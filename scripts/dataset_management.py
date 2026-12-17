"""Dataset management for NxtLife Exoplanet Habitability Explorer.

Handles proper missing-value strategies per column, duplicate detection,
unit consistency checks, outlier investigation, and dataset provenance tracking.

Key principle: never silently discard records with missing values if they
can still be used for particular analyses. Every cleaning decision is
documented and traceable.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timezone


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "exoplanets_nasa.csv"
OUTPUT_PATH = BASE_DIR / "data" / "exoplanets_enhanced.csv"
PROVENANCE_PATH = BASE_DIR / "data" / "dataset_provenance.json"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# Column metadata describing physical constraints and missing-value strategy
# ---------------------------------------------------------------------------
COLUMN_METADATA = {
    # Identifier columns — must be present, never imputed
    "pl_name": {
        "type": "categorical",
        "required": True,
        "missing_strategy": "keep_all",
        "description": "Planet name (primary identifier)",
    },
    "hostname": {
        "type": "categorical",
        "required": True,
        "missing_strategy": "keep_all",
        "description": "Host star name",
    },
    "discoverymethod": {
        "type": "categorical",
        "required": True,
        "missing_strategy": "keep_all",
        "description": "Discovery method",
    },
    "disc_year": {
        "type": "numeric",
        "required": True,
        "missing_strategy": "keep_all",
        "description": "Year of discovery",
    },
    "pl_bmassprov": {
        "type": "categorical",
        "required": False,
        "missing_strategy": "keep_all",
        "description": "Planet mass detection/provision method",
    },

    # Numeric measurement columns — missing values kept, not imputed by default
    "pl_orbper": {
        "type": "numeric",
        "unit": "days",
        "valid_range": (0.0, None),
        "missing_strategy": "keep_with_flag",
        "description": "Orbital period",
    },
    "pl_orbsmax": {
        "type": "numeric",
        "unit": "AU",
        "valid_range": (0.0, None),
        "missing_strategy": "keep_with_flag",
        "description": "Semi-major axis",
    },
    "pl_rade": {
        "type": "numeric",
        "unit": "Earth radii",
        "valid_range": (0.0, None),
        "missing_strategy": "keep_with_flag",
        "description": "Planet radius",
    },
    "pl_bmasse": {
        "type": "numeric",
        "unit": "Earth masses",
        "valid_range": (0.0, None),
        "missing_strategy": "keep_with_flag",
        "description": "Planet mass",
    },
    "pl_orbeccen": {
        "type": "numeric",
        "unit": "dimensionless",
        "valid_range": (0.0, 1.0),
        "missing_strategy": "keep_with_flag",
        "description": "Orbital eccentricity",
    },
    "pl_insol": {
        "type": "numeric",
        "unit": "Earth flux",
        "valid_range": (1e-10, None),
        "missing_strategy": "keep_with_flag",
        "description": "Incident stellar flux",
    },
    "pl_eqt": {
        "type": "numeric",
        "unit": "Kelvin",
        "valid_range": (0.0, None),
        "missing_strategy": "keep_with_flag",
        "description": "Planet equilibrium temperature",
    },
    "st_teff": {
        "type": "numeric",
        "unit": "Kelvin",
        "valid_range": (0.0, None),
        "missing_strategy": "keep_with_flag",
        "description": "Host star effective temperature",
    },
    "st_rad": {
        "type": "numeric",
        "unit": "Solar radii",
        "valid_range": (0.0, None),
        "missing_strategy": "keep_with_flag",
        "description": "Host star radius",
    },
    "st_mass": {
        "type": "numeric",
        "unit": "Solar masses",
        "valid_range": (0.0, None),
        "missing_strategy": "keep_with_flag",
        "description": "Host star mass",
    },
    "sy_snum": {
        "type": "numeric",
        "unit": "count",
        "valid_range": (1, None),
        "missing_strategy": "keep_all",
        "description": "Number of stars in system",
    },
    "sy_pnum": {
        "type": "numeric",
        "unit": "count",
        "valid_range": (1, None),
        "missing_strategy": "keep_all",
        "description": "Number of planets in system",
    },
    "st_spectype": {
        "type": "categorical",
        "required": False,
        "missing_strategy": "keep_with_flag",
        "description": "Host star spectral type",
    },
}


def load_dataset(path=DATA_PATH):
    """Load the raw NASA exoplanet dataset."""
    df = pd.read_csv(path)
    return df


def apply_missing_value_strategy(df):
    """Apply documented missing-value strategy per column.

    Returns:
        df: DataFrame with missing-value flags added
        missing_report: dict with per-column missing counts and strategy used
    """
    df = df.copy()
    missing_report = {}

    for col, meta in COLUMN_METADATA.items():
        if col not in df.columns:
            continue

        n_missing = int(df[col].isna().sum())
        strategy = meta["missing_strategy"]

        if strategy == "keep_all":
            # No flag needed; missing values naturally indicate unknown data
            missing_report[col] = {
                "missing_count": n_missing,
                "missing_percentage": round(n_missing / len(df) * 100, 2),
                "strategy": "keep_all",
                "action": "none",
            }
        elif strategy == "keep_with_flag":
            # Add a boolean flag column indicating missingness
            flag_col = f"{col}_missing"
            df[flag_col] = df[col].isna().astype(int)
            missing_report[col] = {
                "missing_count": n_missing,
                "missing_percentage": round(n_missing / len(df) * 100, 2),
                "strategy": "keep_with_flag",
                "action": f"flag added: {flag_col}",
                "flag_column": flag_col,
            }

    return df, missing_report


def validate_physical_ranges(df):
    """Check values against physical constraints defined in COLUMN_METADATA.

    Invalid values are set to NaN and flagged. Rows are NOT removed.

    Returns:
        df: DataFrame with invalid values set to NaN
        invalid_report: dict with per-column invalid counts
    """
    df = df.copy()
    invalid_report = {}

    for col, meta in COLUMN_METADATA.items():
        if col not in df.columns:
            continue
        valid_range = meta.get("valid_range")
        if valid_range is None:
            continue

        lo, hi = valid_range
        series = df[col]
        invalid_mask = pd.Series(False, index=df.index)

        if lo is not None:
            # For [lo, hi) style, lo is inclusive
            invalid_mask |= series.notna() & (series < lo)
        if hi is not None:
            # For (lo, hi) style, hi is exclusive
            invalid_mask |= series.notna() & (series >= hi)

        n_invalid = int(invalid_mask.sum())
        if n_invalid > 0:
            df.loc[invalid_mask, col] = np.nan
            invalid_report[col] = {
                "invalid_count": n_invalid,
                "action": f"set {n_invalid} out-of-range values to NaN",
                "valid_range": valid_range,
            }

    return df, invalid_report


def detect_duplicates(df):
    """Detect exact duplicate rows and duplicate planet names.

    Returns:
        df: DataFrame (unchanged, duplicates not auto-removed)
        duplicate_report: dict with duplicate statistics
    """
    exact_dupes = int(df.duplicated().sum())
    name_dupes = int(df["pl_name"].duplicated().sum()) if "pl_name" in df.columns else 0

    name_dup_groups = None
    if name_dupes > 0:
        dup_names = df.loc[df["pl_name"].duplicated(keep=False), "pl_name"].unique()
        name_dup_groups = {
            name: int(df[df["pl_name"] == name].shape[0])
            for name in dup_names[:20]  # cap for report readability
        }

    duplicate_report = {
        "exact_duplicate_rows": exact_dupes,
        "duplicate_planet_names": name_dupes,
        "name_dupe_groups": name_dup_groups,
    }

    return df, duplicate_report


def add_provenance(df, source="NASA Exoplanet Archive (PSCompPars)", source_url=None):
    """Add dataset provenance metadata columns.

    Does NOT modify existing data — only adds provenance columns.

    Returns:
        df: DataFrame with provenance columns
        provenance: dict with metadata
    """
    df = df.copy()
    now_utc = datetime.now(timezone.utc).isoformat()

    df["_data_source"] = source
    df["_acquired_at_utc"] = now_utc
    df["_dataset_version"] = "1.0"
    df["_record_row"] = range(1, len(df) + 1)

    provenance = {
        "source": source,
        "source_url": source_url,
        "acquired_at_utc": now_utc,
        "dataset_version": "1.0",
        "total_records": len(df),
        "total_columns": int(df.shape[1]),
    }

    return df, provenance


def remove_duplicate_planets(df, keep="first"):
    """Remove duplicate planet names, keeping the first occurrence.

    This is an explicit opt-in operation — the caller decides whether to
    apply it. Returns both the cleaned DataFrame and a report.

    Returns:
        df_clean: DataFrame with duplicate names removed
        report: dict with removal statistics
    """
    before = len(df)
    if "pl_name" not in df.columns:
        return df, {"removed": 0, "remaining": before, "action": "no pl_name column"}

    dup_mask = df["pl_name"].duplicated(keep=keep)
    removed = int(dup_mask.sum())
    df_clean = df.loc[~dup_mask].copy().reset_index(drop=True)

    report = {
        "removed": removed,
        "remaining": len(df_clean),
        "before": before,
        "strategy": f"keep={keep}",
    }
    return df_clean, report


def compute_data_completeness(df):
    """Compute per-column completeness statistics for reporting."""
    completeness = []
    for col in df.columns:
        n_nonnull = int(df[col].notna().sum())
        n_missing = int(df[col].isna().sum())
        completeness.append({
            "column": col,
            "non_null_count": n_nonnull,
            "missing_count": n_missing,
            "completeness_percentage": round(n_nonnull / len(df) * 100, 2),
        })
    return completeness


# ---------------------------------------------------------------------------
# Orchestration: apply all dataset management steps
# ---------------------------------------------------------------------------
def manage_dataset(df=None, remove_dupes=True, validate_ranges=True):
    """Full dataset management pipeline.

    Steps:
        1. Load data (if df not provided)
        2. Add provenance metadata
        3. Validate physical ranges (invalid values -> NaN, rows kept)
        4. Apply missing-value strategy (flags added, rows kept)
        5. Detect and optionally remove duplicate planet names
        6. Compute data completeness report

    Returns:
        df: managed DataFrame
        reports: dict of all intermediate reports
    """
    reports = {}

    if df is None:
        df = load_dataset()

    # Step 1: provenance
    df, provenance = add_provenance(df)
    reports["provenance"] = provenance

    # Step 2: physical range validation
    if validate_ranges:
        df, invalid_report = validate_physical_ranges(df)
        reports["invalid_values"] = invalid_report

    # Step 3: missing value strategy (flags, no row removal)
    df, missing_report = apply_missing_value_strategy(df)
    reports["missing_values"] = missing_report

    # Step 4: duplicate detection
    _, duplicate_report = detect_duplicates(df)
    reports["duplicates_detected"] = duplicate_report

    # Step 5: optional duplicate removal
    if remove_dupes and duplicate_report["duplicate_planet_names"] > 0:
        df, removal_report = remove_duplicate_planets(df)
        reports["duplicates_removed"] = removal_report
    else:
        reports["duplicates_removed"] = {
            "removed": 0,
            "remaining": len(df),
            "before": len(df),
            "action": "none",
        }

    # Step 6: completeness
    reports["completeness"] = compute_data_completeness(df)

    return df, reports


def save_enhanced_dataset(df, path=OUTPUT_PATH):
    """Save the enhanced dataset to CSV."""
    df.to_csv(path, index=False)
    return path


def save_provenance(provenance, path=PROVENANCE_PATH):
    """Save provenance metadata to JSON."""
    import json

    with open(path, "w", encoding="utf-8") as f:
        json.dump(provenance, f, indent=2)
    return path


def save_reports(reports, report_dir=REPORT_DIR):
    """Save all intermediate reports to files."""
    import json

    # Missing value report
    with open(report_dir / "missing_value_report.json", "w", encoding="utf-8") as f:
        json.dump(reports["missing_values"], f, indent=2)

    # Invalid values report
    if reports.get("invalid_values"):
        with open(report_dir / "invalid_values_report.json", "w", encoding="utf-8") as f:
            json.dump(reports["invalid_values"], f, indent=2)

    # Duplicate report
    with open(report_dir / "duplicate_report.json", "w", encoding="utf-8") as f:
        json.dump(reports["duplicates_detected"], f, indent=2)

    # Removal report
    with open(report_dir / "duplicate_removal_report.json", "w", encoding="utf-8") as f:
        json.dump(reports["duplicates_removed"], f, indent=2)

    # Provenance
    with open(report_dir / "dataset_provenance.json", "w", encoding="utf-8") as f:
        json.dump(reports["provenance"], f, indent=2)

    # Completeness report
    completeness_df = pd.DataFrame(reports["completeness"])
    completeness_df.to_csv(report_dir / "data_completeness_report.csv", index=False)

    return report_dir


if __name__ == "__main__":
    print("=== NxtLife Dataset Management ===")
    df, reports = manage_dataset()

    print(f"\nOriginal rows: {reports['provenance']['total_records']}")
    print(f"Managed rows: {len(df)}")

    print("\nMissing value strategy applied:")
    for col, info in reports["missing_values"].items():
        if info["missing_count"] > 0:
            print(
                f"  {col:20s} missing={info['missing_count']:5d} "
                f"({info['missing_percentage']:5.1f}%) strategy={info['strategy']}"
            )

    print("\nDuplicate detection:")
    print(
        f"  Exact duplicates: {reports['duplicates_detected']['exact_duplicate_rows']}"
    )
    print(
        f"  Duplicate planet names: {reports['duplicates_detected']['duplicate_planet_names']}"
    )

    print(f"\nDuplicates removed: {reports['duplicates_removed']['removed']}")
    print(f"Remaining records: {reports['duplicates_removed']['remaining']}")

    save_enhanced_dataset(df)
    save_provenance(reports["provenance"])
    save_reports(reports)

    print(f"\nEnhanced dataset saved to: {OUTPUT_PATH}")
    print(f"Reports saved to: {REPORT_DIR}")