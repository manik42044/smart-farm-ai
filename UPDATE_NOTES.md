# Smart Farm AI — Update Notes

## Crop-planning redesign

- Split crop planning into two separate left-sidebar pages: **Personal crop planner** and **District crop intelligence**. The two models answer different questions and do not share prediction outputs.
- Personal crop planning uses the farmer's N/P/K, pH and expected weather inputs. The page offers a recent 90-day local climate prefill for temperature and humidity; its 30-day rainfall equivalent is contextual only and is not automatically fed into the model because the benchmark rainfall period is undocumented.
- Personal results now present a clean crop-name shortlist only; farmer-facing model metrics and match-score figures are hidden. Internal validation metadata remains available to the training code.
- Kept the separate sowing-calendar check, Markdown advisory export and local recommendation history. The result cards emphasize crop names rather than technical model statistics.
- The personal predictor abstains when any input is outside the observed feature range and flags extreme 1% tails. N/P/K unit compatibility must be confirmed because the benchmark CSV does not provide an explicit laboratory unit.
- District crop intelligence remains a separate historical district-season model based on 1997–2015 district-level soil/climate patterns; it does not use personal NPK values.
- The nutrient model bundle version has been increased. The first launch with the validated CSV will retrain the model and save crop-specific reference profiles and held-out class metrics.

## Existing reliability and application features retained

- Left-sidebar navigation, farm profiles, dashboard, soil fertility screening, weather/irrigation, mandi prices and field journal remain available.
- Soil predictions retain uncertainty warnings for weakly supported classes, while model-performance tables are no longer shown in the farmer-facing interface.
- Model outputs remain decision support only and are not guarantees of field success, yield, profit or soil fertility.

## Run on Windows

1. Extract this ZIP into a new folder, or back up the existing project first.
2. Double-click `run_windows.bat`.
3. On first launch, the script installs dependencies, downloads and validates the crop datasets, prepares the models and starts Streamlit.

An internet connection is required for first-time dataset downloads and for live weather/market features. Confirm current soil units, crop calendars and planting decisions with local agricultural guidance.

## Validation performed in this update

- Python syntax compilation passed for the application, project modules and test files.
- Four unit tests passed for personal prediction: in-range ranking, out-of-range abstention, extreme-tail warning and non-numeric input rejection.
- The complete interactive Streamlit interface could not be launched in the build environment because Streamlit is not installed there and package-network access was unavailable. The Windows launcher installs it from `requirements.txt` on first run.

## Visual and presentation refresh

- Refreshed the interface with a cleaner green-and-neutral palette, larger typography, improved spacing, rounded cards, and more prominent controls.
- Increased readability in the main page and left sidebar, including headings, input labels, buttons and recommendation cards.
- Personal and district crop results now display crop names in large cards without accuracy, F1, recall, match-index or other model-performance figures.
- Removed the soil-model performance table from the farmer-facing soil page; uncertainty and input-range warnings remain visible.

