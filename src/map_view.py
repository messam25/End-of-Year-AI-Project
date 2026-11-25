"""Interactive Folium Outage Map Module (Owner: Jovaughn / Vidal)."""

import html
import math

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

# Installed via: pip install -r requirements.txt
try:
    import folium
    from streamlit_folium import st_folium
except ImportError:
    folium = None
    st_folium = None


CLUSTER_COLORS = [
    "#e11d48",
    "#2563eb",
    "#16a34a",
    "#d97706",
    "#9333ea",
    "#0891b2",
    "#4f46e5",
]
NOISE_COLOR = "#64748b"
# Jamaica geographic focus & strict map bounds
JAMAICA_CENTER_LAT = 18.1096
JAMAICA_CENTER_LON = -77.2975
JAMAICA_MIN_LAT = 17.65
JAMAICA_MAX_LAT = 18.60
JAMAICA_MIN_LON = -78.45
JAMAICA_MAX_LON = -76.10
JAMAICA_DEFAULT_ZOOM = 9
JAMAICA_MIN_ZOOM = 8
JAMAICA_MAX_ZOOM = 18
DEFAULT_TILES = "OpenStreetMap"

SMOOTH_ZOOM_CSS = """
<style>
.leaflet-zoom-anim .leaflet-zoom-animated {
    transition: transform 0.35s cubic-bezier(0.25, 0.46, 0.45, 0.94) !important;
}
</style>
"""


def _cluster_color(cluster_label: int) -> str:
    """Return gray for isolated noise (-1) or a distinct cluster palette color."""
    if cluster_label == -1:
        return NOISE_COLOR
    return CLUSTER_COLORS[int(cluster_label) % len(CLUSTER_COLORS)]


def _estimate_cluster_radius_meters(
    group_df: pd.DataFrame, center_lat: float, center_lon: float
) -> float:
    """Estimate a clean visual boundary radius (in meters) around a cluster centroid."""
    cos_lat = math.cos(math.radians(center_lat))
    max_dist_m = 0.0
    for _, row in group_df.iterrows():
        d_lat_m = (float(row["latitude"]) - center_lat) * 111_000.0
        d_lon_m = (float(row["longitude"]) - center_lon) * 111_000.0 * cos_lat
        dist_m = math.hypot(d_lat_m, d_lon_m)
        if dist_m > max_dist_m:
            max_dist_m = dist_m
    return max(250.0, max_dist_m + 150.0)


def build_outage_map(df: pd.DataFrame):
    """Build and return a Folium Map plotting outage clusters and isolated reports."""
    if folium is None:
        raise ImportError(
            "folium is required for the interactive outage map. "
            "Install dependencies with: pip install -r requirements.txt"
        )

    if df.empty or not {"latitude", "longitude"}.issubset(df.columns):
        valid_df = pd.DataFrame(columns=["latitude", "longitude"])
    else:
        valid_df = df.dropna(subset=["latitude", "longitude"]).copy()
        valid_df["latitude"] = pd.to_numeric(valid_df["latitude"], errors="coerce")
        valid_df["longitude"] = pd.to_numeric(valid_df["longitude"], errors="coerce")
        valid_df = valid_df.dropna(subset=["latitude", "longitude"])

    if valid_df.empty:
        center_lat = JAMAICA_CENTER_LAT
        center_lon = JAMAICA_CENTER_LON
        zoom_start = JAMAICA_DEFAULT_ZOOM
    else:
        center_lat = float(valid_df["latitude"].mean())
        center_lon = float(valid_df["longitude"].mean())
        zoom_start = 12

    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=zoom_start,
        tiles=DEFAULT_TILES,
        min_lat=JAMAICA_MIN_LAT,
        max_lat=JAMAICA_MAX_LAT,
        min_lon=JAMAICA_MIN_LON,
        max_lon=JAMAICA_MAX_LON,
        max_bounds=True,
        minZoom=JAMAICA_MIN_ZOOM,
        maxZoom=JAMAICA_MAX_ZOOM,
        maxBoundsViscosity=1.0,
        zoomSnap=0.25,
        zoomDelta=0.5,
        wheelPxPerZoomLevel=120,
        wheelDebounceTime=20,
        zoomAnimation=True,
        fadeAnimation=True,
        markerZoomAnimation=True,
        inertia=True,
        inertiaDeceleration=2000,
    )
    m.get_root().header.add_child(folium.Element(SMOOTH_ZOOM_CSS))

    # 1. Draw translucent shaded boundary circles around each grouped incident first
    #    so individual report markers stay clickable on top.
    if "cluster_label" in valid_df.columns:
        clustered_rows = valid_df[valid_df["cluster_label"] != -1]
        for cluster_id, group_df in clustered_rows.groupby("cluster_label"):
            cluster_int = int(cluster_id)
            color = _cluster_color(cluster_int)
            c_lat = float(group_df["latitude"].mean())
            c_lon = float(group_df["longitude"].mean())
            radius_m = _estimate_cluster_radius_meters(group_df, c_lat, c_lon)

            incident_name = (
                str(group_df["possible_incident_name"].iloc[0])
                if "possible_incident_name" in group_df.columns
                else f"Possible Incident #{cluster_int + 1}"
            )
            total_customers = (
                int(pd.to_numeric(group_df["customers_affected"], errors="coerce").fillna(0).sum())
                if "customers_affected" in group_df.columns
                else 0
            )

            folium.Circle(
                location=[c_lat, c_lon],
                radius=radius_m,
                color=color,
                weight=2,
                fill=True,
                fill_color=color,
                fill_opacity=0.18,
                tooltip=(
                    f"{incident_name} — {len(group_df)} reports, "
                    f"{total_customers} est. customers affected"
                ),
            ).add_to(m)

    # 2. Plot each individual outage report as a color-coded CircleMarker with popup.
    for _, row in valid_df.iterrows():
        cluster_label = int(row["cluster_label"]) if "cluster_label" in valid_df.columns else -1
        color = _cluster_color(cluster_label)

        incident_name = html.escape(
            str(row.get("possible_incident_name", "Unclustered / Isolated"))
        )
        timestamp = html.escape(str(row.get("timestamp", "N/A")))
        service_zone = html.escape(str(row.get("service_zone", "N/A")))
        description = html.escape(str(row.get("description", "No description")))
        customers_affected = html.escape(str(row.get("customers_affected", "N/A")))

        popup_html = (
            f"<div style='font-family: sans-serif; font-size: 13px; line-height: 1.4;'>"
            f"<b>{incident_name}</b><br>"
            f"<b>Timestamp:</b> {timestamp}<br>"
            f"<b>Service Zone:</b> {service_zone}<br>"
            f"<b>Description:</b> {description}<br>"
            f"<b>Est. Customers Affected:</b> {customers_affected}"
            f"</div>"
        )

        folium.CircleMarker(
            location=[float(row["latitude"]), float(row["longitude"])],
            radius=7,
            color=color,
            weight=1.5,
            fill=True,
            fill_color=color,
            fill_opacity=0.85,
            popup=folium.Popup(popup_html, max_width=280),
            tooltip=incident_name,
        ).add_to(m)

    return m


def render_outage_map(df: pd.DataFrame) -> None:
    """Render the interactive Folium outage map inside Streamlit."""
    st.subheader("Interactive Outage Incident Map")

    if folium is None or st_folium is None:
        st.error(
            "Missing mapping dependencies (`folium` / `streamlit-folium`). "
            "Run `pip install -r requirements.txt` to display the interactive map."
        )
        return

    if df.empty or df[["latitude", "longitude"]].dropna().empty:
        st.caption(
            "No outage reports loaded yet — showing base map focused on Jamaica."
        )

    outage_map = build_outage_map(df)
    folium_major = int(getattr(folium, "__version__", "0").split(".")[0])
    if folium_major >= 1 or st_folium is None:
        # Folium 1.0+ changed internal script hooks that streamlit-folium 0.28
        # does not yet attach via .addTo(map), so render full interactive HTML.
        components.html(outage_map.get_root().render(), height=480, scrolling=False)
    else:
        st_folium(outage_map, width=750, height=480)
