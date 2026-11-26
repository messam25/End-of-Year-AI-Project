"""AI vs. Baseline Evaluation Module (Owner: Tia)."""

import pandas as pd

# Installed via: pip install -r requirements.txt
try:
    from sklearn.metrics import adjusted_rand_score, v_measure_score
except ImportError:
    adjusted_rand_score = None
    v_measure_score = None


def calculate_cluster_agreement(
    df: pd.DataFrame,
    predicted_col: str,
    truth_col: str = "incident_id",
) -> float:
    """Calculate percentage of reports matching ground-truth incidents via majority vote.

    - For ``NOISE`` ground-truth rows, counts how many were labeled ``-1``.
    - For each real ``incident_id``, finds the majority non-noise predicted cluster
      (without reusing an already-claimed cluster) and counts matching rows.
    """
    if df.empty or predicted_col not in df.columns or truth_col not in df.columns:
        return 0.0

    correct_count = 0
    used_clusters = set()

    # 1. Check noise reports first.
    noise_rows = df[df[truth_col] == "NOISE"]
    correct_count += int((noise_rows[predicted_col] == -1).sum())

    # 2. Check each real incident group.
    real_incidents = [inc for inc in df[truth_col].unique() if inc != "NOISE"]
    for inc in real_incidents:
        inc_rows = df[df[truth_col] == inc]
        valid_preds = inc_rows[inc_rows[predicted_col] != -1][predicted_col]
        if len(valid_preds) > 0:
            majority_cluster = valid_preds.mode().iloc[0]
            if majority_cluster not in used_clusters:
                used_clusters.add(majority_cluster)
                correct_count += int((inc_rows[predicted_col] == majority_cluster).sum())

    agreement_pct = round((correct_count / len(df)) * 100, 1)
    return agreement_pct


def evaluate_models(df: pd.DataFrame) -> dict:
    """Compare DBSCAN ('cluster_label') against Fixed-Distance Baseline ('baseline_label')."""
    dbscan_pct = calculate_cluster_agreement(df, predicted_col="cluster_label")
    baseline_pct = calculate_cluster_agreement(df, predicted_col="baseline_label")
    improvement_pct = round(dbscan_pct - baseline_pct, 1)

    results = {
        "dbscan_agreement_pct": dbscan_pct,
        "baseline_agreement_pct": baseline_pct,
        "improvement_pct": improvement_pct,
    }

    # Include scikit-learn clustering metrics (ARI & V-Measure) when available.
    if (
        not df.empty
        and adjusted_rand_score is not None
        and v_measure_score is not None
        and {"incident_id", "cluster_label", "baseline_label"}.issubset(df.columns)
    ):
        truth_labels = df["incident_id"].astype(str)
        results["dbscan_ari"] = round(
            float(adjusted_rand_score(truth_labels, df["cluster_label"])), 3
        )
        results["baseline_ari"] = round(
            float(adjusted_rand_score(truth_labels, df["baseline_label"])), 3
        )
        results["dbscan_v_measure"] = round(
            float(v_measure_score(truth_labels, df["cluster_label"])), 3
        )
        results["baseline_v_measure"] = round(
            float(v_measure_score(truth_labels, df["baseline_label"])), 3
        )

    return results
