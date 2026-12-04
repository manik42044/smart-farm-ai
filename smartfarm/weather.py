"""Weather forecast (Open-Meteo, no API key), farm alerts and ET-based irrigation planning."""
import numpy as np
import pandas as pd
import requests
from datetime import date, timedelta

GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
DAILY = ["precipitation_probability_max", "precipitation_sum", "temperature_2m_max", "temperature_2m_min",
         "relative_humidity_2m_mean", "et0_fao_evapotranspiration"]
RENAME = {"time": "date", "precipitation_probability_max": "rain_prob", "precipitation_sum": "rain_mm",
          "temperature_2m_max": "tmax", "temperature_2m_min": "tmin",
          "relative_humidity_2m_mean": "humidity", "et0_fao_evapotranspiration": "et0"}

# crop: (Kc initial, Kc mid, Kc end, season length in days) - FAO-56 style coefficients
KC = {"rice": (1.05, 1.20, 0.90, 130), "maize": (0.30, 1.20, 0.60, 110), "wheat": (0.30, 1.15, 0.40, 140),
      "chickpea": (0.40, 1.00, 0.35, 110), "lentil": (0.40, 1.10, 0.30, 110), "cotton": (0.35, 1.20, 0.70, 170),
      "potato": (0.50, 1.15, 0.75, 110), "tomato": (0.60, 1.15, 0.80, 120), "mustard": (0.35, 1.15, 0.35, 120),
      "sugarcane": (0.40, 1.25, 0.75, 300), "apple": (0.60, 1.20, 0.75, 200), "mungbean": (0.40, 1.05, 0.30, 85)}
KC_DEFAULT = (0.50, 1.05, 0.75, 120)
EFFICIENCY = {"drip": 0.90, "sprinkler": 0.75, "flood": 0.50, "rainfed": 0.60}


def geocode(place):
    r = requests.get(GEO_URL, params={"name": place, "count": 1, "language": "en"}, timeout=10)
    r.raise_for_status()
    res = r.json().get("results")
    if not res:
        raise ValueError(f"Location '{place}' not found. Enter latitude/longitude in the farm profile.")
    return res[0]["latitude"], res[0]["longitude"], res[0].get("name", place)


def get_forecast(lat, lon, days=7):
    r = requests.get(FORECAST_URL, timeout=15, params={
        "latitude": lat, "longitude": lon, "daily": ",".join(DAILY),
        "forecast_days": days, "timezone": "auto"})
    r.raise_for_status()
    df = pd.DataFrame(r.json()["daily"]).rename(columns=RENAME)
    df["date"] = pd.to_datetime(df["date"])
    num = [c for c in df.columns if c != "date"]
    df[num] = df[num].apply(pd.to_numeric, errors="coerce")
    df[["tmax", "tmin"]] = df[["tmax", "tmin"]].ffill().bfill()
    return df.fillna({"rain_prob": 0, "rain_mm": 0, "humidity": 50, "et0": 4.0})


def climate_snapshot(lat, lon, days=90):
    """Recent real climate (ERA5 archive) used to pre-fill the crop recommender."""
    end = date.today() - timedelta(days=6)  # archive lags by a few days
    r = requests.get(ARCHIVE_URL, timeout=20, params={
        "latitude": lat, "longitude": lon, "start_date": (end - timedelta(days=days)).isoformat(),
        "end_date": end.isoformat(), "timezone": "auto",
        "daily": "temperature_2m_mean,relative_humidity_2m_mean,precipitation_sum"})
    r.raise_for_status()
    d = pd.DataFrame(r.json()["daily"]).apply(pd.to_numeric, errors="coerce")
    return {"temperature": round(float(d["temperature_2m_mean"].mean()), 1),
            "humidity": round(float(d["relative_humidity_2m_mean"].mean()), 1),
            "rainfall": round(float(d["precipitation_sum"].sum() / (days / 30)), 1)}  # mm per month


def crop_stage(crop, days_since_sowing):
    """Growth stage and crop coefficient (Kc) from crop age."""
    ini, mid, end, total = KC.get(str(crop).strip().lower(), KC_DEFAULT)
    f = max(days_since_sowing, 0) / total
    if f < 0.20: return "Initial", ini
    if f < 0.45: return "Development", round(ini + (mid - ini) * (f - 0.20) / 0.25, 2)
    if f < 0.75: return "Mid-season (peak water demand)", mid
    if f <= 1.0: return "Late season", round(mid + (end - mid) * (f - 0.75) / 0.25, 2)
    return "Maturity / harvest window", end


def farm_alerts(df):
    """Plain-language warnings for the next days."""
    out = []
    for _, r in df.iterrows():
        d = r["date"].strftime("%a %d %b")
        if r["tmax"] >= 40: out.append(("error", f"{d}: Heatwave ({r['tmax']:.0f} °C) - irrigate in the evening, mulch, avoid spraying."))
        elif r["tmax"] >= 35: out.append(("warning", f"{d}: Heat stress risk ({r['tmax']:.0f} °C) for flowering/fruiting crops."))
        if r["tmin"] <= 2: out.append(("error", f"{d}: Frost risk ({r['tmin']:.0f} °C) - protect nurseries, light irrigation in the evening helps."))
        elif r["tmin"] <= 5: out.append(("warning", f"{d}: Cold night ({r['tmin']:.0f} °C) - slows germination and growth."))
        if r["rain_mm"] >= 40: out.append(("error", f"{d}: Heavy rain ({r['rain_mm']:.0f} mm) - clear drains, delay harvest/spraying."))
        elif r["rain_prob"] >= 70: out.append(("info", f"{d}: Rain likely ({r['rain_prob']:.0f}%) - postpone fertiliser and pesticide spraying."))
        if r["humidity"] >= 85 and 15 <= (r["tmax"] + r["tmin"]) / 2 <= 30:
            out.append(("warning", f"{d}: Humid + mild weather may favour fungal pressure in susceptible crops; inspect the field. This is a weather alert, not a disease diagnosis."))
    return out


def irrigation_plan(df, moisture, crop, days_since_sowing, method, area_ha, ph=None):
    """FAO-style water balance for the next 7 days + a simple go / no-go decision."""
    stage, kc = crop_stage(crop, days_since_sowing)
    t = df.copy()
    t["kc"] = kc
    t["etc"] = t["et0"] * kc  # crop water demand, mm/day
    t["eff_rain"] = np.where(t["rain_mm"] >= 5, t["rain_mm"] * 0.8, t["rain_mm"] * 0.3)
    t["deficit"] = (t["etc"] - t["eff_rain"]).clip(lower=0)
    eff = EFFICIENCY.get(str(method).lower(), 0.6)
    need_mm = float(t["deficit"].sum()) * (1 - moisture / 100)  # stored soil water covers part of demand
    gross_mm = need_mm / eff
    litres = gross_mm * area_ha * 10_000  # 1 mm over 1 ha = 10,000 L

    today = t.iloc[0]
    rain_today = today["rain_prob"] > 60 or today["rain_mm"] >= 5
    rain_soon = bool((t["rain_prob"].iloc[1:4] > 60).any())
    if moisture >= 60:
        level, decision, why = "success", "NO IRRIGATION NEEDED", "Soil moisture is sufficient."
    elif rain_today:
        level, decision = ("warning", "IRRIGATE LIGHTLY") if moisture < 30 else ("info", "WAIT FOR RAIN")
        why = (f"Rain likely today ({today['rain_prob']:.0f}%, {today['rain_mm']:.1f} mm). "
               + ("Soil is very dry, so give a light irrigation only." if moisture < 30 else "Re-check soil after the rain."))
    elif moisture < 30:
        level, decision, why = "error", "IRRIGATE NOW", "Soil moisture is critically low and no rain is expected today."
    elif rain_soon:
        level, decision, why = "info", "WAIT AND MONITOR", "Rain is likely within 3 days; check soil daily."
    else:
        level, decision, why = "warning", "IRRIGATE SOON", "Moisture is moderate and no rain is forecast soon."
    notes = []
    if today["tmax"] >= 30: notes.append(f"High temperature ({today['tmax']:.0f} °C) increases evaporation.")
    if today["humidity"] < 40: notes.append("Low humidity increases crop water demand.")
    if ph is not None and not 5.5 <= ph <= 8.5: notes.append(f"Soil pH {ph} is outside 5.5-8.5; water/nutrient uptake may be poor.")
    if str(method).lower() == "drip": notes.append("Drip: split the volume into short daily runs.")
    return dict(level=level, decision=decision, reason=" ".join([why] + notes), stage=stage, kc=kc,
                need_mm=round(need_mm, 1), gross_mm=round(gross_mm, 1), litres=int(litres), table=t)
