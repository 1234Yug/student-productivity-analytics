# Student Study & Productivity Analytics Dashboard

A lightweight analytics project that tracks student study behavior, processes it through a simple ETL pipeline, stores cleaned data in SQLite, and visualizes insights with Streamlit.

## Project Structure

```
student-productivity-analytics/
├── app/
│   └── dashboard.py
├── data/
│   └── study_logs.csv
├── scripts/
│   └── etl.py
├── outputs/
├── study.db
├── README.md
└── requirements.txt
```

## Features

- Daily study tracking by date, day, and subject
- ETL pipeline with cleaning and enrichment (`productivity_level`)
- SQLite storage for analytics-ready querying
- Interactive dashboard with filters, KPIs, and charts

## Dataset Columns

- `date`
- `day`
- `subject`
- `study_hours`
- `break_hours`
- `productivity_rating`

### Derived Column

`productivity_level` from `productivity_rating`:

- `High`: rating >= 4
- `Medium`: rating == 3
- `Low`: rating < 3

## Setup

1. Create and activate a virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

## Run ETL

```bash
python scripts/etl.py
```

Optional custom paths:

```bash
python scripts/etl.py --input data/study_logs.csv --db study.db
```

## Run Dashboard

```bash
python -m streamlit run app/dashboard.py
```

## Dashboard Contents

- Filters: day, subject
- KPIs: total study hours, average productivity rating, number of subjects studied
- Charts:
  - Study hours per subject
  - Productivity level distribution
  - Study-hours trend over time

## Enhanced Dashboard Elements

- Extra filters: productivity level and date range
- Additional KPIs: total break hours, top focus subject, session count, study/break ratio
- Extra charts:
  - Study vs break pattern by day
  - Study-time vs productivity correlation
- Data table with CSV download for filtered records
