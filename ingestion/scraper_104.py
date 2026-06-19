"""
104.com.tw job scraper.
Hits the unofficial JSON search API used by the 104 website itself,
so no HTML parsing is needed.  Rate-limit is respected via DELAY_SECONDS.
"""

import time
import logging
import re
from datetime import date
from typing import Generator

import requests

logger = logging.getLogger(__name__)

BASE_URL = "https://www.104.com.tw/jobs/search/list"
DELAY_SECONDS = 1.5  # polite crawl rate

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Referer": "https://www.104.com.tw/jobs/search/",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8",
}

# Tech job keywords to cover the full Taiwan software market
KEYWORDS = [
    "後端工程師",
    "前端工程師",
    "全端工程師",
    "資料工程師",
    "資料科學家",
    "機器學習工程師",
    "DevOps工程師",
    "SRE工程師",
    "iOS工程師",
    "Android工程師",
    "軟體工程師",
    "資安工程師",
]

# 6001001000 = Taipei City + New Taipei (covers most tech jobs)
DEFAULT_AREA = "6001001000"
MAX_PAGES = 50   # 50 pages × 20 results = up to 1000 jobs per keyword


def _parse_salary(desc: str, low: int, high: int) -> tuple[int | None, int | None]:
    """Normalize salary to monthly TWD.  104 sometimes gives annual figures."""
    if low and high:
        # 104 salaryLow/High are already monthly TWD when salaryType is monthly
        # Annual salaries are ~10-14x monthly; heuristic threshold = 500_000
        if low > 500_000:
            return low // 12, high // 12
        return low, high
    # Fall back to regex on the description string
    m = re.search(r"(\d[\d,]+).*?[~～至到].*?(\d[\d,]+)", desc or "")
    if m:
        lo = int(m.group(1).replace(",", ""))
        hi = int(m.group(2).replace(",", ""))
        if lo > 500_000:
            return lo // 12, hi // 12
        return lo, hi
    return None, None


def _fetch_page(keyword: str, page: int, area: str) -> dict:
    params = {
        "ro": "0",
        "keyword": keyword,
        "area": area,
        "order": "15",   # sort by date desc
        "asc": "0",
        "sr": "99",
        "page": str(page),
        "rows": "20",
        "jobsource": "joblist_search",
    }
    resp = requests.get(BASE_URL, headers=HEADERS, params=params, timeout=15)
    resp.raise_for_status()
    return resp.json()


def scrape_keyword(
    keyword: str,
    area: str = DEFAULT_AREA,
    max_pages: int = MAX_PAGES,
) -> Generator[dict, None, None]:
    """Yield one normalised job dict per posting for *keyword*."""
    page = 1
    total_pages = 1
    seen: set[str] = set()

    while page <= min(total_pages, max_pages):
        try:
            data = _fetch_page(keyword, page, area)
        except requests.RequestException as exc:
            logger.warning("Page %d for '%s' failed: %s", page, keyword, exc)
            break

        payload = data.get("data", {})
        total_pages = int(payload.get("totalPage", 1))
        jobs = payload.get("list", [])

        if not jobs:
            break

        for job in jobs:
            job_no = job.get("jobNo", "")
            if not job_no or job_no in seen:
                continue
            seen.add(job_no)

            salary_low, salary_high = _parse_salary(
                job.get("salaryDesc", ""),
                job.get("salaryLow", 0),
                job.get("salaryHigh", 0),
            )

            company = job.get("company", {})
            link = job.get("link", {})

            appear_raw = job.get("appearDate", "")
            try:
                appear_date = date.fromisoformat(appear_raw.replace("/", "-"))
            except (ValueError, AttributeError):
                appear_date = date.today()

            yield {
                "job_id": job_no,
                "title": job.get("jobName", "").strip(),
                "search_keyword": keyword,
                "company_name": company.get("name", "").strip(),
                "company_id": company.get("custNo", ""),
                "industry": company.get("industry", "").strip(),
                "company_size": company.get("size", "").strip(),
                "salary_desc": job.get("salaryDesc", ""),
                "salary_low": salary_low,
                "salary_high": salary_high,
                "salary_avg": (
                    (salary_low + salary_high) // 2
                    if salary_low and salary_high
                    else None
                ),
                "experience": job.get("experience", "").strip(),
                "education": job.get("edu", "").strip(),
                "job_type": job.get("period", "").strip(),
                "tags": job.get("tags", []),
                "job_url": link.get("job", ""),
                "appear_date": appear_date,
                "scraped_date": date.today(),
            }

        logger.info("Keyword='%s' page=%d/%d done", keyword, page, total_pages)
        page += 1
        time.sleep(DELAY_SECONDS)


def scrape_all(
    keywords: list[str] = KEYWORDS,
    area: str = DEFAULT_AREA,
    max_pages: int = MAX_PAGES,
) -> Generator[dict, None, None]:
    """Iterate over all keywords and yield every unique job."""
    global_seen: set[str] = set()
    for kw in keywords:
        for job in scrape_keyword(kw, area, max_pages):
            if job["job_id"] not in global_seen:
                global_seen.add(job["job_id"])
                yield job
