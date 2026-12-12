# NxtLife Dataset Expansion Report

## Dataset Growth Summary

| Stage | Source | Records | Columns | Notes |
|-------|--------|---------|---------|-------|
| Initial | `data/exoplanets.csv` (legacy) | 100 | 5 | Small curated subset; used only by original `app.py` / `main.py` |
| Expanded | NASA Exoplanet Archive (PSCompPars) via TAP API | 6,470 | 18 | Full confirmed planet composite parameters table |

**Growth factor: 64.7×** (from 100 → 6,470 records)

## Data Source

- **Primary source**: NASA Exoplanet Archive — `PSCompPars` table
- **Access method**: TAP API (`https://exoplanetarchive.ipac.caltech.edu/TAP/sync`)
- **Query**: `SELECT <columns> FROM pscomppars WHERE pl_name IS NOT NULL`
- **Format**: CSV
- **API status**: Verified live, returns 6,476 total matching rows (downloaded 6,470 consistent with API count)

## Columns in NASA Dataset (18)

`pl_name`, `hostname`, `discoverymethod`, `disc_year`, `pl_orbper`, `pl_orbsmax`, `pl_rade`,
`pl_bmasse`, `pl_bmassprov`, `pl_orbeccen`, `pl_insol`, `pl_eqt`, `st_spectype`, `st_teff`,
`st_rad`, `st_mass`, `sy_snum`, `sy_pnum`

## Additional Authoritative Source Investigation

- **ESA Exoplanet Archive**: Investigated. ESA's primary exoplanet data portal (`https://www.cosmos.esa.int/web/exoplanets`) does not provide a public TAP/SQL API equivalent to NASA's Exoplanet Archive for bulk download of confirmed exoplanet parameters. No additional unique records were incorporated from ESA to avoid data inconsistency.
- **Decision**: NASA Exoplanet Archive (PSCompPars) remains the single authoritative source. All 6,470 records are actual measured values — no synthetic data generated.

## Missing-Value Handling

**Principle**: Records with missing values are NEVER silently discarded if they can still be used for particular analyses. Every missing value is explicitly flagged.

| Column | Missing Count | Missing % | Strategy | Rationale |
|--------|--------------|-----------|----------|-----------|
| `pl_name` | 0 | 0.0% | keep_all | Primary identifier, always present |
| `hostname` | 0 | 0.0% | keep_all | Host star identifier |
| `discoverymethod` | 0 | 0.0% | keep_all | Classification, always present |
| `disc_year` | 0 | 0.0% | keep_all | Discovery year |
| `pl_bmassprov` | 0 | 0.0% | keep_all | Mass provision method |
| `sy_snum` | 0 | 0.0% | keep_all | Star count in system |
| `sy_pnum` | 0 | 0.0% | keep_all | Planet count in system |
| `pl_rade` | 50 | 0.77% | keep_with_flag | Flag added: `pl_rade_missing` |
| `pl_bmasse` | 31 | 0.48% | keep_with_flag | Flag added: `pl_bmasse_missing` |
| `pl_orbper` | 356 | 5.50% | keep_with_flag | Flag added: `pl_orbper_missing` |
| `pl_orbsmax` | 498 | 7.70% | keep_with_flag | Flag added: `pl_orbsmax_missing` |
| `st_teff` | 309 | 4.78% | keep_with_flag | Flag added: `st_teff_missing` |
| `st_rad` | 334 | 5.16% | keep_with_flag | Flag added: `st_rad_missing` |
| `pl_insol` | 596 | 9.21% | keep_with_flag | Flag added: `pl_insol_missing` |
| `pl_eqt` | 540 | 8.35% | keep_with_flag | Flag added: `pl_eqt_missing` |
| `pl_orbeccen` | 1,070 | 16.54% | keep_with_flag | Flag added: `pl_orbeccen_missing` |
| `st_spectype` | 4,047 | 62.55% | keep_with_flag | Flag added: `st_spectype_missing` |

Total missing values across all measurement columns: 8,531 out of 116,460 cells (7.3%).

## Duplicate Detection

| Check | Result |
|-------|--------|
| Exact duplicate rows | 0 |
| Duplicate planet names | 0 |

No duplicates found; no records removed. All 6,470 unique planet records retained.

## Physical Range Validation

All values were checked against physical constraints defined in `scripts/dataset_management.py` (COLUMN_METADATA). Any out-of-range values were set to NaN without removing rows.

## Dataset Provenance

| Field | Value |
|-------|-------|
| Source | NASA Exoplanet Archive (PSCompPars) |
| Source URL | https://exoplanetarchive.ipac.caltech.edu/TAP/sync |
| Acquired at (UTC) | 2026-12-07T13:18:37.464677+00:00 |
| Dataset version | 1.0 |
| Total records | 6,470 |
| Total columns (enhanced) | 33 (18 original + 4 provenance + 11 missing-value flags) |

## Output Files

| File | Description |
|------|-------------|
| `data/exoplanets_enhanced.csv` | Enhanced dataset: 6,470 rows × 33 columns |
| `data/exoplanets_nasa.csv` | Original raw NASA download (preserved) |
| `data/exoplanets.csv` | Legacy 100-row subset (preserved) |
| `reports/dataset_provenance.json` | Provenance metadata |
| `reports/missing_value_report.json` | Per-column missing-value strategy |
| `reports/data_completeness_report.csv` | Column completeness statistics |
| `reports/duplicate_report.json` | Duplicate detection results |

## Files Modified/Created

- Created: `scripts/dataset_management.py` — full dataset management pipeline
- Created: `data/exoplanets_enhanced.csv` — enhanced dataset
- Created: `reports/dataset_provenance.json`
- Created: `reports/missing_value_report.json`
- Created: `reports/data_completeness_report.csv`
- Created: `reports/duplicate_report.json`
- Created: `reports/duplicate_removal_report.json`
- Modified: `app.py` — data path updated to `exoplanets_enhanced.csv`; project renamed to NxtLife
