"""District-level Indian crop recommender trained on historical soil and climate data.

The source has no phosphorus or potassium fields.  This model therefore uses
SoilGrids 0-30 cm soil properties, NASA POWER climate variables and season.
"""
from __future__ import annotations

from datetime import datetime
from functools import lru_cache
import hashlib
import re
import unicodedata
from difflib import get_close_matches

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.model_selection import GroupKFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from .config import DATA_DIR, DISTRICT_CROP_CSV, MODEL_DIR

DATASET_PATH = DATA_DIR / DISTRICT_CROP_CSV
MODEL_PATH = MODEL_DIR / "district_crop_model.pkl"
BUNDLE_VERSION = 2
MIN_CLASS_ROWS = 100
MIN_DATA_ROWS = 30_000
MIN_CROPS = 30

SOIL_FEATURES = [
    "soil_ph_h2o_0_30cm",
    "soil_total_n_g_kg_0_30cm",
    "soil_soc_g_kg_0_30cm",
    "soil_cec_cmol_kg_0_30cm",
    "soil_clay_pct_0_30cm",
    "soil_sand_pct_0_30cm",
    "soil_silt_pct_0_30cm",
    "soil_bulk_density_kg_dm3_0_30cm",
    "soil_org_c_density_kg_m3_0_30cm",
    "soil_coarse_frag_pct_0_30cm",
]
CLIMATE_FEATURES = [
    "temp_mean_c", "temp_max_c", "temp_min_c", "humidity_pct", "rainfall_mm",
    "rain_days_proxy_mm_per_day", "solar_mj_m2_day", "wind_m_s",
    "annual_rainfall_mm", "annual_temp_mean_c", "annual_humidity_pct", "elevation_m",
]
NUMERIC_FEATURES = SOIL_FEATURES + CLIMATE_FEATURES
CATEGORICAL_FEATURES = ["season"]
MODEL_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES
REQUIRED_COLUMNS = [
    "district_key", "state", "district", "crop_year", "season", "dominant_crop",
    *NUMERIC_FEATURES,
]
SEASONS = ["Kharif", "Rabi", "Summer", "Autumn", "Winter", "Whole Year"]


def _signature() -> str | None:
    if not DATASET_PATH.exists():
        return None
    digest = hashlib.sha256()
    with DATASET_PATH.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


@lru_cache(maxsize=1)
def load_full_dataset() -> pd.DataFrame:
    """Load only columns needed by this project; leave source file unchanged."""
    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"District crop dataset not found at data/{DISTRICT_CROP_CSV}. "
            "Run run_windows.bat with internet access."
        )
    header = pd.read_csv(DATASET_PATH, nrows=0).columns.tolist()
    missing = [column for column in REQUIRED_COLUMNS if column not in header]
    if missing:
        raise ValueError(f"District dataset is missing required columns: {missing}")

    frame = pd.read_csv(DATASET_PATH, usecols=REQUIRED_COLUMNS)
    for feature in NUMERIC_FEATURES + ["crop_year"]:
        frame[feature] = pd.to_numeric(frame[feature], errors="coerce")
    for col in ("state", "district", "season", "dominant_crop", "district_key"):
        frame[col] = frame[col].astype("string").str.strip()
    frame = frame.replace([np.inf, -np.inf], np.nan)
    frame = frame.dropna(subset=REQUIRED_COLUMNS).copy()
    frame = frame[
        frame["state"].ne("") & frame["district"].ne("") & frame["season"].ne("")
        & frame["dominant_crop"].ne("") & frame["district_key"].ne("")
    ]
    # Normalize only season casing; preserve readable crop names from source.
    season_lookup = {item.casefold(): item for item in SEASONS}
    frame["season"] = frame["season"].map(lambda value: season_lookup.get(str(value).casefold(), str(value).title()))
    frame = frame.drop_duplicates().reset_index(drop=True)
    if len(frame) < MIN_DATA_ROWS:
        raise ValueError(f"Only {len(frame):,} clean rows found; expected at least {MIN_DATA_ROWS:,}.")
    if frame["district_key"].nunique() < 100:
        raise ValueError("District dataset has insufficient district coverage; expected at least 100 districts.")
    return frame


def training_frame() -> pd.DataFrame:
    """Apply the source project's >=100-record crop rule before fitting."""
    frame = load_full_dataset()
    counts = frame["dominant_crop"].value_counts()
    eligible = counts[counts >= MIN_CLASS_ROWS].index
    training = frame[frame["dominant_crop"].isin(eligible)].copy()
    if len(training) < MIN_DATA_ROWS // 2 or training["dominant_crop"].nunique() < MIN_CROPS:
        raise ValueError(
            "After retaining crop classes with at least 100 examples, the district dataset "
            "does not contain enough rows/classes for training."
        )
    return training.reset_index(drop=True)


def _make_pipeline() -> Pipeline:
    preprocess = ColumnTransformer(
        transformers=[
            ("numeric", "passthrough", NUMERIC_FEATURES),
            ("season", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_FEATURES),
        ],
        remainder="drop",
    )
    classifier = ExtraTreesClassifier(
        n_estimators=180,
        max_features=0.85,
        min_samples_leaf=2,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )
    return Pipeline([("preprocess", preprocess), ("classifier", classifier)])


def train(progress=print) -> dict:
    frame = training_frame()
    X = frame[MODEL_FEATURES].copy()
    y = frame["dominant_crop"].astype(str)
    groups = frame["district_key"].astype(str)

    # District-grouped validation avoids putting the same district's repeated
    # soil profile in both train and validation folds.
    n_splits = min(3, int(groups.nunique()))
    if n_splits < 3:
        raise ValueError("At least three distinct districts are required for grouped validation.")
    cv = GroupKFold(n_splits=n_splits)
    progress(
        f"Training district crop model on {len(frame):,} records, "
        f"{y.nunique()} crops and {groups.nunique()} districts..."
    )
    pipeline = _make_pipeline()
    cv_scores = cross_val_score(
        pipeline, X, y, groups=groups, cv=cv, scoring="f1_macro", n_jobs=1,
    )
    pipeline.fit(X, y)

    counts = y.value_counts().to_dict()
    bundle = {
        "bundle_version": BUNDLE_VERSION,
        "kind": "district_crop",
        "model": pipeline,
        "features": MODEL_FEATURES,
        "numeric_features": NUMERIC_FEATURES,
        "classes": [str(value) for value in pipeline.classes_],
        "metrics": {
            "rows": int(len(frame)),
            "districts": int(groups.nunique()),
            "crops": int(y.nunique()),
            "group_cv_macro_f1_mean": float(np.mean(cv_scores)),
            "group_cv_macro_f1_std": float(np.std(cv_scores)),
            "fold_scores": [float(value) for value in cv_scores],
            "class_counts": {str(key): int(value) for key, value in counts.items()},
            "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        },
        "data_sig": _signature(),
        "numeric_ranges": {
            column: [float(X[column].min()), float(X[column].max())]
            for column in NUMERIC_FEATURES
        },
        "typical_ranges": {
            column: [float(X[column].quantile(0.01)), float(X[column].quantile(0.99))]
            for column in NUMERIC_FEATURES
        },
    }
    joblib.dump(bundle, MODEL_PATH, compress=3)
    progress(
        f"District crop model saved. Grouped CV macro-F1: "
        f"{bundle['metrics']['group_cv_macro_f1_mean']:.3f} ± "
        f"{bundle['metrics']['group_cv_macro_f1_std']:.3f}."
    )
    return bundle


def get_bundle(retrain: bool = False) -> dict:
    if not retrain and MODEL_PATH.exists():
        try:
            bundle = joblib.load(MODEL_PATH)
            if (bundle.get("bundle_version") == BUNDLE_VERSION
                    and bundle.get("data_sig") == _signature()
                    and bundle.get("kind") == "district_crop"):
                return bundle
        except Exception:
            pass
    return train()


def _normalise_name(value: str) -> str:
    text = str(value).strip().casefold().replace("&", " and ")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(char for char in text if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", "", text)


def available_locations() -> pd.DataFrame:
    frame = load_full_dataset()
    return (frame[["state", "district"]].drop_duplicates()
            .sort_values(["state", "district"], key=lambda s: s.str.casefold())
            .reset_index(drop=True))


def match_location(state: str, district: str) -> tuple[str | None, str | None]:
    locations = available_locations()
    state_key, district_key = _normalise_name(state), _normalise_name(district)
    state_rows = locations[locations["state"].map(_normalise_name).eq(state_key)]
    if state_rows.empty:
        return None, None
    district_rows = state_rows[state_rows["district"].map(_normalise_name).eq(district_key)]
    if district_rows.empty and district_key:
        candidates = state_rows["district"].astype(str).tolist()
        normalised_candidates = {_normalise_name(name): name for name in candidates}
        close = get_close_matches(district_key, list(normalised_candidates), n=1, cutoff=0.84)
        if close:
            district_rows = state_rows[state_rows["district"].eq(normalised_candidates[close[0]])]
    if district_rows.empty:
        return str(state_rows.iloc[0]["state"]), None
    row = district_rows.iloc[0]
    return str(row["state"]), str(row["district"])


def seasons_for_location(state: str, district: str) -> list[str]:
    frame = load_full_dataset()
    mask = frame["state"].eq(state) & frame["district"].eq(district)
    available = set(frame.loc[mask, "season"].astype(str))
    return [season for season in SEASONS if season in available]


def district_profile(state: str, district: str, season: str) -> dict:
    """Return a historical district-season soil/climate profile for inference.

    Averages the latest five completed source years (up to 2014). 2015 is
    partial in the source and is deliberately excluded from the baseline.
    """
    frame = load_full_dataset()
    subset = frame[
        frame["state"].eq(state) & frame["district"].eq(district)
        & frame["season"].eq(season)
    ].copy()
    if subset.empty:
        raise ValueError(f"No historical {season} records are available for {district}, {state}.")

    completed = subset[subset["crop_year"] <= 2014]
    if not completed.empty:
        subset = completed
    years = sorted(int(value) for value in subset["crop_year"].dropna().unique())
    recent_years = years[-5:]
    recent = subset[subset["crop_year"].isin(recent_years)]
    values = {column: float(recent[column].median()) for column in NUMERIC_FEATURES}
    values["season"] = season
    values["state"] = state
    values["district"] = district
    values["years"] = f"{min(recent_years)}–{max(recent_years)}" if recent_years else "Historical"
    values["records"] = int(len(recent))
    values["year_count"] = int(len(recent_years))
    return values


def predict_top_details(bundle: dict, profile: dict, top: int = 3) -> list[dict]:
    """Return ranked historical crop classes and raw ensemble model scores.

    These scores are not calibrated probabilities of yield, profitability,
    or field-level suitability.
    """
    row = {feature: profile[feature] for feature in MODEL_FEATURES}
    frame = pd.DataFrame([row], columns=MODEL_FEATURES)
    model_scores = bundle["model"].predict_proba(frame)[0]
    order = np.argsort(model_scores)[::-1][:max(1, int(top))]
    best = float(model_scores[order[0]])
    runner_up = float(model_scores[order[1]]) if len(order) > 1 else 0.0
    margin = best - runner_up
    if best >= 0.75 and margin >= 0.25:
        consensus = "Strong score separation"
    elif best >= 0.50 and margin >= 0.10:
        consensus = "Moderate score separation"
    else:
        consensus = "Low score separation"
    return [
        {
            "crop": str(bundle["classes"][index]),
            "model_score": float(model_scores[index]),
            "consensus": consensus if rank == 0 else "Alternative model match",
            "top_margin": margin if rank == 0 else None,
        }
        for rank, index in enumerate(order)
    ]


def predict_top(bundle: dict, profile: dict, top: int = 3) -> list[tuple[str, float]]:
    """Compatibility helper returning (crop, ensemble score) pairs."""
    return [(item["crop"], item["model_score"])
            for item in predict_top_details(bundle, profile, top)]


def input_range_warnings(bundle: dict, profile: dict) -> list[str]:
    warnings = []
    for feature in NUMERIC_FEATURES:
        value = float(profile[feature])
        low, high = bundle.get("numeric_ranges", {}).get(feature, (None, None))
        if low is not None and (value < low or value > high):
            warnings.append(
                f"{feature} ({value:g}) is outside the model training range "
                f"{low:.2f}–{high:.2f}; this district profile is an extrapolation."
            )
            continue
        typical = bundle.get("typical_ranges", {}).get(feature)
        if typical and not typical[0] <= value <= typical[1]:
            warnings.append(
                f"{feature} ({value:g}) is in the extreme 1% tail of the training data "
                f"(central range {typical[0]:.2f}–{typical[1]:.2f})."
            )
    return warnings


def profile_summary(profile: dict) -> pd.DataFrame:
    labels = [
        ("Soil pH", "soil_ph_h2o_0_30cm", "pH"),
        ("Soil total nitrogen", "soil_total_n_g_kg_0_30cm", "g/kg"),
        ("Soil organic carbon", "soil_soc_g_kg_0_30cm", "g/kg"),
        ("Clay", "soil_clay_pct_0_30cm", "%"),
        ("Sand", "soil_sand_pct_0_30cm", "%"),
        ("Mean temperature", "temp_mean_c", "°C"),
        ("Humidity", "humidity_pct", "%"),
        ("Seasonal rainfall", "rainfall_mm", "mm"),
        ("Elevation", "elevation_m", "m"),
    ]
    return pd.DataFrame([
        {"District indicator": label, "Historical value": round(float(profile[key]), 2), "Unit": unit}
        for label, key, unit in labels
    ])


def current_season_default(month: int | None = None) -> str:
    from datetime import date
    month = month or date.today().month
    if month in (12, 1, 2):
        return "Winter"
    if month in (3, 4, 5):
        return "Summer"
    if month in (6, 7, 8, 9, 10):
        return "Kharif"
    return "Rabi"
