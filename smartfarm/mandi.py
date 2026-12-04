"""Mandi (market) prices from Agmarknet via data.gov.in, local price history, trend and profit estimate."""
import numpy as np
import pandas as pd
import requests

from .config import COMMODITY_MAP, DATA_GOV_API_KEY, HISTORY_FILE, MANDI_URL

HIST_COLS = ["arrival_date", "state", "district", "market", "commodity", "variety",
             "min_price", "max_price", "modal_price"]
# crop: (indicative yield q/ha, indicative cost Rs/ha). Illustrative averages - farmers should edit them.
YIELD_COST = {"rice": (40, 55000), "maize": (45, 45000), "chickpea": (15, 30000), "kidneybeans": (14, 40000),
              "pigeonpeas": (14, 35000), "mungbean": (8, 25000), "blackgram": (8, 25000), "lentil": (10, 28000),
              "mothbeans": (6, 20000), "cotton": (20, 70000), "jute": (25, 50000), "watermelon": (250, 90000),
              "muskmelon": (150, 80000), "banana": (400, 150000), "papaya": (400, 120000), "mango": (100, 80000)}


def mandi_name(crop):
    return COMMODITY_MAP.get(str(crop).lower(), str(crop).title())


def fetch_mandi(commodity, state, api_key=None, limit=500):
    """Latest prices (Rs/quintal). Raises RuntimeError without an API key."""
    key = api_key or DATA_GOV_API_KEY
    if not key:
        raise RuntimeError("No data.gov.in API key. Get a free key and paste it in the sidebar "
                           "(or: export DATA_GOV_API_KEY=<key>).")
    base = {"api-key": key, "format": "json", "limit": limit}
    records = []
    for extra in ({"filters[state.keyword]": state, "filters[commodity]": commodity},
                  {"filters[commodity]": commodity}):  # fallback: filter by state afterwards
        r = requests.get(MANDI_URL, params={**base, **extra}, timeout=20)
        r.raise_for_status()
        records = r.json().get("records", [])
        if records:
            break
    df = pd.DataFrame(records)
    if df.empty:
        return pd.DataFrame(columns=HIST_COLS)
    df.columns = df.columns.str.lower()
    if not set(HIST_COLS) <= set(df.columns):
        raise RuntimeError("Unexpected API response format.")
    df = df[df["state"].str.lower() == state.lower()][HIST_COLS].copy()
    for c in ("min_price", "max_price", "modal_price"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["arrival_date"] = pd.to_datetime(df["arrival_date"], dayfirst=True, errors="coerce")
    return df.dropna(subset=["arrival_date", "modal_price"])


def save_history(df):
    frames = [df]
    if HISTORY_FILE.exists():
        frames.insert(0, pd.read_csv(HISTORY_FILE, parse_dates=["arrival_date"]))
    pd.concat(frames).drop_duplicates(HIST_COLS[:6], keep="last").to_csv(HISTORY_FILE, index=False)


def load_history(commodity, state):
    if not HISTORY_FILE.exists():
        return pd.DataFrame(columns=HIST_COLS)
    h = pd.read_csv(HISTORY_FILE, parse_dates=["arrival_date"])
    return h[(h["commodity"].str.lower() == commodity.lower()) & (h["state"].str.lower() == state.lower())]


def latest_prices(df):
    if df.empty:
        return df
    newest = df.groupby(["market", "variety"])["arrival_date"].transform("max")
    return df[df["arrival_date"] == newest]


def current_table(cur, district):
    cur = cur.assign(nearby=cur["district"].str.lower() == district.lower())
    cur = cur.sort_values(["nearby", "modal_price"], ascending=[False, False])
    out = cur[["market", "district", "variety", "arrival_date", "min_price", "max_price", "modal_price"]].copy()
    out["arrival_date"] = out["arrival_date"].dt.strftime("%d-%m-%Y")
    out.insert(0, "your district", np.where(cur["nearby"], "⭐", ""))
    return out


def compare_markets(cur, top=10):
    return (cur.groupby("market").agg(district=("district", "first"), min_price=("min_price", "min"),
                                      max_price=("max_price", "max"), modal_price=("modal_price", "mean"))
            .round(0).sort_values("modal_price", ascending=False).head(top))


def price_trend(hist):
    """Linear trend of the daily average modal price (needs >= 5 days of saved history)."""
    daily = hist.groupby("arrival_date")["modal_price"].mean()
    if len(daily) < 5:
        return None
    x = (daily.index - daily.index[0]).days.values
    slope, icpt = np.polyfit(x, daily.values, 1)
    direction = ("RISING" if slope > 0.001 * daily.mean() else
                 "FALLING" if slope < -0.001 * daily.mean() else "STABLE")
    est = max(slope * (x[-1] + 7) + icpt, 0)
    return dict(daily=daily, slope=float(slope), direction=direction, estimate_7d=float(est))


def estimate_profit(price_q, yield_q_ha, cost_ha, area_ha):
    revenue, cost = price_q * yield_q_ha * area_ha, cost_ha * area_ha
    profit = revenue - cost
    return dict(revenue=revenue, cost=cost, profit=profit, roi=(profit / cost * 100) if cost else 0.0,
                breakeven_price=(cost_ha / yield_q_ha) if yield_q_ha else 0.0)
