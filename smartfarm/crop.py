"""N-P-K and weather based crop recommender using a validated 2,200-row benchmark."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
import hashlib

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.metrics import accuracy_score, balanced_accuracy_score, classification_report, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split

from .config import DATA_DIR, MODEL_DIR

CROP_CSV = "Crop_recommendation.csv"
DATASET_PATH = DATA_DIR / CROP_CSV
MODEL_PATH = MODEL_DIR / "crop_model.pkl"
BUNDLE_VERSION = 3
FEATURES = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
TARGET = "label"
MIN_ROWS = 1000
MIN_CLASSES = 10


def _signature() -> str | None:
    if not DATASET_PATH.exists():
        return None
    digest = hashlib.sha256()
    with DATASET_PATH.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_dataset_from(path) -> pd.DataFrame:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Crop recommendation dataset not found: {path}")
    source = pd.read_csv(path)
    source.columns = [str(col).strip() for col in source.columns]
    lookup = {col.casefold(): col for col in source.columns}
    missing = [name for name in FEATURES + [TARGET] if name.casefold() not in lookup]
    if missing:
        raise ValueError(f"Crop recommendation dataset is missing columns: {missing}")
    frame = source[[lookup[name.casefold()] for name in FEATURES + [TARGET]]].copy()
    frame.columns = FEATURES + [TARGET]
    for col in FEATURES:
        frame[col] = pd.to_numeric(frame[col], errors="coerce")
    frame[TARGET] = frame[TARGET].astype("string").str.strip().str.lower()
    frame = frame.replace([np.inf, -np.inf], np.nan).dropna()
    frame = frame[frame[TARGET].ne("") & frame[TARGET].ne("nan")]
    frame = frame.drop_duplicates().reset_index(drop=True)
    if len(frame) != 2200 or frame[TARGET].nunique() != 22:
        raise ValueError(
            f"Expected the authentic 2,200-row / 22-crop benchmark; found "
            f"{len(frame):,} rows and {frame[TARGET].nunique()} crop classes."
        )
    class_counts = frame[TARGET].value_counts()
    if not (class_counts == 100).all():
        raise ValueError("The crop benchmark should contain exactly 100 records for each of its 22 crop labels.")

    # Known reference observation from the benchmark. This catches similarly
    # shaped synthetic/demo CSVs that carry the same columns but random labels.
    sentinel = np.array([90.0, 42.0, 43.0, 20.87974371, 82.00274423, 6.502985292, 202.9355362])
    feature_values = frame[FEATURES].to_numpy(dtype=float)
    sentinel_match = np.isclose(feature_values, sentinel, rtol=0, atol=1e-5).all(axis=1)
    if not (sentinel_match & frame[TARGET].eq("rice").to_numpy()).any():
        raise ValueError(
            "This file does not match the verified crop benchmark reference record. "
            "Remove the CSV and run download_crop_data.py again."
        )
    return frame


def load_dataset() -> pd.DataFrame:
    return load_dataset_from(DATASET_PATH)


def _candidates():
    return {
        "Random Forest": RandomForestClassifier(
            n_estimators=350, max_features="sqrt", min_samples_leaf=1,
            class_weight="balanced_subsample", random_state=42, n_jobs=-1,
        ),
        "Extra Trees": ExtraTreesClassifier(
            n_estimators=350, max_features=0.9, min_samples_leaf=1,
            class_weight="balanced", random_state=42, n_jobs=-1,
        ),
    }


def train(progress=print) -> dict:
    frame = load_dataset()
    X = frame[FEATURES].astype(float)
    y = frame[TARGET].astype(str)
    if int(y.value_counts().min()) < 5:
        raise ValueError("Each crop class needs at least five records for stratified evaluation.")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y,
    )
    folds = min(5, int(y_train.value_counts().min()))
    cv = StratifiedKFold(n_splits=folds, shuffle=True, random_state=42)
    scores = {}
    candidates = _candidates()
    for name, candidate in candidates.items():
        score = cross_val_score(
            candidate, X_train, y_train, cv=cv, scoring="f1_macro", n_jobs=1,
        ).mean()
        scores[name] = float(score)
        progress(f"crop: {name} cross-validation macro-F1 {score * 100:.1f}%")

    best_name = max(scores, key=scores.get)
    if scores[best_name] < 0.50:
        raise ValueError(
            f"Crop model validation was unexpectedly low ({scores[best_name]:.3f} macro-F1). "
            "The dataset was not used for training; check its source and labels."
        )
    evaluator = _candidates()[best_name].fit(X_train, y_train)
    prediction = evaluator.predict(X_test)
    test_probabilities = evaluator.predict_proba(X_test)
    class_order = np.asarray(evaluator.classes_)
    top_two = np.argsort(test_probabilities, axis=1)[:, -2:]
    top_two_accuracy = float(np.mean([
        str(actual) in set(class_order[indices].astype(str))
        for actual, indices in zip(y_test.astype(str), top_two)
    ]))
    metrics = {
        "model_name": best_name,
        "cv_scores": scores,
        "cv_macro_f1": float(scores[best_name]),
        "accuracy": float(accuracy_score(y_test, prediction)),
        "balanced_accuracy": float(balanced_accuracy_score(y_test, prediction)),
        "f1_macro": float(f1_score(y_test, prediction, average="macro")),
        "class_report": classification_report(
            y_test, prediction, output_dict=True, zero_division=0
        ),
        "top_2_accuracy": top_two_accuracy,
        "rows": int(len(frame)),
        "crops": int(y.nunique()),
        "test_rows": int(len(y_test)),
        "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "class_counts": y.value_counts().astype(int).to_dict(),
    }
    model = _candidates()[best_name].fit(X, y)
    class_profiles = {}
    for crop_name, crop_rows in frame.groupby(TARGET):
        class_profiles[str(crop_name)] = {
            "count": int(len(crop_rows)),
            "median": {name: float(crop_rows[name].median()) for name in FEATURES},
            "q25": {name: float(crop_rows[name].quantile(0.25)) for name in FEATURES},
            "q75": {name: float(crop_rows[name].quantile(0.75)) for name in FEATURES},
        }

    bundle = {
        "bundle_version": BUNDLE_VERSION,
        "kind": "nutrient_crop",
        "model": model,
        "features": FEATURES,
        "classes": [str(value) for value in model.classes_],
        "metrics": metrics,
        "data_sig": _signature(),
        "ranges": {name: [float(X[name].min()), float(X[name].max())] for name in FEATURES},
        "typical_ranges": {
            name: [float(X[name].quantile(0.01)), float(X[name].quantile(0.99))]
            for name in FEATURES
        },
        "global_iqr_scales": {
            name: max(float(X[name].quantile(0.75) - X[name].quantile(0.25)) / 1.349,
                      float(X[name].std()) * 0.05, 1e-6)
            for name in FEATURES
        },
        "class_profiles": class_profiles,
    }
    joblib.dump(bundle, MODEL_PATH, compress=3)
    progress(
        f"crop: selected {best_name}; hold-out accuracy {metrics['accuracy'] * 100:.1f}% "
        f"across {metrics['crops']} crop classes."
    )
    return bundle


def get_bundle(retrain: bool = False) -> dict:
    if not retrain and MODEL_PATH.exists():
        try:
            bundle = joblib.load(MODEL_PATH)
            if (bundle.get("bundle_version") == BUNDLE_VERSION
                    and bundle.get("kind") == "nutrient_crop"
                    and bundle.get("features") == FEATURES
                    and bundle.get("data_sig") == _signature()):
                return bundle
        except Exception:
            pass
    return train()


def predict_top_details(bundle: dict, values: dict, top: int = 3) -> list[dict]:
    """Return crop ranks plus raw ensemble model score (not a probability of success)."""
    frame = pd.DataFrame(
        [[float(values[name]) for name in bundle["features"]]],
        columns=bundle["features"],
    )
    model = bundle["model"]
    model_scores = model.predict_proba(frame)[0]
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


def personalized_recommendations(
    bundle: dict,
    values: dict,
    top: int = 5,
    planting_month: int | None = None,
    state: str = "",
    district: str = "",
) -> dict:
    """Create a cautious, explainable personal crop shortlist.

    The model vote share and class-profile distance are combined only for
    ranking. Neither is a calibrated probability of crop success or yield.
    Inputs outside the observed dataset range are rejected (abstention).
    """
    clean = {}
    for feature in FEATURES:
        if feature not in values:
            raise ValueError(f"Missing required input: {feature}")
        try:
            value = float(values[feature])
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{feature} must be a valid number.") from exc
        if not np.isfinite(value):
            raise ValueError(f"{feature} must be finite.")
        clean[feature] = value

    warnings = input_range_warnings(bundle, clean)
    out_of_range = []
    for feature in FEATURES:
        low, high = bundle["ranges"][feature]
        if clean[feature] < low or clean[feature] > high:
            out_of_range.append((feature, clean[feature], low, high))

    if out_of_range:
        details = [
            f"{name}={value:g} is outside the observed range {low:.2f}–{high:.2f}."
            for name, value, low, high in out_of_range
        ]
        return {
            "status": "unsupported",
            "candidates": [],
            "warnings": warnings,
            "reasons": details,
            "message": (
                "No crop ranking was produced because one or more inputs are outside "
                "the benchmark's observed range. Check the measurement, unit and lab report."
            ),
            "values": clean,
            "planting_month": planting_month,
        }

    profile_map = bundle.get("class_profiles", {})
    if not profile_map:
        raise ValueError(
            "The trained crop model does not include class profiles. "
            "Retrain it using the current project version before generating a personal shortlist."
        )

    frame = pd.DataFrame([[clean[name] for name in FEATURES]], columns=FEATURES)
    model = bundle["model"]
    model_scores = model.predict_proba(frame)[0]
    classes = [str(value) for value in model.classes_]
    global_scales = bundle.get("global_iqr_scales", {})

    # Local calendar information is presented separately from ML fit; it is
    # used as a transparent tie-breaker, not as a claim of verified suitability.
    from . import seasons
    from datetime import date as _date

    candidates = []
    for index, crop_name in enumerate(classes):
        profile = profile_map.get(crop_name)
        if not profile:
            continue
        squared_z = []
        comparisons = []
        for feature in FEATURES:
            median = float(profile["median"][feature])
            q25 = float(profile["q25"][feature])
            q75 = float(profile["q75"][feature])
            class_scale = (q75 - q25) / 1.349
            fallback_scale = max(float(global_scales.get(feature, 1.0)) * 0.10, 1e-6)
            scale = class_scale if class_scale > 1e-6 else fallback_scale
            z = (clean[feature] - median) / scale
            squared_z.append(min(z * z, 64.0))
            if q25 <= clean[feature] <= q75:
                status = "Within the reference middle 50%"
            elif clean[feature] < q25:
                status = "Below the reference middle 50%"
            else:
                status = "Above the reference middle 50%"
            comparisons.append({
                "Feature": feature,
                "Your input": round(clean[feature], 2),
                "Reference median": round(median, 2),
                "Reference middle 50%": f"{q25:.2f}–{q75:.2f}",
                "Comparison": status,
                "Distance from median (robust units)": round(abs(z), 2),
            })

        distance = float(np.sqrt(np.mean(squared_z)))
        similarity = 1.0 / (1.0 + distance)
        if planting_month:
            calendar = seasons.season_info(
                crop_name, today=_date(2020, int(planting_month), 15),
                state=state, district=district,
            )
            calendar_status = calendar["in_window"]
            calendar_window = calendar["window"]
            calendar_season = calendar["season"]
            calendar_note = calendar["note"]
        else:
            calendar_status, calendar_window, calendar_season, calendar_note = None, "Not selected", "Not selected", ""

        class_validation = bundle.get("metrics", {}).get("class_report", {}).get(crop_name, {})
        candidates.append({
            "crop": crop_name,
            "model_vote_share": float(model_scores[index]),
            "heldout_class_f1": float(class_validation.get("f1-score", 0.0)),
            "heldout_class_recall": float(class_validation.get("recall", 0.0)),
            "heldout_class_support": int(class_validation.get("support", 0)),
            "profile_distance": distance,
            "profile_similarity_raw": similarity,
            "reference_count": int(profile.get("count", 0)),
            "feature_comparison": sorted(
                comparisons,
                key=lambda row: row["Distance from median (robust units)"],
            ),
            "calendar_in_window": calendar_status,
            "calendar_window": calendar_window,
            "calendar_season": calendar_season,
            "calendar_note": calendar_note,
        })

    if not candidates:
        raise ValueError("The model bundle does not contain usable crop reference profiles.")

    max_model = max((item["model_vote_share"] for item in candidates), default=0.0) or 1.0
    max_similarity = max((item["profile_similarity_raw"] for item in candidates), default=0.0) or 1.0
    for item in candidates:
        model_index = 100.0 * item["model_vote_share"] / max_model
        profile_index = 100.0 * item["profile_similarity_raw"] / max_similarity
        # Equal weighting prevents one model output from silently dominating.
        item["match_index"] = round(0.5 * model_index + 0.5 * profile_index, 1)
        item["model_rank_component"] = round(model_index, 1)
        item["profile_similarity_index"] = round(profile_index, 1)
        item["best_matches"] = [
            row for row in item["feature_comparison"]
            if row["Comparison"] == "Within the reference middle 50%"
        ][:3]
        item["largest_differences"] = sorted(
            item["feature_comparison"],
            key=lambda row: row["Distance from median (robust units)"],
            reverse=True,
        )[:2]

    # The calendar is shown as an independent planning constraint. In-season
    # suggestions are surfaced first; unknown windows are not treated as a match.
    calendar_order = {True: 0, None: 1, False: 2}
    candidates.sort(
        key=lambda item: (
            calendar_order.get(item["calendar_in_window"], 1),
            -item["match_index"],
        )
    )
    selected = candidates[:max(1, min(int(top), len(candidates)))]

    central_tail_warnings = [
        warning for warning in warnings if "extreme 1% tail" in warning
    ]
    if central_tail_warnings:
        status = "caution"
        message = (
            "A ranking is available, but one or more inputs are in an extreme tail "
            "of the reference data. Verify them and treat this shortlist as exploratory."
        )
    else:
        status = "reference_supported"
        message = (
            "Inputs fall inside the observed benchmark ranges. The list is a reference-pattern "
            "shortlist, not a validated field-level suitability or yield forecast."
        )

    return {
        "status": status,
        "candidates": selected,
        "warnings": warnings,
        "reasons": [],
        "message": message,
        "values": clean,
        "planting_month": planting_month,
        "state": state,
        "district": district,
    }


def predict_top(bundle: dict, values: dict, top: int = 3) -> list[str]:
    """Compatibility helper returning only ranked crop names."""
    return [item["crop"] for item in predict_top_details(bundle, values, top)]


def input_range_warnings(bundle: dict, values: dict) -> list[str]:
    warnings = []
    for feature in bundle["features"]:
        low, high = bundle["ranges"][feature]
        value = float(values[feature])
        if value < low or value > high:
            warnings.append(
                f"{feature} ({value:g}) is outside the training data range {low:.2f}–{high:.2f}. "
                "This is an extrapolation; do not treat the crop ranking as a reliable recommendation."
            )
            continue
        typical = bundle.get("typical_ranges", {}).get(feature)
        if typical and not typical[0] <= value <= typical[1]:
            warnings.append(
                f"{feature} ({value:g}) is in the extreme 1% tail of the training data "
                f"(typical central range {typical[0]:.2f}–{typical[1]:.2f}); verify the value and units."
            )
    return warnings
