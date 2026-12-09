"""AI vs. Baseline Evaluation Module with Error Breakdown (Owner: Tia)."""

import pandas as pd

# Installed via: pip install -r requirements.txt
try:
    from sklearn.metrics import adjusted_rand_score, v_measure_score
except ImportError:
    adjusted_rand_score = None
    v_measure_score = None


def _analyze_predictions(
    df: pd.DataFrame,
    predicted_col: str,
    truth_col: str = "incident_id",
) -> dict:
    """Compute majority-vote agreement and detailed error breakdown against ground truth."""
    if df.empty or predicted_col not in df.columns or truth_col not in df.columns:
        return {
            "agreement_pct": 0.0,
            "correct_reports": 0,
            "total_reports": 0,
            "missed_as_noise": 0,
            "split_or_merged": 0,
            "false_alarm_noise": 0,
        }

    # Evaluate only rows that carry known ground-truth labels (live-injected rows
    # without ground truth may have 'LIVE_SIM' or NaN, or match if labeled).
    eval_df = df[df[truth_col].notna()].copy()
    if eval_df.empty:
        return {
            "agreement_pct": 0.0,
            "correct_reports": 0,
            "total_reports": 0,
            "missed_as_noise": 0,
            "split_or_merged": 0,
            "false_alarm_noise": 0,
        }

    correct_count = 0
    missed_as_noise = 0
    split_or_merged = 0
    used_clusters = set()

    # 1. Check noise reports first.
    noise_rows = eval_df[eval_df[truth_col] == "NOISE"]
    noise_correct = int((noise_rows[predicted_col] == -1).sum())
    false_alarm_noise = int(len(noise_rows) - noise_correct)
    correct_count += noise_correct

    # 2. Check each real incident group (largest incidents claim their majority cluster first).
    real_incidents = (
        eval_df[eval_df[truth_col] != "NOISE"][truth_col]
        .value_counts()
        .index.tolist()
    )
    for inc in real_incidents:
        inc_rows = eval_df[eval_df[truth_col] == inc]
        missed_here = int((inc_rows[predicted_col] == -1).sum())
        missed_as_noise += missed_here

        valid_preds = inc_rows[inc_rows[predicted_col] != -1][predicted_col]
        if len(valid_preds) > 0:
            majority_cluster = valid_preds.mode().iloc[0]
            if majority_cluster not in used_clusters:
                used_clusters.add(majority_cluster)
                matched_here = int((inc_rows[predicted_col] == majority_cluster).sum())
                correct_count += matched_here
                split_or_merged += int(len(valid_preds) - matched_here)
            else:
                # Entire incident was merged into a cluster already claimed by a larger incident.
                split_or_merged += int(len(valid_preds))

    agreement_pct = round((correct_count / len(eval_df)) * 100, 1)
    return {
        "agreement_pct": agreement_pct,
        "correct_reports": correct_count,
        "total_reports": int(len(eval_df)),
        "missed_as_noise": missed_as_noise,
        "split_or_merged": split_or_merged,
        "false_alarm_noise": false_alarm_noise,
    }


def calculate_cluster_agreement(
    df: pd.DataFrame,
    predicted_col: str,
    truth_col: str = "incident_id",
) -> float:
    """Calculate percentage of reports matching ground-truth incidents via majority vote."""
    return _analyze_predictions(df, predicted_col=predicted_col, truth_col=truth_col)[
        "agreement_pct"
    ]


def evaluate_models(df: pd.DataFrame) -> dict:
    """Compare DBSCAN ('cluster_label') against Fixed-Distance Baseline ('baseline_label')."""
    dbscan_stats = _analyze_predictions(df, predicted_col="cluster_label")
    baseline_stats = _analyze_predictions(df, predicted_col="baseline_label")

    dbscan_pct = dbscan_stats["agreement_pct"]
    baseline_pct = baseline_stats["agreement_pct"]
    improvement_pct = round(dbscan_pct - baseline_pct, 1)

    results = {
        "dbscan_agreement_pct": dbscan_pct,
        "baseline_agreement_pct": baseline_pct,
        "improvement_pct": improvement_pct,
        "dbscan_breakdown": dbscan_stats,
        "baseline_breakdown": baseline_stats,
    }

    # Include scikit-learn clustering metrics (ARI & V-Measure) when available.
    if (
        not df.empty
        and adjusted_rand_score is not None
        and v_measure_score is not None
        and {"incident_id", "cluster_label", "baseline_label"}.issubset(df.columns)
    ):
        eval_df = df[df["incident_id"].notna()]
        if not eval_df.empty:
            truth_labels = eval_df["incident_id"].astype(str)
            results["dbscan_ari"] = round(
                float(adjusted_rand_score(truth_labels, eval_df["cluster_label"])), 3
            )
            results["baseline_ari"] = round(
                float(adjusted_rand_score(truth_labels, eval_df["baseline_label"])), 3
            )
            results["dbscan_v_measure"] = round(
                float(v_measure_score(truth_labels, eval_df["cluster_label"])), 3
            )
            results["baseline_v_measure"] = round(
                float(v_measure_score(truth_labels, eval_df["baseline_label"])), 3
            )

    return results
