import pandas as pd
from pathlib import Path

# Resolve project root relative to this file so scripts work regardless of cwd
PROJECT_ROOT = Path(__file__).resolve().parent
DATA_PATH = PROJECT_ROOT / "data" / "exoplanets_enhanced.csv"

# Load dataset
try:
    df = pd.read_csv(DATA_PATH)
    print(f"\nLoaded enhanced dataset (from NASA Exoplanet Archive) from: {DATA_PATH}")
except FileNotFoundError:
    raise SystemExit(
        f"Dataset not found at: {DATA_PATH}\n"
        "Run scripts/download_nasa_data.py first to download the data."
    )
except Exception as exc:
    raise SystemExit(f"Failed to load dataset: {exc}")

# Display dataset information
print("\nDataset Shape:")
print(df.shape)

print("\nColumns:")
print(df.columns.tolist())

print("\nColumn Information:")
print(df.info())

print("\nMissing Values:")
print(df.isnull().sum())

print("\nStatistical Summary:")
print(df.describe())

print("\nFirst 10 Records:")
print(df.head(10))