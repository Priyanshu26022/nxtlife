# NxtLife Exoplanet Habitability Explorer

## Project Overview

NxtLife is an interactive exoplanet data exploration and screening tool that provides:
- Interactive dataset exploration with search and advanced filtering
- Machine learning analysis (Isolation Forest anomaly detection, K-Means clustering)
- Explainable habitability screening with configurable criteria
- Planet comparison and individual profiles
- Data provenance tracking and missing-value flagging

The project has been renamed from "Exoplanet Habitability Explorer" to **NxtLife** across all Python files, documentation, and deployment configuration.

## Architecture

```
nxtlife/
├── app.py                          # Streamlit application (primary UI)
├── main.py                         # CLI entry point for dataset loading + summary
├── requirements.txt                # Pinned dependencies
├── scripts/
│   ├── dataset_management.py       # Dataset management pipeline (12 functions)
│   ├── feature_engineering.py      # Derived feature computation (physics-based)
│   └── ml_pipeline.py              # ML pipeline: IF, clustering, explainable scoring
├── data/
│   ├── exoplanets.csv              # Legacy 100-row subset (preserved, original)
│   ├── exoplanets_nasa.csv         # Raw NASA download (preserved, 6,470 × 18)
│   ├── exoplanets_enhanced.csv     # Enhanced dataset (6,470 × 33)
│   ├── exoplanets_features.csv     # Feature-engineered dataset
│   └── exoplanets_ml_results.csv   # ML-enriched results (6,470 × 56)
├── models/
│   ├── isolation_forest.pkl        # Trained Isolation Forest model
│   ├── kmeans.pkl                  # Trained K-Means model
│   ├── scaler.pkl                  # Fitted StandardScaler
│   └── imputer.pkl                 # Fitted SimpleImputer
└── reports/
    ├── dataset_provenance.json     # Source, acquisition timestamp, version, row numbering
    ├── missing_value_report.json   # Per-column missing-value strategy
    ├── data_completeness_report.csv # Per-column completeness statistics
    ├── duplicate_report.json       # Duplicate detection results
    ├── feature_engineering_report.json # Derived feature computation report
    └── ml_pipeline_report.json     # Full ML pipeline results
```

## Data Acquisition & Preprocessing Methodology

### Data Source

- **Primary source**: NASA Exoplanet Archive — PSCompPars table
- **Access method**: TAP API at https://exoplanetarchive.ipac.caltech.edu/TAP/sync
- **Query**: `SELECT <columns> FROM pscomppars WHERE pl_name IS NOT NULL`
- **Format**: CSV
- **Records**: 6,470 confirmed exoplanets
- **Original columns**: 18 planetary and stellar parameters

### Missing-Value Handling (Non-Negotiable Rule)

**Records with missing values are NEVER silently discarded if they can still be used for particular analyses.**

Every missing value is explicitly flagged:

| Column | Missing Count | Missing % | Strategy |
|--------|--------------|-----------|----------|
| `pl_name` | 0 | 0.0% | keep_all |
| `hostname` | 0 | 0.0% | keep_all |
| `discoverymethod` | 0 | 0.0% | keep_all |
| `disc_year` | 0 | 0.0% | keep_all |
| `pl_bmassprov` | 0 | 0.0% | keep_all |
| `sy_snum` | 0 | 0.0% | keep_all |
| `sy_pnum` | 0 | 0.0% | keep_all |
| `pl_rade` | 50 | 0.77% | keep_with_flag |
| `pl_bmasse` | 31 | 0.48% | keep_with_flag |
| `pl_orbper` | 356 | 5.50% | keep_with_flag |
| `pl_orbsmax` | 498 | 7.70% | keep_with_flag |
| `st_teff` | 309 | 4.78% | keep_with_flag |
| `st_rad` | 334 | 5.16% | keep_with_flag |
| `pl_insol` | 596 | 9.21% | keep_with_flag |
| `pl_eqt` | 540 | 8.35% | keep_with_flag |
| `pl_orbeccen` | 1,070 | 16.54% | keep_with_flag |
| `st_spectype` | 4,047 | 62.55% | keep_with_flag |

Total: 8,531 missing values across 116,460 cells (7.3%).

**All flag columns**: binary (0/1) indicating whether the corresponding measurement column has a missing value for that record. No rows were removed.

### Dataset Expansion (100 → 6,470 records)

- Original subset: `data/exoplanets.csv` — 100 rows, preserved as-is
- Raw NASA download: `data/exoplanets_nasa.csv` — 6,470 × 18, preserved as-is
- **Enhanced dataset**: `data/exoplanets_enhanced.csv` — 6,470 × 33
  - 18 original columns
  - 4 provenance columns: `_data_source`, `_acquired_at_utc`, `_dataset_version`, `_record_row`
  - 11 missing-value flag columns: `pl_orbper_missing`, `pl_orbsmax_missing`, `pl_rade_missing`, `pl_bmasse_missing`, `pl_orbeccen_missing`, `pl_insol_missing`, `pl_eqt_missing`, `st_teff_missing`, `st_rad_missing`, `st_mass_missing`, `st_spectype_missing`

### Physical Range Validation

All values were checked against physically defined ranges from `COLUMN_METADATA`. Out-of-range values were set to NaN **without removing rows**. All 6,470 rows retained with 100% data integrity.

### Dataset Provenance

| Field | Value |
|-------|-------|
| Source | NASA Exoplanet Archive (PSCompPars) |
| Source URL | https://exoplanetarchive.ipac.caltech.edu/TAP/sync |
| Acquired at (UTC) | 2026-12-07T13:18:37.464677+00:00 |
| Dataset version | 1.0 |
| Total records | 6,470 |
| Total columns (enhanced) | 33 |

### Feature Engineering

Derived features computed via physically defensible formulas:

- **Stellar luminosity**: L*/L☉ = (R*/R☉)² × (T*/T☉)⁴ via Stefan-Boltzmann law
- **Incident stellar flux**: S_eff = (L*/L☉) / (a/AU)² via inverse-square law
- **Equilibrium temperature**: T_eq = T_eff × sqrt(R*/(2a)) × (1-A)^(1/4), A=0.3
- **Planet density**: ρ/ρ_earth = (M/M_earth) / (R/R_earth)³
- **Surface gravity**: g/g_earth = (M/M_earth) / (R/R_earth)²
- **Kepler semi-major axis**: a³ = P² × M* (P in years, a in AU, M* in solar masses)
- **Habitable zone classification**: Kopparapu et al. (2013) conservative HZ:
  - [runaway greenhouse inner edge, maximum greenhouse outer edge]

### Machine Learning Pipeline

1. **Feature preparation**: Log transform for skewed features, per-column median imputation, StandardScaler
2. **Isolation Forest**: Anomaly detection (unsupervised, no labels needed)
   - 797 anomalies detected out of 6,470 planets
   - Anomaly score: lower = more anomalous
   - Path-length-based isolation measurement
3. **K-Means clustering**: Optimal k=2 via silhouette score (0.495)
   - Clusters groups of planets with similar characteristics
4. **Explainable screening score**: Weighted composite of 7 criteria:
   - Radius Earth-like (0.8–1.25 R⊕): weight configurable
   - Mass Earth-like (0.5–2.0 M⊕): weight configurable
   - Flux in conservative HZ (0.356–1.107 S⊕): weight configurable
   - Temperature temperate (180–310 K): weight configurable
   - Low eccentricity (< 0.1): weight configurable
   - Star temperature stable (3700–6500 K): weight configurable
   - Data completeness: weight configurable
   - Final score renormalized per row (handles missing components)
   - Higher score = more Earth-like characteristics for screening

**Strict scientific safeguards:**
- No fabricated habitability labels
- No supervised learning without ground truth
- Missing values handled explicitly per-model (not globally discarded)
- Feature scaling before distance-based models
- Per-planet explanations for anomaly scores and screening scores
- Clear documentation that screening scores ≠ probability of habitability or life

### Security

No critical or high-severity issues identified:

- No exposed API keys / secrets / credentials
- No user file uploads
- All paths derived from script location (no user-controlled paths)
- No SQL database; only CSV file I/O
- Streamlit production mode; no debug mode
- All I/O wrapped in try/except with user-friendly messages
- Download buttons serve server-generated CSV only

### Deployment

- Streamlit app runs on `http://localhost:8501` (or cloud deployment)
- All data and models are self-contained; no external file dependencies after initial load
- Falls back gracefully if dataset files are missing
- Model artifacts saved to `models/`; downloadable but not exposed via UI
- Streamlit config: headless mode, port 8501

## Installation

1. Clone or ensure the project directory is at the expected path
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the Streamlit app:
   ```bash
   streamlit run app.py
   ```
   or with headless mode:
   ```bash
   streamlit run app.py --server.headless=true --server.port=8501
   ```
4. Open your browser to `http://localhost:8501`

**Cloud deployment**: When deploying to Streamlit Community Cloud or similar:
- Ensure `data/` directory files are included in the deployment package
- Model artifacts in `models/` will persist across runs
- Set environment secrets via the platform's secret management if adding authentication
- Use the platform's built-in dependency management (requirements.txt must be honored)

## Usage

### Pages / Navigation (Streamlit sidebar):

1. **Overview**: Dataset summary metrics and preview
2. **Explore**: Interactive search and filtering by radius, mass, temperature, HZ status, anomaly status
3. **Compare**: Side-by-side planet comparison with screening score breakdown
4. **Screening**: Rank planets by configurable explainable screening score
5. **Profiles**: Detailed individual planet profiles with derived features and ML analysis
6. **ML Analysis**: Anomaly detection and clustering summary
7. **About**: Data source, methodology, limitations

### Key Features:

- **Search**: Type planet name or host star to filter
- **Filters**: Slider-based filtering by radius, mass, equilibrium temperature, HZ status, discovery method, ML anomaly status
- **Download**: Filtered results and comparisons available as CSV
- **Screening weights**: Adjustable weights (must sum to 1.0) with real-time score recalculation
- **Per-planet breakdown**: Score decomposition showing contribution of each criterion

## Limitations

- **No ground-truth habitability labels** — this is exploratory screening, not predictive modeling
- **Unsupervised learning does NOT predict life or habitability** — Isolation Forest and clustering identify unusual/characteristic patterns only
- **Screening scores use assumed thresholds** that are configurable but arbitrary (e.g., Earth-like radius 0.8–1.25 R⊕)
- **Equilibrium temperature assumes Earth-like Bond albedo (0.3)** and uniform heat redistribution — actual planet temperatures depend on atmosphere
- **HZ classification uses Kopparapu et al. (2013) analytical limits** — does not account for atmospheric composition, greenhouse effects, or stellar variability
- **Being 'inside the HZ' does NOT mean a planet is habitable**
- **Data quality varies**: Some measurements (e.g., st_spectype) have >62% missing values — flagged but not imputed
- **No atmospheric or composition data** included — critical habitability factors are not modeled

## Project History / Phases

| Phase | Description |
|-------|-------------|
| M1 (audit) | Initial module-wise audit, dataset integration fixes |
| M2 (expansion) | Dataset expansion 100 → 6,470 records; proper missing-value handling; provenance tracking |
| M3 (ML) | Feature engineering; Isolation Forest anomaly detection; K-Means clustering; explainable screening |
| M4 (app) | Enhanced Streamlit application with search/filtering, ML analysis, comparison, screening, profiles |
| M5 (testing) | 37 unit/integration tests; dataset validation; ML pipeline tests; error-handling tests |
| M6 (security) | Security review; no critical/high issues identified |
| M7 (doc) | Full documentation: architecture, methodologies, deployment, limitations |

## Deployment

### Streamlit Community Cloud Deployment

This project is configured for deployment on [Streamlit Community Cloud](https://share.streamlit.io/).

**Startup command:**
```bash
streamlit run app.py --server.headless=true --server.port=$PORT
```

**Expected port:** `$PORT` (set by Streamlit Community Cloud environment)

**Data and model files included in deployment:**
- `data/exoplanets_ml_results.csv` (primary dataset, 6,470 × 56)
- `data/exoplanets_enhanced.csv` (fallback dataset, 6,470 × 33)
- `models/isolation_forest.pkl` (trained model artifact)
- `models/kmeans.pkl` (trained model artifact)
- `models/scaler.pkl` (fitted scaler artifact)
- `models/imputer.pkl` (fitted imputer artifact)
- `reports/*.json` and `reports/*.csv` (analysis reports)

**How it works:**
1. On first run, Streamlit loads `data/exoplanets_ml_results.csv`
2. If that file is missing, it falls back to `data/exoplanets_enhanced.csv`
3. All model artifacts are saved to `models/` and included in the deployment package
4. Paths are resolved via `Path(__file__).resolve().parent`, making them portable across working directories

**Repository structure requirement:**
The project root must contain `app.py`, `requirements.txt`, `data/`, `models/`, and `reports/` directories at the top level. No nested subdirectories.

### Local Execution (for development)

```bash
streamlit run app.py --server.headless=true --server.port=8501
```

or simply:

```bash
streamlit run app.py
```

The app will be available at `http://localhost:8501`.

## Contact & Contributing

This is a research/exploration project. For questions, contributions, or issues, please refer to the GitHub repository (if applicable) or contact the project maintainer.

**Important**: Do not use this tool for production habitability prediction, exoplanet characterization for mission planning, or any application requiring scientific-grade habitability assessment without proper astronomer review.

## License

This project is licensed under the [MIT License](LICENSE).

**Third-party data attribution:** The NASA Exoplanet Archive PSCompPars data used in this project is a public dataset provided by NASA and the Exoplanet Archive team. This project makes no claims of ownership over the NASA data or any third-party dataset. Please cite the NASA Exoplanet Archive when using this data in publications or presentations.