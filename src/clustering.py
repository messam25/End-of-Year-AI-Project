"""DBSCAN AI Clustering Module (Owner: Jovaughn / Vidal)."""

import numpy as np
import pandas as pd

# Installed via: pip install -r requirements.txt
try:
    from sklearn.cluster import DBSCAN
except ImportError:
    DBSCAN = None


def _format_incident_name(label: int) -> str:
    """Map numeric DBSCAN cluster labels to human-readable incident names."""
    if label == -1:
        return "Unclustered / Isolated"
    return f"Possible Incident #{int(label) + 1}"


def run_dbscan_clustering(
    df: pd.DataFrame,
    eps_km: float = 0.8,
    min_samples: int = 3,
    time_window_minutes=None,
) -> pd.DataFrame:
    """Group nearby outage reports by GPS coordinates using DBSCAN.

    CRITICAL RULE: Never include ``incident_id`` in the features passed to
    DBSCAN! Only GPS coordinates (``latitude``, ``longitude``) — and optionally
    ``timestamp`` when ``time_window_minutes`` is set — are used.
    """
    result_df = df.copy()

    if result_df.empty:
        result_df["cluster_label"] = pd.Series(dtype=int)
        result_df["possible_incident_name"] = pd.Series(dtype="object")
        return result_df

    if DBSCAN is None:
        raise ImportError(
            "scikit-learn is required for DBSCAN clustering. "
            "Install dependencies with: pip install -r requirements.txt"
        )

    lat = pd.to_numeric(result_df["latitude"], errors="coerce")
    lon = pd.to_numeric(result_df["longitude"], errors="coerce")
    valid_mask = lat.notna() & lon.notna()

    labels = np.full(len(result_df), -1, dtype=int)
    if valid_mask.any():
        # CRITICAL RULE: Only extract GPS coordinates (never incident_id).
        coords = np.column_stack((lat[valid_mask].to_numpy(), lon[valid_mask].to_numpy()))

        # Convert eps_km to approximate degrees (1 degree latitude ≈ 111 km).
        eps_degrees = float(eps_km) / 111.0

        use_time_window = (
            time_window_minutes is not None
            and "timestamp" in result_df.columns
            and pd.to_datetime(result_df.loc[valid_mask, "timestamp"], errors="coerce")
            .notna()
            .all()
        )

        if use_time_window:
            timestamps = pd.to_datetime(result_df.loc[valid_mask, "timestamp"])
            minutes = (timestamps - timestamps.min()).dt.total_seconds().to_numpy() / 60.0
            diff = coords[:, None, :] - coords[None, :, :]
            spatial_dist = np.linalg.norm(diff, axis=2)
            time_diff = np.abs(minutes[:, None] - minutes[None, :])
            # Points outside the time window are treated as infinitely far apart.
            combined_dist = np.where(
                time_diff <= float(time_window_minutes),
                spatial_dist,
                eps_degrees + 1.0,
            )
            model = DBSCAN(
                eps=eps_degrees,
                min_samples=int(min_samples),
                metric="precomputed",
            )
            labels[valid_mask.to_numpy()] = model.fit_predict(combined_dist)
        else:
            model = DBSCAN(
                eps=eps_degrees,
                min_samples=int(min_samples),
                metric="euclidean",
            )
            labels[valid_mask.to_numpy()] = model.fit_predict(coords)

    result_df["cluster_label"] = labels
    result_df["possible_incident_name"] = [
        _format_incident_name(int(label)) for label in labels
    ]
    return result_df
