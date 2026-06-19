# Taiwan Tech Job Market Intelligence

> BDA Final Project – Spring 2026, National Taiwan University

A data pipeline that scrapes Taiwan tech job postings from 104.com.tw daily, stores them in PostgreSQL, and delivers a self-serve analytics dashboard for HR teams.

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

### 1. Prerequisites

- Python 3.10+
- Docker + Docker Compose

### 2. Clone and set up

```bash
git clone <repo-url>
cd FinalProject

cp .env.example .env          # edit POSTGRES_PASSWORD if needed
pip install -r requirements.txt
```

### 3. Start the database

```bash
docker compose up -d
```

This spins up PostgreSQL and automatically runs `storage/schema.sql` on first start.

### 4. Run the initial scrape

```bash
python -m ingestion.run_ingestion --max-pages 5
```

`--max-pages 5` collects ~100 jobs per keyword (12 keywords × 100 = ~1,200 jobs).  
Use `--max-pages 50` for a full crawl (~12,000 jobs, takes ~30 min).

### 5. Launch the dashboard

```bash
streamlit run delivery/dashboard.py
```

Open [http://localhost:8501](http://localhost:8501) in your browser.

---

## Evidence of Demand

Run the demand analysis script to regenerate the charts and data used in the report:

```bash
python -m evidence.demand_analysis
```

Output goes to `evidence/output/`:

| File | Contents |
|------|----------|
| `evidence_a_hr_demand.csv / .png` | HR analytics job postings on 104 |
| `evidence_b_market_size.csv / .png` | Taiwan tech job market size by role |
| `evidence_c_pricing_benchmark.csv / .png` | Competitor pricing benchmark |
| `survey_questions.json` | Interview guide for potential customers |
| `demand_summary.json` | TAM / WTP estimates |

---

## Deployment (Streamlit Cloud — Bonus)

### 1. Generate sample data and push to GitHub

```bash
# In WSL / your Python env
python scripts/generate_sample_data.py   # creates data/sample_jobs.csv

git init
git add .
git commit -m "initial commit"
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```

### 2. Deploy on Streamlit Cloud

1. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub
2. Click **New app**
3. Set:
   - **Repository**: `<your-username>/<your-repo>`
   - **Branch**: `main`
   - **Main file path**: `delivery/dashboard.py`
4. Click **Deploy**

The dashboard runs in **demo mode** automatically (reads `data/sample_jobs.csv`).  
A banner says "Demo mode" so graders know it's sample data.

### 3. Optional: connect a live database

If you want live data on Streamlit Cloud, add secrets under **Settings → Secrets**:

```toml
[postgres]
host     = "your-neon-or-supabase-host"
port     = 5432
dbname   = "taiwan_jobs"
user     = "postgres"
password = "yourpassword"
```

Then update `storage/db.py` to read from `st.secrets["postgres"]` when available.

---

## Airflow (Optional — production scheduling)

Airflow has a large dependency tree and requires Linux/macOS (use WSL2 on Windows).  
Install it separately to avoid conflicts with the main stack:

```bash
pip install -r requirements-airflow.txt

export AIRFLOW_HOME=$(pwd)/airflow
airflow db init
airflow users create --username admin --password admin \
  --firstname Taiwan --lastname Jobs --role Admin --email admin@example.com
airflow webserver -p 8080 &
airflow scheduler &
```

The DAG `taiwan_jobs_daily` runs every day at 02:00 CST (18:00 UTC):
1. `scrape_jobs` — scrapes fresh 104.com.tw data
2. `refresh_stats` — rebuilds `daily_skill_counts` and `daily_salary_stats`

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
│       └── daily_pipeline.py # Airflow DAG
├── evidence/
│   ├── demand_analysis.py    # Demand evidence script (Component 2)
│   └── output/               # Generated charts and CSVs (git-ignored)
├── docker-compose.yml
├── requirements.txt          # Core dependencies
├── requirements-airflow.txt  # Airflow (install separately)
└── .env.example
```

---

## Technologies

| Layer      | Tool                  | Reason                                              |
|------------|-----------------------|-----------------------------------------------------|
| Ingestion  | Python `requests`     | 104 exposes a JSON API — no HTML parsing needed     |
| Scheduling | Apache Airflow        | DAG-based orchestration, retry logic, backfill      |
| Storage    | PostgreSQL 15         | Relational model fits jobs ↔ skills JOIN pattern    |
| Processing | Pandas                | Sufficient for ~100k rows; Spark path documented    |
| Delivery   | Streamlit + Plotly    | Interactive dashboard with no frontend code         |
| Evidence   | Matplotlib            | Static charts for the PDF report                    |
| Deployment | Docker Compose (local) / Streamlit Cloud (demo) | Reproducible; free-tier deployable |
