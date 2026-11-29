import sqlite3

from config.logging_config import get_logger
from config.settings import DATABASE_PATH

from src.exceptions.database_exceptions import DatabaseError

logger = get_logger(__name__)

def create_database(database_path=DATABASE_PATH):
    """
    Creates all Pathfinder database tables.
    """
    logger.info("Creating database schema...")
    try:
        conn = sqlite3.connect(database_path)
        conn.execute("PRAGMA foreign_keys = ON")
        cursor = conn.cursor()

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            education TEXT,
            branch TEXT,
            current_year TEXT,
            cgpa REAL,
            experience_years REAL,
            timeline_months INTEGER,
            learning_hours_week INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_skills (
            skill_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            skill_name TEXT,
            proficiency TEXT,
            FOREIGN KEY(user_id) REFERENCES users(user_id)
        )
        """)
        
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_preferences (
            preference_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            preference_type TEXT,
            preference_value TEXT,
            FOREIGN KEY(user_id) REFERENCES users(user_id)
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS roles (
            role_id INTEGER PRIMARY KEY,
            role_name TEXT,
            industry TEXT,
            domain TEXT,
            role_description TEXT,
            entry_level TEXT,
            minimum_experience_years REAL,
            average_salary_lpa REAL,
            market_demand_score INTEGER,
            competition_score INTEGER,
            growth_score INTEGER,
            automation_risk_score INTEGER,
            preparation_months INTEGER,
            coding_intensity INTEGER,
            mathematics_intensity INTEGER,
            communication_intensity INTEGER,
            work_life_balance INTEGER,
            work_mode TEXT,
            travel_required TEXT,
            client_interaction TEXT,
            leadership_required TEXT,
            networking_required TEXT,
            shift_type TEXT,
            remote_opportunity TEXT,
            required_skills TEXT,
            preferred_skills TEXT,
            recommended_certifications TEXT,
            portfolio_required TEXT,
            future_growth_roles TEXT,
            role_characteristics TEXT
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS skill_taxonomy (
            skill_id INTEGER PRIMARY KEY,
            skill_name TEXT,
            category TEXT,
            subcategory TEXT,
            description TEXT,
            importance_level TEXT,
            is_active TEXT
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS career_verdicts (
            verdict_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            role_id INTEGER,
            skill_match INTEGER,
            timeline_match INTEGER,
            final_score INTEGER,
            verdict TEXT,
            reasons TEXT,
            risks TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(user_id),
            FOREIGN KEY(role_id) REFERENCES roles(role_id)
        )
        """)

        # Controlled role knowledge remains separate from refreshable empirical evidence.
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS market_sources (
            source_id TEXT PRIMARY KEY,
            source_name TEXT NOT NULL,
            source_url TEXT, collection_date TEXT, dataset_version TEXT,
            geography TEXT, sample_size INTEGER, methodology TEXT,
            license_notes TEXT, provenance_status TEXT NOT NULL
        )
        """)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS market_observations (
            observation_id INTEGER PRIMARY KEY AUTOINCREMENT,
            role_name TEXT NOT NULL, source_id TEXT NOT NULL, metric TEXT NOT NULL,
            value REAL NOT NULL, geography TEXT, collected_at TEXT,
            dataset_version TEXT, sample_size INTEGER,
            UNIQUE(role_name, source_id, metric, geography),
            FOREIGN KEY(source_id) REFERENCES market_sources(source_id)
        )
        """)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS market_role_mapping (
            mapping_id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_id TEXT NOT NULL,
            raw_role_title TEXT NOT NULL,
            normalized_raw_title TEXT NOT NULL,
            canonical_role_id INTEGER NOT NULL,
            mapping_method TEXT NOT NULL CHECK(mapping_method IN ('exact', 'manual_alias', 'reviewed_contextual')),
            confidence REAL NOT NULL CHECK(confidence >= 0 AND confidence <= 1),
            review_status TEXT NOT NULL CHECK(review_status IN ('approved', 'pending', 'rejected')),
            dataset_version TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(source_id, normalized_raw_title, dataset_version),
            FOREIGN KEY(source_id) REFERENCES market_sources(source_id),
            FOREIGN KEY(canonical_role_id) REFERENCES roles(role_id)
        )
        """)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS market_ingestion_runs (
            run_id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_id TEXT NOT NULL, dataset_version TEXT NOT NULL,
            run_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, accepted_rows INTEGER NOT NULL,
            rejected_rows INTEGER NOT NULL, mapped_rows INTEGER NOT NULL,
            unmapped_rows INTEGER NOT NULL, validation_status TEXT NOT NULL,
            FOREIGN KEY(source_id) REFERENCES market_sources(source_id)
        )
        """)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS role_skill_stats (
            role_skill_stat_id INTEGER PRIMARY KEY AUTOINCREMENT,
            role_id INTEGER NOT NULL,
            skill_name TEXT NOT NULL,
            importance TEXT NOT NULL CHECK(importance IN ('Core', 'Important', 'Optional')),
            posting_count INTEGER NOT NULL,
            role_posting_count INTEGER NOT NULL,
            pct_of_role REAL NOT NULL CHECK(pct_of_role >= 0 AND pct_of_role <= 100),
            source_id TEXT NOT NULL,
            dataset_version TEXT NOT NULL,
            collected_at TEXT NOT NULL,
            UNIQUE(role_id, skill_name, source_id, dataset_version),
            FOREIGN KEY(role_id) REFERENCES roles(role_id)
        )
        """)
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_market_observations_role ON market_observations(role_name)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_market_observations_source_metric ON market_observations(source_id, metric)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_market_mapping_lookup ON market_role_mapping(source_id, normalized_raw_title, review_status)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_role_skill_stats_role ON role_skill_stats(role_id, pct_of_role DESC)")

        conn.commit()

        logger.info("Database schema created successfully.")

    except sqlite3.Error as e:
        logger.exception("Failed to create database schema.")
        raise DatabaseError(str(e)) from e

    finally:
        if conn:
            conn.close()
            logger.info("Database connection closed.")



if __name__ == "__main__":
    create_database()
