import streamlit as st
import pandas as pd


# 1. TOP KPI SUMMARY CARDS
def render_top_kpis(df):

    total_reports = len(df)

    # Count unique cluster labels, excluding -1
    possible_incidents = len([
        c for c in df['cluster_label'].unique() if c != -1
    ])

    service_zones = df['service_zone'].nunique()

    col1, col2, col3 = st.columns(3)

    col1.metric(
        label="TOTAL REPORTS",
        value=total_reports
    )

    col2.metric(
        label="POSSIBLE INCIDENTS (DBSCAN)",
        value=possible_incidents
    )

    col3.metric(
        label="SERVICE ZONES",
        value=service_zones
    )


# 2. REPORTS BY SERVICE ZONE CHART
def render_zone_chart(df):

    st.subheader("Reports by Service Zone (Actual CSV Output)")

    zone_counts = df['service_zone'].value_counts().reset_index()

    zone_counts.columns = ['Service Zone', 'Report Count']

    st.bar_chart(
        data=zone_counts.set_index('Service Zone')
    )


# 3. EVALUATION COMPARISON CARDS
def render_evaluation_card(eval_results):

    st.subheader("Model Evaluation Comparison")

    col1, col2 = st.columns(2)

    # Confirm these dictionary keys with Tia
    dbscan_score = eval_results["dbscan_agreement"]
    baseline_score = eval_results["baseline_agreement"]

    col1.metric(
        label="DBSCAN Cluster Agreement",
        value=f"{dbscan_score:.2f}%"
    )

    col2.metric(
        label="Fixed-Distance Baseline",
        value=f"{baseline_score:.2f}%"
    )

    st.caption(
        "Measured against ground-truth incident_id labels "
        "(incident_id is never passed to DBSCAN as an input)."
    )
