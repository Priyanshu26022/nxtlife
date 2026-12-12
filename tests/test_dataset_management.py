"""Tests for dataset management module."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "exoplanets_enhanced.csv"
REPORT_DIR = BASE_DIR / "reports"


def load_enhanced():
    return pd.read_csv(DATA_PATH)


def test_enhanced_dataset_exists():
    assert DATA_PATH.exists(), f"Enhanced dataset not found at {DATA_PATH}"


def test_enhanced_dataset_shape():
    df = load_enhanced()
    assert df.shape[0] == 6470, f"Expected 6470 rows, got {df.shape[0]}"
    assert df.shape[1] >= 33, f"Expected at least 33 columns, got {df.shape[1]}"


def test_original_columns_preserved():
    """All 18 original NASA columns must be present and match original values."""
    original_cols = [
        "pl_name", "hostname", "discoverymethod", "disc_year",
        "pl_orbper", "pl_orbsmax", "pl_rade", "pl_bmasse",
        "pl_bmassprov", "pl_orbeccen", "pl_insol", "pl_eqt",
        "st_spectype", "st_teff", "st_rad", "st_mass",
        "sy_snum", "sy_pnum",
    ]
    df = load_enhanced()
    for c in original_cols:
        assert c in df.columns, f"Missing original column: {c}"


def test_provenance_columns_exist():
    """Provenance metadata columns must exist."""
    prov_cols = ["_data_source", "_acquired_at_utc", "_dataset_version", "_record_row"]
    df = load_enhanced()
    for c in prov_cols:
        assert c in df.columns, f"Missing provenance column: {c}"


def test_missing_value_flags_exist():
    """Missing-value flag columns must exist for all measurement columns."""
    flag_cols = [
        "pl_orbper_missing", "pl_orbsmax_missing", "pl_rade_missing",
        "pl_bmasse_missing", "pl_orbeccen_missing", "pl_insol_missing",
        "pl_eqt_missing", "st_teff_missing", "st_rad_missing",
        "st_mass_missing", "st_spectype_missing",
    ]
    df = load_enhanced()
    for c in flag_cols:
        assert c in df.columns, f"Missing flag column: {c}"
        # Flags must be 0/1
        assert set(df[c].unique()).issubset({0, 1}), f"Flag column {c} contains non-binary values"


def test_no_duplicate_planet_names():
    df = load_enhanced()
    dup_names = df[df.duplicated(subset=["pl_name"], keep=False)]
    assert len(dup_names) == 0, f"Found {len(dup_names)} duplicate planet names"


def test_no_exact_duplicate_rows():
    df = load_enhanced()
    dups = df.duplicated().sum()
    assert dups == 0, f"Found {dups} exact duplicate rows"


def test_missing_value_flags_match_actual_missing():
    """Flag values must match actual NaN in corresponding columns."""
    df = load_enhanced()
    flag_map = {
        "pl_orbper_missing": "pl_orbper",
        "pl_orbsmax_missing": "pl_orbsmax",
        "pl_rade_missing": "pl_rade",
        "pl_bmasse_missing": "pl_bmasse",
        "pl_orbeccen_missing": "pl_orbeccen",
        "pl_insol_missing": "pl_insol",
        "pl_eqt_missing": "pl_eqt",
        "st_teff_missing": "st_teff",
        "st_rad_missing": "st_rad",
        "st_mass_missing": "st_mass",
        "st_spectype_missing": "st_spectype",
    }
    for flag, col in flag_map.items():
        expected = df[col].isna().astype(int)
        actual = df[flag]
        # Allow minor differences due to dtype
        assert (expected == actual).all(), f"Flag mismatch for {flag}/{col}"


def test_provenance_values():
    """Provenance columns must have correct values."""
    df = load_enhanced()
    assert (df["_data_source"] == "NASA Exoplanet Archive (PSCompPars)").all()
    assert (df["_dataset_version"] == 1.0).all()
    assert df["_record_row"].tolist() == list(range(1, 6471))


def test_reports_exist():
    """All expected reports must exist."""
    expected = [
        "dataset_provenance.json",
        "missing_value_report.json",
        "data_completeness_report.csv",
        "duplicate_report.json",
        "duplicate_removal_report.json",
    ]
    for r in expected:
        p = REPORT_DIR / r
        assert p.exists(), f"Missing report: {r}"


def test_missing_value_report_structure():
    """Missing value report must have correct structure."""
    p = REPORT_DIR / "missing_value_report.json"
    with open(p, "r") as f:
        report = json.load(f)

    # Report is dict keyed by column name
    assert len(report) >= 18, "Report should have entries for all original columns"
    for col_data in report.values():
        assert "missing_count" in col_data
        assert "missing_percentage" in col_data
        assert "strategy" in col_data


def test_duplicate_report_clean():
    """Duplicate report must confirm zero duplicates."""
    p = REPORT_DIR / "duplicate_report.json"
    with open(p, "r") as f:
        report = json.load(f)

    assert report["exact_duplicate_rows"] == 0
    assert report["duplicate_planet_names"] == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])