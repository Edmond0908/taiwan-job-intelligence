"""
Maps raw 104 tag strings → canonical skill names.
Also infers skills from job titles when tags are sparse.
"""

import re

# Canonical skill name → list of aliases / substrings to match (case-insensitive)
SKILL_ALIASES: dict[str, list[str]] = {
    # Languages
    "Python":       ["python"],
    "Java":         ["java(?!script)"],
    "JavaScript":   ["javascript", "js(?!on)"],
    "TypeScript":   ["typescript", "ts"],
    "Go":           [r"\bgo\b", "golang"],
    "Rust":         [r"\brust\b"],
    "C++":          [r"c\+\+", "cpp"],
    "C#":           [r"c#", "csharp"],
    "PHP":          [r"\bphp\b"],
    "Ruby":         [r"\bruby\b"],
    "Scala":        ["scala"],
    "Kotlin":       ["kotlin"],
    "Swift":        [r"\bswift\b"],
    # Frontend
    "React":        ["react"],
    "Vue.js":       [r"vue\.?js", r"\bvue\b"],
    "Angular":      ["angular"],
    "Next.js":      [r"next\.?js"],
    "HTML/CSS":     ["html", "css"],
    # Backend / Frameworks
    "Node.js":      [r"node\.?js"],
    "Spring Boot":  ["spring boot", "springboot"],
    "Django":       ["django"],
    "FastAPI":      ["fastapi"],
    "Flask":        [r"\bflask\b"],
    "Laravel":      ["laravel"],
    # Databases
    "MySQL":        ["mysql"],
    "PostgreSQL":   ["postgresql", "postgres"],
    "MongoDB":      ["mongodb", "mongo"],
    "Redis":        [r"\bredis\b"],
    "Elasticsearch":["elasticsearch", "elastic search"],
    "Cassandra":    ["cassandra"],
    "ClickHouse":   ["clickhouse"],
    # Big Data
    "Apache Spark": [r"spark(?! plug)", "pyspark"],
    "Kafka":        ["kafka"],
    "Hadoop":       ["hadoop"],
    "Flink":        [r"\bflink\b"],
    "Airflow":      ["airflow"],
    "dbt":          [r"\bdbt\b"],
    # Cloud
    "AWS":          [r"\baws\b", "amazon web services"],
    "GCP":          [r"\bgcp\b", "google cloud"],
    "Azure":        [r"\bazure\b"],
    # DevOps
    "Docker":       ["docker"],
    "Kubernetes":   ["kubernetes", r"\bk8s\b"],
    "CI/CD":        ["ci/cd", "cicd", "jenkins", "github actions", "gitlab ci"],
    "Terraform":    ["terraform"],
    # ML / AI
    "TensorFlow":   ["tensorflow"],
    "PyTorch":      ["pytorch"],
    "Scikit-learn": ["scikit", "sklearn"],
    "LLM":          [r"\bllm\b", "large language model", "chatgpt", "openai"],
    # Other
    "Git":          [r"\bgit\b"],
    "Linux":        ["linux", "ubuntu", "centos"],
    "REST API":     ["rest api", "restful", "restapi"],
    "GraphQL":      ["graphql"],
    "Microservices":["microservice"],
}

_COMPILED: list[tuple[str, re.Pattern]] = [
    (canonical, re.compile("|".join(aliases), re.IGNORECASE))
    for canonical, aliases in SKILL_ALIASES.items()
]


def extract_skills(tags: list[str], title: str = "") -> list[str]:
    """Return sorted list of canonical skills found in *tags* and *title*."""
    text = " ".join(tags) + " " + title
    found = {
        canonical
        for canonical, pattern in _COMPILED
        if pattern.search(text)
    }
    return sorted(found)


def categorise_role(title: str) -> str:
    """Map a raw job title to a broad role category for salary grouping."""
    t = title.lower()
    if any(k in t for k in ["資料科學", "data science", "ml工程", "機器學習", "ai工程"]):
        return "Data Science / ML"
    if any(k in t for k in ["資料工程", "data engineer", "數據工程"]):
        return "Data Engineering"
    if any(k in t for k in ["前端", "frontend", "front-end", "react", "vue", "ui工程"]):
        return "Frontend"
    if any(k in t for k in ["後端", "backend", "back-end"]):
        return "Backend"
    if any(k in t for k in ["全端", "fullstack", "full stack", "full-stack"]):
        return "Full Stack"
    if any(k in t for k in ["devops", "sre", "platform", "infra", "雲端", "cloud"]):
        return "DevOps / SRE"
    if any(k in t for k in ["ios", "android", "mobile", "app工程", "flutter"]):
        return "Mobile"
    if any(k in t for k in ["資安", "security", "pentest", "cybersec"]):
        return "Security"
    if any(k in t for k in ["軟體", "software", "系統", "system"]):
        return "Software Engineer"
    return "Other"
