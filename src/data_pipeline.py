"""Python Data Pipeline, Validation, Stress-Test Generator & Fixed-Distance Baseline (Owner: Sherwin)."""

from datetime import datetime, timedelta
from pathlib import Path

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


def _clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Clean and normalize validated outage report columns."""
    if df.empty:
        return df

    cleaned = df.dropna(subset=["latitude", "longitude", "service_zone"]).copy()
    cleaned["latitude"] = pd.to_numeric(cleaned["latitude"], errors="coerce")
    cleaned["longitude"] = pd.to_numeric(cleaned["longitude"], errors="coerce")
    cleaned = cleaned.dropna(subset=["latitude", "longitude"]).copy()

    cleaned["timestamp"] = pd.to_datetime(cleaned["timestamp"], errors="coerce")
    cleaned["customers_affected"] = (
        pd.to_numeric(cleaned["customers_affected"], errors="coerce")
        .fillna(1)
        .astype(int)
    )
    cleaned["description"] = cleaned["description"].fillna("").astype(str)
    cleaned["service_zone"] = cleaned["service_zone"].astype(str).str.strip()
    return cleaned.reset_index(drop=True)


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

    return _clean_dataframe(df)


def load_data_with_backup(
    csv_path: str = "data/synthetic_outage_reports.csv",
    backup_path: str = "data/final_clustered_backup.csv",
    force_backup: bool = False,
) -> tuple[pd.DataFrame, bool]:
    """Load primary CSV with automatic offline fallback to the backup CSV.

    Returns ``(df, used_backup)`` so the UI can display a clear status banner
    when running from the backup snapshot.
    """
    if not force_backup and Path(csv_path).exists():
        try:
            df = load_and_validate_data(csv_path)
            if not df.empty:
                return df, False
        except (OSError, ValueError):
            pass

    backup_df = load_and_validate_data(backup_path)
    return backup_df, True


def build_stress_test_dataset(base_df: pd.DataFrame, seed: int = 101) -> pd.DataFrame:
    """Create a realistic noisy/overlapping storm stress-test dataset.

    Adds GPS jitter, a MEDIUM-tier cluster, a REVIEW-tier cluster, a delayed
    repeat outage (90 min later near INC_01, separable via time_window_minutes),
    and drifting edge-case points so evaluation honestly shows realistic limits.
    """
    rng = np.random.default_rng(seed)
    df = base_df[REQUIRED_COLUMNS].copy()

    # Add modest GPS jitter (+- ~220m) to existing reports to simulate noisy phones.
    df["latitude"] = df["latitude"] + rng.uniform(-0.0020, 0.0020, size=len(df))
    df["longitude"] = df["longitude"] + rng.uniform(-0.0020, 0.0020, size=len(df))

    extra_rows = []
    next_id = len(df) + 1

    # 1. MEDIUM-priority incident (5 reports, ~95 customers, no critical keywords)
    medium_start = datetime(2026, 11, 17, 9, 25, 0)
    medium_descs = [
        "Street lights flickered and went dark",
        "Power out on side road",
        "Brief blackout in townhouse complex",
        "Electricity dropped across several homes",
        "No power on local feeder branch",
    ]
    for i in range(5):
        extra_rows.append(
            {
                "report_id": f"REP_{next_id:03d}",
                "timestamp": medium_start + timedelta(minutes=i * 3),
                "latitude": round(18.0215 + float(rng.uniform(-0.0012, 0.0012)), 6),
                "longitude": round(-76.8190 + float(rng.uniform(-0.0012, 0.0012)), 6),
                "service_zone": "Synthetic Zone B",
                "description": medium_descs[i],
                "customers_affected": 19,
                "incident_id": "INC_07",
            }
        )
        next_id += 1

    # 2. REVIEW-priority incident (3 reports, ~27 customers, no critical keywords)
    review_start = datetime(2026, 11, 17, 9, 50, 0)
    review_descs = [
        "Small lane lost power",
        "Three houses dark on dead-end street",
        "Local drop wire outage reported",
    ]
    for i in range(3):
        extra_rows.append(
            {
                "report_id": f"REP_{next_id:03d}",
                "timestamp": review_start + timedelta(minutes=i * 4),
                "latitude": round(17.9945 + float(rng.uniform(-0.0010, 0.0010)), 6),
                "longitude": round(-76.8215 + float(rng.uniform(-0.0010, 0.0010)), 6),
                "service_zone": "Synthetic Zone C",
                "description": review_descs[i],
                "customers_affected": 9,
                "incident_id": "INC_08",
            }
        )
        next_id += 1

    # 3. Delayed repeat outage near INC_01 (90 min later) — merged without a
    #    time window, cleanly separated when time_window_minutes <= 60!
    delayed_start = datetime(2026, 11, 17, 10, 50, 0)
    delayed_descs = [
        "Second outage hit the avenue after restoration",
        "Power tripped again on same feeder",
        "Lights went back out near main square",
        "Secondary breaker fault reported on street",
    ]
    for i in range(4):
        extra_rows.append(
            {
                "report_id": f"REP_{next_id:03d}",
                "timestamp": delayed_start + timedelta(minutes=i * 3),
                "latitude": round(18.0132 + float(rng.uniform(-0.0010, 0.0010)), 6),
                "longitude": round(-76.7915 + float(rng.uniform(-0.0010, 0.0010)), 6),
                "service_zone": "Synthetic Zone A",
                "description": delayed_descs[i],
                "customers_affected": 16,
                "incident_id": "INC_09",
            }
        )
        next_id += 1

    # 4. Two drifted GPS edge-case reports belonging to INC_03 & INC_05
    extra_rows.extend(
        [
            {
                "report_id": f"REP_{next_id:03d}",
                "timestamp": datetime(2026, 11, 17, 9, 31, 0),
                "latitude": 18.0138,
                "longitude": -76.7572,
                "service_zone": "Synthetic Zone B",
                "description": "Inaccurate mobile GPS pin from commercial strip",
                "customers_affected": 12,
                "incident_id": "INC_03",
            },
            {
                "report_id": f"REP_{next_id + 1:03d}",
                "timestamp": datetime(2026, 11, 17, 9, 52, 0),
                "latitude": 18.0495,
                "longitude": -76.8205,
                "service_zone": "Synthetic Zone C",
                "description": "Weak GPS signal report from hillside edge",
                "customers_affected": 8,
                "incident_id": "INC_05",
            },
        ]
    )

    combined = pd.concat([df, pd.DataFrame(extra_rows)], ignore_index=True)
    return _clean_dataframe(combined)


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
