from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[1]
DEFAULT_INPUT_PATH = ROOT_DIR / "data" / "study_logs.csv"
DEFAULT_DB_PATH = ROOT_DIR / "study.db"
TABLE_NAME = "study_sessions"

REQUIRED_COLUMNS = [
    "date",
    "day",
    "subject",
    "study_hours",
    "break_hours",
    "productivity_rating",
]


def productivity_level(rating: int) -> str:
    if rating >= 4:
        return "High"
    if rating == 3:
        return "Medium"
    return "Low"


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    missing_columns = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_columns:
        raise ValueError(f"Missing required columns: {', '.join(missing_columns)}")

    cleaned = df[REQUIRED_COLUMNS].copy()
    cleaned["date"] = pd.to_datetime(cleaned["date"], errors="coerce")
    cleaned["subject"] = cleaned["subject"].astype(str).str.strip().str.title()

    for numeric_column in ["study_hours", "break_hours", "productivity_rating"]:
        cleaned[numeric_column] = pd.to_numeric(cleaned[numeric_column], errors="coerce")

    cleaned = cleaned.dropna(
        subset=["date", "subject", "study_hours", "break_hours", "productivity_rating"]
    )

    cleaned["day"] = cleaned["date"].dt.day_name()
    cleaned = cleaned[cleaned["study_hours"] >= 0]
    cleaned = cleaned[cleaned["break_hours"] >= 0]
    cleaned = cleaned[cleaned["productivity_rating"].between(1, 5)]

    cleaned["productivity_rating"] = cleaned["productivity_rating"].round().astype(int)
    cleaned["productivity_level"] = cleaned["productivity_rating"].map(productivity_level)

    cleaned = cleaned.sort_values(["date", "subject"]).reset_index(drop=True)
    cleaned["date"] = cleaned["date"].dt.strftime("%Y-%m-%d")
    return cleaned


def run_etl(input_path: Path, db_path: Path) -> None:
    raw_data = pd.read_csv(input_path)
    processed_data = clean_data(raw_data)

    with sqlite3.connect(db_path) as connection:
        processed_data.to_sql(TABLE_NAME, connection, if_exists="replace", index=False)

    print(f"ETL completed. {len(processed_data)} records loaded into '{db_path}'.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Load, clean, and store student study analytics data in SQLite."
    )
    parser.add_argument("--input", default=str(DEFAULT_INPUT_PATH), help="Path to input CSV file")
    parser.add_argument("--db", default=str(DEFAULT_DB_PATH), help="Path to output SQLite database")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run_etl(Path(args.input), Path(args.db))
