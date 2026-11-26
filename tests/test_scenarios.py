"""Automated End-to-End Test Scenarios & Backup CSV Generator (Owner: Sonya)."""

from pathlib import Path
import sys

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.clustering import run_dbscan_clustering  # noqa: E402
from src.data_pipeline import (  # noqa: E402
    load_and_validate_data,
    run_fixed_distance_baseline,
)
from src.evaluation import evaluate_models  # noqa: E402
from src.priority_rules import PRIORITY_ORDER, build_priority_queue  # noqa: E402

DATA_PATH = PROJECT_ROOT / "data" / "synthetic_outage_reports.csv"
BACKUP_PATH = PROJECT_ROOT / "data" / "final_clustered_backup.csv"


def run_scenario_1_normal_load(raw_df: pd.DataFrame) -> pd.DataFrame:
    """Scenario 1: Normal storm load with default DBSCAN params (eps_km=0.8, min_samples=3)."""
    baseline_df = run_fixed_distance_baseline(raw_df)
    clustered_df = run_dbscan_clustering(baseline_df, eps_km=0.8, min_samples=3)
    priority_df = build_priority_queue(clustered_df)
    eval_results = evaluate_models(clustered_df)

    incident_count = len(
        [c for c in clustered_df["cluster_label"].unique() if c != -1]
    )
    noise_rows = clustered_df[clustered_df["incident_id"] == "NOISE"]
    noise_correct = int((noise_rows["cluster_label"] == -1).sum())

    print(
        f"[Scenario 1] Rows={len(clustered_df)}, Clusters={incident_count}, "
        f"NoiseCorrect={noise_correct}/{len(noise_rows)}, "
        f"PriorityRows={len(priority_df)}, Eval={eval_results}"
    )

    assert 4 <= incident_count <= 8, (
        f"Expected 4..8 incidents in Scenario 1, got {incident_count}"
    )
    assert noise_correct == len(noise_rows), (
        f"Expected all {len(noise_rows)} NOISE rows to be labeled -1, got {noise_correct}"
    )
    assert len(priority_df) == incident_count, (
        f"Priority queue rows ({len(priority_df)}) must match cluster count ({incident_count})"
    )

    # Verify priority queue sorting: HIGH -> MEDIUM -> REVIEW.
    ranks = [PRIORITY_ORDER[level] for level in priority_df["priority_level"]]
    assert ranks == sorted(ranks), (
        f"Priority queue is not sorted HIGH -> MEDIUM -> REVIEW: {priority_df['priority_level'].tolist()}"
    )
    assert eval_results["dbscan_agreement_pct"] >= eval_results["baseline_agreement_pct"], (
        f"Expected DBSCAN ({eval_results['dbscan_agreement_pct']}%) >= "
        f"Baseline ({eval_results['baseline_agreement_pct']}%)"
    )

    return clustered_df


def run_scenario_2_tight_radius(raw_df: pd.DataFrame) -> pd.DataFrame:
    """Scenario 2: Over-tight radius risk test (eps_km=0.1)."""
    clustered_df = run_dbscan_clustering(raw_df, eps_km=0.1, min_samples=3)
    noise_count = int((clustered_df["cluster_label"] == -1).sum())
    print(
        f"[Scenario 2] Tight radius (eps_km=0.1): Unclustered/Noise rows = "
        f"{noise_count}/{len(clustered_df)}"
    )
    assert noise_count > int((raw_df["incident_id"] == "NOISE").sum()), (
        "Expected over-tight radius (eps_km=0.1) to leave extra reports unclustered"
    )
    return clustered_df


def run_scenario_3_save_backup(scenario_1_df: pd.DataFrame) -> None:
    """Scenario 3: Save mandatory backup CSV to data/final_clustered_backup.csv."""
    scenario_1_df.to_csv(BACKUP_PATH, index=False)
    reloaded = pd.read_csv(BACKUP_PATH)
    required_backup_cols = {
        "report_id",
        "timestamp",
        "latitude",
        "longitude",
        "service_zone",
        "description",
        "customers_affected",
        "incident_id",
        "baseline_label",
        "cluster_label",
        "possible_incident_name",
    }
    missing = required_backup_cols - set(reloaded.columns)
    assert not missing, f"Backup CSV missing columns: {missing}"
    assert len(reloaded) == len(scenario_1_df), (
        f"Backup row mismatch: expected {len(scenario_1_df)}, got {len(reloaded)}"
    )
    print(
        f"[Scenario 3] Saved & verified {len(reloaded)} rows in {BACKUP_PATH}"
    )


def main() -> None:
    raw_df = load_and_validate_data(str(DATA_PATH))
    assert not raw_df.empty, f"Dataset at {DATA_PATH} is empty!"

    scenario_1_df = run_scenario_1_normal_load(raw_df)
    run_scenario_2_tight_radius(raw_df)
    run_scenario_3_save_backup(scenario_1_df)
    print("[PASS] All 3 end-to-end scenarios passed successfully!")


if __name__ == "__main__":
    main()
