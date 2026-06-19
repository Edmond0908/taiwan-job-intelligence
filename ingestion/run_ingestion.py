"""
Entry point: run the full ingestion pipeline.
  python -m ingestion.run_ingestion [--max-pages N] [--keywords kw1 kw2 ...]
Scraped jobs are upserted into PostgreSQL via storage.db.
"""

import argparse
import logging
import sys

from tqdm import tqdm

from ingestion.scraper_104 import KEYWORDS, scrape_all
from storage.db import upsert_jobs

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(description="Scrape 104.com.tw tech jobs")
    parser.add_argument(
        "--max-pages",
        type=int,
        default=5,
        help="Max pages per keyword (default 5 = 100 jobs/keyword)",
    )
    parser.add_argument(
        "--keywords",
        nargs="+",
        default=KEYWORDS,
        help="Override default keyword list",
    )
    args = parser.parse_args()

    logger.info(
        "Starting ingestion: %d keywords, max %d pages each",
        len(args.keywords),
        args.max_pages,
    )

    batch: list[dict] = []
    batch_size = 100
    total = 0

    for job in tqdm(
        scrape_all(keywords=args.keywords, max_pages=args.max_pages),
        desc="Scraping jobs",
        unit="job",
    ):
        batch.append(job)
        if len(batch) >= batch_size:
            upsert_jobs(batch)
            total += len(batch)
            batch.clear()

    if batch:
        upsert_jobs(batch)
        total += len(batch)

    logger.info("Ingestion complete. Total jobs upserted: %d", total)


if __name__ == "__main__":
    main()
