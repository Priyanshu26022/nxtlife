"""NxtLife Exoplanet Habitability Explorer — Streamlit application.

Features:
  - Interactive exploration with search and advanced filtering
  - ML-powered analysis (Isolation Forest anomalies, clustering)
  - Habitability screening with explainable scoring
  - Planet comparison tool
  - Planet profiles with per-planet detail
  - Downloadable results (CSV)
  - Clear explanations of screening scores and ML outputs

The app loads data/exoplanets_ml_results.csv (output of the ML pipeline).
If unavailable, it falls back to data/exoplanets_enhanced.csv.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent
ML_RESULTS_PATH = PROJECT_ROOT / "data" / "exoplanets_ml_results.csv"
ENHANCED_PATH = PROJECT_ROOT / "data" / "exoplanets_enhanced.csv"
REPORT_DIR = PROJECT_ROOT / "reports"

st.set_page_config(
    page_title="NxtLife Exoplanet Habitability Explorer",
    page_icon="🪐",
    layout="wide",
)

# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------
@st.cache_data
def load_data():
    """Load ML-enriched dataset, falling back to enhanced dataset."""
    for path in (ML_RESULTS_PATH, ENHANCED_PATH):
        try:
            df = pd.read_csv(path)
            st.session_state["_data_loaded_from"] = str(path)
            return df
        except FileNotFoundError:
            continue
    return pd.DataFrame()


@st.cache_data
def load_json_report(name):
    p = REPORT_DIR / name
    if p.exists():
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


# ---------------------------------------------------------------------------
# UI helpers
# ---------------------------------------------------------------------------
def metric_card(label, value, delta=None, help_text=None):
    st.metric(label=label, value=value, delta=delta, help=help_text)


def fmt(value, decimals=2):
    if pd.isna(value):
        return "—"
    try:
        return f"{float(value):.{decimals}f}"
    except (TypeError, ValueError):
        return str(value)


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
def page_overview(df):
    st.title("🪐 NxtLife Exoplanet Habitability Explorer")
    st.write(
        "Explore confirmed exoplanets using their recorded planetary and "
        "stellar properties. Data comes from the NASA Exoplanet Archive "
        "(PSCompPars table). This tool supports exploration and screening "
        "— it does **not** make a definitive determination of habitability."
    )
    st.divider()

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Planets in Dataset", len(df))
    with col2:
        n_radius = int(df["pl_rade"].notna().sum()) if "pl_rade" in df.columns else 0
        st.metric("Radius Available", n_radius)
    with col3:
        n_mass = int(df["pl_bmasse"].notna().sum()) if "pl_bmasse" in df.columns else 0
        st.metric("Mass Available", n_mass)
    with col4:
        n_hz = 0
        if "hz_status" in df.columns:
            n_hz = int((df["hz_status"] == "inside").sum())
        st.metric("In Conservative HZ", n_hz)

    st.divider()

    st.subheader("Dataset Preview")
    show_cols = [
        "pl_name", "hostname", "disc_year", "discoverymethod",
        "pl_rade", "pl_bmasse", "pl_eqt", "st_teff", "st_rad", "st_mass",
    ]
    show_cols = [c for c in show_cols if c in df.columns]
    st.dataframe(df[show_cols].head(10), width="stretch", hide_index=True)

    st.subheader("Numerical Summary")
    num_cols = df.select_dtypes(include=[np.number]).columns
    st.dataframe(df[num_cols].describe(), width="stretch")


def page_explore(df):
    st.title("🔍 Interactive Exploration")
    st.write("Search and filter the exoplanet dataset.")

    # Search box
    search = st.text_input(
        "Search by planet name or host star",
        placeholder="e.g. TOI-700 d, Proxima Cen b",
    )

    # Filters in expanders
    with st.expander("📊 Filters", expanded=True):
        col_f1, col_f2, col_f3 = st.columns(3)

        filtered = df.copy()

        # Radius filter
        if "pl_rade" in df.columns and df["pl_rade"].notna().any():
            r_min, r_max = float(df["pl_rade"].min()), float(df["pl_rade"].max())
            r_range = col_f1.slider(
                "Planet radius (Earth radii)",
                r_min, r_max, (r_min, r_max),
                help="Filter by pl_rade",
            )
            filtered = filtered[
                filtered["pl_rade"].isna()
                | (filtered["pl_rade"].between(r_range[0], r_range[1]))
            ]

        # Mass filter
        if "pl_bmasse" in df.columns and df["pl_bmasse"].notna().any():
            m_min, m_max = float(df["pl_bmasse"].min()), float(df["pl_bmasse"].max())
            m_range = col_f2.slider(
                "Planet mass (Earth masses)",
                m_min, m_max, (m_min, m_max),
                help="Filter by pl_bmasse",
            )
            filtered = filtered[
                filtered["pl_bmasse"].isna()
                | (filtered["pl_bmasse"].between(m_range[0], m_range[1]))
            ]

        # Equilibrium temperature filter
        if "pl_eqt" in df.columns and df["pl_eqt"].notna().any():
            t_min, t_max = float(df["pl_eqt"].min()), float(df["pl_eqt"].max())
            t_range = col_f3.slider(
                "Equilibrium temperature (K)",
                t_min, t_max, (t_min, t_max),
                help="Filter by pl_eqt",
            )
            filtered = filtered[
                filtered["pl_eqt"].isna()
                | (filtered["pl_eqt"].between(t_range[0], t_range[1]))
            ]

    col_f4, col_f5, col_f6 = st.columns(3)

    # HZ status filter
    with col_f4:
        if "hz_status" in df.columns:
            hz_options = ["All"] + sorted(df["hz_status"].dropna().unique().tolist())
            hz_sel = st.selectbox("Habitable zone status", hz_options)
            if hz_sel != "All":
                filtered = filtered[filtered["hz_status"] == hz_sel]

    # Discovery method filter
    with col_f5:
        if "discoverymethod" in df.columns:
            dm_options = ["All"] + sorted(df["discoverymethod"].dropna().unique().tolist())
            dm_sel = st.selectbox("Discovery method", dm_options)
            if dm_sel != "All":
                filtered = filtered[filtered["discoverymethod"] == dm_sel]

    # Anomaly filter
    with col_f6:
        if "if_is_anomaly" in df.columns:
            anomaly_sel = st.selectbox(
                "ML anomaly status", ["All", "Anomaly only", "Normal only"]
            )
            if anomaly_sel == "Anomaly only":
                filtered = filtered[filtered["if_is_anomaly"] == -1]
            elif anomaly_sel == "Normal only":
                filtered = filtered[filtered["if_is_anomaly"] == 1]

    # Apply search
    if search:
        mask = filtered["pl_name"].astype(str).str.contains(search, case=False, na=False)
        mask |= filtered["hostname"].astype(str).str.contains(search, case=False, na=False)
        filtered = filtered[mask]

    st.divider()
    st.subheader(f"Results ({len(filtered)} planets)")

    display_cols = [
        "pl_name", "hostname", "disc_year", "discoverymethod",
        "pl_rade", "pl_bmasse", "pl_orbsmax", "pl_eqt", "st_teff",
        "hz_status", "screening_score", "cluster",
    ]
    display_cols = [c for c in display_cols if c in filtered.columns]

    st.dataframe(filtered[display_cols], width="stretch", hide_index=True)

    # Download
    csv = filtered.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Download filtered results (CSV)",
        data=csv,
        file_name="nxtlife_filtered_results.csv",
        mime="text/csv",
    )


def page_comparison(df):
    st.title("⚖️ Planet Comparison")
    st.write("Compare two or more exoplanets side by side.")

    all_names = sorted(df["pl_name"].dropna().unique().tolist())
    selected = st.multiselect(
        "Select planets to compare (2–6 recommended)",
        all_names,
        default=all_names[:2] if len(all_names) >= 2 else all_names,
    )

    if not selected:
        st.info("Select at least one planet to compare.")
        return

    compare_df = df[df["pl_name"].isin(selected)].copy()

    st.subheader("Comparison Table")
    compare_cols = [
        "pl_name", "hostname", "disc_year", "discoverymethod",
        "pl_rade", "pl_bmasse", "pl_orbper", "pl_orbsmax",
        "pl_orbeccen", "pl_insol", "pl_eqt",
        "st_teff", "st_rad", "st_mass", "st_spectype",
        "planet_density", "surface_gravity", "incident_flux_calc",
        "hz_status", "screening_score", "cluster",
    ]
    compare_cols = [c for c in compare_cols if c in compare_df.columns]
    st.dataframe(compare_df[compare_cols], width="stretch", hide_index=True)

    st.subheader("Screening Score Breakdown")
    score_cols = [
        "pl_name", "score_radius", "score_mass", "score_flux",
        "score_temp", "score_ecc", "score_star_temp", "score_completeness",
        "screening_score",
    ]
    score_cols = [c for c in score_cols if c in compare_df.columns]
    st.dataframe(compare_df[score_cols], width="stretch", hide_index=True)

    st.caption(
        "Screening score is a weighted composite of Earth-like characteristics. "
        "Higher score = more Earth-like characteristics for screening purposes. "
        "NOT a probability of habitability or life."
    )

    csv = compare_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Download comparison (CSV)",
        data=csv,
        file_name="nxtlife_planet_comparison.csv",
        mime="text/csv",
    )


def page_screening(df):
    st.title("🎯 Habitability Screening")
    st.write(
        "Rank planets by an explainable, configurable screening score. "
        "Each criterion is transparent and the contribution of each factor "
        "is shown per planet."
    )

    # Weight configuration
    with st.expander("⚙️ Screening criteria weights", expanded=False):
        st.write("Adjust weights (must sum to 1.0):")
        c1, c2, c3 = st.columns(3)
        w_radius = c1.number_input("Radius Earth-like", 0.0, 1.0, 0.20, 0.05)
        w_mass = c2.number_input("Mass Earth-like", 0.0, 1.0, 0.15, 0.05)
        w_flux = c3.number_input("Flux in HZ", 0.0, 1.0, 0.20, 0.05)
        c4, c5, c6, c7 = st.columns(4)
        w_temp = c4.number_input("Temperature temperate", 0.0, 1.0, 0.20, 0.05)
        w_ecc = c5.number_input("Low eccentricity", 0.0, 1.0, 0.10, 0.05)
        w_star = c6.number_input("Star temp stable", 0.0, 1.0, 0.10, 0.05)
        w_comp = c7.number_input("Data completeness", 0.0, 1.0, 0.05, 0.05)

    weights = {
        "radius_earthlike": w_radius,
        "mass_earthlike": w_mass,
        "flux_hz": w_flux,
        "temperature_temperate": w_temp,
        "eccentricity_low": w_ecc,
        "star_temp_stable": w_star,
        "data_completeness": w_comp,
    }

    total = sum(weights.values())
    if not np.isclose(total, 1.0, atol=1e-6):
        st.error(f"Weights sum to {total:.3f}, must equal 1.0")
        return

    # Recompute scores with current weights
    from scripts.ml_pipeline import compute_explainable_score

    df_scored, scoring_report = compute_explainable_score(df, weights=weights)
    df_scored = df_scored.sort_values("screening_score", ascending=False).reset_index(drop=True)

    top_n = st.slider("Show top N planets", 5, 100, 20)

    st.subheader(f"Top {top_n} by Screening Score")
    top = df_scored.head(top_n)

    display_cols = [
        "pl_name", "hostname", "screening_score",
        "score_radius", "score_mass", "score_flux", "score_temp",
        "score_ecc", "score_star_temp", "score_completeness",
        "hz_status", "if_is_anomaly", "cluster",
    ]
    display_cols = [c for c in display_cols if c in top.columns]

    st.dataframe(top[display_cols], width="stretch", hide_index=True)

    # Per-planet breakdown chart for the top planet
    if len(top) > 0:
        st.subheader("Score Breakdown — Top Planet")
        top_planet = top.iloc[0]
        st.write(f"**{top_planet['pl_name']}** (host: {top_planet['hostname']})")
        st.write(f"Overall screening score: {top_planet['screening_score']:.3f}")

        breakdown = {
            "Radius Earth-like": top_planet["score_radius"],
            "Mass Earth-like": top_planet["score_mass"],
            "Flux in HZ": top_planet["score_flux"],
            "Temperature Temperate": top_planet["score_temp"],
            "Low Eccentricity": top_planet["score_ecc"],
            "Star Temp Stable": top_planet["score_star_temp"],
            "Data Completeness": top_planet["score_completeness"],
        }
        breakdown_df = pd.DataFrame(
            list(breakdown.items()), columns=["Criterion", "Score"]
        )
        st.bar_chart(breakdown_df.set_index("Criterion"))

    st.divider()
    st.subheader("Scoring Methodology")
    for key, desc in scoring_report["criteria"].items():
        w = scoring_report["weights"][key]
        st.write(f"• **{key.replace('_', ' ').title()}** (weight {w:.2f}): {desc}")

    st.info(
        "Interpretation: Higher score = more Earth-like characteristics for "
        "screening. This is NOT a probability of habitability or life. "
        "No ground-truth habitability labels exist, so this is an "
        "exploratory screening tool only."
    )


def page_profiles(df):
    st.title("📋 Planet Profiles")
    st.write("Detailed profile for an individual exoplanet.")

    all_names = sorted(df["pl_name"].dropna().unique().tolist())
    selected = st.selectbox("Select a planet", all_names)

    if not selected:
        return

    row = df[df["pl_name"] == selected].iloc[0]

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Basic Properties")
        props = {
            "Planet name": row.get("pl_name", "—"),
            "Host star": row.get("hostname", "—"),
            "Discovery method": row.get("discoverymethod", "—"),
            "Discovery year": fmt(row.get("disc_year"), 0),
            "Planet radius": fmt(row.get("pl_rade"), 3) + " R⊕",
            "Planet mass": fmt(row.get("pl_bmasse"), 3) + " M⊕",
            "Orbital period": fmt(row.get("pl_orbper"), 2) + " days",
            "Semi-major axis": fmt(row.get("pl_orbsmax"), 3) + " AU",
            "Orbital eccentricity": fmt(row.get("pl_orbeccen"), 3),
        }
        for k, v in props.items():
            st.write(f"**{k}:** {v}")

    with col2:
        st.subheader("Stellar Properties")
        stellar = {
            "Host temperature": fmt(row.get("st_teff"), 0) + " K",
            "Host radius": fmt(row.get("st_rad"), 3) + " R☉",
            "Host mass": fmt(row.get("st_mass"), 3) + " M☉",
            "Spectral type": row.get("st_spectype", "—"),
            "Incident flux": fmt(row.get("pl_insol"), 3) + " S⊕",
            "Equilibrium temp": fmt(row.get("pl_eqt"), 1) + " K",
        }
        for k, v in stellar.items():
            st.write(f"**{k}:** {v}")

    st.divider()

    col3, col4 = st.columns(2)

    with col3:
        st.subheader("Derived Features")
        derived = {
            "Planet density": fmt(row.get("planet_density"), 3) + " × ρ⊕",
            "Surface gravity": fmt(row.get("surface_gravity"), 3) + " × g⊕",
            "Stellar luminosity": fmt(row.get("st_luminosity"), 3) + " L☉",
            "Calc. incident flux": fmt(row.get("incident_flux_calc"), 3),
            "Calc. eq. temperature": fmt(row.get("pl_eqt_calc"), 1) + " K",
            "Kepler semi-major axis": fmt(row.get("a_kepler"), 3) + " AU",
        }
        for k, v in derived.items():
            st.write(f"**{k}:** {v}")

    with col4:
        st.subheader("ML Analysis")
        hz = row.get("hz_status", "—")
        hz_color = {"inside": "🟢", "too_hot": "🔴", "too_cold": "🔵"}.get(hz, "⚪")
        st.write(f"**Habitable zone status:** {hz_color} {hz}")
        st.write(f"**Isolation Forest anomaly:** {'Yes' if row.get('if_is_anomaly') == -1 else 'No'}")
        st.write(f"**Anomaly score:** {fmt(row.get('if_anomaly_score'), 3)}")
        st.write(f"**Cluster:** {row.get('cluster', '—')}")
        st.write(f"**Screening score:** {fmt(row.get('screening_score'), 3)}")

    # Missing value flags
    st.divider()
    st.subheader("Missing Values")
    flag_cols = [c for c in df.columns if c.endswith("_missing")]
    missing_flags = {c: bool(row.get(c, False)) for c in flag_cols if row.get(c, False)}
    if missing_flags:
        st.write("The following measurements are missing for this planet:")
        for flag in sorted(missing_flags):
            col_name = flag.replace("_missing", "")
            st.write(f"• {col_name}")
    else:
        st.write("All key measurements are available for this planet.")


def page_ml_analysis(df):
    st.title("🤖 ML Analysis")
    st.write("Unsupervised machine learning results: anomaly detection and clustering.")

    if "if_is_anomaly" not in df.columns:
        st.warning("ML results not available. Run scripts/ml_pipeline.py first.")
        return

    col1, col2, col3 = st.columns(3)
    n_anom = int((df["if_is_anomaly"] == -1).sum())
    n_norm = int((df["if_is_anomaly"] == 1).sum())
    n_clusters = df["cluster"].nunique() if "cluster" in df.columns else 0

    with col1:
        st.metric("Anomalies Detected", n_anom)
    with col2:
        st.metric("Normal Planets", n_norm)
    with col3:
        st.metric("Clusters", n_clusters)

    st.divider()

    # Anomaly table
    st.subheader("Most Anomalous Planets (Isolation Forest)")
    anomalies = df[df["if_is_anomaly"] == -1].sort_values("if_anomaly_score").head(20)
    anomaly_cols = [
        "pl_name", "hostname", "if_anomaly_score",
        "pl_rade", "pl_bmasse", "pl_eqt", "st_teff", "hz_status",
    ]
    anomaly_cols = [c for c in anomaly_cols if c in anomalies.columns]
    st.dataframe(anomalies[anomaly_cols], width="stretch", hide_index=True)

    st.caption(
        "Isolation Forest identifies planets with unusual combinations of "
        "characteristics. Lower anomaly score = more anomalous. This does "
        "NOT mean the planet is habitable or inhabited."
    )

    # Cluster summary
    if "cluster" in df.columns:
        st.divider()
        st.subheader("Cluster Summary")
        cluster_summary = df.groupby("cluster").agg(
            n_planets=("pl_name", "count"),
            avg_radius=("pl_rade", "mean"),
            avg_mass=("pl_bmasse", "mean"),
            avg_temp=("pl_eqt", "mean"),
        ).round(2)
        st.dataframe(cluster_summary, width="stretch")


def page_about(df):
    st.title("ℹ️ About NxtLife")
    st.write(
        "NxtLife is an Exoplanet Habitability Explorer that provides "
        "interactive exploration, ML-powered analysis, and explainable "
        "screening of confirmed exoplanets from the NASA Exoplanet Archive."
    )

    st.subheader("Data Source")
    st.write(
        "• **Source:** NASA Exoplanet Archive — PSCompPars table "
        "(Planetary Systems Composite Parameters)\n"
        "• **Records:** 6,470 confirmed exoplanets\n"
        "• **Original columns:** 18 planetary and stellar parameters\n"
        "• **Enhanced columns:** 33 total (18 original + provenance + missing-value flags + derived features)\n"
        "• **Access:** TAP API at https://exoplanetarchive.ipac.caltech.edu/TAP/sync"
    )

    st.subheader("Methodology")
    st.write(
        "• All records are preserved — missing values are flagged, never silently discarded.\n"
        "• Physical range validation: out-of-range values set to NaN, rows retained.\n"
        "• Duplicate detection: no exact duplicate rows or duplicate planet names found.\n"
        "• Dataset provenance: source, acquisition timestamp, version, and row numbering recorded.\n"
        "• Feature engineering: luminosity, incident flux, equilibrium temperature, density, gravity, HZ classification.\n"
        "• ML: Isolation Forest anomaly detection, K-Means clustering, explainable screening score.\n"
    )

    st.subheader("Important Limitations")
    st.write(
        "• No reliable ground-truth habitability labels exist — this is exploratory, not predictive.\n"
        "• Unsupervised learning does NOT predict life or habitability.\n"
        "• Screening scores use assumed thresholds (e.g., Earth-like radius 0.8–1.25 R⊕) that are configurable.\n"
        "• Equilibrium temperature assumes Earth-like Bond albedo (0.3) and uniform heat redistribution.\n"
        "• HZ classification uses Kopparapu et al. (2013) analytical limits — does not account for atmosphere.\n"
        "• Being 'inside the HZ' does NOT mean a planet is habitable."
    )

    st.subheader("Project Structure")
    st.code(
        "nxtlife/\n"
        "├── app.py                          # Streamlit application\n"
        "├── main.py                         # CLI entry point\n"
        "├── requirements.txt                # Pinned dependencies\n"
        "├── scripts/\n"
        "│   ├── dataset_management.py     # Dataset pipeline\n"
        "│   ├── feature_engineering.py    # Derived feature computation\n"
        "│   └── ml_pipeline.py            # ML: anomaly detection, clustering, scoring\n"
        "├── data/\n"
        "│   ├── exoplanets.csv              # Legacy 100-row subset (preserved)\n"
        "│   ├── exoplanets_nasa.csv         # Raw NASA download (preserved)\n"
        "│   ├── exoplanets_enhanced.csv     # Enhanced dataset (6,470 × 33)\n"
        "│   ├── exoplanets_features.csv     # Feature-engineered dataset\n"
        "│   └── exoplanets_ml_results.csv   # ML-enriched results\n"
        "├── models/\n"
        "│   ├── isolation_forest.pkl\n"
        "│   ├── kmeans.pkl\n"
        "│   ├── scaler.pkl\n"
        "│   └── imputer.pkl\n"
        "└── reports/\n"
        "    ├── dataset_provenance.json\n"
        "    ├── missing_value_report.json\n"
        "    ├── data_completeness_report.csv\n"
        "    ├── duplicate_report.json\n"
        "    ├── feature_engineering_report.json\n"
        "    └── ml_pipeline_report.json"
    )


# ---------------------------------------------------------------------------
# Main app
# ---------------------------------------------------------------------------
def main():
    df = load_data()

    if df.empty:
        st.error(
            "No dataset available. Expected data at:\n"
            f"  {ML_RESULTS_PATH}\n"
            f"  or fallback:\n"
            f"  {ENHANCED_PATH}\n\n"
            "Run scripts/ to generate the datasets first."
        )
        return

    # Navigation
    st.sidebar.title("NxtLife")
    st.sidebar.caption("Exoplanet Habitability Explorer")
    st.sidebar.divider()

    pages = {
        "Overview": page_overview,
        "Explore": page_explore,
        "Compare": page_comparison,
        "Screening": page_screening,
        "Profiles": page_profiles,
        "ML Analysis": page_ml_analysis,
        "About": page_about,
    }

    selection = st.sidebar.radio("Navigate", list(pages.keys()), index=0)
    st.sidebar.divider()
    st.sidebar.caption(f"Dataset: {len(df)} planets × {len(df.columns)} columns")

    pages[selection](df)


if __name__ == "__main__":
    main()