import pandas as pd

import sqlite3

from src.exceptions.database_exceptions import (
    DatabaseImportError,
)

from config.logging_config import get_logger
from config.settings import (
    SEED_DIR,
    PROCESSED_DATA_DIR,
    DATABASE_PATH,
)

from src.database.connection import (
    get_connection,
    execute_query,
)

logger = get_logger(__name__)


class DatabaseLoader:
    """
    Loads cleaned datasets into the Pathfinder database.
    """

    def __init__(self, roles_file=None, taxonomy_file=None, database_path=DATABASE_PATH):
        self.roles_file = roles_file or PROCESSED_DATA_DIR / "seed_roles_clean.csv"
        self.taxonomy_file = taxonomy_file or SEED_DIR / "skill_taxonomy.csv"
        self.database_path = database_path

    def _connection(self):
        connection = sqlite3.connect(self.database_path)
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def import_roles(self):
        logger.info("Importing career roles into database...")

        df = pd.read_csv(self.roles_file)

        # Mappings are derived from the controlled role catalog; clear them
        # before replacing their foreign-key targets during a seed reload.
        conn = self._connection()
        conn.execute("DELETE FROM market_role_mapping")
        conn.execute("DELETE FROM role_skill_stats")
        conn.execute("DELETE FROM roles")
        role_rows = df.copy()
        role_rows["required_skills"] = ""
        role_rows["preferred_skills"] = ""
        role_rows.to_sql("roles", conn, if_exists="append", index=False)
        seed_stats = []
        for row in df.itertuples(index=False):
            for skill in str(row.required_skills).split("|"):
                if skill.strip():
                    seed_stats.append((row.role_id, skill.strip(), "Core", 1, 1, 100.0,
                                       "seed_role_catalog", "seed-v1", "unknown"))
            for skill in str(row.preferred_skills).split("|"):
                if skill.strip():
                    seed_stats.append((row.role_id, skill.strip(), "Optional", 0, 1, 0.0,
                                       "seed_role_catalog", "seed-v1", "unknown"))
        conn.executemany("""
            INSERT INTO role_skill_stats (
                role_id, skill_name, importance, posting_count, role_posting_count,
                pct_of_role, source_id, dataset_version, collected_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, seed_stats)
        conn.commit()
        conn.close()

        logger.info(f"{len(df)} career roles imported successfully.")

    def import_skill_taxonomy(self):
        logger.info("Importing skill taxonomy into database...")

        df = pd.read_csv(self.taxonomy_file)
        conn = self._connection()
        conn.execute("DELETE FROM skill_taxonomy")
        df.to_sql("skill_taxonomy", conn, if_exists="append", index=False)
        conn.close()

        logger.info(f"{len(df)} skills imported successfully.")

    def import_all(self):
        try:
            logger.info("Starting database import process...")

            self.import_roles()
            self.import_skill_taxonomy()

            logger.info("Database seeded successfully.")

        except sqlite3.Error as e:
            logger.exception("Database import failed.")
            raise DatabaseImportError(str(e))


if __name__ == "__main__":
    loader = DatabaseLoader()
    loader.import_all()
