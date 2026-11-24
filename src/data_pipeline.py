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
    """Load, validate, and clean synthetic outage report data from CSV.

    TODO (Sherwin): Complete the data cleaning steps below:
      1. Drop rows missing latitude, longitude, or service_zone:
         df = df.dropna(subset=["latitude", "longitude", "service_zone"])
      2. Convert latitude and longitude to numeric floats:
         df["latitude"] = pd.to_numeric(df["latitude"], errors="coerce")
         df["longitude"] = pd.to_numeric(df["longitude"], errors="coerce")
      3. Convert timestamp to Pandas datetime objects:
         df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
      4. Fill any missing customers_affected values with 1 and convert to int:
         df["customers_affected"] = df["customers_affected"].fillna(1).astype(int)
      5. Return the cleaned DataFrame.
    """
    df = pd.read_csv(csv_path)

    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        raise ValueError(
            f"Missing required column(s) in {csv_path}: {', '.join(missing_cols)}"
        )

    # Skeleton pass-through until Sherwin implements full cleaning/coercion.
    return df


def run_fixed_distance_baseline(
    df: pd.DataFrame,
    grid_size_degrees: float = 0.015,
) -> pd.DataFrame:
    """Group reports into a simple non-AI fixed-distance grid baseline.

    Adds a ``baseline_label`` column where isolated grid cells (count < 2)
    are marked ``-1`` and grouped cells receive integer IDs ``0, 1, 2...``.

    TODO (Sherwin): Implement the fixed-distance grid grouper:
      - lat_bin = (baseline_df["latitude"] / grid_size_degrees).round().astype(int)
      - lon_bin = (baseline_df["longitude"] / grid_size_degrees).round().astype(int)
      - grid_keys = lat_bin.astype(str) + "_" + lon_bin.astype(str)
      - Mark grid cells with only 1 report as -1; map cells with >= 2 reports
        to integer group IDs 0, 1, 2...
    """
    baseline_df = df.copy()
    # Skeleton stub: preserve expected schema without crashing on empty or raw data.
    baseline_df["baseline_label"] = pd.Series(-1, index=baseline_df.index, dtype=int)
    return baseline_df
