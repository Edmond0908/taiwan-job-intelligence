"""
Airflow DAG: daily ingestion + analytics refresh.

Schedule: 02:00 Taiwan time every day.
  1. scrape_jobs   – hits 104.com.tw and upserts fresh postings
  2. refresh_stats – recomputes daily_skill_counts & daily_salary_stats tables
"""

from __future__ import annotations

from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator

DEFAULT_ARGS = {
    "owner": "taiwan-jobs",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "email_on_failure": False,
}


def _scrape_jobs() -> None:
    import logging
    from ingestion.scraper_104 import KEYWORDS, scrape_all
    from storage.db import upsert_jobs

    logger = logging.getLogger(__name__)
    batch: list[dict] = []

    for job in scrape_all(keywords=KEYWORDS, max_pages=10):
        batch.append(job)
        if len(batch) >= 200:
            upsert_jobs(batch)
            batch.clear()

    if batch:
        upsert_jobs(batch)
    logger.info("Daily scrape complete.")


def _refresh_stats() -> None:
    """
    Recompute materialised summary tables used by the dashboard for fast queries.
    This avoids running GROUP BY over the full jobs table on every page load.
    """
    import logging
    from datetime import date
    import pandas as pd
    from storage.db import get_conn, load_jobs_df
    from processing.cleaner import clean
    from processing.analyzer import top_skills, salary_by_role

    logger = logging.getLogger(__name__)
    today = date.today()

    df = clean(load_jobs_df(days=90))
    if df.empty:
        logger.warning("No data to refresh stats.")
        return

    # ── skill counts ───────────────────────────────────────────────────────
    skill_rows = [
        (today, row["canonical_skills"], int(row["job_count"]))
        for _, row in top_skills(df, top_n=50).iterrows()
    ]

    # ── salary stats ───────────────────────────────────────────────────────
    salary_rows = [
        (
            today,
            row["role_category"],
            int(row["p25"]),
            int(row["median"]),
            int(row["p75"]),
            int(row["count"]),
        )
        for _, row in salary_by_role(df).iterrows()
    ]

    import psycopg2.extras
    from storage.db import get_conn

    with get_conn() as conn:
        with conn.cursor() as cur:
            # Delete today's existing snapshot before re-inserting
            cur.execute(
                "DELETE FROM daily_skill_counts WHERE snapshot_date = %s", (today,)
            )
            cur.execute(
                "DELETE FROM daily_salary_stats WHERE snapshot_date = %s", (today,)
            )
            if skill_rows:
                psycopg2.extras.execute_values(
                    cur,
                    "INSERT INTO daily_skill_counts VALUES %s",
                    skill_rows,
                )
            if salary_rows:
                psycopg2.extras.execute_values(
                    cur,
                    "INSERT INTO daily_salary_stats VALUES %s",
                    salary_rows,
                )

    logger.info(
        "Stats refreshed: %d skill rows, %d salary rows.",
        len(skill_rows),
        len(salary_rows),
    )


with DAG(
    dag_id="taiwan_jobs_daily",
    default_args=DEFAULT_ARGS,
    description="Daily 104.com.tw scrape + analytics refresh",
    schedule_interval="0 18 * * *",  # 02:00 CST = 18:00 UTC
    start_date=datetime(2024, 1, 1),
    catchup=False,
    tags=["taiwan-jobs", "ingestion"],
) as dag:

    t1 = PythonOperator(
        task_id="scrape_jobs",
        python_callable=_scrape_jobs,
        execution_timeout=timedelta(hours=2),
    )

    t2 = PythonOperator(
        task_id="refresh_stats",
        python_callable=_refresh_stats,
        execution_timeout=timedelta(minutes=15),
    )

    t1 >> t2
