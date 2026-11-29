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
    )
    import sqlite3
    with sqlite3.connect(DATABASE_PATH) as connection:
        pipeline = TechMarketPipeline(BASE_DIR / "resource" / "indian_tech_jobs_2026.csv", source)
        count = pipeline.run(connection)
    coverage = pipeline.last_coverage
    print(f"Loaded {count} empirical market observations; mapping coverage: {coverage.percent}% ({coverage.mapped_rows}/{coverage.total_rows} postings).")
    print(f"Collection date derived from scraped_at: {pipeline.source.collection_date} (the filename says 2026; rows are scraped in 2025).")
    print("Top unmapped titles:")
    for title, count in pipeline.last_top_unmapped_titles:
        print(f"- {title}: {count}")


if __name__ == "__main__":
    main()
