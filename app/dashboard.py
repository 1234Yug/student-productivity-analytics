from __future__ import annotations

import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st


ROOT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = ROOT_DIR / "study.db"
TABLE_NAME = "study_sessions"
DAY_ORDER = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]
LEVEL_ORDER = ["High", "Medium", "Low"]
TABLE_FIELDS = [
    "date",
    "day",
    "subject",
    "study_hours",
    "break_hours",
    "productivity_rating",
    "productivity_level",
]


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
        .section-title {
            font-size: 1.05rem;
            font-weight: 700;
            color: #1d3557;
            margin-top: 0.6rem;
            margin-bottom: 0.5rem;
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


def ordered_days(days: list[str]) -> list[str]:
    return [day for day in DAY_ORDER if day in days]


def trend_figure(filtered: pd.DataFrame) -> px.line:
    trend_data = filtered.groupby("date", as_index=False)["study_hours"].sum().sort_values("date")
    figure = px.line(
        trend_data,
        x="date",
        y="study_hours",
        title="Study Trend",
        markers=True,
        color_discrete_sequence=["#4f8fc9"],
        template="plotly_white",
    )
    figure.update_layout(xaxis_title="Date", yaxis_title="Study Hours")
    return figure


def break_pattern_figure(filtered: pd.DataFrame) -> px.bar:
    break_pattern = (
        filtered.groupby("day", as_index=False)[["study_hours", "break_hours"]]
        .sum()
        .assign(day=lambda frame: pd.Categorical(frame["day"], categories=DAY_ORDER, ordered=True))
        .sort_values("day")
    )
    long_format = break_pattern.melt(id_vars="day", var_name="metric", value_name="hours")
    long_format["metric"] = long_format["metric"].map(
        {"study_hours": "Study Hours", "break_hours": "Break Hours"}
    )

    figure = px.bar(
        long_format,
        x="day",
        y="hours",
        color="metric",
        barmode="group",
        title="Study vs Break Pattern by Day",
        color_discrete_map={"Study Hours": "#6faee8", "Break Hours": "#ef9e7b"},
        template="plotly_white",
    )
    figure.update_layout(xaxis_title="Day", yaxis_title="Hours", legend_title="")
    return figure


def correlation_figure(filtered: pd.DataFrame) -> px.scatter:
    figure = px.scatter(
        filtered,
        x="study_hours",
        y="productivity_rating",
        color="subject",
        size="break_hours",
        hover_data=["date", "day", "productivity_level"],
        title="Study Time vs Productivity Correlation",
        template="plotly_white",
    )
    figure.update_layout(xaxis_title="Study Hours", yaxis_title="Productivity Rating")

    if len(filtered) > 1 and filtered["study_hours"].nunique() > 1:
        x_values = filtered["study_hours"].to_numpy()
        y_values = filtered["productivity_rating"].to_numpy()
        slope, intercept = np.polyfit(x_values, y_values, deg=1)
        line_x = np.linspace(x_values.min(), x_values.max(), 100)
        line_y = slope * line_x + intercept
        figure.add_scatter(
            x=line_x,
            y=line_y,
            mode="lines",
            name="Trendline",
            line={"color": "#1d3557", "width": 2},
        )

    return figure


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

    day_options = ordered_days(data["day"].dropna().unique().tolist())
    subject_options = sorted(data["subject"].dropna().unique().tolist())
    level_options = [level for level in LEVEL_ORDER if level in data["productivity_level"].unique()]

    min_date = data["date"].min().date()
    max_date = data["date"].max().date()

    st.sidebar.header("Filters")
    selected_days = st.sidebar.multiselect("Day", options=day_options, default=day_options)
    selected_subjects = st.sidebar.multiselect(
        "Subject", options=subject_options, default=subject_options
    )
    selected_levels = st.sidebar.multiselect(
        "Productivity Level", options=LEVEL_ORDER, default=level_options
    )
    selected_date_range = st.sidebar.date_input(
        "Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )

    if isinstance(selected_date_range, tuple) and len(selected_date_range) == 2:
        start_date, end_date = selected_date_range
    else:
        start_date = selected_date_range
        end_date = selected_date_range

    filtered = data[
        data["day"].isin(selected_days)
        & data["subject"].isin(selected_subjects)
        & data["productivity_level"].isin(selected_levels)
        & data["date"].dt.date.between(start_date, end_date)
    ].copy()

    if filtered.empty:
        st.warning("No data matches the selected filters.")
        return

    total_study_hours = filtered["study_hours"].sum()
    total_break_hours = filtered["break_hours"].sum()
    avg_productivity = filtered["productivity_rating"].mean()
    unique_subjects = filtered["subject"].nunique()
    session_count = len(filtered)

    focus_subject_data = (
        filtered.groupby("subject", as_index=False)["study_hours"]
        .sum()
        .sort_values("study_hours", ascending=False)
    )
    top_subject = focus_subject_data.iloc[0]["subject"]
    top_subject_hours = focus_subject_data.iloc[0]["study_hours"]

    study_break_ratio = total_study_hours / total_break_hours if total_break_hours > 0 else 0.0

    kpi_col_1, kpi_col_2, kpi_col_3, kpi_col_4 = st.columns(4)
    kpi_col_1.metric("Total Study Hours", f"{total_study_hours:.1f} hrs")
    kpi_col_2.metric("Avg Productivity", f"{avg_productivity:.2f} / 5")
    kpi_col_3.metric("Subjects Studied", f"{unique_subjects}")
    kpi_col_4.metric("Total Break Hours", f"{total_break_hours:.1f} hrs")

    st.markdown(
        f"**Focus Subject:** `{top_subject}` ({top_subject_hours:.1f} hrs)  |  "
        f"**Sessions:** `{session_count}`  |  **Study/Break Ratio:** `{study_break_ratio:.2f}`"
    )

    chart_col_1, chart_col_2 = st.columns(2)

    hours_per_subject = focus_subject_data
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

    secondary_chart_col_1, secondary_chart_col_2 = st.columns(2)
    secondary_chart_col_1.plotly_chart(trend_figure(filtered), use_container_width=True)
    secondary_chart_col_2.plotly_chart(break_pattern_figure(filtered), use_container_width=True)

    st.plotly_chart(correlation_figure(filtered), use_container_width=True)

    display_data = filtered[TABLE_FIELDS].copy().sort_values(["date", "subject"])
    display_data["date"] = display_data["date"].dt.strftime("%Y-%m-%d")
    st.markdown('<div class="section-title">Study Session Records</div>', unsafe_allow_html=True)
    st.dataframe(display_data, use_container_width=True, hide_index=True)
    st.download_button(
        "Download Filtered Data (CSV)",
        data=display_data.to_csv(index=False).encode("utf-8"),
        file_name="filtered_study_sessions.csv",
        mime="text/csv",
    )


if __name__ == "__main__":
    main()
