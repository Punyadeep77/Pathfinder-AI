import sqlite3

import pandas as pd
import pytest

from src.engines.constraint_filter import HardConstraintFilter
from src.engines.reality.reality_engine import RealityEngine
from src.engines.skill_normalization import SkillNormalizer
from src.engines.constraint_filter import role_violates
from src.models.career_identity import CareerIdentity
from src.models.career_role import CareerRole
from src.services.recommendation_service import RecommendationService
from src.utils.market_pipeline import MarketSource, TechMarketPipeline
from src.research.metrics import f1_at_k, mean_reciprocal_rank, ndcg_at_k, precision_at_k, recall_at_k


def identity(**changes):
    values = dict(name="User", education="BTech", branch="CSE", current_year="Final Year",
                  cgpa=8.0, experience_years=0, timeline_months=8, learning_hours_week=20,
                  skills={"python3": "Advanced", "SQL": "Beginner"}, positive_preferences=[],
                  negative_preferences=[], career_interests=["Analytics"])
    values.update(changes)
    return CareerIdentity(**values)


def role(**changes):
    values = dict(role_id=1, role_name="Data Analyst", industry="IT", domain="Analytics",
                  role_description="", entry_level="Yes", minimum_experience_years=0,
                  average_salary_lpa=5, market_demand_score=70, competition_score=50,
                  growth_score=70, automation_risk_score=30, preparation_months=4,
                  coding_intensity=2, mathematics_intensity=2, communication_intensity=2,
                  work_life_balance=3, work_mode="Hybrid", travel_required="Low",
                  client_interaction="Low", leadership_required="No", networking_required="Low",
                  shift_type="Day", remote_opportunity="High", required_skills=["Python", "SQL"],
                  preferred_skills=["Power BI"], recommended_certifications=[], portfolio_required="No",
                  future_growth_roles=[], role_characteristics=[])
    values.update(changes)
    return CareerRole(**values)


def test_skill_alias_and_proficiency_are_normalized_and_weighted():
    assert SkillNormalizer().same_skill("Python programming", "python3")
    evidence = RealityEngine().evaluate(identity(), role())
    assert "Python" in evidence["matched_skills"]
    assert "SQL" in evidence["partially_matched_skills"]
    assert evidence["skill_match"] == pytest.approx(44.44)
    assert evidence["optional_missing_skills"] == ["Power BI"]


def test_skill_normalization_is_configurable_and_merges_highest_alias_level():
    user = identity(skills={"Python": "Beginner", "python3": "Expert", "Python Programming": "Advanced"})
    normalizer = SkillNormalizer()
    assert normalizer.merge_profile_skills(user.skills) == {"python": "Expert"}
    assert normalizer.same_skill("Node.js", "node js")
    assert RealityEngine().skill_evidence(user, role(required_skills=["Python"], preferred_skills=[]), normalization=True, proficiency=True)["skill_match"] == 100
    assert RealityEngine().skill_evidence(user, role(required_skills=["Python"], preferred_skills=[]), normalization=False, proficiency=True)["skill_match"] == 25


def test_proficiency_flag_and_baseline_components_change_scores():
    beginner = identity(skills={"Python": "Beginner"}, career_interests=[])
    expert = identity(skills={"Python": "Expert"}, career_interests=[])
    target = role(role_name="Test Analyst", required_skills=["Python"], preferred_skills=[])
    engine = RealityEngine()
    assert engine.skill_evidence(beginner, target, proficiency=False)["skill_match"] == engine.skill_evidence(expert, target, proficiency=False)["skill_match"] == 100
    assert RecommendationService("skill_only").evaluate_all_roles(beginner, [target])[0].component_scores == {"skill": 100.0}
    assert RecommendationService("market_only").evaluate_all_roles(beginner, [target])[0].component_scores == {"market": 65.0}
    assert RecommendationService("skill_market").evaluate_all_roles(beginner, [target])[0].component_scores.keys() == {"skill", "market"}
    assert RecommendationService("skill_market_feasibility").evaluate_all_roles(beginner, [target])[0].component_scores.keys() == {"skill", "market", "timeline", "experience"}


def test_constraints_can_be_audited_or_disabled_without_affecting_baseline_score():
    blocked = role(networking_required="High")
    user = identity(negative_preferences=["no_networking"])
    assert role_violates(blocked, user.negative_preferences)[0][0] == "networking_required"
    assert RecommendationService("full_pathfinder").evaluate_all_roles(user, [blocked])[0].hard_constraint_status == "excluded"
    unblocked = RecommendationService("skill_only").evaluate_all_roles(user, [blocked])[0]
    assert unblocked.hard_constraint_status == "clear"
    baseline_without_preference = RecommendationService("skill_only").evaluate_all_roles(
        identity(negative_preferences=[]), [blocked]
    )[0]
    assert unblocked.final_score == baseline_without_preference.final_score


@pytest.mark.parametrize("preference,override", [
    ("no_networking", {"networking_required": "High"}),
    ("no_client_facing", {"client_interaction": "High"}),
    ("no_travel", {"travel_required": "High"}),
    ("no_night_shifts", {"shift_type": "Night"}),
    ("no_heavy_coding", {"coding_intensity": 4}),
    ("no_sales", {"role_name": "Sales Engineer", "domain": "Sales"}),
])
def test_every_hard_constraint_excludes_through_service(preference, override):
    verdict = RecommendationService().evaluate_all_roles(identity(negative_preferences=[preference]), [role(**override)])[0]
    assert verdict.hard_constraint_status == "excluded"


def test_salesforce_is_not_a_sales_constraint_and_negative_phrases_are_respected():
    assert role_violates(role(role_name="Salesforce Developer", domain="Platform"), ["no_sales"]) == []


def test_learning_capacity_changes_estimated_preparation_not_skill_evidence():
    engine = RealityEngine()
    fast = engine.evaluate(identity(learning_hours_week=20), role())
    slow = engine.evaluate(identity(learning_hours_week=4), role())
    assert slow["estimated_preparation_months"] > fast["estimated_preparation_months"]
    assert slow["skill_match"] == fast["skill_match"]


def test_hard_constraint_is_excluded_before_and_never_enters_recommendations():
    blocked = role(networking_required="High")
    user = identity(negative_preferences=["no_networking"])
    assert HardConstraintFilter().exclusions(user, blocked)
    results = RecommendationService().evaluate_all_roles(user, [blocked])
    primary, exploration = RecommendationService.split_primary_and_exploration(results)
    assert primary == [] and exploration == []
    assert results[0].hard_constraint_status == "excluded"
    assert results[0].exclusion_reasons


def test_sales_is_a_distinct_hard_constraint_not_a_client_facing_proxy():
    sales_role = role(role_name="Sales Engineer", domain="Sales")
    exclusions = HardConstraintFilter().exclusions(identity(negative_preferences=["no_sales"]), sales_role)
    assert exclusions[0].constraint == "sales_required"


def test_counterfactual_confidence_and_alternative_are_deterministic():
    service = RecommendationService()
    results = service.add_alternatives_and_counterfactuals(service.evaluate_all_roles(identity(), [role(), role(role_id=2, role_name="BI Analyst", preparation_months=2)]))
    assert all(item.evidence_completeness > 0 and item.confidence in {"High", "Medium", "Low"} for item in results)
    assert results[0].best_alternative is not None


def test_research_metrics_are_available_without_embedded_benchmarks():
    ranking, relevant = ["A", "B", "C"], {"A", "C"}
    assert precision_at_k(ranking, relevant, 2) == 0.5
    assert recall_at_k(ranking, relevant, 2) == 0.5
    assert f1_at_k(ranking, relevant, 2) == 0.5
    assert ndcg_at_k(ranking, relevant, 3) > 0
    assert mean_reciprocal_rank([(ranking, relevant)]) == 1.0


def test_current_metric_characterization_deduplicates_relevance_and_validates_k():
    duplicate, relevant = ["A", "A"], {"A"}
    assert precision_at_k(duplicate, relevant, 2) == 0.5
    assert recall_at_k(duplicate, relevant, 2) == 1.0
    assert ndcg_at_k(duplicate, relevant, 2) == 1.0
    with pytest.raises(ValueError, match="positive"):
        precision_at_k(["A"], relevant, 0)


def test_metric_edge_cases_and_violation_rate_semantics():
    from src.research.metrics import constraint_violation_rate
    assert precision_at_k([], {"A"}, 3) == 0.0
    assert precision_at_k(["A"], {"A"}, 3) == pytest.approx(1 / 3)
    assert recall_at_k([], {"A"}, 3) == 0.0
    assert recall_at_k(["A"], set(), 1) is None
    assert f1_at_k(["A"], set(), 1) is None
    assert ndcg_at_k(["A"], set(), 1) is None
    assert ndcg_at_k(["A", "A"], {"A"}, 2) == 1.0
    blocked = role(networking_required="High")
    clear = role(role_id=2, networking_required="Low")
    assert constraint_violation_rate([blocked, clear], ["no_networking"]) == 0.5
    assert constraint_violation_rate([], ["no_networking"]) is None


def test_constraint_violation_rate_distinguishes_constraints_off_from_full_mode():
    from src.research.metrics import constraint_violation_rate
    blocked = role(networking_required="High")
    preferences = ["no_networking"]
    off = RecommendationService("skill_only").evaluate_all_roles(identity(negative_preferences=preferences), [blocked])
    full = RecommendationService("full_pathfinder").evaluate_all_roles(identity(negative_preferences=preferences), [blocked])
    assert constraint_violation_rate([blocked], preferences) == 1.0
    assert RecommendationService.excluded(full)[0].role_name == blocked.role_name
    assert RecommendationService.split_primary_and_exploration(full)[0] == []
    assert off[0].hard_constraint_status == "clear"


def test_tech_market_pipeline_rejects_duplicate_postings_and_loads_observations(tmp_path):
    source = MarketSource("test", "Test", "https://example.invalid", "v1", "India")
    path = tmp_path / "jobs.csv"
    rows = [dict(job_id=index, job_title="Data Analyst", experience_min_yrs=0,
                 skills_required="SQL", salary_disclosed=True, salary_midpoint_lpa=5,
                 work_mode="Hybrid", scraped_at="2025-01-01") for index in range(1, 6)]
    pd.DataFrame(rows).to_csv(path, index=False)
    pipeline = TechMarketPipeline(path, source)
    connection = sqlite3.connect(":memory:")
    connection.executescript("""
        CREATE TABLE market_sources (source_id TEXT PRIMARY KEY, source_name TEXT, source_url TEXT,
          collection_date TEXT, dataset_version TEXT, geography TEXT, sample_size INTEGER, methodology TEXT,
          license_notes TEXT, provenance_status TEXT);
        CREATE TABLE market_observations (observation_id INTEGER PRIMARY KEY, role_name TEXT, source_id TEXT,
          metric TEXT, value REAL, geography TEXT, collected_at TEXT, dataset_version TEXT, sample_size INTEGER,
          UNIQUE(role_name, source_id, metric, geography));
            CREATE TABLE roles (role_id INTEGER PRIMARY KEY, role_name TEXT);
            INSERT INTO roles VALUES (1, 'Data Analyst');
            CREATE TABLE market_role_mapping (mapping_id INTEGER PRIMARY KEY, source_id TEXT, raw_role_title TEXT,
              normalized_raw_title TEXT, canonical_role_id INTEGER, mapping_method TEXT, confidence REAL,
              review_status TEXT, dataset_version TEXT, created_at TEXT, updated_at TEXT,
              UNIQUE(source_id, normalized_raw_title, dataset_version));
            CREATE TABLE market_ingestion_runs (run_id INTEGER PRIMARY KEY, source_id TEXT, dataset_version TEXT,
              run_at TEXT, accepted_rows INTEGER, rejected_rows INTEGER, mapped_rows INTEGER,
              unmapped_rows INTEGER, validation_status TEXT);
    """)
    assert pipeline.run(connection) >= 4
    assert connection.execute("SELECT COUNT(*) FROM market_observations").fetchone()[0] >= 4
    pd.DataFrame(rows + [rows[0]]).to_csv(path, index=False)
    with pytest.raises(Exception, match="duplicate job_id"):
        pipeline.extract_and_validate()
