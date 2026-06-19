# Taiwan Tech Job Market Intelligence

A data pipeline that scrapes Taiwan tech job postings from 104.com.tw daily, stores them in PostgreSQL, and serves a self-serve analytics dashboard for HR teams.

**Live demo:** [taiwan-job-intelligence.streamlit.app](https://taiwan-job-intelligence-9ojgpbwfjop8gxkvqkkpk5.streamlit.app/)

---

## Architecture

```
┌──────────────────────────────────────────────────────────────────────┐
│  Ingestion (daily, Airflow)                                          │
│  104.com.tw Search API  ──►  scraper_104.py  ──►  upsert_jobs()     │
└───────────────────────────────────────┬──────────────────────────────┘
                                        │ raw job rows + skill tags
                                        ▼
┌──────────────────────────────────────────────────────────────────────┐
│  Storage (PostgreSQL)                                                │
│   jobs  ·  job_skills  ·  daily_skill_counts  ·  daily_salary_stats │
└───────────────────────────────────────┬──────────────────────────────┘
                                        │
          ┌─────────────────────────────┼──────────────────────────┐
          ▼                             ▼                          ▼
   cleaner.py                   analyzer.py               dashboard.py
   (normalise,               (salary, skills,           (Streamlit, served
    categorise)               companies, trends)         on port 8501)
```

---

## Quick Start

**Prerequisites:** Python 3.10+, Docker

```bash
git clone <repo-url>
cd FinalProject

cp .env.example .env
pip install -r requirements.txt

docker compose up -d                                    # start PostgreSQL
python -m ingestion.run_ingestion --max-pages 5         # ~1,200 jobs
streamlit run delivery/dashboard.py                     # open localhost:8501
```

`--max-pages 50` runs a full crawl (~12,000 jobs, ~30 min).

---

## Project Structure

```
FinalProject/
├── ingestion/
│   ├── scraper_104.py        # 104.com.tw JSON API scraper
│   └── run_ingestion.py      # CLI entry point
├── storage/
│   ├── schema.sql            # PostgreSQL schema (4 tables)
│   └── db.py                 # Connection, upsert, query helpers
├── processing/
│   ├── cleaner.py            # Data normalisation + role categorisation
│   ├── skills_extractor.py   # Canonical skill mapping (50+ tech skills)
│   └── analyzer.py           # Analytics: salary, skills, companies, trends
├── delivery/
│   └── dashboard.py          # Streamlit dashboard (5 tabs)
├── airflow/
│   └── dags/
│       └── daily_pipeline.py # Daily scrape + stats refresh DAG
├── evidence/
│   ├── demand_analysis.py    # Demand evidence data collection
│   └── output/               # Generated charts and CSVs
├── scripts/
│   └── generate_sample_data.py  # Generates data/sample_jobs.csv for demo
├── data/
│   └── sample_jobs.csv       # Sample dataset (used when no DB available)
├── docker-compose.yml
├── requirements.txt
├── requirements-airflow.txt
└── .env.example
```

---

## Airflow (production scheduling)

Airflow requires Linux/macOS (WSL2 on Windows). Install separately:

```bash
pip install -r requirements-airflow.txt

export AIRFLOW_HOME=$(pwd)/airflow
airflow db init
airflow users create --username admin --password admin \
  --firstname Admin --lastname User --role Admin --email admin@example.com
airflow webserver -p 8080 &
airflow scheduler &
```

The DAG `taiwan_jobs_daily` runs at 02:00 CST every day:
1. `scrape_jobs` — fresh 104.com.tw data
2. `refresh_stats` — rebuilds summary tables

---

## Technologies

| Layer      | Tool                            | Reason                                           |
|------------|---------------------------------|--------------------------------------------------|
| Ingestion  | Python `requests`               | 104 exposes a JSON API — no HTML parsing needed  |
| Scheduling | Apache Airflow                  | DAG orchestration, retry logic, backfill         |
| Storage    | PostgreSQL 15                   | Relational model fits jobs ↔ skills JOIN         |
| Processing | Pandas                          | Sufficient for ~100k rows                        |
| Delivery   | Streamlit + Plotly              | Interactive dashboard with no frontend code      |
| Deployment | Docker Compose / Streamlit Cloud| Reproducible locally; free-tier cloud demo       |
