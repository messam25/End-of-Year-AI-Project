"""Streamlit UI Metrics, Zone Chart & Evaluation Scorecard (Owner: Yasin)."""

import pandas as pd
import streamlit as st


def render_top_kpis(df: pd.DataFrame, live_added_count: int = 0) -> None:
    """Display top summary KPI metric cards across 3 columns."""
    total_reports = len(df)
    if not df.empty and "cluster_label" in df.columns:
        possible_incidents = len([c for c in df["cluster_label"].unique() if c != -1])
        isolated_reports = int((df["cluster_label"] == -1).sum())
    else:
        possible_incidents = 0
        isolated_reports = 0
    service_zones = (
        df["service_zone"].nunique()
        if not df.empty and "service_zone" in df.columns
        else 0
    )

    col1, col2, col3 = st.columns(3)
    col1.metric(
        label="TOTAL REPORTS",
        value=total_reports,
        delta=f"+{live_added_count} live simulated" if live_added_count > 0 else None,
    )
    col2.metric(
        label="POSSIBLE INCIDENTS (DBSCAN)",
        value=possible_incidents,
        delta=f"{isolated_reports} isolated",
        delta_color="off",
    )
    col3.metric(label="SERVICE ZONES", value=service_zones)


def render_zone_chart(df: pd.DataFrame) -> None:
    """Display the 'Reports by Service Zone (Actual CSV Output)' bar chart."""
    st.subheader("Reports by Service Zone (Actual CSV Output)")
    if df.empty or "service_zone" not in df.columns:
        st.info(
            "Service Zone chart is wired and ready. Add rows to "
            "data/synthetic_outage_reports.csv to render the bar chart."
        )
        return

    zone_counts = df["service_zone"].value_counts().sort_index().reset_index()
    zone_counts.columns = ["Service Zone", "Report Count"]
    st.bar_chart(data=zone_counts.set_index("Service Zone"))


def render_evaluation_card(eval_results: dict) -> None:
    """Display side-by-side DBSCAN vs. Fixed-Distance Baseline comparison cards & error breakdown."""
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

    if "dbscan_ari" in eval_results and "baseline_ari" in eval_results:
        st.caption(
            f"Adjusted Rand Index (ARI): DBSCAN **{eval_results['dbscan_ari']:.3f}** "
            f"vs. Baseline **{eval_results['baseline_ari']:.3f}** · "
            f"V-Measure: DBSCAN **{eval_results['dbscan_v_measure']:.3f}** "
            f"vs. Baseline **{eval_results['baseline_v_measure']:.3f}**"
        )

    db_b = eval_results.get("dbscan_breakdown")
    bl_b = eval_results.get("baseline_breakdown")
    if db_b and bl_b and db_b.get("total_reports", 0) > 0:
        breakdown_df = pd.DataFrame(
            [
                {
                    "Model": "DBSCAN (Haversine)",
                    "Correct": f"{db_b['correct_reports']}/{db_b['total_reports']}",
                    "Missed as Noise": db_b["missed_as_noise"],
                    "Split / Merged": db_b["split_or_merged"],
                    "Noise False Alarms": db_b["false_alarm_noise"],
                },
                {
                    "Model": "Fixed-Grid Baseline",
                    "Correct": f"{bl_b['correct_reports']}/{bl_b['total_reports']}",
                    "Missed as Noise": bl_b["missed_as_noise"],
                    "Split / Merged": bl_b["split_or_merged"],
                    "Noise False Alarms": bl_b["false_alarm_noise"],
                },
            ]
        )
        st.dataframe(breakdown_df, hide_index=True)

    st.caption(
        "Measured against ground-truth incident_id labels "
        "(incident_id is never passed to DBSCAN as an input)."
    )
