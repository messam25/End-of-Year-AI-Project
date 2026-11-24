"""Automated End-to-End Test Scenarios & Backup CSV Generator (Owner: Sonya)."""

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.clustering import run_dbscan_clustering  # noqa: E402
from src.data_pipeline import (  # noqa: E402
    load_and_validate_data,
    run_fixed_distance_baseline,
)
from src.evaluation import evaluate_models  # noqa: E402
from src.priority_rules import build_priority_queue  # noqa: E402

DATA_PATH = PROJECT_ROOT / "data" / "synthetic_outage_reports.csv"
BACKUP_PATH = PROJECT_ROOT / "data" / "final_clustered_backup.csv"


def run_scenario_1_normal_load(raw_df):
    """Scenario 1: Normal storm load with default DBSCAN params (eps_km=0.8, min_samples=3)."""
    baseline_df = run_fixed_distance_baseline(raw_df)
    clustered_df = run_dbscan_clustering(baseline_df, eps_km=0.8, min_samples=3)
    priority_df = build_priority_queue(clustered_df)
    eval_results = evaluate_models(clustered_df)

    incident_count = len(
        [c for c in clustered_df["cluster_label"].unique() if c != -1]
    )
    print(
        f"[Scenario 1] Rows={len(clustered_df)}, Clusters={incident_count}, "
        f"PriorityRows={len(priority_df)}, Eval={eval_results}"
    )
    # TODO (Sonya): Once Javoy's 84-row dataset and Jovaughn's DBSCAN are implemented,
    # assert 4 <= incident_count <= 8 and verify isolated NOISE points get -1.
    return clustered_df


def run_scenario_2_tight_radius(raw_df):
    """Scenario 2: Over-tight radius risk test (eps_km=0.1)."""
    clustered_df = run_dbscan_clustering(raw_df, eps_km=0.1, min_samples=3)
    noise_count = int((clustered_df["cluster_label"] == -1).sum())
    print(
        f"[Scenario 2] Tight radius (eps_km=0.1): Unclustered/Noise rows = "
        f"{noise_count}/{len(clustered_df)}"
    )
    # TODO (Sonya): Assert most reports become unclustered (-1) under eps_km=0.1.
    return clustered_df


def run_scenario_3_save_backup(scenario_1_df) -> None:
    """Scenario 3: Save mandatory backup CSV to data/final_clustered_backup.csv."""
    # TODO (Sonya): Save live Scenario 1 clustered DataFrame once dataset is populated:
    # scenario_1_df.to_csv(BACKUP_PATH, index=False)
    scenario_1_df.to_csv(BACKUP_PATH, index=False)
    print(f"[Scenario 3] Saved backup CSV schema/output to {BACKUP_PATH}")


def main() -> None:
    raw_df = load_and_validate_data(str(DATA_PATH))
    if raw_df.empty:
        print(
            "[Skeleton Check] All module imports and pipeline routing succeeded. "
            "Dataset currently has 0 data rows; scenario assertions are pending "
            "Javoy's dataset and team module implementations."
        )
        baseline_df = run_fixed_distance_baseline(raw_df)
        clustered_df = run_dbscan_clustering(baseline_df, eps_km=0.8, min_samples=3)
        priority_df = build_priority_queue(clustered_df)
        eval_results = evaluate_models(clustered_df)
        print(
            f"[Skeleton Check] Pipeline outputs -> "
            f"clustered_cols={list(clustered_df.columns)}, "
            f"priority_cols={list(priority_df.columns)}, eval={eval_results}"
        )
        return

    scenario_1_df = run_scenario_1_normal_load(raw_df)
    run_scenario_2_tight_radius(raw_df)
    run_scenario_3_save_backup(scenario_1_df)


if __name__ == "__main__":
    main()
