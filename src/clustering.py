"""DBSCAN AI Clustering Module (Owner: Jovaughn / Vidal)."""

import numpy as np
import pandas as pd

# Installed via: pip install -r requirements.txt
try:
    from sklearn.cluster import DBSCAN
except ImportError:
    DBSCAN = None


def run_dbscan_clustering(
    df: pd.DataFrame,
    eps_km: float = 0.8,
    min_samples: int = 3,
    time_window_minutes=None,
) -> pd.DataFrame:
    """Group nearby outage reports by GPS coordinates using DBSCAN.

    CRITICAL RULE: Never include ``incident_id`` in the features passed to
    DBSCAN! Only pass ``latitude`` and ``longitude``.

    TODO (Jovaughn): Implement DBSCAN clustering:
      1. Copy df: result_df = df.copy()
      2. Extract GPS coordinates only:
         coords = result_df[["latitude", "longitude"]].to_numpy()
      3. Convert eps_km to approximate degrees:
         eps_degrees = eps_km / 111.0
      4. Fit DBSCAN(eps=eps_degrees, min_samples=min_samples, metric="euclidean")
         and assign result_df["cluster_label"] = model.fit_predict(coords).
      5. Create human-readable result_df["possible_incident_name"] where -1 becomes
         "Unclustered / Isolated" and cluster 0, 1, 2... become
         "Possible Incident #1", "Possible Incident #2", etc.
      6. Optionally incorporate time_window_minutes as a stretch goal.
    """
    result_df = df.copy()
    # Skeleton stub: preserve output columns for downstream Priority Queue, Map, & Eval.
    result_df["cluster_label"] = pd.Series(-1, index=result_df.index, dtype=int)
    result_df["possible_incident_name"] = pd.Series(
        "Unclustered / Isolated", index=result_df.index, dtype="object"
    )
    return result_df
