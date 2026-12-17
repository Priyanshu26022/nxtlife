"""Astronomical feature engineering for NxtLife.

Computes scientifically defensible derived features using only columns where
input data is available. Every feature documents its formula, assumptions,
and limitations. No data is fabricated — if required inputs are missing,
the feature is left as NaN for that record.

Formulas reference standard exoplanet science conventions:
- Stellar luminosity via Stefan-Boltzmann law (solar units).
- Incident stellar flux via inverse-square law.
- Equilibrium temperature via energy balance (with assumed Bond albedo).
- Planet density and surface gravity via basic physics.
- Habitable-zone estimates via Kopparapu et al. (2013) analytical limits.
"""

import numpy as np
import pandas as pd
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "exoplanets_enhanced.csv"
OUTPUT_PATH = BASE_DIR / "data" / "exoplanets_features.csv"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# Physical constants
# ---------------------------------------------------------------------------
# Solar effective temperature (IAU nominal)
T_SUN_K = 5778.0

# Earth reference values
R_EARTH = 6371.0  # km
M_EARTH = 5.972e24  # kg
G = 6.67430e-11  # m^3 kg^-1 s^-2

# Earth density (kg/m^3)
RHO_EARTH = 5514.0

# Earth surface gravity (m/s^2)
G_EARTH = 9.80665

# Default Bond albedo assumption for equilibrium temperature
DEFAULT_ALBEDO = 0.3  # Earth-like Bond albedo
ALBEDO_FACTOR = (1.0 - DEFAULT_ALBEDO) ** 0.25  # ~0.9036

# Stefan-Boltzmann constant (W m^-2 K^-4)
SIGMA = 5.670374419e-8


# ---------------------------------------------------------------------------
# Feature computation functions
# ---------------------------------------------------------------------------
def compute_stellar_luminosity(st_rad, st_teff):
    """Stellar luminosity in solar units via Stefan-Boltzmann law.

    L*/L☉ = (R*/R☉)² × (T*/T☉)⁴

    Assumptions:
        - Star radiates as a blackbody.
        - st_rad in solar radii, st_teff in Kelvin.
    Limitations:
        - Real stars are not perfect blackbodies.
        - Uncertainty in st_rad propagates squared.
    """
    with np.errstate(all="ignore"):
        lum = (st_rad ** 2) * ((st_teff / T_SUN_K) ** 4)
    return lum


def compute_incident_flux(st_luminosity, pl_orbsmax):
    """Incident stellar flux in Earth flux units via inverse-square law.

    S_eff = (L*/L☉) / (a/AU)²

    Assumptions:
        - Circular orbit approximation (uses semi-major axis).
        - st_luminosity in solar units, pl_orbsmax in AU.
    Limitations:
        - Does not account for orbital eccentricity.
    """
    with np.errstate(all="ignore"):
        flux = st_luminosity / (pl_orbsmax ** 2)
    return flux


def compute_equilibrium_temperature(st_teff, st_rad, pl_orbsmax, albedo=DEFAULT_ALBEDO):
    """Planet equilibrium temperature in Kelvin via energy balance.

    T_eq = T_eff × sqrt(R*/(2a)) × (1 - A)^(1/4)

    Assumptions:
        - Rapidly rotating planet with uniform heat redistribution (factor 1/4).
        - Bond albedo A assumed constant (default 0.3, Earth-like).
        - st_teff in K, st_rad in solar radii, pl_orbsmax in AU.
    Limitations:
        - Real planets have non-uniform heat distribution.
        - Albedo varies by planet and wavelength.
        - Does not include greenhouse effects.
    """
    albedo_factor = (1.0 - albedo) ** 0.25
    with np.errstate(all="ignore"):
        # Convert st_rad from solar radii to AU for dimensional consistency
        # R_sun = 6.957e5 km, 1 AU = 1.496e8 km => R_sun/AU = 0.00465047
        RSUN_TO_AU = 0.00465047
        teq = st_teff * np.sqrt((st_rad * RSUN_TO_AU) / (2.0 * pl_orbsmax)) * albedo_factor
    return teq


def compute_planet_density(pl_rade, pl_bmasse):
    """Planet density relative to Earth density.

    ρ/ρ_earth = (M/M_earth) / (R/R_earth)³

    Assumptions:
        - pl_rade in Earth radii, pl_bmasse in Earth masses.
    Limitations:
        - Assumes spherical planet.
    """
    with np.errstate(all="ignore"):
        rho = pl_bmasse / (pl_rade ** 3)
    return rho


def compute_surface_gravity(pl_rade, pl_bmasse):
    """Surface gravity relative to Earth gravity.

    g/g_earth = (M/M_earth) / (R/R_earth)²

    Assumptions:
        - pl_rade in Earth radii, pl_bmasse in Earth masses.
    Limitations:
        - Assumes spherical planet, no rotation effects.
    """
    with np.errstate(all="ignore"):
        grav = pl_bmasse / (pl_rade ** 2)
    return grav


def compute_kepler_semimajor_axis(pl_orbper, st_mass):
    """Semi-major axis from orbital period via Kepler's third law.

    a³ = P² × M*   (a in AU, P in years, M* in solar masses)

    P_days / 365.25 = P_years

    Assumptions:
        - Planet mass negligible compared to star mass.
        - Circular orbit.
    Limitations:
        - Only a consistency check against archive pl_orbsmax.
    """
    P_YEARS = pl_orbper / 365.25
    with np.errstate(all="ignore"):
        a = (P_YEARS ** 2 * st_mass) ** (1.0 / 3.0)
    return a


# ---------------------------------------------------------------------------
# Habitable-zone estimates (Kopparapu et al. 2013 analytical limits)
# ---------------------------------------------------------------------------
# Kopparapu et al. (2013) coefficients for stellar effective temperature
# S_eff values as a function of T_eff (K): S_eff = S_eff_sun + a*T + b*T² + c*T³ + d*T⁴
# where T = T_eff - 5700 K
HZ_COEFFS = {
    "recent_venus": {"S_sun": 1.776, "a": 1.434e-4, "b": 3.392e-9, "c": -7.735e-12, "d": -3.038e-15},
    "runaway_greenhouse": {"S_sun": 1.107, "a": 1.334e-4, "b": 1.580e-9, "c": -8.378e-12, "d": -3.209e-15},
    "moist_greenhouse": {"S_sun": 1.042, "a": 1.268e-4, "b": 1.414e-9, "c": -5.796e-12, "d": -1.625e-15},
    "maximum_greenhouse": {"S_sun": 0.356, "a": 6.171e-5, "b": 1.698e-9, "c": -3.198e-12, "d": -5.575e-16},
    "early_mars": {"S_sun": 0.320, "a": 5.547e-5, "b": 1.525e-9, "c": -2.787e-12, "d": -5.006e-16},
}


def compute_hz_effective_flux(st_teff):
    """Kopparapu et al. (2013) effective stellar flux limits for HZ boundaries.

    Returns dict of boundary names -> S_eff values (Earth flux units).

    Assumptions:
        - Analytical fit valid for 2600 K <= T_eff <= 7200 K.
        - T = T_eff - 5700 K.
    Limitations:
        - Does not account for stellar metallicity or age.
        - Conservative estimates; actual HZ depends on planet atmosphere.
    """
    T = st_teff - 5700.0
    results = {}
    for name, coeffs in HZ_COEFFS.items():
        s = (
            coeffs["S_sun"]
            + coeffs["a"] * T
            + coeffs["b"] * T ** 2
            + coeffs["c"] * T ** 3
            + coeffs["d"] * T ** 4
        )
        results[name] = s
    return results


# Fully vectorized version using NumPy (replaces Python loop)
def compute_hz_vectorized(st_teff_series):
    """Vectorized Kopparapu HZ flux limits for a Series of stellar temperatures.

    Returns DataFrame with columns for each HZ boundary.
    """
    # Convert to numpy array for vectorized computation
    st_teff = np.asarray(st_teff_series, dtype=float)
    T = st_teff - 5700.0
    
    results = {}
    for name, coeffs in HZ_COEFFS.items():
        s = (
            coeffs["S_sun"]
            + coeffs["a"] * T
            + coeffs["b"] * T ** 2
            + coeffs["c"] * T ** 3
            + coeffs["d"] * T ** 4
        )
        # Set NaN where input was NaN
        s[np.isnan(st_teff)] = np.nan
        results[name] = s
    
    return pd.DataFrame(results, index=st_teff_series.index)


def compute_hz_inner_outer(incident_flux, st_teff):
    """Determine whether a planet is inside the conservative HZ.

    Conservative HZ = [runaway greenhouse inner edge, maximum greenhouse outer edge].

    Returns:
        hz_status: 'inside', 'too_hot', 'too_cold', or NaN
        hz_inner_s_eff: inner edge S_eff limit
        hz_outer_s_eff: outer edge S_eff limit
    """
    hz_df = compute_hz_vectorized(st_teff)
    inner_s = hz_df["runaway_greenhouse"]
    outer_s = hz_df["maximum_greenhouse"]

    # Fully vectorized comparison using numpy
    flux_arr = np.asarray(incident_flux, dtype=float)
    inner_arr = np.asarray(inner_s, dtype=float)
    outer_arr = np.asarray(outer_s, dtype=float)

    # Valid mask: all three values non-NaN
    valid = ~np.isnan(flux_arr) & ~np.isnan(inner_arr) & ~np.isnan(outer_arr)

    status = np.full(len(flux_arr), np.nan, dtype=object)
    status[valid] = np.where(
        flux_arr[valid] > inner_arr[valid],
        "too_hot",
        np.where(flux_arr[valid] < outer_arr[valid], "too_cold", "inside")
    )

    return status.tolist(), inner_s, outer_s


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------
def engineer_features(df=None, path=DATA_PATH):
    """Compute all engineered features.

    Steps:
        1. Load data (if df not provided)
        2. Stellar luminosity (from st_rad, st_teff)
        3. Incident stellar flux (from st_luminosity, pl_orbsmax)
        4. Equilibrium temperature cross-check (from st_teff, st_rad, pl_orbsmax)
        5. Planet density (from pl_rade, pl_bmasse)
        6. Surface gravity (from pl_rade, pl_bmasse)
        7. Kepler consistency check (from pl_orbper, st_mass)
        8. Habitable-zone classification (from incident_flux, st_teff)

    Each feature is computed only where all required inputs are non-null.
    Missing inputs -> NaN output, no row removal.

    Returns:
        df: DataFrame with engineered feature columns
        feature_report: dict documenting each feature
    """
    if df is None:
        df = pd.read_csv(path)

    df = df.copy()
    feature_report = {}

    # --- Stellar luminosity ---
    mask = df["st_rad"].notna() & df["st_teff"].notna()
    df.loc[mask, "st_luminosity"] = compute_stellar_luminosity(
        df.loc[mask, "st_rad"], df.loc[mask, "st_teff"]
    )
    n_lum = int(mask.sum())
    feature_report["st_luminosity"] = {
        "formula": "L*/L☉ = (R*/R☉)² × (T*/T☉)⁴",
        "inputs": ["st_rad", "st_teff"],
        "computed_count": n_lum,
        "missing_count": int(len(df) - n_lum),
        "assumptions": "Blackbody radiation; solar units.",
        "limitations": "Real stars not perfect blackbodies.",
    }

    # --- Incident stellar flux ---
    mask = df["st_luminosity"].notna() & df["pl_orbsmax"].notna()
    df.loc[mask, "incident_flux_calc"] = compute_incident_flux(
        df.loc[mask, "st_luminosity"], df.loc[mask, "pl_orbsmax"]
    )
    n_flux = int(mask.sum())
    feature_report["incident_flux_calc"] = {
        "formula": "S_eff = (L*/L☉) / (a/AU)²",
        "inputs": ["st_luminosity", "pl_orbsmax"],
        "computed_count": n_flux,
        "missing_count": int(len(df) - n_flux),
        "assumptions": "Circular orbit; inverse-square law.",
        "limitations": "Ignores orbital eccentricity.",
    }

    # --- Equilibrium temperature cross-check ---
    mask = df["st_teff"].notna() & df["st_rad"].notna() & df["pl_orbsmax"].notna()
    df.loc[mask, "pl_eqt_calc"] = compute_equilibrium_temperature(
        df.loc[mask, "st_teff"], df.loc[mask, "st_rad"], df.loc[mask, "pl_orbsmax"]
    )
    n_teq = int(mask.sum())
    feature_report["pl_eqt_calc"] = {
        "formula": "T_eq = T_eff × sqrt(R*/(2a)) × (1-A)^(1/4), A=0.3",
        "inputs": ["st_teff", "st_rad", "pl_orbsmax"],
        "computed_count": n_teq,
        "missing_count": int(len(df) - n_teq),
        "assumptions": "Uniform heat redistribution; Bond albedo 0.3 (Earth-like).",
        "limitations": "No greenhouse effect; uniform temperature assumption.",
    }

    # --- Planet density ---
    mask = df["pl_rade"].notna() & df["pl_bmasse"].notna()
    df.loc[mask, "planet_density"] = compute_planet_density(
        df.loc[mask, "pl_rade"], df.loc[mask, "pl_bmasse"]
    )
    n_rho = int(mask.sum())
    feature_report["planet_density"] = {
        "formula": "ρ/ρ_earth = (M/M_earth) / (R/R_earth)³",
        "inputs": ["pl_rade", "pl_bmasse"],
        "computed_count": n_rho,
        "missing_count": int(len(df) - n_rho),
        "assumptions": "Spherical planet; Earth reference density.",
        "limitations": "Ignores internal structure/composition.",
    }

    # --- Surface gravity ---
    mask = df["pl_rade"].notna() & df["pl_bmasse"].notna()
    df.loc[mask, "surface_gravity"] = compute_surface_gravity(
        df.loc[mask, "pl_rade"], df.loc[mask, "pl_bmasse"]
    )
    n_g = int(mask.sum())
    feature_report["surface_gravity"] = {
        "formula": "g/g_earth = (M/M_earth) / (R/R_earth)²",
        "inputs": ["pl_rade", "pl_bmasse"],
        "computed_count": n_g,
        "missing_count": int(len(df) - n_g),
        "assumptions": "Spherical planet; Earth reference gravity.",
        "limitations": "Ignores rotation and oblateness.",
    }

    # --- Kepler consistency check ---
    mask = df["pl_orbper"].notna() & df["st_mass"].notna()
    df.loc[mask, "a_kepler"] = compute_kepler_semimajor_axis(
        df.loc[mask, "pl_orbper"], df.loc[mask, "st_mass"]
    )
    n_a = int(mask.sum())
    feature_report["a_kepler"] = {
        "formula": "a³ = P² × M* (P in years, a in AU, M* in solar masses)",
        "inputs": ["pl_orbper", "st_mass"],
        "computed_count": n_a,
        "missing_count": int(len(df) - n_a),
        "assumptions": "Planet mass negligible; circular orbit.",
        "limitations": "Consistency check against archive pl_orbsmax only.",
    }

    # --- Habitable-zone classification ---
    # Requires incident_flux_calc and st_teff
    mask = df["incident_flux_calc"].notna() & df["st_teff"].notna()
    hz_status, hz_inner, hz_outer = compute_hz_inner_outer(
        df.loc[mask, "incident_flux_calc"], df.loc[mask, "st_teff"]
    )
    df.loc[mask, "hz_status"] = hz_status
    df.loc[mask, "hz_inner_s_eff"] = hz_inner
    df.loc[mask, "hz_outer_s_eff"] = hz_outer
    n_hz = int(mask.sum())
    feature_report["hz_status"] = {
        "formula": "Kopparapu et al. (2013) conservative HZ: [runaway greenhouse, maximum greenhouse]",
        "inputs": ["incident_flux_calc", "st_teff"],
        "computed_count": n_hz,
        "missing_count": int(len(df) - n_hz),
        "assumptions": "2600 K <= T_eff <= 7200 K; analytical fit.",
        "limitations": "Does not account for atmospheric composition.",
        "note": "Inside HZ != habitable; see project scope limitations.",
    }

    # Count features per row (how many derived features available)
    derived_cols = [
        "st_luminosity", "incident_flux_calc", "pl_eqt_calc",
        "planet_density", "surface_gravity", "a_kepler", "hz_status",
    ]
    available_cols = [c for c in derived_cols if c in df.columns]
    df["n_derived_features"] = df[available_cols].notna().sum(axis=1)

    feature_report["summary"] = {
        "total_records": len(df),
        "derived_features": derived_cols,
        "records_with_at_least_one_feature": int((df["n_derived_features"] > 0).sum()),
        "records_with_all_features": int((df["n_derived_features"] == len(derived_cols)).sum()),
    }

    return df, feature_report


def save_feature_report(feature_report, path=REPORT_DIR / "feature_engineering_report.json"):
    import json
    with open(path, "w", encoding="utf-8") as f:
        json.dump(feature_report, f, indent=2)
    return path


if __name__ == "__main__":
    print("=== NxtLife Feature Engineering ===")
    df, report = engineer_features()

    print(f"\nTotal records: {len(df)}")
    print(f"Derived features: {report['summary']['derived_features']}")
    print(f"Records with >= 1 derived feature: {report['summary']['records_with_at_least_one_feature']}")
    print(f"Records with all features: {report['summary']['records_with_all_features']}")

    print("\nFeature computation summary:")
    for feat, info in report.items():
        if feat == "summary":
            continue
        print(
            f"  {feat:25s} computed={info['computed_count']:5d} "
            f"missing={info['missing_count']:5d}"
        )

    df.to_csv(OUTPUT_PATH, index=False)
    save_feature_report(report)

    print(f"\nFeature dataset saved to: {OUTPUT_PATH}")
    print(f"Feature report saved to: {REPORT_DIR / 'feature_engineering_report.json'}")