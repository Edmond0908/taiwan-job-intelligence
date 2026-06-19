"""
Takes the raw DataFrame from storage.db.load_jobs_df() and returns a
cleaned, enriched DataFrame ready for analysis.
"""

import pandas as pd

from processing.skills_extractor import categorise_role, extract_skills

EXPERIENCE_ORDER = {
    "不拘": 0,
    "1年以下": 1,
    "1至3年": 2,
    "3至5年": 3,
    "5至10年": 4,
    "10年以上": 5,
}


def clean(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df

    df = df.copy()

    # ── dates ──────────────────────────────────────────────────────────────
    df["appear_date"] = pd.to_datetime(df["appear_date"], errors="coerce")
    df["scraped_date"] = pd.to_datetime(df["scraped_date"], errors="coerce")

    # ── salary ─────────────────────────────────────────────────────────────
    for col in ["salary_low", "salary_high", "salary_avg"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Remove extreme outliers (< 20k or > 500k monthly TWD)
    mask = df["salary_avg"].notna()
    df.loc[mask & (df["salary_avg"] < 20_000), "salary_avg"] = pd.NA
    df.loc[mask & (df["salary_avg"] > 500_000), "salary_avg"] = pd.NA

    # ── role category ───────────────────────────────────────────────────────
    df["role_category"] = df["title"].apply(categorise_role)

    # ── experience ordinal ─────────────────────────────────────────────────
    df["experience_order"] = df["experience"].map(EXPERIENCE_ORDER).fillna(-1).astype(int)

    # ── canonical skills from tags + title ─────────────────────────────────
    def _skills(row):
        tags = row["skills"] if isinstance(row["skills"], list) else []
        return extract_skills(tags, row["title"])

    df["canonical_skills"] = df.apply(_skills, axis=1)

    # ── company size bucket ────────────────────────────────────────────────
    def _size_bucket(s: str) -> str:
        if not isinstance(s, str):
            return "Unknown"
        s = s.replace(",", "").replace("人", "")
        parts = [p.strip() for p in s.replace("~", "-").split("-") if p.strip().isdigit()]
        if not parts:
            return "Unknown"
        n = int(parts[-1])
        if n < 50:
            return "< 50"
        if n < 200:
            return "50–199"
        if n < 500:
            return "200–499"
        if n < 1000:
            return "500–999"
        return "1000+"

    df["size_bucket"] = df["company_size"].apply(_size_bucket)

    return df
