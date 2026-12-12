import pandas as pd
import numpy as np
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "exoplanets_nasa.csv"
OUTPUT_PATH = BASE_DIR / "data" / "exoplanets_cleaned.csv"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(exist_ok=True)

df = pd.read_csv(DATA_PATH)

print("Original Dataset Shape:", df.shape)

df.columns = df.columns.str.strip()

df = df.replace(r"^\s*$", np.nan, regex=True)

numeric_columns = [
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
    "sy_pnum"
]

for col in numeric_columns:
    if col in df.columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")

original_rows = len(df)

exact_duplicates = int(df.duplicated().sum())

duplicate_planets = int(df["pl_name"].duplicated().sum())

missing_before = df.isnull().sum()

invalid_rules = {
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
    "sy_pnum": lambda x: x <= 0
}

invalid_counts = {}

for col, rule in invalid_rules.items():
    if col in df.columns:
        invalid_mask = df[col].notna() & rule(df[col])
        invalid_counts[col] = int(invalid_mask.sum())
        df.loc[invalid_mask, col] = np.nan

missing_after = df.isnull().sum()

summary = pd.DataFrame({
    "Column": df.columns,
    "Data_Type": [str(df[col].dtype) for col in df.columns],
    "Missing_Values": [int(df[col].isnull().sum()) for col in df.columns],
    "Missing_Percentage": [
        round(df[col].isnull().mean() * 100, 2)
        for col in df.columns
    ],
    "Unique_Values": [int(df[col].nunique()) for col in df.columns]
})

summary.to_csv(REPORT_DIR / "data_quality_summary.csv", index=False)

df.describe(include="all").transpose().to_csv(
    REPORT_DIR / "statistical_summary.csv"
)

df.to_csv(OUTPUT_PATH, index=False)

report = [
    "EXOPLANET DATA QUALITY REPORT",
    "=" * 40,
    f"Original rows: {original_rows}",
    f"Original columns: {len(df.columns)}",
    f"Exact duplicate rows: {exact_duplicates}",
    f"Duplicate planet names: {duplicate_planets}",
    "",
    "Invalid measurements:",
    str(invalid_counts),
    "",
    "Missing values before validation:",
    missing_before.to_string(),
    "",
    "Missing values after validation:",
    missing_after.to_string(),
    "",
    f"Cleaned dataset shape: {df.shape}",
    f"Cleaned dataset: {OUTPUT_PATH}"
]

report_text = "\n".join(report)

(REPORT_DIR / "data_quality_report.txt").write_text(
    report_text,
    encoding="utf-8"
)

print("\nDATA QUALITY ANALYSIS COMPLETED")
print(report_text)
print("\nReports saved in:", REPORT_DIR)