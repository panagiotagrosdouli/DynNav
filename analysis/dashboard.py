"""Read-only dashboard for retained statistical summaries (not new experiments)."""

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

DATA_DIR = Path(__file__).resolve().parents[1] / "contributions" / "_unsorted" / "results"
SUMMARY_PATH = DATA_DIR / "statistical_summary.csv"
TESTS_PATH = DATA_DIR / "t_test_results.csv"

st.set_page_config(page_title="DynNav Research Analytics", layout="wide")
st.title("DynNav — Research Analytics Dashboard")
st.info(
    "Retained legacy statistical summaries only. Provenance and experimental design "
    "must be reviewed before drawing research conclusions. This page does not "
    "execute experiments or demonstrate physical robot validation."
)
st.caption(
    "Source: contributions/_unsorted/results/statistical_summary.csv and "
    "t_test_results.csv. Intervals use the retained normal approximation "
    "(1.96 × sample SD / √N); small samples and dependence can limit coverage."
)


@st.cache_data
def load_data(summary_path: str, tests_path: str):
    stats = pd.read_csv(summary_path)
    tests = pd.read_csv(tests_path)
    if not {"metric", "variant", "mean", "ci_95", "N"}.issubset(stats.columns):
        raise ValueError("Statistical summary is missing required columns.")
    if not {"metric", "mean_A", "mean_B", "p_value"}.issubset(tests.columns):
        raise ValueError("T-test summary is missing required columns.")
    return stats, tests


try:
    stats_df, ttest_df = load_data(str(SUMMARY_PATH), str(TESTS_PATH))
except (OSError, ValueError, pd.errors.ParserError) as exc:
    st.error(f"Retained evidence could not be loaded: {exc}")
    st.stop()

if stats_df.empty:
    st.warning("No retained summary rows are available.")
    st.stop()

st.sidebar.header("Controls")
metric = st.sidebar.selectbox("Select metric", stats_df["metric"].unique())
variants = stats_df["variant"].unique()
selected = st.sidebar.multiselect("Select variants", variants, default=list(variants))
filtered = stats_df[
    (stats_df["metric"] == metric) & stats_df["variant"].isin(selected)
]

st.subheader(f"Mean and retained interval — {metric}")
if filtered.empty:
    st.info("Select at least one variant with data for this metric.")
else:
    fig = px.bar(filtered, x="variant", y="mean", error_y="ci_95", hover_data=["N"])
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(filtered, use_container_width=True)

st.download_button(
    "Download retained statistical summary", SUMMARY_PATH.read_bytes(),
    file_name=SUMMARY_PATH.name, mime="text/csv",
)

st.subheader("Retained t-test results")
st.dataframe(ttest_df, use_container_width=True)
st.download_button(
    "Download retained t-test results", TESTS_PATH.read_bytes(),
    file_name=TESTS_PATH.name, mime="text/csv",
)
st.caption(
    "The 0.05 threshold is nominal and unadjusted for multiple comparisons. "
    "A small p-value is not evidence of practical improvement, and a large "
    "p-value does not establish equivalence."
)

for _, row in ttest_df.iterrows():
    p_value = pd.to_numeric(row["p_value"], errors="coerce")
    name = row["metric"]
    if pd.isna(p_value) or not 0 <= p_value <= 1:
        st.warning(f"{name}: no valid retained p-value.")
    elif p_value < 0.05:
        st.write(f"{name}: nominal p < 0.05 (p = {p_value:.2e}).")
    else:
        st.write(f"{name}: nominal threshold not met (p = {p_value:.2e}).")
