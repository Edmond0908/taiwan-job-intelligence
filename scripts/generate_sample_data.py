"""
Generate realistic synthetic job data for demo / Streamlit Cloud deployment.
Run once before pushing to GitHub:
    python scripts/generate_sample_data.py
Output: data/sample_jobs.csv  (~300 records)
"""

import random
import json
import pandas as pd
from datetime import date, timedelta
from pathlib import Path

random.seed(42)

OUTPUT = Path(__file__).parent.parent / "data" / "sample_jobs.csv"

# ── Reference data ─────────────────────────────────────────────────────────

COMPANIES = [
    ("Google Taiwan",           "資訊服務業",           "1000+",    (150_000, 280_000)),
    ("LINE Taiwan",             "網際網路相關業",        "500-999",  (100_000, 200_000)),
    ("Shopee Taiwan",           "電子商務業",            "1000+",    (90_000,  180_000)),
    ("Trend Micro",             "資訊服務業",            "1000+",    (80_000,  160_000)),
    ("KKBOX",                   "網際網路相關業",        "100-199",  (70_000,  140_000)),
    ("91App",                   "電子商務業",            "100-199",  (65_000,  130_000)),
    ("Appier",                  "資訊服務業",            "200-499",  (90_000,  160_000)),
    ("Garena",                  "網際網路相關業",        "1000+",    (85_000,  160_000)),
    ("Synology",                "電腦及其週邊設備製造業","500-999",  (75_000,  150_000)),
    ("iKala",                   "資訊服務業",            "100-199",  (70_000,  130_000)),
    ("PChome Online",           "電子商務業",            "500-999",  (60_000,  120_000)),
    ("momo富邦媒體",            "電子商務業",            "1000+",    (55_000,  110_000)),
    ("Asus",                    "電腦及其週邊設備製造業","1000+",    (60_000,  120_000)),
    ("Acer",                    "電腦及其週邊設備製造業","1000+",    (55_000,  110_000)),
    ("Chunghwa Telecom",        "電信及通訊相關業",      "1000+",    (60_000,  115_000)),
    ("FarEasTone",              "電信及通訊相關業",      "1000+",    (58_000,  110_000)),
    ("Cathay Financial Holdings","金融業",               "1000+",    (65_000,  130_000)),
    ("Fubon Financial",         "金融業",                "1000+",    (63_000,  125_000)),
    ("MediaTek",                "半導體業",              "1000+",    (80_000,  170_000)),
    ("TSMC",                    "半導體業",              "1000+",    (85_000,  180_000)),
    ("Wistron",                 "電腦及其週邊設備製造業","1000+",    (55_000,  100_000)),
    ("Maicoin",                 "金融業",                "50-99",    (80_000,  160_000)),
    ("17Live",                  "網際網路相關業",        "200-499",  (70_000,  140_000)),
    ("Gogoro",                  "其他製造業",            "500-999",  (70_000,  140_000)),
    ("KKday",                   "旅遊及休閒業",          "100-199",  (60_000,  120_000)),
]

ROLES = {
    "Backend":      (["後端工程師", "Backend Engineer", "Python Engineer", "Java Engineer", "Node.js Engineer"],
                     [["Python","Django","FastAPI","PostgreSQL","Redis"],
                      ["Java","Spring Boot","MySQL","Kafka","Docker"],
                      ["Node.js","TypeScript","MongoDB","Redis","AWS"],
                      ["Go","Docker","Kubernetes","PostgreSQL","REST API"],
                      ["Python","Flask","PostgreSQL","Docker","Git"]],
                     0.9),
    "Frontend":     (["前端工程師", "Frontend Engineer", "React Engineer", "Vue.js Engineer"],
                     [["React","TypeScript","HTML/CSS","REST API","Git"],
                      ["Vue.js","JavaScript","HTML/CSS","Webpack","Git"],
                      ["React","Next.js","TypeScript","GraphQL","AWS"],
                      ["Angular","TypeScript","HTML/CSS","REST API","CI/CD"]],
                     0.85),
    "Full Stack":   (["全端工程師", "Full Stack Engineer"],
                     [["React","Node.js","PostgreSQL","Docker","AWS"],
                      ["Vue.js","Python","Django","MySQL","Git"]],
                     0.85),
    "Data Engineer":(["資料工程師", "Data Engineer", "Big Data Engineer"],
                     [["Python","Apache Spark","Kafka","Airflow","AWS"],
                      ["Python","dbt","Airflow","PostgreSQL","ClickHouse"],
                      ["Scala","Apache Spark","Kafka","Hadoop","GCP"]],
                     0.75),
    "Data Science / ML":(["資料科學家", "Data Scientist", "ML Engineer", "機器學習工程師", "AI Engineer"],
                     [["Python","PyTorch","Scikit-learn","Pandas","AWS"],
                      ["Python","TensorFlow","Scikit-learn","Docker","GCP"],
                      ["Python","LLM","PyTorch","Kubernetes","Azure"],
                      ["Python","Scikit-learn","Pandas","SQL","Git"]],
                     0.65),
    "DevOps / SRE": (["DevOps工程師", "SRE Engineer", "Cloud Engineer", "Platform Engineer"],
                     [["Docker","Kubernetes","AWS","Terraform","CI/CD"],
                      ["Docker","Kubernetes","GCP","Terraform","Linux"],
                      ["AWS","CI/CD","Terraform","Linux","Python"]],
                     0.7),
    "Mobile":       (["iOS工程師", "Android工程師", "Flutter Engineer"],
                     [["Swift","iOS","Git","REST API","Xcode"],
                      ["Kotlin","Android","Git","REST API","Java"],
                      ["Flutter","Dart","iOS","Android","REST API"]],
                     0.7),
    "Security":     (["資安工程師", "Security Engineer", "Cybersecurity Analyst"],
                     [["Linux","Python","CI/CD","Docker","Git"],
                      ["Python","Linux","REST API","Git","Docker"]],
                     0.6),
}

EXPERIENCE_BANDS = [
    ("不拘",    0,   0),
    ("1年以下", 1,  10),
    ("1至3年",  2,  35),
    ("3至5年",  3,  30),
    ("5至10年", 4,  18),
    ("10年以上",5,   7),
]

def pick_exp():
    weights = [w for _, _, w in EXPERIENCE_BANDS]
    return random.choices([e for e, _, _ in EXPERIENCE_BANDS], weights=weights)[0]

def salary_for(company_range, exp_label, has_salary_prob):
    if random.random() > has_salary_prob:
        return None, None, None, "面議"
    lo_base, hi_base = company_range
    exp_mult = {"不拘": 0.7, "1年以下": 0.75, "1至3年": 0.9, "3至5年": 1.0, "5至10年": 1.2, "10年以上": 1.4}
    mult = exp_mult.get(exp_label, 1.0) * random.uniform(0.85, 1.15)
    lo = int(lo_base * mult / 1000) * 1000
    hi = int(hi_base * mult / 1000) * 1000
    avg = (lo + hi) // 2
    desc = f"月薪 {lo:,}~{hi:,}元"
    return lo, hi, avg, desc


def generate(n: int = 300) -> pd.DataFrame:
    rows = []
    today = date.today()

    for i in range(n):
        company_name, industry, size, salary_range = random.choice(COMPANIES)
        category = random.choice(list(ROLES.keys()))
        titles, skill_sets, sal_prob = ROLES[category]

        title = random.choice(titles)
        skills = random.choice(skill_sets)
        exp = pick_exp()
        sal_lo, sal_hi, sal_avg, sal_desc = salary_for(salary_range, exp, sal_prob)
        appear_date = today - timedelta(days=random.randint(0, 89))

        rows.append({
            "job_id":        f"demo_{i:05d}",
            "title":         title,
            "search_keyword": category,
            "company_name":  company_name,
            "company_id":    f"co_{hash(company_name) % 99999:05d}",
            "industry":      industry,
            "company_size":  size,
            "salary_desc":   sal_desc,
            "salary_low":    sal_lo,
            "salary_high":   sal_hi,
            "salary_avg":    sal_avg,
            "experience":    exp,
            "education":     random.choice(["大學", "大學", "大學", "碩士", "不拘"]),
            "job_type":      "全職",
            "job_url":       f"https://www.104.com.tw/job/demo{i:05d}",
            "appear_date":   appear_date.isoformat(),
            "scraped_date":  today.isoformat(),
            "skills":        json.dumps(skills),
        })

    return pd.DataFrame(rows)


if __name__ == "__main__":
    OUTPUT.parent.mkdir(exist_ok=True)
    df = generate(300)
    df.to_csv(OUTPUT, index=False, encoding="utf-8-sig")
    print(f"Generated {len(df)} sample jobs → {OUTPUT}")
