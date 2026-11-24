"""Interactive Folium Outage Map Module (Owner: Jovaughn / Vidal)."""

import pandas as pd
import streamlit as st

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


def render_outage_map(df: pd.DataFrame) -> None:
    """Render an interactive Folium map of clustered and isolated outage reports.

    TODO (Jovaughn): Implement the Folium map view:
      1. Compute center_lat = df["latitude"].mean() and center_lon = df["longitude"].mean().
      2. Create folium.Map(location=[center_lat, center_lon], zoom_start=12,
         tiles="CartoDB positron").
      3. Iterate over rows: color cluster_label == -1 gray (#64748b), otherwise
         CLUSTER_COLORS[int(row["cluster_label"]) % len(CLUSTER_COLORS)].
      4. Add a folium.CircleMarker (radius=7) with popup showing timestamp,
         service_zone, description, customers_affected, and possible_incident_name.
      5. Draw a translucent shaded circle around the center of each grouped
         incident (where cluster_label != -1).
      6. Display with st_folium(m, width=750, height=480).
    """
    st.subheader("Interactive Outage Incident Map")
    if df.empty:
        st.info(
            "Outage map is wired and ready. Populate data/synthetic_outage_reports.csv "
            "and implement render_outage_map() in src/map_view.py to plot clusters."
        )
        return

    st.info(
        f"Map placeholder: {len(df)} report(s) routed to render_outage_map(). "
        "Implement Folium plotting in src/map_view.py (Owner: Jovaughn)."
    )
