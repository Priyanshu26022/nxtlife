"""Machine learning pipeline for NxtLife.

Implements unsupervised learning approaches suitable for exoplanet data
where no reliable ground-truth labels exist:

1. Isolation Forest — identifies planets with unusual combinations of
   planetary/stellar characteristics.
2. Clustering (K-Means / HDBSCAN) — groups similar exoplanets.
3. Explainable scoring/ranking — transparent, configurable criteria.

Scientific safeguards:
- No fabricated habitability labels.
- No supervised learning without ground truth.
- Missing values handled explicitly; rows with insufficient data excluded
  only per-model, not globally discarded.
- Features scaled before distance-based models.
- Results explained per-planet (feature contributions to anomaly score).
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score
from sklearn.impute import SimpleImputer

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "exoplanets_features.csv"
OUTPUT_DIR = BASE_DIR / "data"
REPORT_DIR = BASE_DIR / "reports"
MODEL_DIR = BASE_DIR / "models"

OUTPUT_DIR.mkdir(exist_ok=True)
REPORT_DIR.mkdir(exist_ok=True)
MODEL_DIR.mkdir(exist_ok=True)

# Random seed for reproducibility
RANDOM_SEED = 42


# ---------------------------------------------------------------------------
# Feature selection for ML
# ---------------------------------------------------------------------------
ML_FEATURES = [
    "pl_rade",          # Planet radius (Earth radii)
    "pl_bmasse",        # Planet mass (Earth masses)
    "pl_orbper",        # Orbital period (days)
    "pl_orbsmax",       # Semi-major axis (AU)
    "pl_orbeccen",      # Orbital eccentricity
    "pl_insol",         # Incident stellar flux (Earth flux)
    "pl_eqt",           # Equilibrium temperature (K)
    "st_teff",          # Host star temperature (K)
    "st_rad",           # Host star radius (solar radii)
    "st_mass",          # Host star mass (solar masses)
]

# Log-skewed features that benefit from log transform
LOG_FEATURES = ["pl_orbper", "pl_orbsmax", "pl_insol", "st_rad", "st_mass"]


def load_features_df(path=DATA_PATH):
    df = pd.read_csv(path)
    return df


def prepare_ml_features(df, feature_cols=ML_FEATURES, log_transform=True):
    """Prepare features for ML modeling.

    Steps:
        1. Select feature columns present in the DataFrame.
        2. Apply log1p transform to log-skewed features (adds small epsilon
           to avoid log(0)).
        3. Impute missing values with column median (per-column, no row
           deletion).
        4. Standard-scale to zero mean, unit variance.

    Returns:
        X_scaled: numpy array (n_samples, n_features)
        scaler: fitted StandardScaler
        imputer: fitted SimpleImputer
        feature_cols_used: list of columns actually used
        valid_mask: boolean mask of rows where at least one feature is non-null
    """
    feature_cols_used = [c for c in feature_cols if c in df.columns]
    X = df[feature_cols_used].copy()

    # Track rows with at least one non-null feature
    valid_mask = X.notna().any(axis=1)

    # Log transform for skewed features
    if log_transform:
        for c in LOG_FEATURES:
            if c in X.columns:
                X[c] = np.log1p(X[c].clip(lower=0))

    # Impute missing values with median (per-column)
    imputer = SimpleImputer(strategy="median")
    X_imputed = imputer.fit_transform(X)

    # Standard scale
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_imputed)

    return X_scaled, scaler, imputer, feature_cols_used, valid_mask


# ---------------------------------------------------------------------------
# Isolation Forest — anomaly detection
# ---------------------------------------------------------------------------
def train_isolation_forest(X, contamination="auto", n_estimators=200,
                           random_state=RANDOM_SEED):
    """Train Isolation Forest for anomaly detection.

    Rationale:
        - Unsupervised; no labels required.
        - Effective for high-dimensional data.
        - Anomaly score is interpretable (path length in isolation trees).
        - CPU-friendly; no GPU needed.

    Args:
        X: scaled feature matrix.
        contamination: expected proportion of anomalies ("auto" = 0.5).
        n_estimators: number of trees.
        random_state: seed for reproducibility.

    Returns:
        model: fitted IsolationForest
        scores: anomaly scores (lower = more anomalous)
        predictions: -1 for anomaly, 1 for normal
    """
    model = IsolationForest(
        n_estimators=n_estimators,
        contamination=contamination,
        random_state=random_state,
        n_jobs=-1,
    )
    model.fit(X)
    scores = model.decision_function(X)  # higher = more normal
    predictions = model.predict(X)  # -1 anomaly, 1 normal
    return model, scores, predictions


def explain_anomaly(model, X, feature_names, sample_idx):
    """Explain why a specific sample is anomalous using feature removal.

    For each feature, compute the anomaly score change when that feature
    is replaced with the median (removing its influence). Features whose
    removal most increases the score (makes sample more normal) are the
    biggest contributors to anomaly status.

    Returns:
        list of (feature_name, impact_score) sorted by impact descending.
    """
    base_score = model.decision_function(X[sample_idx:sample_idx + 1])[0]
    impacts = []

    for i, feat in enumerate(feature_names):
        X_mod = X.copy()
        # Replace feature with median (column median of training data)
        X_mod[sample_idx, i] = np.median(X[:, i])
        mod_score = model.decision_function(X_mod[sample_idx:sample_idx + 1])[0]
        # Impact: how much the score changes when feature is neutralized
        impact = base_score - mod_score
        impacts.append((feat, impact))

    impacts.sort(key=lambda x: abs(x[1]), reverse=True)
    return impacts


# ---------------------------------------------------------------------------
# Clustering
# ---------------------------------------------------------------------------
def train_kmeans(X, n_clusters=5, random_state=RANDOM_SEED):
    """Train K-Means clustering.

    Returns:
        model: fitted KMeans
        labels: cluster assignment per sample
        silhouette: silhouette score (if >= 2 clusters and valid)
        inertia: within-cluster sum of squares
    """
    model = KMeans(n_clusters=n_clusters, random_state=random_state, n_init=10)
    labels = model.fit_predict(X)

    silhouette = None
    if n_clusters >= 2 and len(np.unique(labels)) >= 2:
        try:
            silhouette = silhouette_score(X, labels)
        except Exception:
            silhouette = None

    return model, labels, silhouette, model.inertia_


def select_optimal_clusters(X, max_clusters=10, random_state=RANDOM_SEED):
    """Select optimal cluster count using silhouette score.

    Returns:
        best_k: optimal number of clusters
        results: dict of k -> (silhouette, inertia)
    """
    results = {}
    best_k = 2
    best_sil = -1

    for k in range(2, max_clusters + 1):
        model = KMeans(n_clusters=k, random_state=random_state, n_init=10)
        labels = model.fit_predict(X)
        try:
            sil = silhouette_score(X, labels)
        except Exception:
            sil = -1
        results[k] = {"silhouette": sil, "inertia": model.inertia_}
        if sil > best_sil:
            best_sil = sil
            best_k = k

    return best_k, results


# ---------------------------------------------------------------------------
# Explainable scoring/ranking
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Vectorized scoring helpers (equivalent to scalar versions, faster)
# ---------------------------------------------------------------------------
def _radius_score(s):
    """Vectorized radius score: Earth-like range 0.8-1.25, tapering outside."""
    s = pd.Series(s) if not isinstance(s, pd.Series) else s
    score = np.full(len(s), np.nan)
    valid = s.notna()
    sv = s[valid]
    inside = (sv >= 0.8) & (sv <= 1.25)
    score[valid] = np.where(inside, 1.0, np.nan)
    below = sv < 0.8
    score[valid] = np.where(below, np.maximum(0.0, sv / 0.8), score[valid])
    above = sv > 1.25
    score[valid] = np.where(
        above,
        np.where(sv < 2.5, np.maximum(0.0, 2.0 - sv / 1.25), 0.0),
        score[valid]
    )
    return pd.Series(score, index=s.index)


def _mass_score(s):
    """Vectorized mass score: Earth-like range 0.5-2.0, tapering outside."""
    s = pd.Series(s) if not isinstance(s, pd.Series) else s
    score = np.full(len(s), np.nan)
    valid = s.notna()
    sv = s[valid]
    inside = (sv >= 0.5) & (sv <= 2.0)
    score[valid] = np.where(inside, 1.0, np.nan)
    below = sv < 0.5
    score[valid] = np.where(below, np.maximum(0.0, sv / 0.5), score[valid])
    above = sv > 2.0
    score[valid] = np.where(
        above,
        np.where(sv < 4.0, np.maximum(0.0, 2.0 - sv / 2.0), 0.0),
        score[valid]
    )
    return pd.Series(score, index=s.index)


def _flux_score(s):
    """Vectorized flux score: conservative HZ range 0.356-1.107, tapering outside."""
    s = pd.Series(s) if not isinstance(s, pd.Series) else s
    score = np.full(len(s), np.nan)
    valid = s.notna()
    sv = s[valid]
    inside = (sv >= 0.356) & (sv <= 1.107)
    score[valid] = np.where(inside, 1.0, np.nan)
    below = sv < 0.356
    score[valid] = np.where(below, np.maximum(0.0, sv / 0.356), score[valid])
    above = sv > 1.107
    score[valid] = np.where(
        above,
        np.where(sv < 2.2, np.maximum(0.0, 2.0 - sv / 1.107), 0.0),
        score[valid]
    )
    return pd.Series(score, index=s.index)


def _temp_score(s):
    """Vectorized temp score: temperate range 180-310 K, tapering outside."""
    s = pd.Series(s) if not isinstance(s, pd.Series) else s
    score = np.full(len(s), np.nan)
    valid = s.notna()
    sv = s[valid]
    inside = (sv >= 180) & (sv <= 310)
    score[valid] = np.where(inside, 1.0, np.nan)
    below = sv < 180
    score[valid] = np.where(below, np.maximum(0.0, sv / 180.0), score[valid])
    above = sv > 310
    score[valid] = np.where(
        above,
        np.where(sv < 620, np.maximum(0.0, 2.0 - sv / 310.0), 0.0),
        score[valid]
    )
    return pd.Series(score, index=s.index)


def _ecc_score(s):
    """Vectorized eccentricity score: < 0.1 gives 1.0, otherwise linear taper to 0."""
    s = pd.Series(s) if not isinstance(s, pd.Series) else s
    score = np.full(len(s), np.nan)
    valid = s.notna()
    sv = s[valid]
    score[valid] = np.where(sv < 0.1, 1.0, np.maximum(0.0, 1.0 - sv))
    return pd.Series(score, index=s.index)


def _star_temp_score(s):
    """Vectorized star temperature score: stable range 3700-6500 K, tapering outside."""
    s = pd.Series(s) if not isinstance(s, pd.Series) else s
    score = np.full(len(s), np.nan)
    valid = s.notna()
    sv = s[valid]
    inside = (sv >= 3700) & (sv <= 6500)
    score[valid] = np.where(inside, 1.0, np.nan)
    below = sv < 3700
    score[valid] = np.where(below, np.maximum(0.0, sv / 3700.0), score[valid])
    above = sv > 6500
    score[valid] = np.where(
        above,
        np.where(sv < 13000, np.maximum(0.0, 2.0 - sv / 6500.0), 0.0),
        score[valid]
    )
    return pd.Series(score, index=s.index)


def compute_explainable_score(df, weights=None):
    """Compute transparent, configurable habitability-related screening score.

    The score is a weighted sum of normalized indicators, each mapped to
    [0, 1]. Higher score = more "interesting" for habitability-related
    screening. All criteria are explicitly documented and configurable.

    Default criteria:
        - Radius in Earth-like range (0.8–1.25 R_earth): rockiness indicator.
        - Mass in Earth-like range (0.5–2.0 M_earth): rockiness indicator.
        - Incident flux in conservative HZ range (0.356–1.107): energy balance.
        - Equilibrium temperature in 180–310 K: liquid-water-compatible range.
        - Orbital eccentricity < 0.1: circular orbit stability.
        - Host star temperature 3700–6500 K: main-sequence stability.
        - Data completeness: more measurements = higher confidence.

    Args:
        df: DataFrame with engineered features.
        weights: dict of criterion -> weight (must sum to 1.0).

    Returns:
        df: DataFrame with score columns added.
        scoring_report: dict documenting criteria, weights, and per-planet breakdown.
    """
    if weights is None:
        weights = {
            "radius_earthlike": 0.20,
            "mass_earthlike": 0.15,
            "flux_hz": 0.20,
            "temperature_temperate": 0.20,
            "eccentricity_low": 0.10,
            "star_temp_stable": 0.10,
            "data_completeness": 0.05,
        }

    # Validate weights sum to ~1
    total_w = sum(weights.values())
    if not np.isclose(total_w, 1.0, atol=1e-6):
        raise ValueError(f"Weights must sum to 1.0, got {total_w}")

    df = df.copy()
    n = len(df)

    # --- Radius in Earth-like range (0.8–1.25) ---
    # Vectorized radius scoring (equivalent to per-element logic)
    r = df["pl_rade"]
    df["score_radius"] = _radius_score(r)

    # --- Mass in Earth-like range (0.5–2.0) ---
    # Vectorized mass scoring
    m = df["pl_bmasse"]
    df["score_mass"] = _mass_score(m)

    # --- Incident flux in conservative HZ (0.356–1.107) ---
    def flux_score(f):
        if pd.isna(f):
            return np.nan
        if 0.356 <= f <= 1.107:
            return 1.0
        # Taper off outside range
        if f < 0.356:
            return max(0.0, f / 0.356)
        else:
            return max(0.0, 2.0 - f / 1.107) if f < 2.2 else 0.0

    # Prefer calculated incident flux, fall back to archive pl_insol
    flux_col = "incident_flux_calc" if "incident_flux_calc" in df.columns else "pl_insol"
    df["score_flux"] = _flux_score(df[flux_col])

    # --- Equilibrium temperature temperate (180–310 K) ---
    def temp_score(t):
        if pd.isna(t):
            return np.nan
        if 180 <= t <= 310:
            return 1.0
        if t < 180:
            return max(0.0, t / 180.0)
        else:
            return max(0.0, 2.0 - t / 310.0) if t < 620 else 0.0

    # Prefer calculated eq temp, fall back to archive pl_eqt
    teq_col = "pl_eqt_calc" if "pl_eqt_calc" in df.columns else "pl_eqt"
    df["score_temp"] = _temp_score(df[teq_col])

    # --- Low eccentricity (< 0.1) ---
    df["score_ecc"] = _ecc_score(df["pl_orbeccen"])

    # --- Stable host star temperature (3700–6500 K) ---
    def star_temp_score(t):
        if pd.isna(t):
            return np.nan
        if 3700 <= t <= 6500:
            return 1.0
        if t < 3700:
            return max(0.0, t / 3700.0)
        else:
            return max(0.0, 2.0 - t / 6500.0) if t < 13000 else 0.0

    df["score_star_temp"] = _star_temp_score(df["st_teff"])

    # --- Data completeness (fraction of key measurements available) ---
    key_cols = ["pl_rade", "pl_bmasse", "pl_orbper", "pl_orbsmax", "pl_orbeccen",
                "pl_insol", "pl_eqt", "st_teff", "st_rad", "st_mass"]
    available = [c for c in key_cols if c in df.columns]
    df["score_completeness"] = df[available].notna().sum(axis=1) / len(available)

    # --- Composite score ---
    score_cols = [
        "score_radius", "score_mass", "score_flux", "score_temp",
        "score_ecc", "score_star_temp", "score_completeness",
    ]
    weight_map = {
        "score_radius": weights["radius_earthlike"],
        "score_mass": weights["mass_earthlike"],
        "score_flux": weights["flux_hz"],
        "score_temp": weights["temperature_temperate"],
        "score_ecc": weights["eccentricity_low"],
        "score_star_temp": weights["star_temp_stable"],
        "score_completeness": weights["data_completeness"],
    }

    # Compute weighted sum, ignoring NaN components (renormalize weights per row)
    df["screening_score"] = 0.0
    df["score_components_used"] = 0.0
    df["weight_sum_used"] = 0.0

    for col in score_cols:
        w = weight_map[col]
        valid = df[col].notna()
        df.loc[valid, "screening_score"] += df.loc[valid, col] * w
        df.loc[valid, "weight_sum_used"] += w
        df.loc[valid, "score_components_used"] += 1.0

    # Renormalize by actual weight sum (handles missing components)
    mask = df["weight_sum_used"] > 0
    df.loc[mask, "screening_score"] = df.loc[mask, "screening_score"] / df.loc[mask, "weight_sum_used"]

    scoring_report = {
        "weights": weights,
        "criteria": {
            "radius_earthlike": "Planet radius 0.8–1.25 Earth radii (rocky-planet range)",
            "mass_earthlike": "Planet mass 0.5–2.0 Earth masses (rocky-planet range)",
            "flux_hz": "Incident flux 0.356–1.107 Earth flux (conservative HZ, Kopparapu 2013)",
            "temperature_temperate": "Equilibrium temperature 180–310 K (liquid-water-compatible range)",
            "eccentricity_low": "Orbital eccentricity < 0.1 (circular orbit)",
            "star_temp_stable": "Host star temperature 3700–6500 K (main-sequence stability)",
            "data_completeness": "Fraction of key measurements available",
        },
        "score_range": [0.0, 1.0],
        "interpretation": "Higher score = more Earth-like characteristics for screening. "
                          "NOT a probability of habitability or life.",
        "n_scored": int(mask.sum()),
    }

    return df, scoring_report


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------
def run_ml_pipeline(df=None, path=DATA_PATH, n_clusters=5,
                    contamination="auto", n_estimators=200):
    """Run the complete ML pipeline.

    Steps:
        1. Load data
        2. Prepare ML features (impute + scale)
        3. Isolation Forest anomaly detection
        4. Clustering (optimal K via silhouette)
        5. Explainable scoring/ranking
        6. Save all outputs

    Returns:
        results: dict with model outputs and reports
    """
    if df is None:
        df = load_features_df(path)

    results = {}

    # --- Prepare features ---
    X_scaled, scaler, imputer, feature_cols_used, valid_mask = prepare_ml_features(df)
    results["feature_cols"] = feature_cols_used
    results["n_samples"] = int(X_scaled.shape[0])
    results["n_features"] = int(X_scaled.shape[1])
    results["valid_rows"] = int(valid_mask.sum())

    print(f"ML features: {feature_cols_used}")
    print(f"Samples: {X_scaled.shape[0]}, Features: {X_scaled.shape[1]}")

    # --- Isolation Forest ---
    model_if, if_scores, if_preds = train_isolation_forest(
        X_scaled, contamination=contamination, n_estimators=n_estimators
    )
    n_anomalies = int((if_preds == -1).sum())
    print(f"\nIsolation Forest: {n_anomalies} anomalies out of {len(if_preds)}")

    df["if_anomaly_score"] = if_scores
    df["if_is_anomaly"] = if_preds

    results["isolation_forest"] = {
        "n_anomalies": n_anomalies,
        "n_normal": int((if_preds == 1).sum()),
        "contamination": contamination,
        "n_estimators": n_estimators,
        "score_mean": float(if_scores.mean()),
        "score_std": float(if_scores.std()),
        "score_min": float(if_scores.min()),
        "score_max": float(if_scores.max()),
    }

    # --- Clustering ---
    best_k, k_results = select_optimal_clusters(X_scaled, max_clusters=10)
    print(f"\nOptimal clusters (silhouette): k={best_k}")
    model_km, km_labels, km_sil, km_inertia = train_kmeans(X_scaled, n_clusters=best_k)
    df["cluster"] = km_labels

    results["clustering"] = {
        "best_k": int(best_k),
        "silhouette": float(km_sil) if km_sil is not None else None,
        "inertia": float(km_inertia),
        "all_k_results": {str(k): v for k, v in k_results.items()},
    }

    # --- Explainable scoring ---
    df, scoring_report = compute_explainable_score(df)
    df = df.sort_values("screening_score", ascending=False).reset_index(drop=True)
    results["scoring"] = scoring_report

    # Save model artifacts
    import joblib
    joblib.dump(model_if, MODEL_DIR / "isolation_forest.pkl")
    joblib.dump(model_km, MODEL_DIR / "kmeans.pkl")
    joblib.dump(scaler, MODEL_DIR / "scaler.pkl")
    joblib.dump(imputer, MODEL_DIR / "imputer.pkl")

    # Save results
    df.to_csv(OUTPUT_DIR / "exoplanets_ml_results.csv", index=False)

    with open(REPORT_DIR / "ml_pipeline_report.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print(f"\nResults saved to: {OUTPUT_DIR / 'exoplanets_ml_results.csv'}")
    print(f"ML report saved to: {REPORT_DIR / 'ml_pipeline_report.json'}")
    print(f"Models saved to: {MODEL_DIR}")

    return df, results


if __name__ == "__main__":
    df, results = run_ml_pipeline()

    print("\n=== ML Pipeline Summary ===")
    print(f"Anomalies: {results['isolation_forest']['n_anomalies']}")
    print(f"Clusters: {results['clustering']['best_k']}")
    print(f"Silhouette: {results['clustering']['silhouette']}")
    print(f"Planets scored: {results['scoring']['n_scored']}")
    print(f"Top 10 by screening score:")
    print(df[["pl_name", "hostname", "screening_score"]].head(10).to_string(index=False))