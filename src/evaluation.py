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

    TODO (Tia): Implement majority-vote cluster agreement:
      1. If df is empty, return 0.0.
      2. Check noise reports (df[truth_col] == "NOISE"): count how many got -1.
      3. For each real incident_id (!= "NOISE"):
         - Find non-noise predictions (predicted_col != -1).
         - Take majority cluster via mode().iloc[0]; avoid reusing an already
           claimed cluster in used_clusters.
         - Add matching count to correct_count.
      4. Return round((correct_count / len(df)) * 100, 1).
    """
    if df.empty:
        return 0.0
    return 0.0


def evaluate_models(df: pd.DataFrame) -> dict:
    """Compare DBSCAN ('cluster_label') against Fixed-Distance Baseline ('baseline_label')."""
    dbscan_pct = calculate_cluster_agreement(df, predicted_col="cluster_label")
    baseline_pct = calculate_cluster_agreement(df, predicted_col="baseline_label")
    return {
        "dbscan_agreement_pct": dbscan_pct,
        "baseline_agreement_pct": baseline_pct,
        "improvement_pct": round(dbscan_pct - baseline_pct, 1),
    }
