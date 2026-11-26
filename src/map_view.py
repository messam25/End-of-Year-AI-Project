"""Interactive Folium Outage Map Module with Jamaica Focus, Legend & Click-to-Zoom (Owner: Jovaughn / Vidal)."""

import html
import json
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
JAMAICA_MAX_ZOOM = 19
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


def build_outage_map(df: pd.DataFrame, focus_incident: str | None = None):
    """Build and return a Folium Map plotting outage clusters and isolated reports.

    Parameters
    ----------
    df : pd.DataFrame
        Clustered outage reports DataFrame.
    focus_incident : str | None
        Optional ``possible_incident_name`` (e.g. ``"Possible Incident #1"``)
        to smoothly zoom into on map load.
    """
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
    cluster_bounds_by_id = {}
    name_to_cluster_id = {}
    circle_to_cluster = {}
    marker_to_cluster = {}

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

            circle = folium.Circle(
                location=[c_lat, c_lon],
                radius=radius_m,
                color=color,
                weight=2,
                fill=True,
                fill_color=color,
                fill_opacity=0.18,
                tooltip=(
                    f"{incident_name} — {len(group_df)} reports, "
                    f"{total_customers} est. customers affected (Click to zoom in)"
                ),
            )
            circle.add_to(m)
            cluster_bounds_by_id[cluster_int] = [
                [float(group_df["latitude"].min()), float(group_df["longitude"].min())],
                [float(group_df["latitude"].max()), float(group_df["longitude"].max())],
            ]
            name_to_cluster_id[incident_name] = cluster_int
            circle_to_cluster[circle.get_name()] = cluster_int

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

        marker = folium.CircleMarker(
            location=[float(row["latitude"]), float(row["longitude"])],
            radius=7,
            color=color,
            weight=1.5,
            fill=True,
            fill_color=color,
            fill_opacity=0.85,
            popup=folium.Popup(popup_html, max_width=280),
            tooltip=incident_name,
        )
        marker.add_to(m)
        marker_to_cluster[marker.get_name()] = cluster_label

    # 3. Attach smooth click-to-zoom handlers, Reset View control, Map Legend,
    #    and optional initial fly-to focus AFTER all Folium layers are created.
    map_var = m.get_name()
    focus_cluster_id = (
        name_to_cluster_id.get(focus_incident)
        if focus_incident and focus_incident in name_to_cluster_id
        else None
    )
    focus_cluster_js = json.dumps(focus_cluster_id)

    circle_bindings_js = "\n".join(
        f"        bindIncidentCircle(typeof {c_var} !== 'undefined' ? {c_var} : null, {cid});"
        for c_var, cid in circle_to_cluster.items()
    )
    marker_bindings_js = "\n".join(
        f"        bindReportMarker(typeof {m_var} !== 'undefined' ? {m_var} : null, {cid});"
        for m_var, cid in marker_to_cluster.items()
    )

    click_zoom_js = f"""
    window.addEventListener('load', function() {{
        var mapObj = {map_var};
        if (!mapObj) return;

        var clusterBounds = {json.dumps(cluster_bounds_by_id)};
        var focusClusterId = {focus_cluster_js};

        function zoomToIncident(clusterId) {{
            var rawBounds = clusterBounds[String(clusterId)];
            if (!rawBounds) return;
            var ptsBounds = L.latLngBounds(rawBounds);
            mapObj.closePopup();
            mapObj.flyToBounds(ptsBounds, {{
                padding: [55, 55],
                maxZoom: 17.5,
                duration: 0.9,
                easeLinearity: 0.25
            }});
        }}

        function bindIncidentCircle(circleLayer, clusterId) {{
            if (!circleLayer) return;
            circleLayer.on('click', function(e) {{
                L.DomEvent.stopPropagation(e);
                zoomToIncident(clusterId);
            }});
        }}

        function bindReportMarker(markerLayer, clusterId) {{
            if (!markerLayer) return;
            markerLayer.on('click', function() {{
                if (clusterId !== -1 && mapObj.getZoom() < 15.5) {{
                    setTimeout(function() {{
                        markerLayer.closePopup();
                        zoomToIncident(clusterId);
                    }}, 0);
                }} else if (clusterId === -1 && mapObj.getZoom() < 15.0) {{
                    mapObj.flyTo(markerLayer.getLatLng(), 16, {{
                        duration: 0.85,
                        easeLinearity: 0.25
                    }});
                }}
            }});
        }}

{circle_bindings_js}
{marker_bindings_js}

        var ResetControl = L.Control.extend({{
            options: {{ position: 'topright' }},
            onAdd: function() {{
                var btn = L.DomUtil.create('button', 'leaflet-bar');
                btn.type = 'button';
                btn.innerHTML = 'Reset View';
                btn.title = 'Smoothly zoom back out to overview';
                btn.style.background = '#ffffff';
                btn.style.color = '#0f172a';
                btn.style.border = '2px solid rgba(15, 23, 42, 0.2)';
                btn.style.borderRadius = '6px';
                btn.style.padding = '5px 10px';
                btn.style.fontSize = '12px';
                btn.style.fontWeight = '600';
                btn.style.cursor = 'pointer';
                btn.style.boxShadow = '0 1px 4px rgba(0,0,0,0.18)';
                L.DomEvent.disableClickPropagation(btn);
                L.DomEvent.on(btn, 'click', function() {{
                    mapObj.closePopup();
                    mapObj.flyTo([{center_lat}, {center_lon}], {zoom_start}, {{
                        duration: 0.9,
                        easeLinearity: 0.25
                    }});
                }});
                return btn;
            }}
        }});
        mapObj.addControl(new ResetControl());

        var LegendControl = L.Control.extend({{
            options: {{ position: 'bottomleft' }},
            onAdd: function() {{
                var div = L.DomUtil.create('div', 'leaflet-bar');
                div.style.background = 'rgba(255, 255, 255, 0.94)';
                div.style.padding = '8px 10px';
                div.style.borderRadius = '6px';
                div.style.fontFamily = 'sans-serif';
                div.style.fontSize = '11.5px';
                div.style.lineHeight = '1.5';
                div.style.color = '#0f172a';
                div.style.boxShadow = '0 1px 4px rgba(0,0,0,0.18)';
                div.innerHTML =
                    "<div style='font-weight:700; margin-bottom:4px;'>Map Legend</div>" +
                    "<div><span style='display:inline-block;width:10px;height:10px;border-radius:50%;background:#e11d48;margin-right:6px;'></span>Clustered Report (Click to zoom)</div>" +
                    "<div><span style='display:inline-block;width:10px;height:10px;border-radius:50%;background:rgba(37,99,235,0.22);border:1.5px solid #2563eb;margin-right:6px;'></span>Possible Incident Boundary</div>" +
                    "<div><span style='display:inline-block;width:10px;height:10px;border-radius:50%;background:#64748b;margin-right:6px;'></span>Isolated / Unclustered Report</div>";
                L.DomEvent.disableClickPropagation(div);
                return div;
            }}
        }});
        mapObj.addControl(new LegendControl());

        if (focusClusterId !== null) {{
            setTimeout(function() {{
                zoomToIncident(focusClusterId);
            }}, 180);
        }}
    }});
    """
    m.get_root().script.add_child(folium.Element(click_zoom_js))

    return m


def render_outage_map(df: pd.DataFrame, focus_incident: str | None = None) -> None:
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

    outage_map = build_outage_map(df, focus_incident=focus_incident)
    folium_major = int(getattr(folium, "__version__", "0").split(".")[0])
    if folium_major >= 1 or st_folium is None:
        # Folium 1.0+ changed internal script hooks that streamlit-folium 0.28
        # does not yet attach via .addTo(map), so render full interactive HTML.
        components.html(outage_map.get_root().render(), height=480, scrolling=False)
    else:
        st_folium(outage_map, width=750, height=480)
