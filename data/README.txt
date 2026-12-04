Project datasets:

- soil_fertility.csv: 880-row, 12-input soil-fertility dataset used by Soil Fertility.
- Crop_recommendation.csv: downloaded and validated on first launch (2,200 rows / 22 crops); used by the Personal Farm Crop Planner.
- india_district_crop_dataset_1997_2015.csv: downloaded and validated on first launch (about 23 MB); used by District Crop Intelligence.

The district source has no phosphorus/potassium. The nutrient crop benchmark is a separate reference dataset. Its CSV does not clearly state the physical units for N/P/K or the rainfall aggregation period, so do not assume arbitrary soil-lab values are directly compatible. The app requires a user scale confirmation and rejects values beyond the observed training range.

Soil Fertility continues using the 12 soil inputs. See README.md and the CROP_DATA_SOURCE.txt / DISTRICT_DATA_SOURCE.txt files for provenance and limitations.
