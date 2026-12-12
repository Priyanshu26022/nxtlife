import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "exoplanets_cleaned.csv"
REPORT_DIR = BASE_DIR / "reports"
FIGURE_DIR = REPORT_DIR / "figures"

FIGURE_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(DATA_PATH)

numeric_columns = [
    "pl_orbper",
    "pl_orbsmax",
    "pl_rade",
    "pl_bmasse",
    "pl_orbeccen",
    "pl_insol",
    "pl_eqt",
    "st_teff",
    "st_rad",
    "st_mass"
]

available_columns = [
    col for col in numeric_columns if col in df.columns
]

df[available_columns] = df[available_columns].apply(
    pd.to_numeric, errors="coerce"
)

print("Dataset Shape:", df.shape)

print("\nStatistical Summary:")
print(df[available_columns].describe())

df[available_columns].describe().transpose().to_csv(
    REPORT_DIR / "eda_statistics.csv"
)

fig, ax = plt.subplots(figsize=(10, 6))

radius_data = df["pl_rade"].dropna()

ax.hist(radius_data, bins=30, edgecolor="black")
ax.set_xlabel("Planet Radius (Earth Radii)")
ax.set_ylabel("Number of Planets")
ax.set_title("Distribution of Exoplanet Radii")

plt.tight_layout()
plt.savefig(FIGURE_DIR / "planet_radius_distribution.png")
plt.close()

mass_radius = df.dropna(subset=["pl_rade", "pl_bmasse"])

mass_radius = mass_radius[
    (mass_radius["pl_rade"] > 0) &
    (mass_radius["pl_bmasse"] > 0)
]

fig, ax = plt.subplots(figsize=(10, 6))

ax.scatter(
    mass_radius["pl_rade"],
    mass_radius["pl_bmasse"],
    alpha=0.6
)

ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xlabel("Planet Radius (Earth Radii)")
ax.set_ylabel("Planet Mass (Earth Masses)")
ax.set_title("Planet Mass vs Radius")

plt.tight_layout()
plt.savefig(FIGURE_DIR / "mass_vs_radius.png")
plt.close()

period_data = df["pl_orbper"].dropna()
period_data = period_data[period_data > 0]

fig, ax = plt.subplots(figsize=(10, 6))

ax.hist(period_data, bins=30, edgecolor="black")
ax.set_xscale("log")
ax.set_xlabel("Orbital Period (Days)")
ax.set_ylabel("Number of Planets")
ax.set_title("Distribution of Orbital Periods")

plt.tight_layout()
plt.savefig(FIGURE_DIR / "orbital_period_distribution.png")
plt.close()

stellar_data = df.dropna(subset=["st_teff", "pl_eqt"])

fig, ax = plt.subplots(figsize=(10, 6))

ax.scatter(
    stellar_data["st_teff"],
    stellar_data["pl_eqt"],
    alpha=0.6
)

ax.set_xlabel("Host Star Temperature (Kelvin)")
ax.set_ylabel("Planet Equilibrium Temperature (Kelvin)")
ax.set_title("Stellar Temperature vs Planet Equilibrium Temperature")

plt.tight_layout()
plt.savefig(FIGURE_DIR / "stellar_vs_planet_temperature.png")
plt.close()

method_counts = df["discoverymethod"].value_counts().head(10)

fig, ax = plt.subplots(figsize=(12, 6))

method_counts.plot(kind="bar", ax=ax)

ax.set_xlabel("Discovery Method")
ax.set_ylabel("Number of Planets")
ax.set_title("Top 10 Exoplanet Discovery Methods")
ax.tick_params(axis="x", rotation=45)

plt.tight_layout()
plt.savefig(FIGURE_DIR / "discovery_methods.png")
plt.close()

correlation = df[available_columns].corr()

fig, ax = plt.subplots(figsize=(12, 9))

image = ax.imshow(correlation, cmap="coolwarm", vmin=-1, vmax=1)

ax.set_xticks(range(len(correlation.columns)))
ax.set_yticks(range(len(correlation.columns)))

ax.set_xticklabels(correlation.columns, rotation=90)
ax.set_yticklabels(correlation.columns)

ax.set_title("Exoplanet Feature Correlation Matrix")

fig.colorbar(image, ax=ax, label="Correlation")

plt.tight_layout()
plt.savefig(FIGURE_DIR / "correlation_matrix.png")
plt.close()

print("\nEDA COMPLETED")
print("\nGenerated Visualizations:")

for file in FIGURE_DIR.iterdir():
    print(file.name)

print("\nReports saved in:", REPORT_DIR)