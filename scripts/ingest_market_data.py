"""Explicit opt-in ingestion; never runs automatically with the seed pipeline."""

from config.settings import BASE_DIR, DATABASE_PATH
from src.database.schema import create_database
from src.utils.market_pipeline import MarketSource, TechMarketPipeline


def main():
    create_database()
    source = MarketSource(
        source_id="indian_tech_jobs_2026",
        source_name="Indian Tech Job Market 2026 (local supplied file)",
        source_url="https://www.kaggle.com/datasets/shree0910/india-tech-job-market-2026-23k-records",
        dataset_version="local-file-unknown-version", geography="India",
        collection_date="2025-06-10",
    )
    import sqlite3
    with sqlite3.connect(DATABASE_PATH) as connection:
        pipeline = TechMarketPipeline(BASE_DIR / "resource" / "indian_tech_jobs_2026.csv", source)
        count = pipeline.run(connection)
    print(f"Loaded {count} empirical market observations; mapping coverage: {pipeline.last_coverage.percent}% ({pipeline.last_coverage.mapped_rows}/{pipeline.last_coverage.total_rows} postings).")


if __name__ == "__main__":
    main()
