"""AI Outage Intelligence — Main Streamlit Application (Owners: Messam & Yasin)."""

import streamlit as st

from src.clustering import run_dbscan_clustering
from src.data_pipeline import load_and_validate_data, run_fixed_distance_baseline
from src.evaluation import evaluate_models
from src.map_view import render_outage_map
from src.priority_rules import build_priority_queue
from src.ui_metrics import (
    render_evaluation_card,
    render_top_kpis,
    render_zone_chart,
)

DATA_PATH = "data/synthetic_outage_reports.csv"
DEFAULT_ZONES = ["All Zones", "Synthetic Zone A", "Synthetic Zone B", "Synthetic Zone C"]


def main() -> None:
    st.set_page_config(page_title="AI Outage Intelligence", layout="wide")

    st.warning("Research Prototype: Simulated Utility Data")
    st.title("AI Outage Intelligence — Incident Clustering & Priority Dashboard")

    # 1. Load & validate outage reports
    try:
        raw_df = load_and_validate_data(DATA_PATH)
    except FileNotFoundError:
        st.error(
            f"Dataset not found at `{DATA_PATH}`. Ensure the CSV file exists before running."
        )
        st.stop()
    except ValueError as err:
        st.error(f"Dataset validation failed: {err}")
        st.stop()

    # 2. Sidebar controls (dynamic zone options with synthetic defaults)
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

    if raw_df.empty:
        st.info(
            "Dataset currently has headers only. Populate "
            "`data/synthetic_outage_reports.csv` to view live clusters."
        )

    # 3. Filter data by selected service zone
    if selected_zone != "All Zones" and not raw_df.empty:
        filtered_df = raw_df[raw_df["service_zone"] == selected_zone].copy()
    else:
        filtered_df = raw_df.copy()

    # 4. Run end-to-end routed pipeline: Baseline -> DBSCAN -> Priority -> Evaluation
    baseline_df = run_fixed_distance_baseline(filtered_df)
    clustered_df = run_dbscan_clustering(
        baseline_df, eps_km=eps_km, min_samples=min_samples
    )
    priority_df = build_priority_queue(clustered_df)
    eval_results = evaluate_models(clustered_df)

    # 5. Render dashboard layout
    render_top_kpis(clustered_df)

    col_map, col_queue = st.columns([2, 1])
    with col_map:
        render_outage_map(clustered_df)
    with col_queue:
        st.subheader("Incident Priority Queue")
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
                    "has_critical_keyword",
                ]
            ].rename(
                columns={
                    "priority_level": "Priority",
                    "possible_incident_name": "Possible Incident",
                    "service_zone": "Zone",
                    "report_count": "Reports",
                    "customers_affected": "Est. Customers",
                    "has_critical_keyword": "Critical Flag",
                }
            )
            st.dataframe(display_queue, hide_index=True)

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

    col_chart, col_eval = st.columns(2)
    with col_chart:
        render_zone_chart(clustered_df)
    with col_eval:
        render_evaluation_card(eval_results)


if __name__ == "__main__":
    main()
