import requests
import pandas as pd
from io import StringIO
from pathlib import Path

# NASA Exoplanet Archive TAP endpoint
URL = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"

# Columns required for our project
columns = [
    "pl_name",
    "hostname",
    "discoverymethod",
    "disc_year",
    "pl_orbper",
    "pl_orbsmax",
    "pl_rade",
    "pl_bmasse",
    "pl_bmassprov",
    "pl_orbeccen",
    "pl_insol",
    "pl_eqt",
    "st_spectype",
    "st_teff",
    "st_rad",
    "st_mass",
    "sy_snum",
    "sy_pnum"
]

query = f"""
SELECT {','.join(columns)}
FROM pscomppars
WHERE pl_name IS NOT NULL
"""

params = {
    "query": query,
    "format": "csv"
}

print("Connecting to NASA Exoplanet Archive...")

response = requests.get(
    URL,
    params=params,
    timeout=120
)

response.raise_for_status()

df = pd.read_csv(StringIO(response.text))

# Create data directory if necessary
output_path = Path(__file__).resolve().parent.parent / "data"
output_path.mkdir(parents=True, exist_ok=True)

# Save dataset
file_path = output_path / "exoplanets_nasa.csv"

df.to_csv(file_path, index=False)

print("\nDownload completed!")

print("Dataset shape:", df.shape)

print("\nColumns:")
print(df.columns.tolist())

print("\nMissing values:")
print(df.isnull().sum())

print("\nSaved to:", file_path)