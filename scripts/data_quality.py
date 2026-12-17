"""Data quality analysis for NxtLife exoplanet dataset.

Computes per-column completeness, validates physical ranges, detects
duplicates, and writes reports. All logic lives in functions; execution
is guarded under ``if __name__ == "__main__":`` so importing this module
does not trigger side effects.
"""

import pandas as pd
import numpy as np
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "exoplanets_nasa.csv"
OUTPUT_PATH = BASE_DIR / "data" / "exoplanets_cleaned.csv"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(exist_ok=True)

NUMERIC_COLUMNS = [
    "disc_year",
    "pl_orbper",
    "pl_orbsmax",
    "pl_rade",
    "pl_bmasse",
    "pl_orbeccen",
    "pl_insol",
    "pl_eqt",
    "st_teff",
    "st_rad",
    "st_mass",
    "sy_snum",
    "sy_pnum",
]

INVALID_RULES = {
    "pl_orbper": lambda x: x <= 0,
    "pl_orbsmax": lambda x: x <= 0,
    "pl_rade": lambda x: x <= 0,
    "pl_bmasse": lambda x: x <= 0,
    "pl_orbeccen": lambda x: (x < 0) | (x >= 1),
    "pl_insol": lambda x: x < 0,
    "pl_eqt": lambda x: x <= 0,
    "st_teff": lambda x: x <= 0,
    "st_rad": lambda x: x <= 0,
    "st_mass": lambda x: x <= 0,
    "sy_snum": lambda x: x <= 0,
    "sy_pnum": lambda x: x <= 0,
}


def load_dataset(path=DATA_PATH):
    """Load the raw NASA exoplanet dataset."""
    return pd.read_csv(path)


def clean_numeric_columns(df):
    """Strip column whitespace, coerce numerics, and blank-string cells to NaN."""
    df = df.copy()
    df.columns = df.columns.str.strip()
    df = df.replace(r"^\s*$", np.nan, regex=True)
    for col in NUMERIC_COLUMNS:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def validate_physical_ranges(df):
    """Set out-of-range measurements to NaN; rows are kept.

    Returns (df, invalid_counts).
    """
    df = df.copy()
    invalid_counts = {}
    for col, rule in INVALID_RULES.items():
        if col not in df.columns:
            continue
        invalid_mask = df[col].notna() & rule(df[col])
        invalid_counts[col] = int(invalid_mask.sum())
        if invalid_mask.any():
            df.loc[invalid_mask, col] = np.nan
    return df, invalid_counts


def compute_summary(df):
    """Build a per-column summary DataFrame."""
    return pd.DataFrame({
        "Column": df.columns,
        "Data_Type": [str(df[col].dtype) for col in df.columns],
        "Missing_Values": [int(df[col].isnull().sum()) for col in df.columns],
        "Missing_Percentage": [
            round(df[col].isnull().mean() * 100, 2) for col in df.columns
        ],
        "Unique_Values": [int(df[col].nunique()) for col in df.columns],
    })


def run_data_quality(path=DATA_PATH):
    """Run the full data-quality pipeline.

    Returns:
        df: cleaned DataFrame
        report: dict of intermediate statistics
    """
    df = load_dataset(path)
    original_rows = len(df)

    df = clean_numeric_columns(df)

    exact_duplicates = int(df.duplicated().sum())
    duplicate_planets = int(df["pl_name"].duplicated().sum()) if "pl_name" in df.columns else 0

    missing_before = df.isnull().sum()

    df, invalid_counts = validate_physical_ranges(df)

    missing_after = df.isnull().sum()

    summary = compute_summary(df)

    report = {
        "original_rows": original_rows,
        "original_columns": int(len(df.columns)),
        "exact_duplicate_rows": exact_duplicates,
        "duplicate_planet_names": duplicate_planets,
        "invalid_counts": invalid_counts,
        "missing_before": missing_before,
        "missing_after": missing_after,
        "summary": summary,
    }

    return df, report


def save_outputs(df, report, output_path=OUTPUT_PATH):
    """Persist cleaned dataset and generated reports."""
    summary = report["summary"]
    summary.to_csv(REPORT_DIR / "data_quality_summary.csv", index=False)
    df.describe(include="all").transpose().to_csv(
        REPORT_DIR / "statistical_summary.csv"
    )
    df.to_csv(output_path, index=False)

    report_text = "\n".join([
        "EXOPLANET DATA QUALITY REPORT",
        "=" * 40,
        f"Original rows: {report['original_rows']}",
        f"Original columns: {report['original_columns']}",
        f"Exact duplicate rows: {report['exact_duplicate_rows']}",
        f"Duplicate planet names: {report['duplicate_planet_names']}",
        "",
        "Invalid measurements:",
        str(report["invalid_counts"]),
        "",
        "Missing values before validation:",
        report["missing_before"].to_string(),
        "",
        "Missing values after validation:",
        report["missing_after"].to_string(),
        "",
        f"Cleaned dataset shape: {df.shape}",
        f"Cleaned dataset: {output_path}",
    ])
    (REPORT_DIR / "data_quality_report.txt").write_text(report_text, encoding="utf-8")


if __name__ == "__main__":
    df, report = run_data_quality()
    save_outputs(df, report)
    print("\nDATA QUALITY ANALYSIS COMPLETED")
    print((REPORT_DIR / "data_quality_report.txt").read_text(encoding="utf-8"))
