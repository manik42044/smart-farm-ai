"""Download and validate the original 2,200-row crop recommendation benchmark."""
from __future__ import annotations

from pathlib import Path
import sys

import requests

from smartfarm.config import DATA_DIR
from smartfarm.crop import CROP_CSV, load_dataset_from

TARGET = DATA_DIR / CROP_CSV
SOURCES = [
    "https://raw.githubusercontent.com/PAIshanMadusha/crop-recommendation-model/main/dataset/Crop_recommendation.csv",
    "https://raw.githubusercontent.com/gabbygab1233/Crop-Recommender/main/Crop_recommendation.csv",
    "https://raw.githubusercontent.com/Soumik1235678/croprecommendation/main/crop_recommendation.csv",
    "https://raw.githubusercontent.com/Chando0185/Crop_Recommendation/main/Crop_recommendation.csv",
]


def download(force: bool = False) -> Path:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if TARGET.exists() and not force:
        try:
            frame = load_dataset_from(TARGET)
            print(f"Crop dataset ready: {len(frame):,} validated rows, {frame['label'].nunique()} crops.")
            return TARGET
        except Exception as exc:
            print(f"Existing crop CSV failed validation: {exc}")

    temporary = TARGET.with_suffix(TARGET.suffix + ".part")
    temporary.unlink(missing_ok=True)
    session = requests.Session()
    session.headers.update({"User-Agent": "SmartFarmAI/4.0", "Accept": "text/csv,application/octet-stream,*/*"})
    errors = []
    for url in SOURCES:
        try:
            print(f"Downloading crop recommendation data from {url.split('/')[2]}...")
            with session.get(url, timeout=(20, 120), stream=True) as response:
                response.raise_for_status()
                with temporary.open("wb") as handle:
                    for chunk in response.iter_content(chunk_size=256 * 1024):
                        if chunk:
                            handle.write(chunk)
            frame = load_dataset_from(temporary)
            temporary.replace(TARGET)
            (DATA_DIR / "CROP_DATA_SOURCE.txt").write_text(
                "Crop Recommendation Dataset\n"
                "File: Crop_recommendation.csv\n"
                "Validated records: 2,200 across 22 crop labels (100 per crop).\n"
                f"Downloaded from: {url}\n"
                "Features: N, P, K, temperature, humidity, pH and rainfall.\n"
                "The dataset is a reference benchmark and is not a local yield trial.\n",
                encoding="utf-8",
            )
            print(f"Validated crop dataset: {len(frame):,} rows and {frame['label'].nunique()} crop classes.")
            print(f"Saved to: {TARGET}")
            return TARGET
        except Exception as exc:
            errors.append(f"{url}: {exc}")
            temporary.unlink(missing_ok=True)

    raise RuntimeError(
        "Could not download a valid copy of the crop recommendation dataset. "
        "The app will not train on an unverified or synthetic substitute. " + " | ".join(errors)
    )


if __name__ == "__main__":
    try:
        download(force="--force" in sys.argv)
    except Exception as exc:
        print(f"Crop dataset download failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
