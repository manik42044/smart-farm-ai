"""Download and validate the India district-level crop/soil/climate dataset."""
from __future__ import annotations

from pathlib import Path
import sys

import pandas as pd
import requests

from smartfarm.config import DATA_DIR, DISTRICT_CROP_CSV
from smartfarm.district_crop import MIN_DATA_ROWS, MIN_CROPS, MIN_CLASS_ROWS, REQUIRED_COLUMNS

ROOT = Path(__file__).resolve().parent
TARGET = DATA_DIR / DISTRICT_CROP_CSV
SOURCE_PAGE = "https://github.com/priyanshupriyank04/india-district-crop-dataset"
DOWNLOAD_URLS = [
    "https://raw.githubusercontent.com/priyanshupriyank04/india-district-crop-dataset/"
    "main/data/final/india_district_crop_dataset_1997_2015.csv",
    "https://github.com/priyanshupriyank04/india-district-crop-dataset/raw/refs/heads/main/"
    "data/final/india_district_crop_dataset_1997_2015.csv",
]


def validate(path: Path) -> tuple[int, int]:
    header = pd.read_csv(path, nrows=0).columns.tolist()
    missing = [name for name in REQUIRED_COLUMNS if name not in header]
    if missing:
        raise ValueError(f"Downloaded district dataset is missing required columns: {missing}")

    counts = pd.read_csv(path, usecols=["dominant_crop"], dtype={"dominant_crop": "string"})
    labels = counts["dominant_crop"].astype("string").str.strip()
    labels = labels[labels.notna() & labels.ne("")]
    class_counts = labels.value_counts()
    usable_classes = class_counts[class_counts >= MIN_CLASS_ROWS]
    usable_rows = int(usable_classes.sum())
    if len(labels) < MIN_DATA_ROWS or usable_rows < MIN_DATA_ROWS // 2 or len(usable_classes) < MIN_CROPS:
        raise ValueError(
            f"Dataset validation failed: {len(labels):,} rows, "
            f"{len(usable_classes)} crop classes with at least {MIN_CLASS_ROWS} records."
        )
    return int(len(labels)), int(len(usable_classes))


def download(force: bool = False) -> Path:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if TARGET.exists() and not force:
        try:
            rows, crops = validate(TARGET)
            print(f"District dataset ready: {rows:,} records; {crops} trainable crop classes.")
            return TARGET
        except Exception as exc:
            print(f"Existing district dataset failed validation: {exc}")

    temporary = TARGET.with_suffix(TARGET.suffix + ".part")
    temporary.unlink(missing_ok=True)
    session = requests.Session()
    session.headers.update({
        "User-Agent": "SmartFarmAI/3.0 (district-level crop planning dataset downloader)",
        "Accept": "text/csv,application/octet-stream,*/*",
    })
    print("Downloading India district-level crop, soil and climate data (~23 MB)...")
    download_errors = []
    for source_url in DOWNLOAD_URLS:
        try:
            with session.get(source_url, timeout=(30, 300), stream=True) as response:
                response.raise_for_status()
                with temporary.open("wb") as handle:
                    for chunk in response.iter_content(chunk_size=1024 * 1024):
                        if chunk:
                            handle.write(chunk)
            if temporary.stat().st_size < 5_000_000:
                raise ValueError("The downloaded file is unexpectedly small; refusing to use it.")
            rows, crops = validate(temporary)
            temporary.replace(TARGET)
            break
        except Exception as exc:
            download_errors.append(f"{source_url}: {exc}")
            temporary.unlink(missing_ok=True)
    else:
        raise RuntimeError("All district dataset download links failed. " + " | ".join(download_errors))

    (DATA_DIR / "DISTRICT_DATA_SOURCE.txt").write_text(
        "India District Crop Dataset (1997–2015)\n"
        f"Repository: {SOURCE_PAGE}\n"
        f"Downloaded CSV: {DOWNLOAD_URLS[0]}\n"
        f"Rows checked: {rows:,}\n"
        f"Trainable crop classes (at least {MIN_CLASS_ROWS} records): {crops}\n"
        "Coverage described by the repository: 652 districts, 34 states/UTs, 1997–2015.\n"
        "Features: 10 SoilGrids 0–30 cm soil properties, 12 climate/location features, and season.\n"
        "Phosphorus and potassium are not available in this dataset and are not used by its crop model.\n"
        "2015 is partial; inference profiles use the latest completed years available through 2014.\n"
        "Dataset licence: CC BY 4.0. Attribute the repository, Government of India crop statistics, ISRIC SoilGrids and NASA POWER.\n",
        encoding="utf-8",
    )
    print(f"Validated district dataset: {rows:,} rows, {crops} trainable crop classes.")
    print(f"Saved to: {TARGET}")
    return TARGET


if __name__ == "__main__":
    try:
        download(force="--force" in sys.argv)
    except Exception as exc:
        print(f"District crop dataset download failed: {exc}", file=sys.stderr)
        print(f"Dataset repository: {SOURCE_PAGE}", file=sys.stderr)
        raise SystemExit(1)
