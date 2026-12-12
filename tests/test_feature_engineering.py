"""Tests for feature engineering module."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "exoplanets_features.csv"
REPORT_DIR = BASE_DIR / "reports"


def load_features():
    return pd.read_csv(DATA_PATH)


def test_features_dataset_exists():
    assert DATA_PATH.exists(), f"Features dataset not found at {DATA_PATH}"


def test_features_preserves_all_rows():
    df = load_features()
    assert len(df) == 6470, f"Expected 6470 rows, got {len(df)}"


def test_derived_features_exist():
    derived_cols = [
        "st_luminosity", "incident_flux_calc", "pl_eqt_calc",
        "planet_density", "surface_gravity", "a_kepler", "hz_status",
    ]
    df = load_features()
    for c in derived_cols:
        assert c in df.columns, f"Missing derived feature: {c}"


def test_derived_features_only_where_inputs_available():
    """Derived features must be NaN where required inputs are missing."""
    df = load_features()

    # st_luminosity requires st_rad and st_teff
    mask_inputs = df["st_rad"].notna() & df["st_teff"].notna()
    assert (df.loc[~mask_inputs, "st_luminosity"].isna()).all()

    # planet_density requires pl_rade and pl_bmasse
    mask_inputs = df["pl_rade"].notna() & df["pl_bmasse"].notna()
    assert (df.loc[~mask_inputs, "planet_density"].isna()).all()

    # surface_gravity requires pl_rade and pl_bmasse
    assert (df.loc[~mask_inputs, "surface_gravity"].isna()).all()


def test_incident_flux_validation():
    """Calculated incident flux should match archive pl_insol closely (median ~1.0)."""
    df = load_features()
    mask = df["pl_insol"].notna() & df["incident_flux_calc"].notna()
    assert mask.sum() > 1000, "Need enough overlapping records for validation"
    ratio = df.loc[mask, "incident_flux_calc"] / df.loc[mask, "pl_insol"]
    median_ratio = ratio.median()
    assert 0.8 < median_ratio < 1.2, f"Flux ratio median {median_ratio} far from 1.0"


def test_hz_status_values():
    """hz_status must be one of: inside, too_hot, too_cold, or NaN."""
    df = load_features()
    valid = {"inside", "too_hot", "too_cold"}
    observed = set(df["hz_status"].dropna().unique())
    assert observed.issubset(valid), f"Unexpected hz_status values: {observed - valid}"


def test_feature_engineering_report_exists():
    p = REPORT_DIR / "feature_engineering_report.json"
    assert p.exists(), f"Feature engineering report not found at {p}"


def test_feature_report_structure():
    p = REPORT_DIR / "feature_engineering_report.json"
    with open(p, "r") as f:
        report = json.load(f)

    assert "summary" in report
    assert "total_records" in report["summary"]
    assert report["summary"]["total_records"] == 6470
    assert "derived_features" in report["summary"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])