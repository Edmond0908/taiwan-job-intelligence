"""
High-level analytics computed on the cleaned DataFrame.
All functions return DataFrames suitable for direct use in Streamlit charts.
"""

import pandas as pd
import numpy as np


def top_skills(df: pd.DataFrame, top_n: int = 25) -> pd.DataFrame:
    """Frequency of each canonical skill across all postings."""
    exploded = df.explode("canonical_skills").dropna(subset=["canonical_skills"])
    counts = (
        exploded.groupby("canonical_skills")
        .size()
        .reset_index(name="job_count")
        .sort_values("job_count", ascending=False)
        .head(top_n)
    )
    return counts


def salary_by_role(df: pd.DataFrame) -> pd.DataFrame:
    """Percentile salary breakdown per role category."""
    sub = df[df["salary_avg"].notna()].copy()
    result = (
        sub.groupby("role_category")["salary_avg"]
        .agg(
            count="count",
            p25=lambda x: int(np.percentile(x, 25)),
            median=lambda x: int(np.percentile(x, 50)),
            p75=lambda x: int(np.percentile(x, 75)),
            mean="mean",
        )
        .reset_index()
        .sort_values("median", ascending=False)
    )
    result["mean"] = result["mean"].round(0).astype(int)
    return result[result["count"] >= 5]  # suppress noisy categories


def hiring_volume_by_company(df: pd.DataFrame, top_n: int = 20) -> pd.DataFrame:
    """Companies with the most open positions."""
    return (
        df.groupby("company_name")
        .size()
        .reset_index(name="openings")
        .sort_values("openings", ascending=False)
        .head(top_n)
    )


def industry_distribution(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.groupby("industry")
        .size()
        .reset_index(name="job_count")
        .sort_values("job_count", ascending=False)
        .head(15)
    )


def skill_salary_correlation(df: pd.DataFrame, top_skills_list: list[str]) -> pd.DataFrame:
    """Median salary for jobs that require each skill (vs. without)."""
    rows = []
    sub = df[df["salary_avg"].notna()]
    for skill in top_skills_list:
        has_skill = sub["canonical_skills"].apply(lambda s: skill in s)
        if has_skill.sum() < 5:
            continue
        med_with = sub.loc[has_skill, "salary_avg"].median()
        med_without = sub.loc[~has_skill, "salary_avg"].median()
        rows.append(
            {
                "skill": skill,
                "median_salary_with": int(med_with),
                "median_salary_without": int(med_without) if not pd.isna(med_without) else 0,
                "premium": int(med_with - (med_without or med_with)),
                "job_count": int(has_skill.sum()),
            }
        )
    return (
        pd.DataFrame(rows)
        .sort_values("median_salary_with", ascending=False)
    )


def posting_trend(df: pd.DataFrame) -> pd.DataFrame:
    """Weekly job posting count over the available date range."""
    trend = (
        df.set_index("appear_date")
        .resample("W")
        .size()
        .reset_index(name="job_count")
    )
    trend.columns = ["week", "job_count"]
    return trend


def experience_salary(df: pd.DataFrame) -> pd.DataFrame:
    """Median salary by experience band."""
    sub = df[df["salary_avg"].notna() & (df["experience_order"] >= 0)]
    order_map = {0: "不拘", 1: "1年以下", 2: "1–3年", 3: "3–5年", 4: "5–10年", 5: "10年以上"}
    sub = sub.copy()
    sub["exp_label"] = sub["experience_order"].map(order_map)
    result = (
        sub.groupby(["experience_order", "exp_label"])["salary_avg"]
        .agg(median="median", count="count")
        .reset_index()
        .sort_values("experience_order")
    )
    result["median"] = result["median"].round(0).astype(int)
    return result[result["count"] >= 5]
