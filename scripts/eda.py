"""EDA visualizations for NxtLife exoplanet dataset.

All logic lives in functions; execution is guarded under
``if __name__ == "__main__":`` so importing this module does not
trigger side effects (e.g., reading CSVs or saving plots).
"""

import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "exoplanets_cleaned.csv"
REPORT_DIR = BASE_DIR / "reports"
FIGURE_DIR = REPORT_DIR / "figures"

NUMERIC_COLUMNS = [
    "pl_orbper",
    "pl_orbsmax",
    "pl_rade",
    "pl_bmasse",
    "pl_orbeccen",
    "pl_insol",
    "pl_eqt",
    "st_teff",
    "st_rad",
    "st_mass",
]


def load_data(path=DATA_PATH):
    """Load the cleaned dataset."""
    return pd.read_csv(path)


def ensure_numeric(df, cols=None):
    """Coerce specified columns to numeric, non-destructively."""
    cols = cols or NUMERIC_COLUMNS
    df = df.copy()
    available = [c for c in cols if c in df.columns]
    df[available] = df[available].apply(pd.to_numeric, errors="coerce")
    return df


def save_fig(path, tight=True, dpi=150):
    """Save figure and close."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(path, dpi=dpi)
    plt.close()


def plot_radius_distribution(df, fig_dir=FIGURE_DIR):
    """Plot histogram of planet radii."""
    fig_dir.mkdir(parents=True, exist_ok=True)
    radius_data = df["pl_rade"].dropna()
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.hist(radius_data, bins=30, edgecolor="black")
    ax.set_xlabel("Planet Radius (Earth Radii)")
    ax.set_ylabel("Number of Planets")
    ax.set_title("Distribution of Exoplanet Radii")
    save_fig(fig_dir / "planet_radius_distribution.png")
    plt.close()


def plot_mass_vs_radius(df, fig_dir=FIGURE_DIR):
    """Plot planet mass vs radius (log-log)."""
    fig_dir.mkdir(parents=True, exist_ok=True)
    mass_radius = df.dropna(subset=["pl_rade", "pl_bmasse"])
    mass_radius = mass_radius[(mass_radius["pl_rade"] > 0) & (mass_radius["pl_bmasse"] > 0)]

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.scatter(mass_radius["pl_rade"], mass_radius["pl_bmasse"], alpha=0.6)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Planet Radius (Earth Radii)")
    ax.set_ylabel("Planet Mass (Earth Masses)")
    ax.set_title("Planet Mass vs Radius")
    save_fig(fig_dir / "mass_vs_radius.png")


def plot_orbital_period_distribution(df, fig_dir=FIGURE_DIR):
    """Plot histogram of orbital periods."""
    fig_dir.mkdir(parents=True, exist_ok=True)
    period_data = df["pl_orbper"].dropna()
    period_data = period_data[period_data > 0]

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.hist(period_data, bins=30, edgecolor="black")
    ax.set_xscale("log")
    ax.set_xlabel("Orbital Period (Days)")
    ax.set_ylabel("Number of Planets")
    ax.set_title("Distribution of Orbital Periods")
    save_fig(fig_dir / "orbital_period_distribution.png")


def plot_stellar_vs_planet_temp(df, fig_dir=FIGURE_DIR):
    """Plot stellar temperature vs planet equilibrium temperature."""
    fig_dir.mkdir(parents=True, exist_ok=True)
    stellar_data = df.dropna(subset=["st_teff", "pl_eqt"])

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.scatter(stellar_data["st_teff"], stellar_data["pl_eqt"], alpha=0.6)
    ax.set_xlabel("Host Star Temperature (Kelvin)")
    ax.set_ylabel("Planet Equilibrium Temperature (Kelvin)")
    ax.set_title("Stellar Temperature vs Planet Equilibrium Temperature")
    save_fig(fig_dir / "stellar_vs_planet_temperature.png")


def plot_discovery_methods(df, top_n=10, fig_dir=FIGURE_DIR):
    """Plot top discovery methods bar chart."""
    fig_dir.mkdir(parents=True, exist_ok=True)
    method_counts = df["discoverymethod"].value_counts().head(top_n)

    fig, ax = plt.subplots(figsize=(12, 6))
    method_counts.plot(kind="bar", ax=ax)
    ax.set_xlabel("Discovery Method")
    ax.set_ylabel("Number of Planets")
    ax.set_title("Top {} Exoplanet Discovery Methods".format(top_n))
    ax.tick_params(axis="x", rotation=45)
    save_fig(fig_dir / "discovery_methods.png")


def plot_correlation_matrix(df, numeric_cols=None, fig_dir=FIGURE_DIR):
    """Plot feature correlation matrix heatmap."""
    fig_dir.mkdir(parents=True, exist_ok=True)
    numeric_cols = numeric_cols or [
        c for c in NUMERIC_COLUMNS if c in df.columns
    ]
    corr = df[numeric_cols].corr()

    fig, ax = plt.subplots(figsize=(12, 9))
    image = ax.imshow(corr, cmap="coolwarm", vmin=-1, vmax=1)
    ax.set_xticks(range(len(corr.columns)))
    ax.set_yticks(range(len(corr.columns)))
    ax.set_xticklabels(corr.columns, rotation=90)
    ax.set_yticklabels(corr.columns)
    ax.set_title("Exoplanet Feature Correlation Matrix")
    fig.colorbar(image, ax=ax, label="Correlation")
    save_fig(fig_dir / "correlation_matrix.png")


def run_all_eda(path=DATA_PATH, top_n=10):
    """Run full EDA pipeline and save all visualizations."""
    df = load_data(path)
    df = ensure_numeric(df)

    print("Dataset Shape:", df.shape)
    print("\nStatistical Summary:")
    print(df[NUMERIC_COLUMNS].describe())

    df[NUMERIC_COLUMNS].describe().transpose().to_csv(
        Path(__file__).resolve().parent.parent / "reports" / "eda_statistics.csv"
    )

    plot_radius_distribution(df)
    plot_mass_vs_radius(df)
    plot_orbital_period_distribution(df)
    plot_stellar_vs_planet_temp(df)
    plot_discovery_methods(df, top_n=top_n)
    plot_correlation_matrix(df)

    print("\nEDA COMPLETED")
    print("\nGenerated Visualizations:")

    for p in sorted(FIGURE_DIR.iterdir()):
        print(p.name)

    print("\nReports saved in:", Path(__file__).resolve().parent.parent / "reports")


if __name__ == "__main__":
    run_all_eda()
