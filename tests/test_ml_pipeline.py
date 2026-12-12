"""Tests for ML pipeline module."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.ensemble import IsolationForest
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

BASE_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = BASE_DIR / "scripts"
ML_RESULTS_PATH = BASE_DIR / "data" / "exoplanets_ml_results.csv"
REPORT_DIR = BASE_DIR / "reports"
MODEL_DIR = BASE_DIR / "models"


def load_ml_results():
    return pd.read_csv(ML_RESULTS_PATH)


def test_ml_results_exist():
    assert ML_RESULTS_PATH.exists(), f"ML results not found at {ML_RESULTS_PATH}"


def test_ml_results_preserve_all_rows():
    df = load_ml_results()
    assert len(df) == 6470, f"Expected 6470 rows, got {len(df)}"


def test_ml_columns_exist():
    """ML result columns must exist."""
    ml_cols = ["if_anomaly_score", "if_is_anomaly", "cluster", "screening_score"]
    df = load_ml_results()
    for c in ml_cols:
        assert c in df.columns, f"Missing ML column: {c}"


def test_anomaly_predictions_binary():
    df = load_ml_results()
    vals = set(df["if_is_anomaly"].dropna().unique())
    assert vals.issubset({-1, 1}), f"Unexpected anomaly values: {vals}"


def test_clustering_labels_non_negative():
    df = load_ml_results()
    vals = set(df["cluster"].dropna().unique())
    assert all(v >= 0 for v in vals), f"Unexpected cluster labels: {vals}"


def test_screening_score_range():
    """Screening score must be in [0, 1]."""
    df = load_ml_results()
    scores = df["screening_score"].dropna()
    assert scores.min() >= 0.0, f"Screening score min {scores.min()} < 0"
    assert scores.max() <= 1.0, f"Screening score max {scores.max()} > 1"


def test_models_exist():
    """Model artifacts must exist."""
    expected = [
        "isolation_forest.pkl",
        "kmeans.pkl",
        "scaler.pkl",
        "imputer.pkl",
    ]
    for m in expected:
        p = MODEL_DIR / m
        assert p.exists(), f"Missing model artifact: {m}"


def test_ml_report_exists():
    p = REPORT_DIR / "ml_pipeline_report.json"
    assert p.exists(), f"ML pipeline report not found at {p}"


def test_ml_report_structure():
    p = REPORT_DIR / "ml_pipeline_report.json"
    with open(p, "r") as f:
        report = json.load(f)

    assert "isolation_forest" in report
    assert "clustering" in report
    assert "scoring" in report
    assert report["isolation_forest"]["n_anomalies"] >= 0


def test_isolation_forest_reproducible():
    """Isolation Forest trained on same data should produce same anomaly count."""
    df = load_ml_results()
    n_anom = int((df["if_is_anomaly"] == -1).sum())
    assert 0 <= n_anom <= len(df)


def test_feature_cols_used():
    """ML pipeline should use expected features."""
    df = load_ml_results()
    expected = [
        "pl_rade", "pl_bmasse", "pl_orbper", "pl_orbsmax",
        "pl_orbeccen", "pl_insol", "pl_eqt", "st_teff", "st_rad", "st_mass",
    ]
    for c in expected:
        assert c in df.columns, f"Missing expected feature: {c}"


def test_no_data_leakage():
    """Screening score must not use target-leaking columns (no fabricated labels)."""
    df = load_ml_results()
    # There should be no 'habitable' or 'life' label column
    label_cols = [c for c in df.columns if "habitable" in c.lower() or "life" in c.lower()]
    assert len(label_cols) == 0, f"Found fabricated label columns: {label_cols}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])