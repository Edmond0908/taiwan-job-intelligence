"""
Database helpers.
All connection config comes from environment variables (see .env.example).
"""

import os
import logging
from contextlib import contextmanager
from typing import Generator

import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

_DSN = (
    f"host={os.getenv('POSTGRES_HOST', 'localhost')} "
    f"port={os.getenv('POSTGRES_PORT', '5432')} "
    f"dbname={os.getenv('POSTGRES_DB', 'taiwan_jobs')} "
    f"user={os.getenv('POSTGRES_USER', 'postgres')} "
    f"password={os.getenv('POSTGRES_PASSWORD', 'yourpassword')}"
)


@contextmanager
def get_conn() -> Generator[psycopg2.extensions.connection, None, None]:
    conn = psycopg2.connect(_DSN)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_schema() -> None:
    schema_path = os.path.join(os.path.dirname(__file__), "schema.sql")
    with open(schema_path) as f:
        sql = f.read()
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
    logger.info("Schema initialised.")


def upsert_jobs(jobs: list[dict]) -> None:
    if not jobs:
        return

    job_rows = [
        (
            j["job_id"], j["title"], j.get("search_keyword"), j.get("company_name"),
            j.get("company_id"), j.get("industry"), j.get("company_size"),
            j.get("salary_desc"), j.get("salary_low"), j.get("salary_high"),
            j.get("salary_avg"), j.get("experience"), j.get("education"),
            j.get("job_type"), j.get("job_url"), j.get("appear_date"),
            j.get("scraped_date"),
        )
        for j in jobs
    ]

    upsert_sql = """
        INSERT INTO jobs (
            job_id, title, search_keyword, company_name, company_id,
            industry, company_size, salary_desc, salary_low, salary_high,
            salary_avg, experience, education, job_type, job_url,
            appear_date, scraped_date
        ) VALUES %s
        ON CONFLICT (job_id) DO UPDATE SET
            salary_low   = EXCLUDED.salary_low,
            salary_high  = EXCLUDED.salary_high,
            salary_avg   = EXCLUDED.salary_avg,
            salary_desc  = EXCLUDED.salary_desc,
            scraped_date = EXCLUDED.scraped_date,
            updated_at   = NOW()
    """

    skill_rows = [
        (j["job_id"], skill)
        for j in jobs
        for skill in j.get("tags", [])
        if skill
    ]

    with get_conn() as conn:
        with conn.cursor() as cur:
            psycopg2.extras.execute_values(cur, upsert_sql, job_rows)
            if skill_rows:
                psycopg2.extras.execute_values(
                    cur,
                    """
                    INSERT INTO job_skills (job_id, skill) VALUES %s
                    ON CONFLICT DO NOTHING
                    """,
                    skill_rows,
                )

    logger.debug("Upserted %d jobs, %d skill rows.", len(jobs), len(skill_rows))


def load_jobs_df(days: int = 90):
    """Return a pandas DataFrame of jobs posted in the last *days* days."""
    import pandas as pd

    sql = """
        SELECT
            j.job_id, j.title, j.search_keyword, j.company_name, j.industry,
            j.company_size, j.salary_low, j.salary_high, j.salary_avg,
            j.experience, j.education, j.appear_date, j.scraped_date,
            ARRAY_AGG(js.skill) FILTER (WHERE js.skill IS NOT NULL) AS skills
        FROM jobs j
        LEFT JOIN job_skills js ON j.job_id = js.job_id
        WHERE j.appear_date >= CURRENT_DATE - INTERVAL '%s days'
        GROUP BY j.job_id
        ORDER BY j.appear_date DESC
    """
    with get_conn() as conn:
        df = pd.read_sql_query(sql, conn, params=(days,))
    return df


def load_skill_trend(top_n: int = 20):
    """Return daily skill counts for the top-N skills."""
    import pandas as pd

    sql = """
        SELECT
            j.appear_date AS date,
            js.skill,
            COUNT(*) AS job_count
        FROM jobs j
        JOIN job_skills js ON j.job_id = js.job_id
        WHERE j.appear_date >= CURRENT_DATE - INTERVAL '90 days'
        GROUP BY j.appear_date, js.skill
    """
    with get_conn() as conn:
        df = pd.read_sql_query(sql, conn)
    if df.empty:
        return df
    top_skills = (
        df.groupby("skill")["job_count"].sum().nlargest(top_n).index.tolist()
    )
    return df[df["skill"].isin(top_skills)]


def load_salary_by_role():
    """Return salary stats grouped by normalised role category."""
    import pandas as pd

    sql = """
        SELECT title, salary_avg, salary_low, salary_high, industry, company_size
        FROM jobs
        WHERE salary_avg IS NOT NULL
          AND appear_date >= CURRENT_DATE - INTERVAL '90 days'
    """
    with get_conn() as conn:
        df = pd.read_sql_query(sql, conn)
    return df
