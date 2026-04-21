from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


ROOT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = ROOT_DIR / "study.db"
TABLE_NAME = "study_sessions"
LEVEL_ORDER = ["High", "Medium", "Low"]


def inject_styles() -> None:
    st.markdown(
        """
        <style>
        .stApp {
            background: radial-gradient(circle at top left, #f3f9ff 0%, #e6f2ff 45%, #d9ecff 100%);
            color: #102a43;
        }
        .block-container {
            padding-top: 1.2rem;
            padding-bottom: 2rem;
        }
        div[data-testid="stMetric"] {
            background: rgba(255, 255, 255, 0.88);
            border: 1px solid #c3dcf3;
            border-radius: 14px;
            padding: 0.75rem 0.9rem;
        }
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #eef7ff 0%, #deefff 100%);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data(show_spinner=False)
def load_data(db_path: str) -> pd.DataFrame:
    query = f"SELECT date, day, subject, study_hours, break_hours, productivity_rating, productivity_level FROM {TABLE_NAME}"
    with sqlite3.connect(db_path) as connection:
        data = pd.read_sql_query(query, connection, parse_dates=["date"])
    return data


def main() -> None:
    st.set_page_config(
        page_title="Student Productivity Analytics",
        page_icon="📘",
        layout="wide",
    )
    inject_styles()

    st.title("Student Study & Productivity Analytics")
    st.caption("Monitor study behavior, identify productive patterns, and balance focus across subjects.")

    if not DB_PATH.exists():
        st.error("Database not found. Run `python scripts/etl.py` to create `study.db`.")
        return

    data = load_data(str(DB_PATH))
    if data.empty:
        st.warning("No study records found in the database.")
        return

    day_options = sorted(data["day"].dropna().unique().tolist())
    subject_options = sorted(data["subject"].dropna().unique().tolist())

    st.sidebar.header("Filters")
    selected_days = st.sidebar.multiselect("Day", options=day_options, default=day_options)
    selected_subjects = st.sidebar.multiselect(
        "Subject", options=subject_options, default=subject_options
    )

    filtered = data[data["day"].isin(selected_days) & data["subject"].isin(selected_subjects)].copy()

    if filtered.empty:
        st.warning("No data matches the selected filters.")
        return

    total_study_hours = filtered["study_hours"].sum()
    avg_productivity = filtered["productivity_rating"].mean()
    unique_subjects = filtered["subject"].nunique()

    kpi_col_1, kpi_col_2, kpi_col_3 = st.columns(3)
    kpi_col_1.metric("Total Study Hours", f"{total_study_hours:.1f} hrs")
    kpi_col_2.metric("Avg Productivity", f"{avg_productivity:.2f} / 5")
    kpi_col_3.metric("Subjects Studied", f"{unique_subjects}")

    chart_col_1, chart_col_2 = st.columns(2)

    hours_per_subject = (
        filtered.groupby("subject", as_index=False)["study_hours"].sum().sort_values("study_hours", ascending=False)
    )
    fig_subject_hours = px.bar(
        hours_per_subject,
        x="subject",
        y="study_hours",
        title="Study Hours per Subject",
        color_discrete_sequence=["#6faee8"],
        template="plotly_white",
    )
    fig_subject_hours.update_layout(xaxis_title="Subject", yaxis_title="Study Hours")

    productivity_distribution = (
        filtered["productivity_level"]
        .value_counts()
        .reindex(LEVEL_ORDER, fill_value=0)
        .rename_axis("productivity_level")
        .reset_index(name="count")
    )
    fig_productivity = px.pie(
        productivity_distribution,
        names="productivity_level",
        values="count",
        title="Productivity Distribution",
        hole=0.45,
        color="productivity_level",
        color_discrete_map={"High": "#5fb97f", "Medium": "#f2c96d", "Low": "#ef7d7d"},
    )

    chart_col_1.plotly_chart(fig_subject_hours, use_container_width=True)
    chart_col_2.plotly_chart(fig_productivity, use_container_width=True)

    trend_data = filtered.groupby("date", as_index=False)["study_hours"].sum().sort_values("date")
    fig_trend = px.line(
        trend_data,
        x="date",
        y="study_hours",
        title="Study Trend",
        markers=True,
        color_discrete_sequence=["#4f8fc9"],
        template="plotly_white",
    )
    fig_trend.update_layout(xaxis_title="Date", yaxis_title="Study Hours")

    st.plotly_chart(fig_trend, use_container_width=True)
    st.subheader("Filtered Data")
    st.dataframe(
        filtered.sort_values(["date", "subject"]),
        use_container_width=True,
        hide_index=True,
    )


if __name__ == "__main__":
    main()
