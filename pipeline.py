"""
Pathfinder AI
Master Pipeline

Flow
-----
Generate Seed Roles
        ↓
Generate Skill Taxonomy
        ↓
Run ETL Pipeline
        ↓
Create Database
        ↓
Import Clean Data into SQLite
"""

from dataclasses import replace
from pathlib import Path
import os
import shutil
import sqlite3
import tempfile

from config.settings import BASE_DIR, DATA_DIR, DATABASE_PATH, SEED_ROLES_FILE, PROCESSED_ROLES_FILE, SKILL_TAXONOMY_FILE
from scripts.generate_seed_dataset import create_seed_roles
from scripts.generate_skill_taxonomy import create_skill_taxonomy

from src.utils.etl_pipeline import ETLPipeline
from src.database.schema import create_database
from src.database.loader import DatabaseLoader
from src.utils.market_pipeline import MarketSource, TechMarketPipeline
from src.utils.role_skill_pipeline import RoleSkillPipeline

from config.logging_config import get_logger
logger = get_logger(__name__)
REJECTED_ROWS_FILE = DATA_DIR / "processed" / "market_rejected_rows.csv"

def print_header():
   logger.info("=" * 60)
   logger.info("PATHFINDER AI - DATA PIPELINE")
   logger.info("=" * 60)


def print_success():
    logger.info("PATHFINDER CURATED DATASET PROMOTED SUCCESSFULLY")


def print_failure(error):
    logger.error("Pipeline failed; last valid curated dataset remains active: %s", error)


def generate_seed_data():
    logger.info("\n[1/5] Generating Seed Roles...")
    create_seed_roles()

    logger.info("\n[2/5] Generating Skill Taxonomy...")
    create_skill_taxonomy()


def run_curated_pipeline(
    seed_roles_file=SEED_ROLES_FILE, taxonomy_file=SKILL_TAXONOMY_FILE,
    postings_file=BASE_DIR / "resource" / "indian_tech_jobs_2026.csv",
    aggregate_skills_file=BASE_DIR / "resource" / "skills-2026-by-role.csv",
    database_path=DATABASE_PATH, processed_roles_file=PROCESSED_ROLES_FILE,
    rejected_rows_file=REJECTED_ROWS_FILE,
):
    """Run raw → validate → clean → normalize → staging → curated promotion."""
    database_path, processed_roles_file = Path(database_path), Path(processed_roles_file)
    rejected_rows_file = Path(rejected_rows_file)
    for target in (database_path, processed_roles_file, rejected_rows_file):
        target.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix="pathfinder-staging-", dir=DATA_DIR))
    staged_roles, staged_database = staging / "seed_roles_clean.csv", staging / database_path.name
    staged_rejections = staging / "market_rejected_rows.csv"
    source = MarketSource(
        source_id="indian_tech_jobs_2026",
        source_name="Indian Tech Job Market 2026 (local supplied file)",
        source_url="https://www.kaggle.com/datasets/shree0910/india-tech-job-market-2026-23k-records",
        dataset_version="local-file-unknown-version",
        geography="India",
    )
    try:
        ETLPipeline(seed_roles_file, staged_roles).run()
        create_database(staged_database)
        DatabaseLoader(staged_roles, taxonomy_file, staged_database).import_all()
        market = TechMarketPipeline(postings_file, source)
        accepted, rejected = market.extract_with_rejections()
        rejected.to_csv(staged_rejections, index=False)
        if not rejected.empty:
            logger.warning("Rejected %d market rows; reasons are in the staged rejection log.", len(rejected))
        dates = sorted(accepted["scraped_at"].unique())
        market.source = replace(market.source, collection_date=dates[0] if len(dates) == 1 else f"{dates[0]} to {dates[-1]}")
        with sqlite3.connect(staged_database) as connection:
            mapped = market.map_roles(accepted, connection)
            market.load(connection, market.aggregate(mapped), len(accepted), len(rejected))
            RoleSkillPipeline(aggregate_skills_file, postings_file).run(connection, accepted)
        os.replace(staged_roles, processed_roles_file)
        os.replace(staged_rejections, rejected_rows_file)
        os.replace(staged_database, database_path)
    except Exception:
        logger.exception("Staged build failed before promotion; retaining the last valid curated dataset.")
        raise
    finally:
        shutil.rmtree(staging, ignore_errors=True)


def main():
    try:
        print_header()

        generate_seed_data()

        run_curated_pipeline()

        print_success()
        return 0

    except Exception as error:
        print_failure(error)
        return 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
