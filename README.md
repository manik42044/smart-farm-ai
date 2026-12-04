# Smart Farm AI

A farm decision-support workspace with two separate crop-planning pages, soil-fertility screening, weather-based irrigation planning, mandi prices, farm profiles and field records. Main pages are available in the left sidebar. The interface uses larger typography, spacious layouts and crop-name-first recommendation cards.

## Start on Windows

1. Extract the ZIP into a normal writable folder.
2. Double-click `run_windows.bat`.
3. On first launch, the script creates `.venv`, installs dependencies, downloads and validates the two crop datasets, trains the crop models and starts Streamlit.
4. The app opens in your browser. Later launches reuse the local datasets and trained model files.

First-time setup requires internet access for package and dataset downloads. Weather and mandi services also require an internet connection.

## Two separate crop workspaces

### 1. Personal Farm Crop Planner

This page answers: **“Given my own soil test and expected growing conditions, which benchmark crop patterns are closest to my field inputs?”**

Inputs include N, P, K, soil pH, expected temperature, humidity, crop-season rainfall, intended planting month and farm location. Users can optionally fetch a recent 90-day local climate snapshot from Open-Meteo to prefill temperature, humidity and a 30-day-equivalent rainfall value. The fetched values remain editable and are labelled as historical context, not a forecast for the full future crop cycle.

The personal planner combines two signals:

- A Random Forest or Extra Trees classifier, selected by stratified cross-validation on the nutrient benchmark.
- A robust distance between the user's inputs and each crop's observed training profile (median and interquartile range).

The two signals order an exploratory shortlist. The farmer-facing result cards show crop names only: model performance figures and match-score numbers are intentionally hidden to keep the page focused and easy to read. Internal validation metadata remains part of model development, but it is not presented as a field-level success probability.

The selected planting month is checked against the project's indicative crop calendar. The calendar result is displayed separately and is not treated as proof of agronomic suitability. Indicative sowing windows are available separately. A Markdown advisory can be downloaded, and recent personal planning runs are stored in the local farm profile.

**Important N/P/K unit limitation:** the public 2,200-row benchmark CSV does not clearly document the physical measurement unit for N, P and K. The application does not claim it can convert arbitrary laboratory values. Users must confirm that N/P/K inputs are on a scale compatible with the benchmark. When the input falls outside any feature's observed training range, the app abstains and does not generate a ranked list. Extreme 1% tails inside the range are flagged for manual verification.

Benchmark details:

- File: `data/Crop_recommendation.csv` (downloaded on first launch).
- 2,200 records, 22 balanced crop labels, seven input features.
- Features: N, P, K, temperature, humidity, pH and rainfall.
- Model training compares Random Forest and Extra Trees with stratified cross-validation and reports a separate held-out test evaluation.
- The dataset is a reference benchmark, not a local yield trial or geographically validated crop-suitability dataset.
- Source mirror: https://github.com/PAIshanMadusha/crop-recommendation-model/tree/main/dataset

### 2. District Crop Intelligence

This page answers: **“Which crops have historically been dominant in this district and season under similar district-level soil and climate conditions?”**

The user selects a state, district and season. The model constructs a historical district-season profile and ranks historically dominant crop classes. This page does not consume the active farm's individual NPK values and is not connected to the personal planner's result.

- Dataset: India District Crop Dataset, 1997–2015, approximately 34,903 district × year × season rows.
- Features: district-average SoilGrids soil properties, NASA POWER climate indicators, elevation and season.
- Evaluation: district-grouped cross-validation, so repeated observations from the same district are kept out of the validation fold together.
- Target: historical dominant crop by sown area, not measured yield or field-level agronomic suitability.
- The source period is historical; district averages cannot represent every field. The partial 2015 year is excluded from the baseline where possible.
- Source repository: https://github.com/priyanshupriyank04/india-district-crop-dataset

The district dataset does not contain phosphorus or potassium. It also uses district total nitrogen, which is not the same as Soil Health Card available nitrogen.

## Other modules

- **Soil fertility:** a classifier using the included 880-row, 12-feature soil dataset, combined with rule-based nutrient screening. The farmer-facing page shows uncertainty and input-range warnings without displaying model-performance tables. It does not prescribe exact fertilizer dosages.
- **Weather and irrigation:** seven-day forecast, weather alerts and a simplified crop-water planning estimate. It is decision support, not an automated irrigation controller.
- **Mandi prices:** optional data.gov.in API integration, latest price lookup and editable revenue/cost estimates.
- **Farm profile and field journal:** local farm records, current crop details and activity history.

## Reliability and responsible use

- Hiding model metrics from the farmer-facing UI does not make the predictions more accurate; the underlying validation limitations still apply.
- Inputs beyond the model's observed range are rejected. Extreme tail values are flagged.
- District predictions describe historical dominant-crop patterns only.
- The sowing calendar is indicative and must be checked with the local Krishi Vigyan Kendra (KVK) or agriculture department.
- Weather-derived recent climate is not a full crop-cycle climate forecast.
- Neither crop model guarantees suitability, yield, profit or water availability. Use current soil-lab reports, local recommendations, variety information, field history and market conditions before planting.

## Model and data files

- `models/soil_model.pkl`: soil fertility classifier.
- `models/crop_model.pkl`: personal nutrient benchmark model with class-profile statistics. It is rebuilt automatically when the bundle version or dataset signature changes.
- `models/district_crop_model.pkl`: district historical crop model.
- `data/soil_fertility.csv`: included soil dataset.
- The two crop CSV files are downloaded and validated during first launch, rather than bundled in the ZIP.

## Troubleshooting

- If setup fails, check internet access and rerun `run_windows.bat`.
- If a crop dataset fails validation, the application will stop rather than train on an unverified or synthetic substitute.
- Do not run internal files such as `smartfarm/crop.py`, `smartfarm/district_crop.py`, `smartfarm/ml.py` or `smartfarm/weather.py` individually.

Manual setup from PowerShell in the project folder:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe download_crop_data.py
.\.venv\Scripts\python.exe download_data.py
.\.venv\Scripts\python.exe train.py
.\.venv\Scripts\python.exe -m streamlit run app.py
```

## Attribution

The nutrient benchmark is distributed from a public GitHub mirror linked above; verify its upstream attribution and licence before redistribution. The district dataset repository states CC BY 4.0 for the data and MIT for its code. It was assembled using Indian district crop statistics, ISRIC SoilGrids and NASA POWER sources. Preserve the relevant attribution and licence terms when sharing the project.

## Publish a public demo (GitHub + Render)

This repository includes `render.yaml` for one-click Blueprint deployment. It installs pinned Python dependencies, downloads and validates both crop datasets, trains the soil/personal/district models, runs the project tests, and launches Streamlit on Render's assigned port. See [GITHUB_SETUP.md](GITHUB_SETUP.md) for the exact GitHub and Render steps.

For hosted demonstrations, `SMARTFARM_SESSION_STORAGE=true` stores farm profiles in each visitor's Streamlit session rather than a shared JSON file. Session data is temporary and is not a permanent database. Do not use this public prototype for sensitive or production farmer records.
