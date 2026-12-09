<<<<<<< HEAD
import pandas as pd
import streamlit as st

from ui_metrics import render_top_kpis, render_zone_chart


st.set_page_config(page_title="Incident Report Dashboard", layout="wide")
st.title("Incident Report Dashboard")
st.write("Upload a CSV with `cluster_label` and `service_zone` columns.")

uploaded_file = st.file_uploader("Choose a CSV file", type="csv")

if uploaded_file is not None:
    df = pd.read_csv(uploaded_file)
    required_columns = {"cluster_label", "service_zone"}
    missing_columns = required_columns.difference(df.columns)

    if missing_columns:
        st.error(
            "The CSV is missing required columns: "
            + ", ".join(sorted(missing_columns))
        )
        st.stop()

    render_top_kpis(df)
    render_zone_chart(df)
=======
"""AI Outage Intelligence — Main Streamlit Application (Owners: Messam & Yasin)."""

from datetime import datetime, timedelta

import pandas as pd
import streamlit as st

from src.clustering import run_dbscan_clustering
from src.data_pipeline import (
    build_stress_test_dataset,
    load_data_with_backup,
    run_fixed_distance_baseline,
)
from src.evaluation import evaluate_models
from src.map_view import render_outage_map
from src.priority_rules import build_priority_queue
from src.ui_metrics import (
    render_evaluation_card,
    render_top_kpis,
    render_zone_chart,
)

DATA_PATH = "data/synthetic_outage_reports.csv"
BACKUP_PATH = "data/final_clustered_backup.csv"
DEFAULT_ZONES = ["All Zones", "Synthetic Zone A", "Synthetic Zone B", "Synthetic Zone C"]

# Preset storm cluster templates for one-click live demo simulation
LIVE_CLUSTER_PRESETS = [
    {
        "label": "New Storm Outage — Half Way Tree Corridor",
        "zone": "Synthetic Zone A",
        "center": (18.0195, -76.7985),
        "descriptions": [
            "Transformer tripped near school gate",
            "Power out across Half Way Tree shops",
            "Traffic lights dead at main junction",
            "Sudden outage on adjacent avenue",
        ],
        "customers": [28, 35, 22, 19],
    },
    {
        "label": "New Storm Outage — Harbour View Feeder",
        "zone": "Synthetic Zone B",
        "center": (17.9510, -76.7210),
        "descriptions": [
            "Coastal feeder wind gust knocked out power",
            "Lights out on residential lane",
            "Voltage drop followed by outage",
            "No power near community water pump",
        ],
        "customers": [18, 15, 21, 24],
    },
    {
        "label": "New Storm Outage — Constant Spring Ridge",
        "zone": "Synthetic Zone C",
        "center": (18.0610, -76.7890),
        "descriptions": [
            "Small hillside cluster without electricity",
            "Three homes dark on upper road",
            "Branch brushed secondary line",
            "Local drop wire outage on ridge",
        ],
        "customers": [12, 14, 11, 10],
    },
]


def _style_priority_level(val: str) -> str:
    """Color-code priority badges for rapid operator scanning."""
    styles = {
        "HIGH": "background-color: #fee2e2; color: #991b1b; font-weight: 700;",
        "MEDIUM": "background-color: #fef3c7; color: #92400e; font-weight: 700;",
        "REVIEW": "background-color: #dbeafe; color: #1e40af; font-weight: 700;",
    }
    return styles.get(str(val), "")


def _init_session_state() -> None:
    if "live_reports" not in st.session_state:
        st.session_state["live_reports"] = []
    if "preset_counter" not in st.session_state:
        st.session_state["preset_counter"] = 0


def _append_simulated_cluster() -> None:
    idx = st.session_state["preset_counter"] % len(LIVE_CLUSTER_PRESETS)
    preset = LIVE_CLUSTER_PRESETS[idx]
    lat0, lon0 = preset["center"]
    offsets = [(-0.0008, -0.0006), (0.0006, -0.0005), (-0.0004, 0.0008), (0.0007, 0.0007)]
    base_ts = datetime(2026, 11, 17, 10, 15, 0) + timedelta(minutes=10 * st.session_state["preset_counter"])
    inc_id = f"LIVE_INC_{st.session_state['preset_counter'] + 1:02d}"

    for i, ((dlat, dlon), desc, cust) in enumerate(
        zip(offsets, preset["descriptions"], preset["customers"])
    ):
        report_num = len(st.session_state["live_reports"]) + 1
        st.session_state["live_reports"].append(
            {
                "report_id": f"LIVE_{report_num:03d}",
                "timestamp": base_ts + timedelta(minutes=i * 2),
                "latitude": round(lat0 + dlat, 6),
                "longitude": round(lon0 + dlon, 6),
                "service_zone": preset["zone"],
                "description": desc,
                "customers_affected": cust,
                "incident_id": inc_id,
            }
        )
    st.session_state["preset_counter"] += 1


def main() -> None:
    st.set_page_config(page_title="AI Outage Intelligence", layout="wide")
    _init_session_state()

    st.warning("Research Prototype: Simulated Utility Data")
    st.title("AI Outage Intelligence — Incident Clustering & Priority Dashboard")

    # 1. Sidebar: Scenario & Offline Backup Controls
    st.sidebar.header("Scenario & Data Source")
    scenario_choice = st.sidebar.selectbox(
        "Dataset Scenario",
        options=[
            "Normal Storm Load (84 Reports)",
            "Noisy / Overlapping Storm Stress Test",
        ],
    )
    force_backup = st.sidebar.checkbox(
        "Offline Backup Mode (Use Backup CSV)",
        value=False,
        help="Switch to data/final_clustered_backup.csv for stage-safe offline fallback.",
    )

    try:
        base_df, used_backup = load_data_with_backup(
            csv_path=DATA_PATH,
            backup_path=BACKUP_PATH,
            force_backup=force_backup,
        )
    except (FileNotFoundError, ValueError) as err:
        st.error(f"Could not load primary or backup dataset: {err}")
        st.stop()

    if used_backup:
        st.info(
            "Running in **Offline Backup Mode** using `data/final_clustered_backup.csv`."
        )

    if scenario_choice == "Noisy / Overlapping Storm Stress Test":
        raw_df = build_stress_test_dataset(base_df)
        st.caption(
            "Stress-test active: includes GPS jitter, MEDIUM & REVIEW clusters, and a delayed "
            "repeat outage near Incident #1 (enable the Time Window Filter to separate it)."
        )
    else:
        raw_df = base_df.copy()

    # Append any live demo reports injected in this session.
    live_reports = st.session_state["live_reports"]
    if live_reports:
        live_df = pd.DataFrame(live_reports)
        live_df["timestamp"] = pd.to_datetime(live_df["timestamp"])
        raw_df = pd.concat([raw_df, live_df], ignore_index=True)

    # 2. Sidebar: Model & Filter Controls
    st.sidebar.divider()
    st.sidebar.header("Model & Filter Controls")
    if not raw_df.empty and "service_zone" in raw_df.columns:
        unique_zones = sorted(raw_df["service_zone"].dropna().astype(str).unique().tolist())
        zone_options = ["All Zones"] + unique_zones if unique_zones else DEFAULT_ZONES
    else:
        zone_options = DEFAULT_ZONES

    selected_zone = st.sidebar.selectbox("Service Zone", options=zone_options)
    eps_km = st.sidebar.slider(
        "DBSCAN Proximity Radius (km)",
        min_value=0.2,
        max_value=3.0,
        value=0.8,
        step=0.1,
    )
    min_samples = st.sidebar.slider(
        "Minimum Reports per Incident",
        min_value=2,
        max_value=6,
        value=3,
        step=1,
    )
    use_time_window = st.sidebar.checkbox(
        "Enable Time Window Filter",
        value=False,
        help="Only group reports within the selected time window (separates repeat outages).",
    )
    time_window_minutes = None
    if use_time_window:
        time_window_minutes = st.sidebar.slider(
            "Time Window (minutes)",
            min_value=10,
            max_value=120,
            value=30,
            step=5,
        )

    # 3. Sidebar: Live Report Simulator (Stretch Goal)
    st.sidebar.divider()
    st.sidebar.header("Live Demo: Add Reports")
    if st.sidebar.button("Simulate New Storm Cluster (+4 Reports)"):
        _append_simulated_cluster()
        st.rerun()

    with st.sidebar.expander("Add Custom Single Report"):
        with st.form("add_custom_report_form", clear_on_submit=True):
            c_zone = st.selectbox(
                "Zone", ["Synthetic Zone A", "Synthetic Zone B", "Synthetic Zone C"]
            )
            c_lat = st.number_input("Latitude", value=18.0150, format="%.4f", step=0.001)
            c_lon = st.number_input("Longitude", value=-76.7950, format="%.4f", step=0.001)
            c_desc = st.text_input("Description", value="Transformer spark near clinic")
            c_cust = st.number_input("Est. Customers Affected", min_value=1, max_value=500, value=25)
            submitted = st.form_submit_button("Add Report Live")
            if submitted:
                report_num = len(st.session_state["live_reports"]) + 1
                st.session_state["live_reports"].append(
                    {
                        "report_id": f"LIVE_{report_num:03d}",
                        "timestamp": datetime(2026, 11, 17, 10, 20, 0),
                        "latitude": float(c_lat),
                        "longitude": float(c_lon),
                        "service_zone": c_zone,
                        "description": c_desc,
                        "customers_affected": int(c_cust),
                        "incident_id": "NOISE",
                    }
                )
                st.rerun()

    if live_reports:
        if st.sidebar.button(f"Reset Live Reports ({len(live_reports)})"):
            st.session_state["live_reports"] = []
            st.session_state["preset_counter"] = 0
            st.rerun()

    # 4. Filter data by selected service zone
    if selected_zone != "All Zones" and not raw_df.empty:
        filtered_df = raw_df[raw_df["service_zone"] == selected_zone].copy()
    else:
        filtered_df = raw_df.copy()

    # 5. Run end-to-end routed pipeline: Baseline -> Haversine DBSCAN -> Priority -> Evaluation
    baseline_df = run_fixed_distance_baseline(filtered_df)
    clustered_df = run_dbscan_clustering(
        baseline_df,
        eps_km=eps_km,
        min_samples=min_samples,
        time_window_minutes=time_window_minutes,
    )
    priority_df = build_priority_queue(clustered_df)
    eval_results = evaluate_models(clustered_df)

    # 6. Render dashboard layout
    render_top_kpis(clustered_df, live_added_count=len(live_reports))

    # Jump-to-incident selector paired with the Priority Queue & Map
    incident_names = (
        priority_df["possible_incident_name"].tolist() if not priority_df.empty else []
    )
    focus_options = ["All Incidents (Overview)"] + incident_names

    col_map, col_queue = st.columns([2, 1])
    with col_queue:
        st.subheader("Incident Priority Queue")
        selected_focus = st.selectbox(
            "Jump to Incident on Map",
            options=focus_options,
            help="Select an incident to smoothly zoom the map directly into its report dots.",
        )

        if priority_df.empty:
            st.info(
                "No grouped incidents detected for the current filter and DBSCAN settings."
            )
        else:
            display_queue = priority_df[
                [
                    "priority_level",
                    "possible_incident_name",
                    "service_zone",
                    "report_count",
                    "customers_affected",
                    "priority_reason",
                ]
            ].rename(
                columns={
                    "priority_level": "Priority",
                    "possible_incident_name": "Possible Incident",
                    "service_zone": "Zone",
                    "report_count": "Reports",
                    "customers_affected": "Est. Customers",
                    "priority_reason": "Priority Reason",
                }
            )
            styled_queue = display_queue.style.map(
                _style_priority_level, subset=["Priority"]
            )
            st.dataframe(styled_queue, hide_index=True)

        # Surface unclustered noise reports separately for operator review.
        isolated_df = clustered_df[clustered_df["cluster_label"] == -1]
        if not isolated_df.empty:
            with st.expander(f"Isolated Reports for Review ({len(isolated_df)})"):
                st.dataframe(
                    isolated_df[
                        ["report_id", "service_zone", "description", "customers_affected"]
                    ].rename(
                        columns={
                            "report_id": "Report ID",
                            "service_zone": "Zone",
                            "description": "Description",
                            "customers_affected": "Est. Customers",
                        }
                    ),
                    hide_index=True,
                )

    with col_map:
        focus_arg = (
            selected_focus if selected_focus != "All Incidents (Overview)" else None
        )
        render_outage_map(clustered_df, focus_incident=focus_arg)

    col_chart, col_eval = st.columns(2)
    with col_chart:
        render_zone_chart(clustered_df)
    with col_eval:
        render_evaluation_card(eval_results)


if __name__ == "__main__":
    main()
>>>>>>> b9ebafedb77c2b1f4b54cc163c20f861ba4fd31b
