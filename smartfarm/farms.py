"""Farm-profile storage with an isolated session-only mode for public demos."""
import json
import os
from datetime import datetime

from .config import FARMS_FILE


def uses_session_storage() -> bool:
    """Return True when hosted demo data must remain isolated per browser session."""
    return os.getenv("SMARTFARM_SESSION_STORAGE", "").strip().lower() in {"1", "true", "yes", "on"}


def _session_store():
    # Import lazily so local CLI scripts do not need an active Streamlit runtime.
    import streamlit as st
    return st.session_state.setdefault("_smartfarm_session_farms", {})


def load_farms():
    if uses_session_storage():
        return _session_store()
    try:
        data = json.loads(FARMS_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {}


def _write_farms(farms):
    if uses_session_storage():
        # The caller mutates the session-scoped dictionary returned by load_farms().
        # No filesystem write is performed in hosted demo mode.
        return
    """Write via a temporary file to reduce the chance of a partial JSON save."""
    temporary = FARMS_FILE.with_suffix(FARMS_FILE.suffix + ".tmp")
    temporary.write_text(json.dumps(farms, indent=2, ensure_ascii=False), encoding="utf-8")
    temporary.replace(FARMS_FILE)


def save_farm(farm):
    farms = load_farms()
    farms[farm["farm_name"]] = farm
    _write_farms(farms)


def delete_farm(name):
    farms = load_farms()
    farms.pop(name, None)
    _write_farms(farms)


def add_activity(farm_name, activity, activity_date, notes, quantity=""):
    farms = load_farms()
    if farm_name not in farms:
        raise KeyError(f"Farm '{farm_name}' was not found.")
    entries = farms[farm_name].setdefault("journal", [])
    entries.append({
        "date": activity_date,
        "activity": activity,
        "quantity": str(quantity).strip(),
        "notes": str(notes).strip(),
        "recorded_at": datetime.now().isoformat(timespec="seconds"),
    })
    farms[farm_name]["journal"] = sorted(entries, key=lambda row: row.get("date", ""), reverse=True)
    _write_farms(farms)
    return farms[farm_name]["journal"]


def area_in_ha(farm):
    area = float(farm["land_area"])
    return area if farm["area_unit"] == "hectares" else area / 2.471
