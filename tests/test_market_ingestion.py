import sqlite3

import pandas as pd
import pytest

import pipeline as seed_pipeline
from src.models.career_verdict import CareerVerdict
from src.services.recommendation_service import RecommendationService
from src.utils.market_pipeline import MarketSource, TechMarketPipeline
from src.utils.role_skill_pipeline import RoleSkillPipeline


def _connection():
    connection = sqlite3.connect(":memory:")
    connection.executescript("""
        CREATE TABLE roles (role_id INTEGER PRIMARY KEY, role_name TEXT);
        INSERT INTO roles VALUES (1, 'Data Engineer');
        INSERT INTO roles VALUES (2, 'Backend Developer');
        INSERT INTO roles VALUES (3, 'AI Engineer');
        INSERT INTO roles VALUES (4, 'Business Analyst');
        INSERT INTO roles VALUES (5, 'Data Analyst');
        CREATE TABLE market_role_mapping (
            mapping_id INTEGER PRIMARY KEY, source_id TEXT, raw_role_title TEXT,
            normalized_raw_title TEXT, canonical_role_id INTEGER, mapping_method TEXT,
            confidence REAL, review_status TEXT, dataset_version TEXT, created_at TEXT,
            updated_at TEXT, UNIQUE(source_id, normalized_raw_title, dataset_version));
        CREATE TABLE market_sources (source_id TEXT PRIMARY KEY, source_name TEXT, source_url TEXT,
            collection_date TEXT, dataset_version TEXT, geography TEXT, sample_size INTEGER,
            methodology TEXT, license_notes TEXT, provenance_status TEXT);
        CREATE TABLE market_observations (observation_id INTEGER PRIMARY KEY, role_name TEXT,
            source_id TEXT, metric TEXT, value REAL, geography TEXT, collected_at TEXT,
            dataset_version TEXT, sample_size INTEGER,
            UNIQUE(role_name, source_id, metric, geography));
        CREATE TABLE market_ingestion_runs (run_id INTEGER PRIMARY KEY, source_id TEXT,
            dataset_version TEXT, run_at TEXT, accepted_rows INTEGER, rejected_rows INTEGER,
            mapped_rows INTEGER, unmapped_rows INTEGER, validation_status TEXT);
        CREATE TABLE role_skill_stats (role_skill_stat_id INTEGER PRIMARY KEY,
            role_id INTEGER, skill_name TEXT, importance TEXT, posting_count INTEGER,
            role_posting_count INTEGER, pct_of_role REAL, source_id TEXT,
            dataset_version TEXT, collected_at TEXT,
            UNIQUE(role_id, skill_name, source_id, dataset_version));
    """)
    return connection


def _row(job_id, title):
    return dict(job_id=job_id, job_title=title, role_category="Data Analyst",
                skill_domain="Business Intelligence", experience_min_yrs=1,
                skills_required="Python, SQL", salary_disclosed=True,
                salary_midpoint_lpa=8, work_mode="Hybrid", scraped_at="2025-06-10")


def test_market_mapping_tolerates_unmapped_titles_and_normalizes_reviewed_qualifiers(tmp_path):
    path = tmp_path / "jobs.csv"
    pd.DataFrame([
        _row(1, "Azure Data Engineer"), _row(2, "Lead Big Data Engineer"),
        _row(3, "Sr. Artificial Intelligence Engineer"), _row(4, "Technical Business Analyst"),
        _row(5, "Data Analyst Intern"), {**_row(6, "Unmapped Wizard"), "skills_required": "Cobol"},
    ]).to_csv(path, index=False)
    market = TechMarketPipeline(path, MarketSource("test", "Test", "", "v1", "India"))
    connection = _connection()

    mapped = market.map_roles(market.extract_and_validate(), connection)

    assert mapped.loc[0, "canonical_role_name"] == "Data Engineer"
    assert mapped.loc[0, "mapping_method"] == "manual_alias"
    assert mapped.loc[1, "canonical_role_name"] == "Data Engineer"
    assert mapped.loc[2, "canonical_role_name"] == "AI Engineer"
    assert mapped.loc[3, "canonical_role_name"] == "Business Analyst"
    assert mapped.loc[4, "canonical_role_name"] == "Data Analyst"
    assert pd.isna(mapped.loc[5, "canonical_role_id"])
    assert market.last_coverage.mapped_rows == 5
    assert market.last_top_unmapped_titles == [("Unmapped Wizard", 1)]
    assert connection.execute(
        "SELECT mapping_method, confidence FROM market_role_mapping WHERE normalized_raw_title = ?",
        ("lead big data engineer",),
    ).fetchone() == ("manual_alias", 0.95)


def test_contextual_mapping_requires_reviewed_category_domain_and_skill_agreement(tmp_path):
    path = tmp_path / "jobs.csv"
    pd.DataFrame([
        {**_row(1, "Senior Analyst"), "skills_required": "SQL, Power BI"},
        {**_row(2, "Senior Analyst"), "skill_domain": "Data Science", "skills_required": "SQL, Power BI"},
        {**_row(3, "Senior Analyst"), "skills_required": "Cobol, Fortran"},
    ]).to_csv(path, index=False)
    market = TechMarketPipeline(path, MarketSource("test", "Test", "", "v1", "India"))

    mapped = market.map_roles(market.extract_and_validate(), _connection())

    assert mapped.loc[0, "canonical_role_name"] == "Data Analyst"
    assert mapped.loc[0, "mapping_method"] == "reviewed_contextual"
    assert pd.isna(mapped.loc[1, "canonical_role_id"])
    assert pd.isna(mapped.loc[2, "canonical_role_id"])


def test_market_run_derives_collection_date_from_rows(tmp_path):
    path = tmp_path / "jobs.csv"
    pd.DataFrame([_row(1, "Data Engineer")]).to_csv(path, index=False)
    market = TechMarketPipeline(path, MarketSource("test", "Test", "", "v1", "India"))
    connection = _connection()

    market.run(connection)

    assert market.source.collection_date == "2025-06-10"
    assert connection.execute("SELECT collection_date FROM market_sources").fetchone()[0] == "2025-06-10"


def test_role_skill_pipeline_derives_thresholds_and_provenance(tmp_path):
    aggregate = tmp_path / "skills.csv"
    postings = tmp_path / "jobs.csv"
    pd.DataFrame([
        {"role_family": "Data Analyst / BI", "role_postings": 100, "skill": "Python", "postings_with_skill": 40, "pct_of_role": 40},
        {"role_family": "Data Analyst / BI", "role_postings": 100, "skill": "SQL", "postings_with_skill": 15, "pct_of_role": 15},
        {"role_family": "Data Analyst / BI", "role_postings": 100, "skill": "Excel", "postings_with_skill": 14, "pct_of_role": 14},
    ]).to_csv(aggregate, index=False)
    pd.DataFrame([_row(index, "Data Analyst") for index in range(1, 6)]).to_csv(postings, index=False)
    connection = _connection()

    RoleSkillPipeline(aggregate, postings).run(connection)

    aggregate_rows = connection.execute(
        "SELECT skill_name, importance, source_id FROM role_skill_stats WHERE role_id = 5 AND source_id = 'skills_2026_by_role' ORDER BY skill_name"
    ).fetchall()
    assert aggregate_rows == [
        ("excel", "Optional", "skills_2026_by_role"),
        ("python", "Core", "skills_2026_by_role"),
        ("sql", "Important", "skills_2026_by_role"),
    ]
    assert connection.execute(
        "SELECT collected_at FROM role_skill_stats WHERE source_id = 'indian_tech_jobs_2026' LIMIT 1"
    ).fetchone()[0] == "2025-06-10"


def test_empirical_evidence_replaces_seed_market_demand_when_a_reviewed_mapping_exists(monkeypatch):
    verdict = CareerVerdict(role_name="Software Engineer", skill_match=0, market_demand_score=92)
    monkeypatch.setattr(
        "src.services.recommendation_service.get_market_observations",
        lambda _: [{"metric": "posting_count", "value": 4}],
    )
    monkeypatch.setattr(
        "src.services.recommendation_service.get_empirical_market_demand",
        lambda *_: {"posting_count": 4, "maximum_posting_count": 16,
                    "source_id": "indian_tech_jobs_2026", "collected_at": "2025-06-10"},
    )

    RecommendationService._apply_empirical_market_evidence(verdict)

    assert verdict.market_demand_score > 30
    assert verdict.market_demand_score != 92
    assert verdict.market_evidence[0]["value"] == 4
    assert "indian_tech_jobs_2026" in verdict.uncertainty[0]


def test_pipeline_main_returns_nonzero_when_a_stage_fails(monkeypatch):
    monkeypatch.setattr(seed_pipeline, "run_curated_pipeline", lambda: (_ for _ in ()).throw(RuntimeError("boom")))

    assert seed_pipeline.main() == 1


def test_pipeline_runs_one_curated_flow_after_raw_seed_generation(monkeypatch):
    calls = []
    monkeypatch.setattr(seed_pipeline, "print_header", lambda: None)
    monkeypatch.setattr(seed_pipeline, "print_success", lambda: None)
    monkeypatch.setattr(seed_pipeline, "generate_seed_data", lambda: calls.append("seed"))
    monkeypatch.setattr(seed_pipeline, "run_curated_pipeline", lambda: calls.append("curated"))

    assert seed_pipeline.main() == 0
    assert calls == ["seed", "curated"]


def test_staged_pipeline_promotes_only_after_validation_and_logs_rejections(tmp_path):
    database = tmp_path / "live.db"
    processed = tmp_path / "seed_roles_clean.csv"
    rejected_log = tmp_path / "market_rejected_rows.csv"
    postings = tmp_path / "jobs.csv"
    pd.DataFrame([
        _row(1, "Data Analyst"),
        {**_row(2, "Data Analyst"), "work_mode": "Unsupported"},
    ]).to_csv(postings, index=False)

    seed_pipeline.run_curated_pipeline(
        postings_file=postings,
        database_path=database,
        processed_roles_file=processed,
        rejected_rows_file=rejected_log,
    )

    assert database.exists() and processed.exists()
    assert pd.read_csv(rejected_log).to_dict("records") == [
        {"job_id": 2, "rejection_reason": "unsupported_work_mode"}
    ]
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT rejected_rows FROM market_ingestion_runs").fetchone()[0] == 1

    preserved = database.read_bytes()
    pd.DataFrame([{**_row(3, "Data Analyst"), "work_mode": "Unsupported"}]).to_csv(postings, index=False)
    with pytest.raises(Exception, match="no valid rows"):
        seed_pipeline.run_curated_pipeline(
            postings_file=postings,
            database_path=database,
            processed_roles_file=processed,
            rejected_rows_file=rejected_log,
        )
    assert database.read_bytes() == preserved
