"""DBSCAN AI Clustering Module with Haversine Distance & Optional Time Window (Owner: Jovaughn / Vidal)."""

import numpy as np
import pandas as pd

# Installed via: pip install -r requirements.txt
try:
    from sklearn.cluster import DBSCAN
except ImportError:
    DBSCAN = None

EARTH_RADIUS_KM = 6371.0088


def _format_incident_name(label: int) -> str:
    """Map numeric DBSCAN cluster labels to human-readable incident names."""
    if label == -1:
        return "Unclustered / Isolated"
    return f"Possible Incident #{int(label) + 1}"


def _haversine_distance_matrix_km(coords_deg: np.ndarray) -> np.ndarray:
    """Compute pairwise great-circle distances in kilometers between (lat, lon) pairs."""
    coords_rad = np.radians(coords_deg)
    lat = coords_rad[:, 0]
    lon = coords_rad[:, 1]
    dlat = lat[:, None] - lat[None, :]
    dlon = lon[:, None] - lon[None, :]
    a = (
        np.sin(dlat / 2.0) ** 2
        + np.cos(lat[:, None]) * np.cos(lat[None, :]) * (np.sin(dlon / 2.0) ** 2)
    )
    a = np.clip(a, 0.0, 1.0)
    return 2.0 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(a))


def run_dbscan_clustering(
    df: pd.DataFrame,
    eps_km: float = 0.8,
    min_samples: int = 3,
    time_window_minutes=None,
) -> pd.DataFrame:
    """Group nearby outage reports by GPS coordinates using Haversine DBSCAN.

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
        coords_deg = np.column_stack(
            (lat[valid_mask].to_numpy(), lon[valid_mask].to_numpy())
        )

        parsed_ts = (
            pd.to_datetime(result_df.loc[valid_mask, "timestamp"], errors="coerce")
            if "timestamp" in result_df.columns
            else pd.Series(dtype="datetime64[ns]")
        )
        use_time_window = (
            time_window_minutes is not None
            and len(parsed_ts) == len(coords_deg)
            and parsed_ts.notna().all()
        )

        if use_time_window:
            minutes = (parsed_ts - parsed_ts.min()).dt.total_seconds().to_numpy() / 60.0
            spatial_dist_km = _haversine_distance_matrix_km(coords_deg)
            time_diff_min = np.abs(minutes[:, None] - minutes[None, :])
            # Pairs outside the time window cannot be DBSCAN neighbors.
            combined_dist_km = np.where(
                time_diff_min <= float(time_window_minutes),
                spatial_dist_km,
                float(eps_km) + 1.0,
            )
            model = DBSCAN(
                eps=float(eps_km),
                min_samples=int(min_samples),
                metric="precomputed",
            )
            labels[valid_mask.to_numpy()] = model.fit_predict(combined_dist_km)
        else:
            coords_rad = np.radians(coords_deg)
            eps_rad = float(eps_km) / EARTH_RADIUS_KM
            model = DBSCAN(
                eps=eps_rad,
                min_samples=int(min_samples),
                metric="haversine",
            )
            labels[valid_mask.to_numpy()] = model.fit_predict(coords_rad)

    result_df["cluster_label"] = labels
    result_df["possible_incident_name"] = [
        _format_incident_name(int(label)) for label in labels
    ]
    return result_df
