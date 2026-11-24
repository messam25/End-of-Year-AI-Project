"""Streamlit UI Metrics, Zone Chart & Evaluation Scorecard (Owner: Yasin)."""

import pandas as pd
import streamlit as st


def render_top_kpis(df: pd.DataFrame) -> None:
    """Display top summary KPI metric cards across 3 columns.

    TODO (Yasin): Verify counts once real/synthetic data and DBSCAN clustering
    are populated (target demo numbers: 84 Reports, 6 Possible Incidents, 3 Zones).
    """
    total_reports = len(df)
    if not df.empty and "cluster_label" in df.columns:
        possible_incidents = len([c for c in df["cluster_label"].unique() if c != -1])
    else:
        possible_incidents = 0
    service_zones = df["service_zone"].nunique() if not df.empty and "service_zone" in df.columns else 0

    col1, col2, col3 = st.columns(3)
    col1.metric(label="TOTAL REPORTS", value=total_reports)
    col2.metric(label="POSSIBLE INCIDENTS (DBSCAN)", value=possible_incidents)
    col3.metric(label="SERVICE ZONES", value=service_zones)


def render_zone_chart(df: pd.DataFrame) -> None:
    """Display the 'Reports by Service Zone (Actual CSV Output)' bar chart.

    TODO (Yasin): Once data/synthetic_outage_reports.csv is populated, capture a
    clean screenshot of this chart for Slide 4 of the presentation deck.
    """
    st.subheader("Reports by Service Zone (Actual CSV Output)")
    if df.empty or "service_zone" not in df.columns:
        st.info(
            "Service Zone chart is wired and ready. Add rows to "
            "data/synthetic_outage_reports.csv to render the bar chart."
        )
        return

    zone_counts = df["service_zone"].value_counts().reset_index()
    zone_counts.columns = ["Service Zone", "Report Count"]
    st.bar_chart(data=zone_counts.set_index("Service Zone"))


def render_evaluation_card(eval_results: dict) -> None:
    """Display side-by-side DBSCAN vs. Fixed-Distance Baseline comparison cards.

    TODO (Yasin): Customize layout or delta styling as needed once Tia's
    evaluation logic returns live agreement percentages.
    """
    st.subheader("AI vs. Baseline Evaluation")
    dbscan_pct = eval_results.get("dbscan_agreement_pct", 0.0)
    baseline_pct = eval_results.get("baseline_agreement_pct", 0.0)
    improvement_pct = eval_results.get("improvement_pct", 0.0)

    col1, col2 = st.columns(2)
    col1.metric(
        label="DBSCAN Cluster Agreement (%)",
        value=f"{dbscan_pct:.1f}%",
        delta=f"{improvement_pct:+.1f}% vs. Baseline",
    )
    col2.metric(
        label="Fixed-Distance Baseline (%)",
        value=f"{baseline_pct:.1f}%",
    )
    st.caption(
        "Measured against ground-truth incident_id labels "
        "(incident_id is never passed to DBSCAN as an input)."
    )
