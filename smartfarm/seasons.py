"""Indicative crop sowing windows, with Jammu and Kashmir calendars where available."""
from datetime import date

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# General India windows for the benchmark crops; local conditions can shift these dates.
INDIA = {
    "rice": ("Kharif", [6, 7]), "maize": ("Kharif", [6, 7]),
    "chickpea": ("Rabi", [10, 11]), "kidneybeans": ("Kharif", [5, 6, 7]),
    "pigeonpeas": ("Kharif", [6, 7]), "mothbeans": ("Kharif", [6, 7]),
    "mungbean": ("Zaid / Kharif", [3, 4, 6, 7]), "blackgram": ("Kharif", [6, 7]),
    "lentil": ("Rabi", [10, 11]), "watermelon": ("Zaid", [2, 3]),
    "muskmelon": ("Zaid", [2, 3]), "cotton": ("Kharif", [4, 5, 6]),
    "jute": ("Kharif", [3, 4, 5]),
}

JAMMU_PLAINS = {
    "rice": ("Kharif", [6, 7]), "maize": ("Kharif / spring", [3, 4, 5, 6]),
    "chickpea": ("Rabi", [10, 11]), "kidneybeans": ("Kharif", [5, 6, 7]),
    "pigeonpeas": ("Kharif", [6, 7]), "mothbeans": ("Kharif", [6, 7]),
    "mungbean": ("Summer / Kharif", [3, 4, 6, 7]), "blackgram": ("Kharif", [6, 7]),
    "lentil": ("Rabi", [10, 11]), "watermelon": ("Zaid", [2, 3]),
    "muskmelon": ("Zaid", [2, 3]), "cotton": ("Kharif", [4, 5, 6]), "jute": ("Kharif", [3, 4, 5]),
}
JAMMU_HILLS = dict(JAMMU_PLAINS, rice=("Kharif", [5, 6]), maize=("Kharif", [4, 5]),
                   wheat=("Rabi", [10, 11, 12]))
JAMMU_PLAINS["wheat"] = ("Rabi", [10, 11, 12, 1])

KASHMIR_VALLEY = dict(INDIA, rice=("Kharif (nursery / transplanting)", [4, 5]),
                      maize=("Kharif", [4]), wheat=("Rabi", [10, 11]),
                      lentil=("Rabi", [10, 11]))

JAMMU_DISTRICTS = {"jammu", "samba", "kathua"}
JAMMU_HILL_DISTRICTS = {"udhampur", "ramban", "reasi", "rajouri", "doda", "kishtwar", "poonch"}
KASHMIR_DISTRICTS = {"srinagar", "anantnag", "baramulla", "budgam", "bandipora", "ganderbal",
                     "kulgam", "kupwara", "pulwama", "shopian"}


def season_info(crop, today=None, state="", district=""):
    today = today or date.today()
    crop = str(crop).strip().lower().replace(" ", "")
    state_key = str(state).strip().lower().replace("&", "and")
    district_key = str(district).strip().lower()
    is_jk = state_key in {"jammu and kashmir", "jammuandkashmir", "jandk", "jk"}
    source_note = "General India calendar; confirm with the local agriculture office."

    if is_jk and district_key in JAMMU_DISTRICTS:
        calendar, source_note = JAMMU_PLAINS, "Jammu Division sowing calendar."
    elif is_jk and district_key in JAMMU_HILL_DISTRICTS:
        calendar, source_note = JAMMU_HILLS, "Jammu Division sowing calendar; hill conditions may shift dates."
    elif is_jk and district_key in KASHMIR_DISTRICTS:
        calendar, source_note = KASHMIR_VALLEY, "Kashmir Valley advisory calendar; rice window includes nursery and transplanting."
    elif is_jk:
        calendar, source_note = JAMMU_PLAINS, "Indicative Jammu and Kashmir calendar; verify by district and altitude."
    else:
        calendar = INDIA

    if crop not in calendar:
        return {"season": "Local calendar required", "window": "No verified window in this guide",
                "in_window": None, "status": "Check local sowing advice", "note": source_note}

    season, months = calendar[crop]
    months = sorted(set(months))
    in_window = today.month in months
    window = ", ".join(MONTHS[m - 1] for m in months)
    return {
        "season": season,
        "window": window,
        "in_window": in_window,
        "status": "Suitable to sow now" if in_window else "NOT SUITABLE TIME PERIOD",
        "note": source_note,
    }
