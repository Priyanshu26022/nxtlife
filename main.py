"""CLI entry point for NxtLife exoplanet dataset inspection.

Loads the enhanced dataset and prints summary information. All logic
lives in functions; execution is guarded under
``if __name__ == "__main__":`` so importing this module does not
trigger side effects.
"""

import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_PATH = PROJECT_ROOT / "data" / "exoplanets_enhanced.csv"


def load_dataset(path=DATA_PATH):
    """Load the enhanced exoplanet dataset.

    Returns:
        pandas.DataFrame
    """
    return pd.read_csv(path)


def summarize(df):
    """Print dataset summary information."""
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


def main():
    try:
        df = load_dataset()
        print(f"\nLoaded enhanced dataset (from NASA Exoplanet Archive) from: {DATA_PATH}")
    except FileNotFoundError:
        raise SystemExit(
            f"Dataset not found at: {DATA_PATH}\n"
            "Run scripts/download_nasa_data.py first to download the data."
        )
    except Exception as exc:
        raise SystemExit(f"Failed to load dataset: {exc}")

    summarize(df)


if __name__ == "__main__":
    main()
