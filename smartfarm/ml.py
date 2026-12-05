"""Soil fertility classifier trained from the included 880-row soil dataset."""
from datetime import datetime
import hashlib

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, classification_report, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .config import DATA_DIR, MODEL_DIR, ROOT, SOIL_CSV, SOIL_FEATURES

SPECS = {
    "soil": {"csv": SOIL_CSV, "features": SOIL_FEATURES, "targets": ("output",)},
}


def dataset_path(kind):
    if kind not in SPECS:
        raise ValueError(f"Unknown soil model: {kind}")
    spec = SPECS[kind]
    return next((p for p in (DATA_DIR / spec["csv"], ROOT / spec["csv"]) if p.exists()), None)


def data_signature(kind):
    path = dataset_path(kind)
    if path is None:
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_dataset(kind):
    spec = SPECS[kind]
    path = dataset_path(kind)
    if path is None:
        raise FileNotFoundError(f"Dataset not found: data/{spec['csv']}")
    df = pd.read_csv(path)
    df.columns = [str(c).strip() for c in df.columns]
    lookup = {column.lower(): column for column in df.columns}
    feature_cols = [lookup.get(name.lower()) for name in spec["features"]]
    target_col = next((lookup[name] for name in spec["targets"] if name in lookup), None)
    missing = [name for name, source in zip(spec["features"], feature_cols) if source is None]
    if target_col is None or missing:
        raise ValueError(f"{spec['csv']} is missing columns: {missing or list(spec['targets'])}")
    frame = df[feature_cols + [target_col]].copy()
    frame.columns = spec["features"] + ["target"]
    for feature in spec["features"]:
        frame[feature] = pd.to_numeric(frame[feature], errors="coerce")
    frame["target"] = frame["target"].astype(str).str.strip()
    frame = frame.replace([np.inf, -np.inf], np.nan).dropna()
    frame = frame[frame["target"].ne("") & frame["target"].ne("nan")]
    return frame.drop_duplicates().reset_index(drop=True)
    
def _candidates():
    return {
        "Random Forest": RandomForestClassifier(
            n_estimators=350,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=1
        ),
        "Extra Trees": ExtraTreesClassifier(
            n_estimators=350,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=1
        ),
        "Logistic Regression": make_pipeline(
            StandardScaler(),
            LogisticRegression(max_iter=3000)
        ),
    }



def _importance(model, features):
    estimator = model.steps[-1][1] if hasattr(model, "steps") else model
    values = estimator.feature_importances_ if hasattr(estimator, "feature_importances_") else np.abs(estimator.coef_).mean(axis=0)
    total = float(np.sum(values)) or 1.0
    return dict(sorted(((name, float(value / total)) for name, value in zip(features, values)),
                       key=lambda item: -item[1]))


def train(kind="soil", progress=print):
    if kind not in SPECS:
        raise ValueError(f"Unknown soil model: {kind}")
    features = SPECS[kind]["features"]
    df = load_dataset(kind)
    if df.empty or df["target"].nunique() < 2:
        raise ValueError("The soil dataset must contain at least two classes.")
    X, y = df[features].astype(float), df["target"].astype(str)
    counts = y.value_counts()
    if int(counts.min()) < 5:
        raise ValueError("Each soil class needs at least five samples for stratified evaluation.")
    test_rows = max(int(np.ceil(0.2 * len(df))), int(y.nunique()))
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_rows, stratify=y, random_state=42)
    folds = int(min(5, y_train.value_counts().min()))
    cv = StratifiedKFold(n_splits=folds, shuffle=True, random_state=42)
    scores = {}
    candidates = _candidates()
    for name, candidate in candidates.items():
        scores[name] = float(cross_val_score(candidate, X_train, y_train, cv=cv,
                                             scoring="f1_macro", n_jobs=1).mean())
        progress(f"soil: {name} CV macro-F1 {scores[name] * 100:.1f}%")
    best_name = max(scores, key=scores.get)
    evaluator = _candidates()[best_name].fit(X_train, y_train)
    predicted = evaluator.predict(X_test)
    metrics = {
        "model_name": best_name,
        "cv_scores": scores,
        "accuracy": float(accuracy_score(y_test, predicted)),
        "balanced_accuracy": float(balanced_accuracy_score(y_test, predicted)),
        "f1_macro": float(f1_score(y_test, predicted, average="macro")),
        "n_total": int(len(df)),
        "n_test": int(len(y_test)),
        "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "report": classification_report(y_test, predicted, output_dict=True, zero_division=0),
        "class_counts": counts.astype(int).to_dict(),
    }
    model = _candidates()[best_name].fit(X, y)
    bundle = {
        "bundle_version": 3,
        "kind": "soil",
        "model": model,
        "features": features,
        "classes": [str(value) for value in model.classes_],
        "metrics": metrics,
        "importance": _importance(model, features),
        "data_sig": data_signature(kind),
        "ranges": {name: [float(X[name].min()), float(X[name].max())] for name in features},
        "medians": {name: float(X[name].median()) for name in features},
    }
    joblib.dump(bundle, MODEL_DIR / "soil_model.pkl", compress=3)
    progress(f"soil: selected {best_name}; test accuracy {metrics['accuracy'] * 100:.1f}%")
    return bundle


def get_bundle(kind="soil", retrain=False):
    if kind not in SPECS:
        raise ValueError(f"Unknown soil model: {kind}")
    path = MODEL_DIR / "soil_model.pkl"
    if path.exists() and not retrain:
        try:
            bundle = joblib.load(path)
            if (bundle.get("bundle_version") == 3 and bundle.get("kind") == "soil"
                    and bundle.get("features") == SPECS[kind]["features"]
                    and bundle.get("data_sig") == data_signature(kind)):
                return bundle
        except Exception:
            pass
    return train(kind)


def _input_frame(bundle, values):
    return pd.DataFrame([[float(values[name]) for name in bundle["features"]]], columns=bundle["features"])


def predict_soil(bundle, values):
    probabilities = bundle["model"].predict_proba(_input_frame(bundle, values))[0]
    index = int(np.argmax(probabilities))
    return bundle["classes"][index], float(probabilities[index]), {
        bundle["classes"][i]: float(probabilities[i]) for i in np.argsort(probabilities)[::-1]
    }


def input_range_warnings(bundle, values):
    warnings = []
    # Use the included training CSV to detect extreme values that are technically
    # inside the min/max but sit in the outer 1% tails of the observed data.
    try:
        training = load_dataset("soil")
        typical_ranges = {
            feature: (float(training[feature].quantile(0.01)),
                      float(training[feature].quantile(0.99)))
            for feature in bundle["features"]
        }
    except Exception:
        typical_ranges = {}

    for feature in bundle["features"]:
        low, high = bundle["ranges"][feature]
        value = float(values[feature])
        if value < low or value > high:
            warnings.append(
                f"{feature} ({value:g}) is outside the dataset range {low:.2f}–{high:.2f}. "
                "This is an extrapolation; the AI class should not be relied on."
            )
            continue
        typical = typical_ranges.get(feature)
        if typical and not typical[0] <= value <= typical[1]:
            warnings.append(
                f"{feature} ({value:g}) is in the extreme 1% tail of the soil training data "
                f"(central range {typical[0]:.2f}–{typical[1]:.2f}); verify the test value and unit."
            )
    return warnings


def prediction_quality(bundle, predicted_class):
    """Class-specific trust checks based on the saved held-out evaluation.

    Accuracy alone can hide poor performance on rare classes, so this helper
    checks the predicted class' held-out F1, recall and support.
    """
    metrics = bundle.get("metrics", {})
    report = metrics.get("report", {})
    class_metrics = report.get(str(predicted_class), {})
    class_f1 = float(class_metrics.get("f1-score", 0.0))
    class_recall = float(class_metrics.get("recall", 0.0))
    support = int(class_metrics.get("support", 0))
    macro_f1 = float(metrics.get("f1_macro", 0.0))
    balanced_accuracy = float(metrics.get("balanced_accuracy", 0.0))

    if support < 10 or class_f1 < 0.50 or class_recall < 0.50:
        return {
            "level": "low",
            "class_f1": class_f1,
            "class_recall": class_recall,
            "support": support,
            "message": (
                "The model has weak held-out test performance for this class "
                f"(F1 {class_f1:.2f}, recall {class_recall:.2f}, support {support}). "
                "Treat the AI class as uncertain and rely on the laboratory-based nutrient screen."
            ),
        }
    if macro_f1 < 0.70 or balanced_accuracy < 0.70:
        level = "moderate"
        message = (
            "This class performed better than the rare classes, but overall model "
            "performance is moderate. Confirm with the nutrient screen and a current lab report."
        )
    else:
        level = "higher"
        message = "The predicted class had reasonable held-out validation; it remains a screening aid, not a lab diagnosis."
    return {
        "level": level,
        "class_f1": class_f1,
        "class_recall": class_recall,
        "support": support,
        "message": message,
    }
