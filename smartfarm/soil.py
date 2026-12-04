"""Transparent soil screening based on indicative Soil Health Card-style bands.

This module intentionally does not train a classifier: a model trained on invented
fertility labels would create misleading confidence. Interpretations below are
screening flags, not laboratory prescriptions.
"""
import pandas as pd

# Screening bands. N/P/K are in kg/ha; micronutrients in mg/kg (often shown as ppm).
# Local laboratory methods and state recommendations can differ.
RULES = {
    "N": ("Nitrogen", "kg/ha", 280, 560),
    "P": ("Available phosphorus", "kg/ha", 11, 25),
    "K": ("Available potassium", "kg/ha", 110, 280),
    "OC": ("Organic carbon", "%", 0.5, 0.75),
    "S": ("Sulphur", "mg/kg", 10, None),
    "Zn": ("Zinc", "mg/kg", 0.6, None),
    "Fe": ("Iron", "mg/kg", 4.5, None),
    "Cu": ("Copper", "mg/kg", 0.2, None),
    "Mn": ("Manganese", "mg/kg", 2.0, None),
    "B": ("Boron", "mg/kg", 0.5, None),
}

PLAUSIBLE = {
    "N": (20, 1000), "P": (1, 200), "K": (20, 1500), "pH": (3.5, 10),
    "EC": (0, 8), "OC": (0.05, 4), "S": (1, 200), "Zn": (0.05, 50),
    "Fe": (0.5, 200), "Cu": (0.05, 50), "Mn": (0.5, 200), "B": (0.05, 20),
}


def _band(value, low, high):
    if value < low:
        return "Low", 0.0
    if high is not None and value <= high:
        return "Medium", 0.7
    if high is not None and value > high:
        return "High", 1.0
    return "Adequate", 1.0


def _ph_status(value):
    if value < 5.5:
        return "Strongly acidic", 0.0
    if value < 6.5:
        return "Moderately acidic", 0.5
    if value <= 7.5:
        return "Near neutral", 1.0
    if value <= 8.5:
        return "Alkaline", 0.5
    return "Strongly alkaline", 0.0


def _ec_status(value):
    if value < 2:
        return "Low salinity signal", 1.0
    if value < 4:
        return "Check salinity sensitivity", 0.5
    return "Elevated salinity signal", 0.0


def assess(soil):
    """Return a parameter-level screen with value, unit, status and score."""
    rows = []
    for key, (name, unit, low, high) in RULES.items():
        value = float(soil[key])
        rating, score = _band(value, low, high)
        rows.append((key, name, value, unit, rating, score))
    for key, name, unit, fn in (
        ("pH", "Soil pH", "", _ph_status),
        ("EC", "Electrical conductivity", "dS/m", _ec_status),
    ):
        rating, score = fn(float(soil[key]))
        rows.append((key, name, float(soil[key]), unit, rating, score))
    df = pd.DataFrame(rows, columns=["Key", "Parameter", "Value", "Unit", "Rating", "score"])
    icons = {"Low": "🔴", "Medium": "🟡", "Adequate": "🟢", "Near neutral": "🟢",
             "High": "🟢", "Strongly acidic": "🔴", "Moderately acidic": "🟡",
             "Alkaline": "🟡", "Strongly alkaline": "🔴", "Low salinity signal": "🟢",
             "Check salinity sensitivity": "🟡", "Elevated salinity signal": "🔴"}
    df["Status"] = [f"{icons.get(r, '⚪')} {r}" for r in df["Rating"]]
    return df


def health_score(assessment):
    """A simple screening index (0-100), not an official Soil Health Card score."""
    if assessment.empty:
        return 0
    return int(round(assessment["score"].mean() * 100))


def summary(assessment):
    """Plain-language summary derived from the parameter screening."""
    low = int(assessment["Rating"].isin(["Low", "Strongly acidic", "Strongly alkaline", "Elevated salinity signal"]).sum())
    caution = int(assessment["Rating"].isin(["Medium", "Moderately acidic", "Alkaline", "Check salinity sensitivity"]).sum())
    if low:
        return f"{low} parameter(s) need attention"
    if caution:
        return f"{caution} parameter(s) should be monitored"
    return "No major screening flags"


def recommend(soil, area_ha=None):
    """Provide next-step guidance without inventing crop-specific fertilizer rates."""
    recs = []

    def add(priority, problem, action):
        recs.append({"Priority": priority, "Finding": problem, "Suggested next step": action})

    ph, ec = float(soil["pH"]), float(soil["EC"])
    if ph < 6.0:
        add("High", f"Acidic soil (pH {ph:.1f})",
            "Ask the soil laboratory for lime requirement / buffer-pH guidance before applying lime.")
    elif ph > 8.5:
        add("High", f"Strongly alkaline soil (pH {ph:.1f})",
            "Check sodicity (ESP/SAR), irrigation-water quality and drainage; gypsum need must be lab-calculated.")
    elif ph > 7.5:
        add("Medium", f"Alkaline tendency (pH {ph:.1f})",
            "Retest pH and review organic matter and micronutrient availability with a local agronomist.")
    if ec >= 4:
        add("High", f"Elevated EC ({ec:.2f} dS/m)",
            "Test irrigation-water salinity and drainage; select salt-tolerant crops only after local advice.")
    elif ec >= 2:
        add("Medium", f"EC needs monitoring ({ec:.2f} dS/m)",
            "Monitor soil and irrigation-water EC, especially for salt-sensitive crops.")

    for key, (name, unit, low, high) in RULES.items():
        value = float(soil[key])
        rating, _ = _band(value, low, high)
        if rating == "Low":
            add("High" if key in ("N", "P", "K", "OC") else "Medium",
                f"Low {name} ({value:g} {unit})",
                "Request a crop- and season-specific nutrient recommendation from the Soil Health Card / KVK. "
                "Do not apply a fixed dose from this screening alone.")

    order = {"High": 0, "Medium": 1}
    recs.sort(key=lambda row: order[row["Priority"]])
    return pd.DataFrame(recs, columns=["Priority", "Finding", "Suggested next step"])


def sanity(soil):
    """Warn about values outside broad plausibility checks; confirm laboratory units."""
    warnings = []
    for key, (low, high) in PLAUSIBLE.items():
        value = float(soil[key])
        if not low <= value <= high:
            warnings.append(
                f"{key} = {value:g} is outside a broad check range ({low}–{high}). "
                "Please verify the laboratory value and unit."
            )
    return warnings
