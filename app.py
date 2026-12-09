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
