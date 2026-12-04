"""Train the soil, nutrient-based crop and district-based crop models."""
from smartfarm import crop, district_crop, ml


if __name__ == "__main__":
    soil = ml.train("soil")
    soil_metrics = soil["metrics"]
    print(
        f"Soil model: {soil_metrics['model_name']} | "
        f"accuracy {soil_metrics['accuracy']:.3f} | "
        f"macro-F1 {soil_metrics['f1_macro']:.3f}"
    )

    nutrient = crop.train()
    nutrient_metrics = nutrient["metrics"]
    print(
        f"Nutrient crop model: {nutrient_metrics['rows']:,} rows | "
        f"{nutrient_metrics['crops']} crops | "
        f"accuracy {nutrient_metrics['accuracy']:.3f} | "
        f"balanced accuracy {nutrient_metrics['balanced_accuracy']:.3f} | "
        f"macro-F1 {nutrient_metrics['f1_macro']:.3f}"
    )

    district = district_crop.train()
    district_metrics = district["metrics"]
    print(
        f"District crop model: {district_metrics['rows']:,} rows | "
        f"{district_metrics['crops']} crops | "
        f"grouped macro-F1 {district_metrics['group_cv_macro_f1_mean']:.3f}"
    )
