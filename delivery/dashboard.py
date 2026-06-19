"""
Taiwan Tech Job Market Intelligence – Streamlit Dashboard
Run: streamlit run delivery/dashboard.py

DB connection is optional: if unavailable (e.g. Streamlit Cloud demo),
the dashboard automatically falls back to data/sample_jobs.csv.
"""

import json
import sys
from pathlib import Path

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# Allow imports from project root regardless of working directory
ROOT = Path(__file__).parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from processing.cleaner import clean
from processing.analyzer import (
    top_skills,
    salary_by_role,
    hiring_volume_by_company,
    industry_distribution,
    skill_salary_correlation,
    posting_trend,
    experience_salary,
)

SAMPLE_CSV = ROOT / "data" / "sample_jobs.csv"


def _load_from_db(days: int) -> pd.DataFrame:
    from storage.db import load_jobs_df
    return load_jobs_df(days=days)


def _load_from_csv() -> pd.DataFrame:
    df = pd.read_csv(SAMPLE_CSV)
    df["skills"] = df["skills"].apply(
        lambda x: json.loads(x) if pd.notna(x) else []
    )
    return df

# ── Page config ────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="台灣科技業職缺情報",
    page_icon="📊",
    layout="wide",
)

st.title("📊 台灣科技業職缺情報平台")
st.caption("資料來源：104人力銀行  ·  每日自動更新")

# ── Sidebar filters ────────────────────────────────────────────────────────
with st.sidebar:
    st.header("篩選條件")
    days = st.selectbox("資料區間", [30, 60, 90, 180], index=2, format_func=lambda d: f"最近 {d} 天")
    selected_industries = st.multiselect(
        "產業別",
        options=[
            "資訊服務業", "電腦及其週邊設備製造業", "網際網路相關業",
            "電信及通訊相關業", "半導體業", "電子商務業",
        ],
        default=[],
        placeholder="全部產業",
    )
    min_salary = st.number_input("最低月薪篩選 (NTD)", min_value=0, max_value=200_000, step=5_000, value=0)

# ── Data load & clean ──────────────────────────────────────────────────────
@st.cache_data(ttl=3600)
def get_data(days: int) -> pd.DataFrame:
    try:
        raw = _load_from_db(days=days)
        if raw.empty:
            raise ValueError("empty")
        return clean(raw)
    except Exception:
        raw = _load_from_csv()
        return clean(raw)

with st.spinner("載入資料中…"):
    df = get_data(days)

is_demo = not any(df["job_id"].astype(str).str.startswith("demo_") == False)
if is_demo:
    st.info("Demo mode — showing sample data. Connect a PostgreSQL database to see live results.", icon="ℹ️")

if df.empty:
    st.warning(
        "資料庫尚無資料。請先執行：\n"
        "```\npython -m ingestion.run_ingestion --max-pages 5\n```"
    )
    st.stop()

# Apply sidebar filters
if selected_industries:
    df = df[df["industry"].isin(selected_industries)]
if min_salary > 0:
    df = df[df["salary_avg"].isna() | (df["salary_avg"] >= min_salary)]

# ── KPI row ────────────────────────────────────────────────────────────────
col1, col2, col3, col4 = st.columns(4)
col1.metric("職缺總數", f"{len(df):,}")
col2.metric("企業數", f"{df['company_name'].nunique():,}")

salary_df = df[df["salary_avg"].notna()]
if not salary_df.empty:
    col3.metric("中位數月薪", f"NT${int(salary_df['salary_avg'].median()):,}")
    col4.metric("有揭露薪資", f"{len(salary_df) / len(df) * 100:.0f}%")
else:
    col3.metric("中位數月薪", "N/A")
    col4.metric("有揭露薪資", "0%")

st.divider()

# ── Tab layout ─────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["🔧 技能需求", "💰 薪資分析", "🏢 企業排行", "📈 趨勢", "🔍 職缺列表"]
)

# ───────────────────────────── Tab 1: Skills ──────────────────────────────
with tab1:
    st.subheader("熱門技能排行")
    skills_df = top_skills(df, top_n=25)

    if not skills_df.empty:
        fig = px.bar(
            skills_df,
            x="job_count",
            y="canonical_skills",
            orientation="h",
            labels={"job_count": "職缺數", "canonical_skills": "技能"},
            color="job_count",
            color_continuous_scale="Blues",
        )
        fig.update_layout(yaxis={"categoryorder": "total ascending"}, showlegend=False, height=600)
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("技能 × 薪資溢酬")
        top20 = skills_df["canonical_skills"].head(20).tolist()
        corr_df = skill_salary_correlation(df, top20)
        if not corr_df.empty:
            fig2 = px.bar(
                corr_df.head(15),
                x="skill",
                y="median_salary_with",
                color="premium",
                color_continuous_scale="RdYlGn",
                labels={"median_salary_with": "中位數月薪 (NT$)", "skill": "技能", "premium": "薪資溢酬"},
                text="job_count",
            )
            fig2.update_traces(texttemplate="%{text} 職缺", textposition="outside")
            fig2.update_layout(height=450)
            st.plotly_chart(fig2, use_container_width=True)

# ───────────────────────────── Tab 2: Salary ─────────────────────────────
with tab2:
    st.subheader("各職位類別薪資分佈")
    role_salary = salary_by_role(df)

    if not role_salary.empty:
        fig = go.Figure()
        for _, row in role_salary.iterrows():
            fig.add_trace(
                go.Bar(
                    name=row["role_category"],
                    x=[row["role_category"]],
                    y=[row["median"]],
                    error_y=dict(
                        type="data",
                        symmetric=False,
                        array=[row["p75"] - row["median"]],
                        arrayminus=[row["median"] - row["p25"]],
                    ),
                    text=f"n={row['count']}",
                    textposition="outside",
                )
            )
        fig.update_layout(
            yaxis_title="月薪 (NT$)",
            xaxis_title="職位類別",
            showlegend=False,
            height=450,
            yaxis_tickformat=",",
        )
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("年資 vs. 薪資")
    exp_df = experience_salary(df)
    if not exp_df.empty:
        fig3 = px.line(
            exp_df,
            x="exp_label",
            y="median",
            markers=True,
            labels={"exp_label": "年資", "median": "中位數月薪 (NT$)"},
            text="count",
        )
        fig3.update_traces(texttemplate="n=%{text}", textposition="top center")
        fig3.update_layout(yaxis_tickformat=",", height=380)
        st.plotly_chart(fig3, use_container_width=True)

# ───────────────────────────── Tab 3: Companies ───────────────────────────
with tab3:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("招募最積極的企業 Top 20")
        comp_df = hiring_volume_by_company(df)
        if not comp_df.empty:
            fig = px.bar(
                comp_df,
                x="openings",
                y="company_name",
                orientation="h",
                labels={"openings": "開缺數", "company_name": "企業名稱"},
                color="openings",
                color_continuous_scale="Oranges",
            )
            fig.update_layout(yaxis={"categoryorder": "total ascending"}, height=550)
            st.plotly_chart(fig, use_container_width=True)

    with c2:
        st.subheader("產業分佈")
        ind_df = industry_distribution(df)
        if not ind_df.empty:
            fig2 = px.pie(
                ind_df,
                values="job_count",
                names="industry",
                hole=0.35,
            )
            fig2.update_layout(height=550)
            st.plotly_chart(fig2, use_container_width=True)

# ───────────────────────────── Tab 4: Trends ─────────────────────────────
with tab4:
    st.subheader("每週職缺發布量趨勢")
    trend_df = posting_trend(df)
    if not trend_df.empty:
        fig = px.area(
            trend_df,
            x="week",
            y="job_count",
            labels={"week": "週", "job_count": "職缺數"},
        )
        fig.update_layout(height=380)
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("各職位類別佔比趨勢")
    role_time = (
        df[df["appear_date"].notna()]
        .assign(week=lambda d: d["appear_date"].dt.to_period("W").dt.start_time)
        .groupby(["week", "role_category"])
        .size()
        .reset_index(name="count")
    )
    if not role_time.empty:
        fig2 = px.area(
            role_time,
            x="week",
            y="count",
            color="role_category",
            labels={"week": "週", "count": "職缺數", "role_category": "職位類別"},
        )
        fig2.update_layout(height=400)
        st.plotly_chart(fig2, use_container_width=True)

# ───────────────────────────── Tab 5: Job list ───────────────────────────
with tab5:
    st.subheader("職缺列表")
    search = st.text_input("搜尋職缺標題、企業名稱", placeholder="e.g. 資料工程師, Google")

    display = df.copy()
    if search:
        mask = (
            display["title"].str.contains(search, case=False, na=False)
            | display["company_name"].str.contains(search, case=False, na=False)
        )
        display = display[mask]

    display_cols = ["title", "company_name", "industry", "salary_desc", "experience", "appear_date", "job_url"]
    display = display[display_cols].rename(
        columns={
            "title": "職缺名稱",
            "company_name": "企業",
            "industry": "產業",
            "salary_desc": "薪資",
            "experience": "年資",
            "appear_date": "發布日期",
            "job_url": "連結",
        }
    )
    st.dataframe(display, use_container_width=True, height=500)
    st.caption(f"共 {len(display):,} 筆")
