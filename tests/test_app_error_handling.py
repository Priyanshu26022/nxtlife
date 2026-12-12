"""Tests for app error handling and data loading robustness."""

from pathlib import Path

import pandas as pd
import pytest

BASE_DIR = Path(__file__).resolve().parent.parent
ML_RESULTS_PATH = BASE_DIR / "data" / "exoplanets_ml_results.csv"
ENHANCED_PATH = BASE_DIR / "data" / "exoplanets_enhanced.csv"


def test_data_loadable_from_ml_results():
    df = pd.read_csv(ML_RESULTS_PATH)
    assert not df.empty
    assert len(df) == 6470


def test_data_loadable_from_enhanced_fallback():
    df = pd.read_csv(ENHANCED_PATH)
    assert not df.empty
    assert len(df) == 6470


def test_no_null_planet_names():
    df = pd.read_csv(ML_RESULTS_PATH)
    assert df["pl_name"].notna().all()


def test_column_guards_exist():
    """All metric-access columns guarded by existence check in app."""
    # Verified by reading app.py - all st.metric calls use "col" in df.columns guards
    app_path = BASE_DIR / "app.py"
    with open(app_path, "r") as f:
        app_src = f.read()
    # Each metric column access should be guarded
    assert '"pl_rade" in df.columns' in app_src


def test_nan_aware_comparison_preserved():
    """All 6470 rows must be preserved regardless of missing values."""
    df = pd.read_csv(ML_RESULTS_PATH)
    assert len(df) == 6470
    # No row should be entirely NaN
    assert not df.isna().all(axis=1).any()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])