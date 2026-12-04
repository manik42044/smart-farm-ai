"""Smart Farm AI Assistant - Streamlit dashboard.   Run:  streamlit run app.py"""
import html
from datetime import date

import pandas as pd
import streamlit as st

from smartfarm import crop as cropmod, district_crop, farms as fm, mandi, ml, report, seasons, soil as soilmod, weather as wx
from smartfarm.config import DATA_GOV_API_KEY, SOIL_FEATURES, SOIL_CLASS_LABELS

st.set_page_config(page_title="Smart Farm AI", page_icon="🌾", layout="wide")
st.markdown("""<style>
:root {
  --farm-green:#214d35;
  --farm-green-2:#3f7850;
  --farm-green-soft:#eaf2e9;
  --farm-cream:#f7f8f4;
  --farm-ink:#1e2b23;
  --farm-muted:#617267;
  --farm-border:#dfe8de;
}
.stApp {
  background:linear-gradient(180deg,#f1f6ef 0%,#fafbf8 34%,#f7f8f5 100%);
  color:var(--farm-ink);
  font-size:18px;
}
.main .block-container {
  max-width:1480px;
  padding-top:1.55rem;
  padding-bottom:3.5rem;
  padding-left:2.2rem;
  padding-right:2.2rem;
}
[data-testid="stSidebar"] {
  background:linear-gradient(180deg,#edf4eb 0%,#f5f7f2 100%);
  border-right:1px solid #d8e4d6;
}
[data-testid="stSidebar"] h1 {
  color:var(--farm-green);
  font-family:ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;
  font-size:1.65rem;
  font-weight:800;
  letter-spacing:-.035em;
}
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
  font-size:1rem !important;
}
.hero {
  background:linear-gradient(118deg,#183e2a 0%,#2d6842 55%,#789052 100%);
  border:1px solid rgba(255,255,255,.16);
  border-radius:26px;
  padding:34px 38px;
  margin:0 0 26px 0;
  box-shadow:0 16px 38px rgba(31,74,45,.15);
}
.hero, .hero * { color:#ffffff !important; }
.hero .eyebrow {
  letter-spacing:.18em;
  font-size:.82rem;
  text-transform:uppercase;
  opacity:.88;
  font-weight:800;
}
.hero h1 {
  font-family:ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;
  margin:.3rem 0 .45rem 0;
  padding:0;
  font-size:2.8rem;
  line-height:1.08;
  font-weight:800;
  letter-spacing:-.045em;
}
.hero .hero-sub { color:#eff7ed !important; opacity:.96; font-size:1.12rem; }
[data-testid="stMetric"] {
  background:#ffffff;
  border:1px solid var(--farm-border);
  border-radius:18px;
  padding:17px 19px;
  box-shadow:0 5px 18px rgba(36,65,43,.055);
}
[data-testid="stMetricLabel"] { color:var(--farm-muted) !important; font-weight:650; font-size:.98rem !important; }
[data-testid="stMetricValue"] { color:#203c2a !important; font-weight:800; font-size:1.65rem !important; }
h1, h2, h3, h4 {
  color:#234b34;
  font-family:ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;
  letter-spacing:-.025em;
}
.stMarkdown h1 { font-size:2.25rem; font-weight:800; }
.stMarkdown h2 { font-size:1.85rem; font-weight:780; margin-top:1.1rem; }
.stMarkdown h3 { font-size:1.42rem; font-weight:750; }
.stMarkdown p, .stMarkdown li { font-size:1.08rem; line-height:1.68; }
.stCaption, [data-testid="stCaptionContainer"] { color:#65766a; font-size:.94rem !important; line-height:1.55; }
label, [data-testid="stWidgetLabel"] p { font-size:1.02rem !important; font-weight:650 !important; color:#334b3b !important; }
input, textarea { font-size:1.05rem !important; }
[data-baseweb="select"] { font-size:1.03rem !important; }
[data-testid="stSidebar"] [role="radiogroup"] { gap:9px; }
[data-testid="stSidebar"] [role="radio"] {
  background:#f9fbf8;
  border:1px solid #dce6d9;
  padding:13px 14px;
  border-radius:13px;
  font-size:1.03rem;
  font-weight:650;
  transition:all .15s ease;
}
[data-testid="stSidebar"] [role="radio"][aria-checked="true"] {
  background:#dcebdd;
  border-color:#8fb297;
  box-shadow:inset 3px 0 0 #39754a;
}
.stButton > button, .stFormSubmitButton > button, [data-testid="stDownloadButton"] button {
  border-radius:13px;
  border:0;
  background:var(--farm-green);
  color:white;
  font-weight:750;
  font-size:1.03rem;
  min-height:3rem;
  padding:.7rem 1.2rem;
  box-shadow:0 5px 14px rgba(33,77,53,.12);
}
.stButton > button:hover, .stFormSubmitButton > button:hover, [data-testid="stDownloadButton"] button:hover {
  background:#173d29;
  color:#fff;
  border:0;
  transform:translateY(-1px);
}
[data-testid="stDataFrame"] { border:1px solid #e3e9df; border-radius:14px; overflow:hidden; }
.section-kicker {
  color:#63806a;
  font-size:.82rem;
  letter-spacing:.15em;
  font-weight:850;
  text-transform:uppercase;
  margin-bottom:.35rem;
}
.section-lead { color:#617466; margin-top:-.35rem; margin-bottom:1rem; font-size:1.08rem; }
.method-card {
  border:1px solid #dce8d9;
  background:linear-gradient(135deg,#f4faf2,#ffffff);
  border-radius:18px;
  padding:18px 20px;
  margin:10px 0 18px 0;
}
.method-card strong { color:#28583b; }
.rec-title {
  font-family:ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;
  color:#234b33;
  font-size:1.55rem;
  font-weight:800;
  line-height:1.25;
  margin:.2rem 0 .25rem 0;
}
.small-muted { color:#718174; font-size:.94rem; }
.crop-name-card {
  min-height:104px;
  display:flex;
  align-items:center;
  justify-content:center;
  text-align:center;
  padding:22px 18px;
  margin:0 0 12px 0;
  border:1px solid #d8e6d7;
  border-radius:18px;
  background:linear-gradient(145deg,#ffffff 0%,#f0f6ee 100%);
  color:#214d35;
  font-size:1.42rem;
  font-weight:800;
  letter-spacing:-.02em;
  box-shadow:0 7px 20px rgba(36,65,43,.055);
}
.crop-name-card:hover { border-color:#9dbb9f; box-shadow:0 10px 24px rgba(36,65,43,.09); }
div[role="radiogroup"] { background:#edf3e9; border:1px solid #dce8d9; padding:9px 13px; border-radius:14px; }
[data-testid="stExpander"] { border:1px solid #e0e9de; border-radius:14px; background:rgba(255,255,255,.72); }
[data-testid="stAlert"] { border-radius:14px; }
hr { border-color:#e0e9de; }
@media (max-width: 900px) {
  .main .block-container { padding-left:1rem; padding-right:1rem; }
  .hero { padding:25px 24px; border-radius:20px; }
  .hero h1 { font-size:2.15rem; }
  .stMarkdown h2 { font-size:1.55rem; }
  .crop-name-card { min-height:84px; font-size:1.2rem; }
}
</style>""", unsafe_allow_html=True)

NEW_FARM = "➕ Add new farm"
SOIL_DEFAULTS = {"N": 250.0, "P": 15.0, "K": 150.0, "pH": 6.8, "EC": 0.4, "OC": 0.6,
                 "S": 12.0, "Zn": 0.7, "Fe": 5.0, "Cu": 0.4, "Mn": 3.0, "B": 0.6}


# ---------- cached helpers ----------
@st.cache_resource(show_spinner="Preparing prediction engine...")
def get_model(kind):
    if kind == "district_crop":
        return district_crop.get_bundle()
    if kind == "crop":
        return cropmod.get_bundle()
    return ml.get_bundle(kind)


@st.cache_data(show_spinner=False)
def cached_district_locations():
    return district_crop.available_locations()


@st.cache_data(show_spinner=False)
def cached_district_profile(state, district, season):
    return district_crop.district_profile(state, district, season)


@st.cache_data(ttl=1800, show_spinner="Fetching weather forecast...")
def cached_forecast(lat, lon):
    return wx.get_forecast(lat, lon)


@st.cache_data(ttl=86400, show_spinner="Reading recent climate for your location...")
def cached_climate(lat, lon):
    return wx.climate_snapshot(lat, lon)


def farm_location(farm):
    lat, lon = farm.get("lat"), farm.get("lon")
    if lat is None or lon is None:
        lat, lon, _ = wx.geocode(farm["location"])
    return lat, lon


def farm_forecast(farm):
    try:
        return cached_forecast(*farm_location(farm))
    except Exception as e:  # network / geocoding problems must not crash the app
        st.warning(f"Weather unavailable: {e}")
        return None


def crop_age(farm):
    return (date.today() - date.fromisoformat(farm["sowing_date"])).days


def show_level(level, text):
    {"success": st.success, "info": st.info, "warning": st.warning, "error": st.error}[level](text)


def hero(farm):
    e = html.escape
    if farm:
        eyebrow, title = farm["state"], farm["farm_name"]
        sub = f"{farm['farmer_name']} · {farm['location']}, {farm['district']}"
    else:
        eyebrow, title, sub = "Smart Farm AI", "Welcome, farmer", "Register your farm to get crop, soil, irrigation and price advice."
    st.markdown(f'<div class="hero"><div class="eyebrow">{e(eyebrow)}</div><h1>{e(title)}</h1>'
                f'<div class="hero-sub">{e(sub)}</div></div>', unsafe_allow_html=True)


# ---------- dashboard sections ----------
def tab_overview(farm):
    area, days = fm.area_in_ha(farm), crop_age(farm)
    stage, _ = wx.crop_stage(farm["crop"], days)
    cols = st.columns(4)
    cols[0].metric("Crop", farm["crop"].title())
    cols[1].metric("Crop age", f"{days} days")
    cols[2].metric("Growth stage", stage.split(" (")[0])
    cols[3].metric("Farm area", f"{area:.2f} ha")

    soil = farm.get("soil_test", {})
    soil_prediction = None
    if set(soil) >= set(SOIL_FEATURES):
        bundle = get_model("soil")
        code, score, _ = ml.predict_soil(bundle, soil)
        quality = ml.prediction_quality(bundle, code)
        predicted_label = SOIL_CLASS_LABELS.get(code, f"Class {code}")
        if quality["level"] == "low":
            soil_prediction = (f"Uncertain — model suggested {predicted_label}", score)
            st.warning(f"AI soil estimate needs confirmation. {quality['message']}")
        else:
            soil_prediction = (predicted_label, score)
            st.info(f"AI soil estimate: **{predicted_label}**. {quality['message']}")
    else:
        st.info("Add a soil test in **Crop & soil** to get an AI fertility prediction.")

    forecast = farm_forecast(farm)
    if forecast is not None:
        today = forecast.iloc[0]
        cols = st.columns(3)
        cols[0].metric("Today", f"{today['tmin']:.0f}°–{today['tmax']:.0f}°C")
        cols[1].metric("Rain chance", f"{today['rain_prob']:.0f}%")
        cols[2].metric("7-day rain", f"{forecast['rain_mm'].sum():.1f} mm")
        alerts = wx.farm_alerts(forecast)
        if alerts:
            with st.expander(f"Weather alerts ({len(alerts)})"):
                for level, message in alerts[:5]:
                    show_level(level, message)
        with st.expander("7-day forecast charts"):
            left, right = st.columns(2)
            left.line_chart(forecast.set_index("date")[["tmax", "tmin"]])
            right.bar_chart(forecast.set_index("date")["rain_mm"])

    st.download_button("Download farm report", report.build_report(farm, area, days, stage,
                       soil_prediction=soil_prediction), file_name=f"{farm['farm_name']}_report.md",
                       mime="text/markdown")


def tab_weather(farm):
    fc = farm_forecast(farm)
    if fc is None:
        return
    ha, days = fm.area_in_ha(farm), crop_age(farm)
    today = fc.iloc[0]
    c = st.columns(4)
    c[0].metric("Today", f"{today['tmin']:.0f}° to {today['tmax']:.0f}°C")
    c[1].metric("Chance of rain", f"{today['rain_prob']:.0f}%", f"{today['rain_mm']:.1f} mm expected")
    c[2].metric("Humidity", f"{today['humidity']:.0f}%")
    c[3].metric("Next 7 days rain", f"{fc['rain_mm'].sum():.0f} mm")
    st.subheader("Should I irrigate today?")
    moisture = st.slider("Current soil moisture (%)", 0, 100, 40,
                         help="0 = bone dry, 100 = field capacity. Use a moisture meter or the feel method.")
    plan = wx.irrigation_plan(fc, moisture, farm["crop"], days, farm["irrigation_method"], ha,
                              farm.get("soil_test", {}).get("pH"))
    show_level(plan["level"], f"**{plan['decision']}** - {plan['reason']}")
    m = st.columns(4)
    m[0].metric("Growth stage", plan["stage"].split(" (")[0], f"Kc = {plan['kc']}")
    m[1].metric("7-day crop water need", f"{plan['need_mm']} mm")
    m[2].metric("Gross irrigation (after losses)", f"{plan['gross_mm']} mm")
    m[3].metric("Water volume for farm", f"{plan['litres']:,} L")
    st.caption(f"Irrigation: {farm['irrigation_method']} · water source: {farm['water_source']}.")
    with st.expander("7-day irrigation breakdown"):
        t = plan["table"][["date", "tmax", "tmin", "humidity", "rain_prob", "rain_mm", "et0", "etc", "deficit"]].copy()
        t["date"] = t["date"].dt.strftime("%a %d %b")
        t.columns = ["Date", "Max °C", "Min °C", "Humidity %", "Rain %", "Rain mm", "ET0 mm", "Crop need mm", "Deficit mm"]
        st.dataframe(t.round(1), hide_index=True, use_container_width=True)


def show_soil_result(farm, vals):
    for warning in soilmod.sanity(vals):
        st.warning(warning)

    bundle = get_model("soil")
    code, _, _ = ml.predict_soil(bundle, vals)
    label = SOIL_CLASS_LABELS.get(code, f"Class {code}")
    quality = ml.prediction_quality(bundle, code)
    assessment = soilmod.assess(vals)
    screening_score = soilmod.health_score(assessment)
    follow_up = soilmod.recommend(vals, fm.area_in_ha(farm))

    if quality["level"] == "low":
        ai_label = "Uncertain — confirm"
    else:
        ai_label = label
    a, b, c = st.columns(3)
    a.metric("AI fertility estimate", ai_label)
    b.metric("Rule-based soil screen", soilmod.summary(assessment))
    c.metric("Screening index", f"{screening_score}/100")

    if quality["level"] == "low":
        st.warning(
            f"The classifier's top class was **{label}**, but it is not sufficiently validated "
            f"for this class. {quality['message']}"
        )
    elif quality["level"] == "moderate":
        st.info(f"Classifier result: **{label}**. {quality['message']}")
    else:
        st.success(f"Classifier result: **{label}**. {quality['message']}")

    st.caption(
        "The AI classifier was trained on the included 880-row dataset. The rule-based screen "
        "uses indicative nutrient bands; neither replaces a current soil laboratory report."
    )
    warnings = ml.input_range_warnings(bundle, vals)
    for warning in warnings:
        st.warning(warning + " Do not rely on the AI class without further testing.")


    with st.expander("Nutrient status and suggested checks"):
        st.dataframe(assessment[["Parameter", "Value", "Unit", "Status"]], hide_index=True, use_container_width=True)
        if follow_up.empty:
            st.success("No major screening flags.")
        else:
            st.dataframe(follow_up, hide_index=True, use_container_width=True)


def tab_soil(farm):
    saved, farm_key = farm.get("soil_test", {}), farm["farm_name"]
    st.caption("Enter the 12 values from your latest soil laboratory report.")
    values = {}
    with st.form(f"soil_form_{farm_key}"):
        columns = st.columns(4)
        for i, key in enumerate(SOIL_FEATURES):
            unit = soilmod.RULES[key][1] if key in soilmod.RULES else ("dS/m" if key == "EC" else "")
            label = f"{key} ({unit})" if unit else key
            values[key] = columns[i % 4].number_input(
                label, min_value=0.0, max_value=14.0 if key == "pH" else 5000.0,
                value=float(saved.get(key, SOIL_DEFAULTS[key])), step=0.1,
                key=f"soil_{farm_key}_{key}")
        submitted = st.form_submit_button("Predict soil fertility", type="primary")
    if submitted:
        farm["soil_test"] = values
        fm.save_farm(farm)
        st.session_state[f"soil_result_{farm_key}"] = values
    else:
        values = st.session_state.get(f"soil_result_{farm_key}", saved)
    if set(values) >= set(SOIL_FEATURES):
        show_soil_result(farm, values)
    else:
        st.info("Enter your soil report values and select **Predict soil fertility**.")


def tab_personal_crop(farm):
    """Personal farm planner using soil/weather inputs plus transparent checks."""
    farm_key = farm["farm_name"]
    climate_state_key = f"personal_climate_{farm_key}"
    result_state_key = f"personal_crop_result_{farm_key}"
    st.markdown("<div class='section-kicker'>Personalized farm planning</div>", unsafe_allow_html=True)
    st.subheader("Personal Farm Crop Planner")
    st.markdown(
        "Use your own soil-test values and the expected growing conditions for this field. "
        "This page is independent of the district-history model and only ranks patterns "
        "found in the nutrient crop benchmark. A ranked match is not a guaranteed crop outcome, yield, or profit."
    )

    profile_cols = st.columns(4)
    profile_cols[0].metric("Farm", farm.get("farm_name", "—"))
    profile_cols[1].metric("District", farm.get("district", "Not set"))
    profile_cols[2].metric("Soil type", str(farm.get("soil_type", "Not recorded")).title())
    profile_cols[3].metric("Farm area", f"{fm.area_in_ha(farm):.2f} ha")

    with st.container(border=True):
        st.markdown("**Local climate prefill**")
        st.caption(
            "Fetch a recent 90-day climate snapshot for the farm location. It is only a starting "
            "reference—not a forecast for the full future crop season. Review and edit every value."
        )
        if st.button("Fetch recent local climate", key=f"fetch_personal_climate_{farm_key}"):
            try:
                lat, lon = farm_location(farm)
                climate = cached_climate(lat, lon)
                st.session_state[climate_state_key] = climate
                st.success(
                    f"Recent climate loaded: {climate['temperature']:.1f} °C mean temperature, "
                    f"{climate['humidity']:.1f}% mean humidity and "
                    f"{climate['rainfall']:.1f} mm per 30-day equivalent rainfall."
                )
            except Exception as exc:
                st.warning(f"Climate prefill is unavailable: {exc}. You can still enter expected values manually.")
        climate = st.session_state.get(climate_state_key, {})
        if climate:
            st.caption(
                "Source: Open-Meteo historical archive. The rainfall figure is a 30-day equivalent "
                "for context only; it is not copied into the model because the benchmark rainfall "
                "aggregation period is not documented."
            )

    saved = farm.get("personal_crop_inputs", {})
    soil_saved = farm.get("soil_test", {})
    defaults = {
        "N": saved.get("N", ""),
        "P": saved.get("P", ""),
        "K": saved.get("K", ""),
        "ph": saved.get("ph", soil_saved.get("pH", "")),
        "temperature": saved.get("temperature", climate.get("temperature", "")),
        "humidity": saved.get("humidity", climate.get("humidity", "")),
        "rainfall": saved.get("rainfall", ""),
    }
    month_names = ["January", "February", "March", "April", "May", "June",
                   "July", "August", "September", "October", "November", "December"]
    previous_month = int(saved.get("planting_month", date.today().month))
    previous_month = min(12, max(1, previous_month))

    st.markdown("### Field inputs")
    st.caption("Use values from a recent soil test and expected growing-season conditions. Do not guess missing measurements.")
    with st.form(f"personal_crop_form_{farm_key}"):
        st.markdown("**1. Soil report**")
        n1, n2, n3, n4 = st.columns(4)
        raw_values = {
            "N": n1.text_input("Nitrogen (N)", value=str(defaults["N"]), placeholder="Required"),
            "P": n2.text_input("Phosphorus (P)", value=str(defaults["P"]), placeholder="Required"),
            "K": n3.text_input("Potassium (K)", value=str(defaults["K"]), placeholder="Required"),
            "ph": n4.text_input("Soil pH", value=str(defaults["ph"]), placeholder="Required"),
        }
        st.markdown("**2. Expected growing conditions**")
        w1, w2, w3 = st.columns(3)
        raw_values["temperature"] = w1.text_input(
            "Mean temperature (°C)", value=str(defaults["temperature"]), placeholder="Required")
        raw_values["humidity"] = w2.text_input(
            "Relative humidity (%)", value=str(defaults["humidity"]), placeholder="Required")
        raw_values["rainfall"] = w3.text_input(
            "Rainfall input (mm, benchmark period)", value=str(defaults["rainfall"]), placeholder="Enter benchmark-compatible value")
        st.markdown("**3. Planting plan**")
        month = st.selectbox("Intended planting month", month_names, index=previous_month - 1)
        water_sources = ["borewell", "canal", "river", "pond", "rain"]
        saved_water_source = str(farm.get("water_source", "rain")).lower()
        water_option = st.selectbox(
            "Water source", water_sources,
            index=water_sources.index(saved_water_source) if saved_water_source in water_sources else 4,
            format_func=lambda value: value.title(),
        )
        units_confirmed = st.checkbox(
            "I have checked that my N, P and K values use a scale compatible with the reference dataset.",
            value=False,
            help="The public benchmark CSV does not define an explicit laboratory unit for N/P/K. Do not assume mg/kg or kg/ha equivalence.",
        )
        submitted = st.form_submit_button(
            "Generate personal crop shortlist", type="primary", use_container_width=True)

    st.info(
        "**Important unit limitation:** the public 2,200-row benchmark does not clearly document the "
        "physical measurement unit for N, P and K in its CSV. The app cannot safely convert arbitrary "
        "soil-lab units. Only continue when the values have been checked against the benchmark's scale. "
        "Soil pH is unitless; temperature is °C, humidity is %, and rainfall is mm."
    )

    if submitted:
        if not units_confirmed:
            st.error("Please confirm the N/P/K measurement scale before requesting a personal shortlist.")
        else:
            try:
                parse_errors = []
                values = {}
                for name, raw in raw_values.items():
                    try:
                        values[name] = float(str(raw).strip())
                    except (TypeError, ValueError):
                        parse_errors.append(f"{name} is missing or is not a number")
                if parse_errors:
                    raise ValueError("; ".join(parse_errors))
                # Match the feature names expected by the trained benchmark pipeline.
                model_values = {
                    "N": values["N"], "P": values["P"], "K": values["K"],
                    "temperature": values["temperature"], "humidity": values["humidity"],
                    "ph": values["ph"], "rainfall": values["rainfall"],
                }
                if not 0 <= values["ph"] <= 14:
                    raise ValueError("Soil pH must be between 0 and 14.")
                if not 0 <= values["humidity"] <= 100:
                    raise ValueError("Relative humidity must be between 0 and 100%.")
                if not -10 <= values["temperature"] <= 60:
                    raise ValueError("Temperature is outside the basic input sanity range (-10 to 60 °C).")
                if values["rainfall"] < 0:
                    raise ValueError("Rainfall cannot be negative.")

                bundle = get_model("crop")
                month_number = month_names.index(month) + 1
                prediction = cropmod.personalized_recommendations(
                    bundle, model_values, top=5, planting_month=month_number,
                    state=farm.get("state", ""), district=farm.get("district", ""),
                )
                values["planting_month"] = month_number
                values["water_access"] = water_option
                farm["personal_crop_inputs"] = values
                history = farm.setdefault("personal_crop_history", [])
                history.insert(0, {
                    "created_at": date.today().isoformat(),
                    "planting_month": month_number,
                    "status": prediction["status"],
                    "top_crops": [item["crop"] for item in prediction["candidates"][:3]],
                })
                farm["personal_crop_history"] = history[:10]
                fm.save_farm(farm)
                st.session_state[result_state_key] = {
                    "prediction": prediction, "values": model_values,
                    "month": month, "water_access": water_option,
                }
            except Exception as exc:
                st.error(f"Could not create the personal crop shortlist: {exc}")

    result = st.session_state.get(result_state_key)
    if not result:
        st.markdown("### How this personal planner works")
        st.write(
            "It combines two independent signals: the crop classifier's relative vote share and "
            "distance from each crop's observed reference profile. The regional sowing calendar is "
            "shown separately, and out-of-range input is rejected rather than extrapolated."
        )
        st.caption("The district-based historical prediction is on its own page and does not feed this model.")
        return

    prediction = result["prediction"]
    model_values = result["values"]

    st.markdown("### Recommended crops")
    if prediction["status"] == "unsupported":
        st.error(prediction["message"])
        for reason in prediction.get("reasons", []):
            st.write(f"• {reason}")
        st.caption("No crop ranking has been generated. Correct the inputs and run the planner again.")
        return
    elif prediction["status"] == "caution":
        st.warning(prediction["message"])
    else:
        st.success(prediction["message"])

    for warning in prediction.get("warnings", []):
        st.warning(warning)

    candidates = prediction.get("candidates", [])
    if not candidates:
        st.info("No crop names are available for the current inputs. Review the values and try again.")
        return

    st.markdown("#### Crop shortlist")
    st.caption("The names below are exploratory matches from the reference dataset, not guaranteed field outcomes.")
    for offset in range(0, len(candidates), 3):
        row_candidates = candidates[offset:offset + 3]
        crop_cols = st.columns(3)
        for col, item in zip(crop_cols, row_candidates):
            with col:
                st.markdown(
                    f"<div class='crop-name-card'>{html.escape(item['crop'].title())}</div>",
                    unsafe_allow_html=True,
                )

    with st.expander("View indicative sowing windows"):
        sowing_rows = []
        for item in candidates:
            if item["calendar_in_window"] is True:
                status = "Within indicative window"
            elif item["calendar_in_window"] is False:
                status = "Outside indicative window"
            else:
                status = "No local window verified"
            sowing_rows.append({"Crop": item["crop"].title(), "Indicative months": item["calendar_window"], "Status": status})
        st.dataframe(pd.DataFrame(sowing_rows), hide_index=True, use_container_width=True)
        st.caption("Sowing windows are indicative. Confirm local variety and sowing dates with the district KVK.")

    st.markdown("### Planning context")
    st.write(
        f"Farm location: {farm.get('district', 'Not recorded')}, {farm.get('state', 'Not recorded')} · "
        f"Planned planting: {result['month']} · Water source: {result['water_access']}"
    )
    st.caption(
        "Water access, soil type, local altitude, variety availability, pests, market demand and "
        "future full-season weather are not features in this benchmark model. Review these separately "
        "with a local KVK/agriculture officer before planting."
    )

    report_lines = [
        f"# Personal Crop Planning Report — {farm.get('farm_name', 'Farm')}",
        f"Generated: {date.today().isoformat()}",
        f"Location: {farm.get('district', '')}, {farm.get('state', '')}",
        f"Planned planting month: {result['month']}",
        f"Water access: {result['water_access']}",
        "", "## Entered field values",
    ]
    report_lines.extend([f"- {name}: {value}" for name, value in model_values.items()])
    report_lines += ["", "## Crop shortlist"]
    report_lines.extend([f"- {item['crop'].title()}" for item in candidates])
    report_lines += [
        "", "## Interpretation", prediction["message"],
        "The shortlist is exploratory and is not a probability of success, yield or profitability.",
        "The public benchmark does not specify explicit physical units for N/P/K or the rainfall aggregation period in the CSV.",
        "The sowing calendar is indicative and not a substitute for current district-specific KVK advice.",
        "The district-based historical crop model is separate from this personal planner.",
    ]
    st.download_button(
        "Download personal crop advisory (Markdown)",
        data="\n".join(report_lines).encode("utf-8"),
        file_name=f"{farm_key.replace(' ', '_')}_personal_crop_advisory.md",
        mime="text/markdown",
    )

    history = farm.get("personal_crop_history", [])
    if history:
        with st.expander("Recent personal crop planning history"):
            st.dataframe(pd.DataFrame(history), hide_index=True, use_container_width=True)


def tab_district_crop(farm):
    """District-level crop planning using historical Indian soil and climate records."""
    farm_key = farm["farm_name"]
    st.markdown("<div class='section-kicker'>Regional agricultural patterns</div>", unsafe_allow_html=True)
    st.subheader("District Crop Intelligence")
    st.markdown("Explore crops historically cultivated in a selected district and season.")
    try:
        locations = cached_district_locations()
        bundle = get_model("district_crop")
    except Exception as exc:
        st.error(f"District-level crop recommendation is unavailable: {exc}")
        return

    states = locations["state"].drop_duplicates().astype(str).tolist()
    matched_state, matched_district = district_crop.match_location(
        farm.get("state", ""), farm.get("district", ""))
    state_index = states.index(matched_state) if matched_state in states else 0
    if matched_state is None or matched_district is None:
        st.info("Your saved farm location does not exactly match a district in this dataset. Select the closest correct State and District below.")

    with st.form(f"district_crop_form_{farm_key}"):
        state = st.selectbox("State / Union Territory", states, index=state_index,
                             key=f"district_state_{farm_key}")
        districts = locations.loc[locations["state"].eq(state), "district"].astype(str).tolist()
        district_index = districts.index(matched_district) if matched_district in districts else 0
        district = st.selectbox("District", districts, index=district_index,
                                key=f"district_name_{farm_key}")
        season_options = district_crop.seasons_for_location(state, district)
        if not season_options:
            st.warning("No historical season records were found for this district.")
            return
        preferred_season = district_crop.current_season_default()
        season_index = season_options.index(preferred_season) if preferred_season in season_options else 0
        season = st.selectbox("Cropping season", season_options, index=season_index,
                              key=f"district_season_{farm_key}")
        submitted = st.form_submit_button("Recommend crops for this district", type="primary")

    if submitted:
        try:
            profile = cached_district_profile(state, district, season)
            top = district_crop.predict_top_details(bundle, profile, top=3)
            st.session_state[f"district_crop_result_{farm_key}"] = {
                "profile": profile, "top": top,
            }
        except Exception as exc:
            st.error(f"Could not prepare this district profile: {exc}")
            return

    result = st.session_state.get(f"district_crop_result_{farm_key}")
    if not result:
        st.caption("Choose a district and season, then request crop recommendations.")
        st.info("This model uses historical district-level soil and climate data. It does not ask for phosphorus or potassium because the source dataset does not contain those measurements.")
        return

    profile, top = result["profile"], result["top"]
    if "year_count" not in profile:
        profile = cached_district_profile(profile["state"], profile["district"], profile["season"])
        st.session_state[f"district_crop_result_{farm_key}"]["profile"] = profile
    if top and isinstance(top[0], tuple):
        top = district_crop.predict_top_details(bundle, profile, top=3)
        st.session_state[f"district_crop_result_{farm_key}"]["top"] = top
    if profile.get("year_count", 0) < 3:
        st.warning(
            f"This district-season baseline uses only {profile.get('year_count', 0)} "
            "completed historical year(s). The crop ranking is weakly supported; check local records before using it."
        )
    profile_warnings = district_crop.input_range_warnings(bundle, profile)
    for warning in profile_warnings:
        st.warning(warning + " Treat the ranking as exploratory until the source values are checked.")
    st.caption(
        f"Historical district profile: {profile['district']}, {profile['state']} · "
        f"reference years {profile['years']} · {profile['year_count']} years / "
        f"{profile['records']} district-season records"
    )

    notes = set()
    st.subheader("District crop shortlist")
    st.caption("These names reflect historical district-level crop patterns, not a field-specific suitability guarantee.")
    district_cols = st.columns(min(3, len(top))) if top else []
    for index, item in enumerate(top):
        crop = item["crop"]
        sowing = seasons.season_info(crop, state=profile["state"], district=profile["district"])
        notes.add(sowing["note"])
        with district_cols[index]:
            st.markdown(
                f"<div class='crop-name-card'>{html.escape(crop.title())}</div>",
                unsafe_allow_html=True,
            )
    if notes:
        st.caption(" ".join(sorted(notes)))

    selected_crop = st.selectbox("View crop details", [item["crop"] for item in top],
                                 key=f"district_crop_pick_{farm_key}")
    selected_detail = seasons.season_info(
        selected_crop, state=profile["state"], district=profile["district"])
    if selected_detail["in_window"] is False:
        st.warning(f"{selected_crop} is outside its indicative sowing period. Suggested months: {selected_detail['window']}.")
    elif selected_detail["in_window"] is True:
        st.success(f"{selected_crop} is within its indicative sowing period for the current month.")
    with st.expander("View district soil and climate profile"):
        st.dataframe(district_crop.profile_summary(profile), hide_index=True, use_container_width=True)
        st.caption("Soil properties are district averages from SoilGrids 0–30 cm; total nitrogen is not the same as Soil Health Card available nitrogen. No phosphorus or potassium fields are present in this source.")

    with st.expander("Optional cost and profit estimate"):
        crop_key = str(selected_crop).strip().lower()
        default_yield, default_cost = mandi.YIELD_COST.get(crop_key, (20, 40000))
        price_key = f"price_{farm_key}_{crop_key}"
        if st.button("Fetch latest mandi price", key=f"fetch_{farm_key}_{crop_key}"):
            try:
                prices = mandi.latest_prices(mandi.fetch_mandi(
                    mandi.mandi_name(crop_key), farm["state"], st.session_state.get("api_key")))
                if prices.empty:
                    st.warning("No matching market price found.")
                else:
                    st.session_state[price_key] = float(prices["modal_price"].mean())
            except Exception as exc:
                st.warning(str(exc))
        st.session_state.setdefault(price_key, 2500.0)
        st.session_state.setdefault(f"yield_{price_key}", float(default_yield))
        st.session_state.setdefault(f"cost_{price_key}", float(default_cost))
        a, b, c = st.columns(3)
        price = a.number_input("Price (Rs/quintal)", min_value=0.0, key=price_key)
        yield_q = b.number_input("Yield (quintal/ha)", min_value=0.0, key=f"yield_{price_key}")
        cost = c.number_input("Cost (Rs/ha)", min_value=0.0, key=f"cost_{price_key}")
        estimate = mandi.estimate_profit(price, yield_q, cost, fm.area_in_ha(farm))
        metrics = st.columns(3)
        metrics[0].metric("Estimated revenue", f"Rs {estimate['revenue']:,.0f}")
        metrics[1].metric("Estimated cost", f"Rs {estimate['cost']:,.0f}")
        metrics[2].metric("Estimated net", f"Rs {estimate['profit']:,.0f}")
        st.caption("Editable planning estimate, not a guaranteed return.")


def tab_mandi(farm):
    commodity = st.text_input("Commodity (Agmarknet name)", mandi.mandi_name(farm["crop"]), key=f"com_{farm['farm_name']}")
    if st.button("Fetch latest prices", type="primary"):
        try:
            df = mandi.fetch_mandi(commodity, farm["state"], st.session_state.get("api_key"))
            if not df.empty:
                mandi.save_history(df)
        except Exception as e:
            st.warning(f"Live fetch failed: {e}\n\nShowing saved history instead.")
    hist = mandi.load_history(commodity, farm["state"])
    cur = mandi.latest_prices(hist)
    if cur.empty:
        st.info(f"No price data for '{commodity}' in {farm['state']} yet. Add your free data.gov.in API key in the sidebar and fetch.")
        return
    market_view = st.radio(
        "Market view", ["Current prices", "Compare markets", "History & trend"],
        horizontal=True, key=f"market_view_{farm['farm_name']}"
    )
    if market_view == "Current prices":
        st.caption("Prices in Rs/quintal; ⭐ = your district (listed first).")
        st.dataframe(mandi.current_table(cur, farm["district"]).head(25), hide_index=True)
        k = st.columns(3)
        k[0].metric("Lowest", f"Rs {cur['min_price'].min():,.0f}")
        k[1].metric("Highest", f"Rs {cur['max_price'].max():,.0f}")
        k[2].metric("Average modal", f"Rs {cur['modal_price'].mean():,.0f}")
    elif market_view == "Compare markets":
        g = mandi.compare_markets(cur)
        st.bar_chart(g["modal_price"])
        st.dataframe(g)
        st.success(f"Best modal price: **{g.index[0]}** (Rs {g.iloc[0]['modal_price']:,.0f}/q). Subtract transport and handling costs before deciding.")
    else:
        tr = mandi.price_trend(hist)
        if tr is None:
            st.info("Need at least 5 days of saved history. Prices are stored every time you fetch - fetch daily to build the chart.")
        else:
            st.line_chart(tr["daily"].rename("Average modal price"))
            st.metric(f"Trend: {tr['direction']}", f"Rs {tr['estimate_7d']:,.0f}/q in 7 days", f"{tr['slope']:+.1f} Rs/q per day")
            st.caption("Simple linear trend - an indication, not a guarantee.")


def tab_journal(farm):
    """Persistent field notebook for day-to-day farm operations."""
    st.caption("Keep a simple history of field work, scouting observations and input applications.")
    activity_date = activity = quantity = notes = None
    fk = farm["farm_name"]
    with st.form(f"journal_form_{fk}"):
        left, right = st.columns(2)
        activity_date = left.date_input("Activity date", date.today(), key=f"journal_date_{fk}")
        activity = right.selectbox(
            "Activity", ["Irrigation", "Sowing / transplanting", "Fertiliser application", "Weeding",
                         "Pest / disease scouting", "Harvest", "Soil sampling", "Other"],
            key=f"journal_activity_{fk}")
        quantity = st.text_input("Quantity / details (optional)", placeholder="e.g. 2 hours, 500 litres, 20 kg")
        notes = st.text_area("Field notes", placeholder="What was done? What did you observe?")
        submitted = st.form_submit_button("Save field entry", type="primary")
    if submitted:
        fm.add_activity(fk, activity, activity_date.isoformat(), notes, quantity)
        st.success("Field entry saved to this farm profile.")
        st.rerun()

    entries = farm.get("journal", [])
    st.subheader("Field history")
    if not entries:
        st.info("No field activities recorded yet. Add the first entry above.")
        return
    frame = pd.DataFrame(entries)
    for col in ("date", "activity", "quantity", "notes"):
        if col not in frame:
            frame[col] = ""
    frame = frame[["date", "activity", "quantity", "notes"]].rename(
        columns={"date": "Date", "activity": "Activity", "quantity": "Quantity / details", "notes": "Field notes"})
    st.dataframe(frame, hide_index=True, use_container_width=True)
    st.download_button("Download field journal (CSV)", frame.to_csv(index=False).encode("utf-8-sig"),
                       file_name=f"{fk}_field_journal.csv", mime="text/csv")


def tab_profile(farm):
    f = farm or {}
    with st.form("profile"):
        c1, c2 = st.columns(2)
        name = c1.text_input("Farm name", f.get("farm_name", ""), disabled=bool(farm))
        farmer = c2.text_input("Farmer name", f.get("farmer_name", ""))
        loc = c1.text_input("Village / city (used for weather)", f.get("location", ""))
        district = c2.text_input("District", f.get("district", ""))
        state = c1.text_input("State", f.get("state", "Jammu and Kashmir"))
        soil_types = ["Loam", "Clay", "Sandy", "Silt", "Clay loam", "Sandy loam", "Other"]
        soil_type = c2.selectbox("Soil type", soil_types, soil_types.index(f["soil_type"]) if f.get("soil_type") in soil_types else 0)
        area = c1.number_input("Land area", 0.01, value=float(f.get("land_area", 1.0)), step=0.25)
        unit = c2.selectbox("Area unit", ["acres", "hectares"], 0 if f.get("area_unit", "acres") == "acres" else 1)
        crop = c1.text_input("Current crop (e.g. rice, maize, wheat, apple)", f.get("crop", ""))
        sowing = c2.date_input("Sowing / planting date", date.fromisoformat(f["sowing_date"]) if f.get("sowing_date") else date.today())
        methods, sources = ["drip", "sprinkler", "flood", "rainfed"], ["borewell", "canal", "river", "pond", "rain"]
        method = c1.selectbox("Irrigation method", methods, methods.index(f["irrigation_method"]) if f.get("irrigation_method") in methods else 0)
        source = c2.selectbox("Water source", sources, sources.index(f["water_source"]) if f.get("water_source") in sources else 0)
        st.caption("GPS (optional): leave 0 to detect automatically from the village/city name.")
        g1, g2 = st.columns(2)
        lat = g1.number_input("Latitude", -90.0, 90.0, float(f.get("lat") or 0.0), format="%.4f")
        lon = g2.number_input("Longitude", -180.0, 180.0, float(f.get("lon") or 0.0), format="%.4f")
        saved = st.form_submit_button("💾 Save farm", type="primary")
    if saved:
        if not all([name.strip(), farmer.strip(), loc.strip(), district.strip(), state.strip(), crop.strip()]):
            st.error("Please fill in all text fields.")
            return
        new = dict(f, farm_name=name.strip(), farmer_name=farmer.strip(), location=loc.strip(), district=district.strip(),
                   state=state.strip(), soil_type=soil_type, land_area=area, area_unit=unit, crop=crop.strip().lower(),
                   sowing_date=sowing.isoformat(), irrigation_method=method, water_source=source)
        new.setdefault("soil_test", {})
        if bool(lat) != bool(lon):
            st.error("Enter both latitude and longitude, or leave both as 0 for automatic location detection.")
            return
        if lat and lon:
            new["lat"], new["lon"] = lat, lon
        else:
            try:
                new["lat"], new["lon"], _ = wx.geocode(loc.strip())
            except Exception as e:
                new["lat"] = new["lon"] = None
                st.warning(f"Could not detect GPS ({e}). Weather features will retry automatically.")
        fm.save_farm(new)
        st.session_state.update(pending_farm=new["farm_name"], flash=f"Profile saved for '{new['farm_name']}'.")
        st.rerun()
    if farm and st.button("🗑️ Delete this farm"):
        fm.delete_farm(farm["farm_name"])
        st.session_state.pop("farm_select", None)
        st.rerun()


# ---------- page navigation ----------
def render_selected_page(page, farm):
    if page == "🏡 Dashboard":
        tab_overview(farm)
    elif page == "🌱 Personal crop planner":
        tab_personal_crop(farm)
    elif page == "🗺️ District crop intelligence":
        tab_district_crop(farm)
    elif page == "🧪 Soil fertility":
        tab_soil(farm)
    elif page == "🌦️ Weather & irrigation":
        tab_weather(farm)
    elif page == "📒 Farm profile":
        tab_profile(farm)
    elif page == "📝 Field journal":
        tab_journal(farm)
    elif page == "💹 Mandi prices":
        tab_mandi(farm)


farms = fm.load_farms()
if "pending_farm" in st.session_state:
    st.session_state["farm_select"] = st.session_state.pop("pending_farm")
options = list(farms) + [NEW_FARM]
if st.session_state.get("farm_select") not in options:
    st.session_state.pop("farm_select", None)

if st.session_state.get("active_page") == "🌾 Crop recommendation":
    st.session_state["active_page"] = "🌱 Personal crop planner"

with st.sidebar:
    st.title("🌾 Smart Farm AI")
    st.caption("Farm decision-support workspace")
    if fm.uses_session_storage():
        st.info("Hosted demonstration mode: farm details stay in this browser session and are not saved permanently. Avoid entering sensitive personal information.")
    selected = st.selectbox("Active farm", options, key="farm_select") if farms else NEW_FARM
    st.divider()
    if farms:
        st.markdown("**PAGES**")
        page = st.radio(
            "Navigate",
            ["🏡 Dashboard", "🌱 Personal crop planner", "🗺️ District crop intelligence",
             "🧪 Soil fertility", "🌦️ Weather & irrigation", "📒 Farm profile",
             "📝 Field journal", "💹 Mandi prices"],
            label_visibility="collapsed",
            key="active_page",
        )
    else:
        page = "📒 Farm profile"
    with st.expander("Mandi API key (optional)"):
        st.text_input("data.gov.in API key", DATA_GOV_API_KEY, type="password", key="api_key")
    st.caption("Predictions are decision support. Confirm important actions with a local KVK or agriculture officer.")

farm = farms.get(selected)
hero(farm)
if "flash" in st.session_state:
    st.success(st.session_state.pop("flash"))
if farm is None:
    st.info("Create your farm profile first. Once saved, the dashboard pages will appear in the left sidebar.")
    tab_profile(None)
else:
    render_selected_page(page, farm)
