"""Download NASA Exoplanet Archive PSCompPars table to CSV.

Execution is guarded under ``if __name__ == "__main__":`` so importing
this module does not trigger a network request.
"""

import requests
import pandas as pd
from io import StringIO
from pathlib import Path

URL = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"

COLUMNS = [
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
    "sy_pnum",
]

QUERY = f"""
SELECT {','.join(COLUMNS)}
FROM pscomppars
WHERE pl_name IS NOT NULL
"""

PARAMS = {
    "query": QUERY,
    "format": "csv",
}


def download_nasa_data(url=URL, params=PARAMS, timeout=120):
    """Fetch PSCompPars table from NASA Exoplanet Archive.

    Returns:
        pandas.DataFrame
    """
    response = requests.get(url, params=params, timeout=timeout)
    response.raise_for_status()
    return pd.read_csv(StringIO(response.text))


def save_dataset(df, path):
    """Save DataFrame to CSV."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)


if __name__ == "__main__":
    print("Connecting to NASA Exoplanet Archive...")
    df = download_nasa_data()

    output_path = Path(__file__).resolve().parent.parent / "data"
    output_path.mkdir(parents=True, exist_ok=True)

    file_path = output_path / "exoplanets_nasa.csv"
    save_dataset(df, file_path)

    print("\nDownload completed!")
    print("Dataset shape:", df.shape)
    print("\nColumns:")
    print(df.columns.tolist())
    print("\nMissing values:")
    print(df.isnull().sum())
    print("\nSaved to:", file_path)
