"""App settings and local data paths."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
MODEL_DIR = ROOT / "models"
FARMS_FILE = ROOT / "farms.json"
HISTORY_FILE = DATA_DIR / "mandi_history.csv"
DATA_DIR.mkdir(exist_ok=True)
MODEL_DIR.mkdir(exist_ok=True)

DATA_GOV_API_KEY = os.getenv("DATA_GOV_API_KEY", "")
MANDI_URL = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"

DISTRICT_CROP_CSV = "india_district_crop_dataset_1997_2015.csv"
CROP_RECOMMENDATION_CSV = "Crop_recommendation.csv"
SOIL_CSV = "soil_fertility.csv"
SOIL_FEATURES = ["N", "P", "K", "pH", "EC", "OC", "S", "Zn", "Fe", "Cu", "Mn", "B"]
SOIL_CLASS_LABELS = {"0": "Less fertile", "1": "Fertile", "2": "Highly fertile"}

COMMODITY_MAP = {
    "rice": "Rice", "maize": "Maize", "chickpea": "Bengal Gram(Gram)(Whole)",
    "kidneybeans": "Rajma", "pigeonpeas": "Arhar (Tur/Red Gram)(Whole)",
    "mungbean": "Green Gram (Moong)(Whole)", "blackgram": "Black Gram (Urd Beans)(Whole)",
    "lentil": "Lentil (Masur)(Whole)", "watermelon": "Water Melon", "muskmelon": "Musk Melon",
}
