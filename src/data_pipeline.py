"""Python Data Pipeline, Validation & Fixed-Distance Baseline (Owner: Sherwin)."""

import numpy as np
import pandas as pd

REQUIRED_COLUMNS = [
    "report_id",
    "timestamp",
    "latitude",
    "longitude",
    "service_zone",
    "description",
    "customers_affected",
    "incident_id",
]


def load_and_validate_data(
    csv_path: str = "data/synthetic_outage_reports.csv",
) -> pd.DataFrame:
    """Load, validate, and clean synthetic outage report data from CSV."""
    df = pd.read_csv(csv_path)

    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        raise ValueError(
            f"Missing required column(s) in {csv_path}: {', '.join(missing_cols)}"
        )

    if df.empty:
        return df

    # 1. Drop rows missing critical location or zone fields.
    df = df.dropna(subset=["latitude", "longitude", "service_zone"]).copy()

    # 2. Convert latitude and longitude to numeric floats and drop non-numeric rows.
    df["latitude"] = pd.to_numeric(df["latitude"], errors="coerce")
    df["longitude"] = pd.to_numeric(df["longitude"], errors="coerce")
    df = df.dropna(subset=["latitude", "longitude"]).copy()

    # 3. Convert timestamp strings to Pandas datetime objects.
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")

    # 4. Fill missing customers_affected with 1 and convert to integer.
    df["customers_affected"] = (
        pd.to_numeric(df["customers_affected"], errors="coerce")
        .fillna(1)
        .astype(int)
    )

    # Ensure descriptions and zones are clean strings.
    df["description"] = df["description"].fillna("").astype(str)
    df["service_zone"] = df["service_zone"].astype(str).str.strip()

    return df.reset_index(drop=True)


def run_fixed_distance_baseline(
    df: pd.DataFrame,
    grid_size_degrees: float = 0.015,
) -> pd.DataFrame:
    """Group reports into a simple non-AI fixed-distance grid baseline.

    Rounds latitude and longitude to fixed grid squares of ``grid_size_degrees``.
    Grid cells with only 1 report are labeled ``-1`` (unclustered), while cells
    with 2+ reports receive sequential group IDs ``0, 1, 2...``.
    """
    baseline_df = df.copy()

    if baseline_df.empty:
        baseline_df["baseline_label"] = pd.Series(dtype=int)
        return baseline_df

    lat_bin = (baseline_df["latitude"] / grid_size_degrees).round().astype(int)
    lon_bin = (baseline_df["longitude"] / grid_size_degrees).round().astype(int)
    grid_keys = lat_bin.astype(str) + "_" + lon_bin.astype(str)

    counts = grid_keys.map(grid_keys.value_counts())
    baseline_df["baseline_label"] = -1

    valid_cells = grid_keys[counts >= 2].unique()
    cell_to_id = {cell: idx for idx, cell in enumerate(valid_cells)}
    baseline_df.loc[counts >= 2, "baseline_label"] = (
        grid_keys[counts >= 2].map(cell_to_id).astype(int)
    )

    return baseline_df
