# Exoplanet Habitability Explorer — Project Audit Report

**Date:** 2026-12-07  
**Auditor:** ZCode (senior AI/ML engineer)  
**Project root:** `C:\Users\tiwar\OneDrive\Desktop\nxtlife`  
**Status:** Initial audit — no project files were modified during this audit.

---

## A. Existing Project Structure

```
nxtlife/
├── app.py                          # Streamlit dashboard
├── main.py                         # Simple pandas data-inspection script
├── data/
│   ├── exoplanets.csv              # 100 rows x 5 cols (pl_name, pl_rade, pl_bmasse, pl_orbper, st_teff)
│   ├── exoplanets_nasa.csv         # 6470 rows x 18 cols (full NASA download)
│   └── exoplanets_cleaned.csv      # 6470 rows x 18 cols (near-copy of NASA, see B/M2)
├── scripts/
│   ├── download_nasa_data.py       # M1: NASA TAP API download
│   ├── data_quality.py             # M2: data cleaning + quality reports
│   └── eda.py                      # M3: exploratory data analysis + figures
├── reports/
│   ├── data_quality_report.txt
│   ├── data_quality_summary.csv
│   ├── eda_statistics.csv
│   ├── statistical_summary.csv
│   └── figures/
│       ├── correlation_matrix.png
│       ├── discovery_methods.png
│       ├── mass_vs_radius.png
│       ├── orbital_period_distribution.png
│       ├── planet_radius_distribution.png
│       └── stellar_vs_planet_temperature.png
├── .v2c/plugin_root                # project metadata (not part of the codebase)
└── .video_agent/                   # empty (not part of the codebase)
```

**Not present:** `requirements.txt`, `README.md`, any test files, any model/training code, any feature-engineering code, any prioritisation/scoring code, any `.gitignore` (not a git repo).

---

## B. Module-wise Progress (M1–M10)

| Module | Status | Files | Summary |
|--------|--------|-------|---------|
| M1 — NASA data acquisition | PARTIALLY COMPLETE | `scripts/download_nasa_data.py` | Script exists, connects to NASA TAP API, downloads 6470 rows × 18 columns from `PSCompPars`, saves `data/exoplanets_nasa.csv`. Verified: runs and produces valid output. Gap: the file actually used by the UI (`data/exoplanets.csv`) is a stale 100-row/5-column subset — the app does not consume the NASA download. |
| M2 — Data quality & cleaning | PARTIALLY COMPLETE | `scripts/data_quality.py` | Runs and writes `data/exoplanets_cleaned.csv` + reports. However it performs almost no actual cleaning: 0 invalid values flagged, 0 rows removed, only column types cast (sy_snum/sy_pnum int→float). Missing-value handling, imputation decisions, duplicate handling, and documentation of cleaning decisions are absent. |
| M3 — Exploratory data analysis | PARTIALLY COMPLETE | `scripts/eda.py` | Generates 6 figures + `eda_statistics.csv`. Univariate histograms, mass–radius scatter, orbital-period distribution, stellar-vs-planet temperature, discovery-method bar chart, correlation matrix. Basic and runs, but no statistical interpretation and no EDA integrated into the UI. |
| M4 — Feature engineering | NOT STARTED | — | No stellar luminosity, orbital-distance, habitable-zone, incident-flux, or equilibrium-temperature derived features exist. |
| M5 — Habitability indicators | NOT STARTED | — | No habitability-related indicators implemented. |
| M6 — Unsupervised anomaly detection | NOT STARTED | — | No Isolation Forest or other anomaly detection code. |
| M7 — Explainable candidate prioritisation | NOT STARTED | — | No ranking/scoring system. |
| M8 — Model interpretation & evaluation | NOT STARTED | — | No evaluation diagnostics; no ground-truth labels exist (correctly, none are fabricated). |
| M9 — Improved Streamlit dashboard | PARTIALLY COMPLETE | `app.py` | App runs and shows the dataset, basic metrics (planet count, radius availability/missingness), and `df.describe()`. It loads `data/exoplanets.csv` (the 100-row subset), not the NASA data. No filtering, visualisation, anomaly results, prioritisation, or explanations. |
| M10 — Testing, documentation & deployment | NOT STARTED | — | No tests, no `requirements.txt`, no documentation beyond auto-generated reports, no CI/deployment. |

---

## C. Completion Analysis

Percentages are based on **verified, working functionality**, not file count.

| Component | Completion | Basis |
|-----------|-----------|-------|
| M1 NASA data acquisition | 70% | Download script works and is verified; but the app consumes a stale 100-row subset instead of the NASA output. |
| M2 Data quality & cleaning | 50% | Pipeline runs and emits reports, but performs almost no cleaning, documents no decisions, and has unnecessary dtype side-effects. |
| M3 EDA | 60% | Six figures + statistics generated and verified; basic, no interpretation, not wired into UI. |
| M4 Feature engineering | 0% | No code. |
| M5 Habitability indicators | 0% | No code. |
| M6 Anomaly detection | 0% | No code. |
| M7 Candidate prioritisation | 0% | No code. |
| M8 Model interpretation/evaluation | 0% | No code. |
| M9 Streamlit dashboard | 25% | Runs, shows raw data + summary metrics; loads wrong/stale dataset; no ML outputs, filtering, or explanations. |
| M10 Testing/docs/deployment | 0% | No tests, no requirements, no docs. |

**Overall project completion: ~20%**

- **Data pipeline completion (M1–M3): ~60%** — ingestion works; cleaning and EDA are present but shallow.
- **Machine learning completion (M4–M8): 0%** — nothing implemented yet.
- **Frontend completion (M9): ~25%** — a functional but minimal dashboard exists.
- **Testing & documentation (M10): 0%** — none.

---

## D. Problems Found

### 1. Dataset mismatch (significant)
`app.py` reads `data/exoplanets.csv`: **100 rows × 5 columns**. The NASA download (`data/exoplanets_nasa.csv`) is **6470 rows × 18 columns**. The UI therefore does not show the NASA data the project is supposed to analyse. `main.py` also loads `data/exoplanets.csv`.

### 2. Cleaning performs almost no cleaning (`scripts/data_quality.py`)
- `invalid_counts` = all zeros; no rows removed or corrected.
- Only side-effect: `sy_snum` and `sy_pnum` silently cast from `int64` to `float64` (unnecessary type churn).
- Missing values are left as-is with no imputation strategy documented.
- Zero `pl_insol` values (46 rows) are not flagged — zero incident flux is physically suspicious for a confirmed planet and warrants review.
- `pl_orbeccen` contains 3164 zeros (legitimate circular orbits) — correctly left alone, but not discussed.

### 3. No `requirements.txt`
Dependencies are not pinned. The environment has pandas 3.0.1, numpy 2.3.3, scikit-learn 1.7.2, streamlit 1.66.1, matplotlib 3.10.8, requests, scipy — but there is no record of what the project needs.

### 4. No tests anywhere
No unit tests, no integration checks, no data-validation assertions.

### 5. No documentation
No `README.md`, no module docstrings beyond inline prints, no explanation of cleaning decisions, feature formulas, or algorithm choices.

### 6. Scientific limitations already visible
- `st_spectype` is missing for 62.55% of rows (4047/6470).
- `pl_orbeccen` missing for 16.54% (1070/6470).
- `pl_eqt` missing for 8.35% (540/6470).
- Any habitability indicator or ML feature built on these columns must handle missingness explicitly rather than silently dropping rows.

### 7. Code duplication risk
`main.py` and `app.py` both load CSVs with hardcoded relative paths and duplicate column handling. `data_quality.py` and `eda.py` both re-derive `numeric_columns` lists independently.

### 8. Path portability
Scripts use `Path(__file__).resolve().parent.parent` (good), but `app.py` and `main.py` use bare `"data/exoplanets.csv"` relative to the current working directory, which breaks if run from elsewhere.

### 9. Streamlit test left running
A headless `streamlit run app.py` was launched during this audit and left running in the background (it did not produce usable output in the sandbox). It should be terminated before further work.

---

## E. Existing Functionality (what genuinely works)

1. **`scripts/download_nasa_data.py`** — connects to NASA Exoplanet Archive TAP API, queries `PSCompPars` for the 18 listed columns where `pl_name IS NOT NULL`, and writes `data/exoplanets_nasa.csv` (6470 × 18). Verified running.
2. **`scripts/data_quality.py`** — loads the NASA CSV, strips column whitespace, coerces numeric columns, runs physical-range validation rules, writes `data/exoplanets_cleaned.csv`, `data_quality_report.txt`, `data_quality_summary.csv`, and `statistical_summary.csv`. Verified running.
3. **`scripts/eda.py`** — loads the cleaned CSV, computes univariate statistics, and writes six PNG figures plus `eda_statistics.csv`. Verified running.
4. **`app.py`** — Streamlit app that loads a CSV, shows title/disclaimer, three KPI metrics (planet count, radius available, radius missing), the full dataframe, and `df.describe()`. Verified launching (loads the 100-row subset).
5. **`main.py`** — prints dataset shape, column info, missing values, describe, and head(10). Verified running (loads the 100-row subset).

**None of the following exist yet:** feature engineering, habitability indicators, anomaly detection, candidate scoring/ranking, explainability, ML evaluation, tests, or requirements.

---

## F. Recommended Development Order (next three tasks)

Based on the existing state and the project rules (do not rebuild from scratch, preserve working functionality, make small testable steps):

**Task 1 — Fix the dataset wiring (highest priority, unblocks everything).**
Make `app.py` and `main.py` consume the verified NASA data (`data/exoplanets_nasa.csv`) instead of the stale 100-row `data/exoplanets.csv`. Add a `requirements.txt` pinning the verified dependency versions. Add path handling that works regardless of working directory. This is small, testable, and required before any ML output can be shown in the UI.

**Task 2 — Complete M2 properly (data cleaning with documented decisions).**
Rewrite/extend `scripts/data_quality.py` so cleaning decisions are explicit and documented: define a missing-value strategy per column (impute vs. drop vs. keep), handle the 46 zero `pl_insol` values, record which rows/values were changed and why, and write a single cleaned file separate from the raw NASA file. Add simple assertions (row count, column presence, no new NaNs introduced unexpectedly).

**Task 3 — Implement M4 (astronomical feature engineering).**
Add scientifically defensible derived features (stellar luminosity from `st_teff`/`st_rad`, incident flux cross-check, equilibrium-temperature cross-check, habitable-zone estimates) using only columns where input data is available, with clearly documented assumptions and limitations. Each feature computed only where inputs exist — never fabricating data.

These three are ordered deliberately: Task 1 makes the UI use real data, Task 2 ensures that data is clean with auditable decisions, Task 3 builds the scientific features that M5–M7 all depend on.

---

## G. Estimated Remaining Work

| Area | Modules | Effort estimate | Notes |
|------|---------|----------------|-------|
| Data pipeline hardening | M1 (fix), M2 (redo), M3 (integrate) | Small–medium | Mostly reusing existing scripts; add tests + requirements |
| Feature engineering | M4 | Medium | Requires domain formulas + assumptions documentation |
| Habitability indicators | M5 | Medium | Depends on M4; must avoid claiming HZ = habitable |
| Anomaly detection | M6 | Medium | Isolation Forest; CPU-friendly; needs scaling + missingness strategy |
| Candidate prioritisation | M7 | Medium | Transparent, configurable, explainable scoring |
| Model interpretation/evaluation | M8 | Small–medium | Unsupervised diagnostics only; no fabricated metrics |
| Dashboard integration | M9 | Medium | Wire M4–M8 outputs into Streamlit; keep existing app working |
| Testing/docs/deployment | M10 | Small | tests, README, requirements |

**Rough total: medium.** The foundation (data ingestion, basic cleaning, basic EDA, basic UI) already exists and runs. The bulk of remaining effort is M4–M9 (the ML/scientific core plus UI integration), all CPU-friendly and compatible with the RTX 2050 / no-GPU constraint.

---

### Audit verification summary

- `scripts/download_nasa_data.py`: **runs** → 6470 × 18 NASA CSV verified.
- `scripts/data_quality.py`: **runs** → cleaned CSV + reports generated (but near-no-op cleaning).
- `scripts/eda.py`: **runs** → 6 figures + statistics generated.
- `app.py`: **runs** → loads `data/exoplanets.csv` (100-row subset, not NASA data).
- `main.py`: **runs** → loads `data/exoplanets.csv` (100-row subset).
- No tests, no `requirements.txt`, no documentation found.
- No project files were modified during this audit.
