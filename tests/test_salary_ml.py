"""Comprehensive unit and regression tests for Machine Learning Salary Prediction."""

from pathlib import Path
import tempfile
import pandas as pd
import pytest
import sklearn

from src.ml.data_loader import (
    clean_skills_text,
    DEFAULT_FRESHER_JOBS_FILE,
    load_fresher_jobs,
    normalize_city,
    normalize_role,
    prepare_salary_features,
)
from src.ml.evaluator import evaluate_models_cv, evaluate_models_grouped_cv, format_markdown_table
from src.ml.salary_predictor import (
    BaselineMedianPredictor,
    SalaryPredictionResult,
    SalaryPredictor,
)
from src.models.career_identity import CareerIdentity
from src.models.career_role import CareerRole
from src.services.recommendation_service import RecommendationService


def sample_training_data() -> pd.DataFrame:
    return pd.DataFrame([
        {"role_name": "Data Scientist", "experience_years": 0.0, "city": "Bangalore", "skills_text": "python, machine learning, sql", "salary_lpa": 8.0, "source": "test"},
        {"role_name": "Data Scientist", "experience_years": 2.0, "city": "Bangalore", "skills_text": "python, machine learning, aws", "salary_lpa": 12.0, "source": "test"},
        {"role_name": "Data Scientist", "experience_years": 5.0, "city": "Delhi NCR", "skills_text": "python, deep learning, nlp", "salary_lpa": 20.0, "source": "test"},
        {"role_name": "Data Analyst", "experience_years": 0.0, "city": "Pune", "skills_text": "excel, sql, power bi", "salary_lpa": 5.0, "source": "test"},
        {"role_name": "Data Analyst", "experience_years": 3.0, "city": "Mumbai", "skills_text": "python, sql, tableau", "salary_lpa": 9.0, "source": "test"},
        {"role_name": "Software Engineer", "experience_years": 0.0, "city": "Hyderabad", "skills_text": "java, dsa, git", "salary_lpa": 7.0, "source": "test"},
        {"role_name": "Software Engineer", "experience_years": 4.0, "city": "Bangalore", "skills_text": "python, docker, kubernetes", "salary_lpa": 16.0, "source": "test"},
        {"role_name": "Software Engineer", "experience_years": 6.0, "city": "Remote", "skills_text": "go, system design, aws", "salary_lpa": 25.0, "source": "test"},
    ])


def test_clean_skills_text():
    assert clean_skills_text("Python, Machine Learning; SQL | AWS / Docker") == "aws, docker, machine learning, python, sql"
    assert clean_skills_text("") == ""
    assert clean_skills_text("None; N/A, not available") == ""


def test_normalize_city_and_role():
    assert normalize_city("Bengaluru") == "Bangalore"
    assert normalize_city("Noida") == "Delhi NCR"
    assert normalize_city("Unknown Small Town") == "Other"

    assert normalize_role("ai/ml engineer") == "Machine Learning Engineer"
    assert normalize_role("python developer") == "Backend Developer"
    assert normalize_role("Cloud Engineer") == "Cloud Engineer"


def test_baseline_median_predictor():
    df = sample_training_data()
    baseline = BaselineMedianPredictor().fit(df)

    # Known role and tier
    pred = baseline.predict_one("Data Scientist", 0.0)
    assert pred == 8.0

    # Known role, unseen tier falls back to role median
    pred_mid = baseline.predict_one("Data Scientist", 8.0)
    assert pred_mid in (12.0, 8.0, 20.0)

    # Completely unknown role falls back to global median
    pred_unknown = baseline.predict_one("Astrophysicist", 2.0)
    assert pred_unknown == baseline.global_median


def test_salary_predictor_fit_predict_save():
    df = sample_training_data()
    predictor = SalaryPredictor(model_type="ridge").fit(df)
    assert predictor.is_fitted

    result = predictor.predict_profile(
        role_name="Data Scientist",
        skills=["python", "machine learning"],
        experience_years=1.0,
        city="Bangalore",
    )

    assert isinstance(result, SalaryPredictionResult)
    assert result.predicted_salary_lpa > 0.0
    assert result.salary_min_lpa <= result.predicted_salary_lpa <= result.salary_max_lpa
    assert result.confidence in ("High", "Medium", "Low")

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir) / "test_model.joblib"
        predictor.save(tmp_path)
        assert tmp_path.exists()

        reloaded = SalaryPredictor.load_or_train(model_path=tmp_path)
        assert reloaded.is_fitted
        res_reloaded = reloaded.predict_profile(
            role_name="Data Scientist",
            skills=["python", "machine learning"],
            experience_years=1.0,
            city="Bangalore",
        )
        assert res_reloaded.predicted_salary_lpa == pytest.approx(result.predicted_salary_lpa, rel=1e-2)


def test_salary_predictor_returns_no_evidence_for_unseen_role_and_low_confidence_for_sparse_role():
    predictor = SalaryPredictor(model_type="ridge").fit(sample_training_data())

    unseen = predictor.predict_profile("Maintenance Engineer", ["hydraulics"], 1.0)
    sparse = predictor.predict_profile("Data Analyst", ["sql"], 1.0)

    assert unseen.predicted_salary_lpa is None
    assert unseen.salary_min_lpa is None and unseen.salary_max_lpa is None
    assert unseen.confidence == "Insufficient data"
    assert unseen.model_name == "No model evidence"
    assert sparse.confidence == "Low"
    assert sparse.training_sample_count < 30


def test_salary_feature_preparation_deduplicates_winsorizes_and_preserves_source(tmp_path):
    features = prepare_salary_features(output_path=tmp_path / "features.csv")

    assert features.attrs["preparation_report"]["duplicates_removed"] == 34
    assert not features.duplicated().any()
    assert features["salary_lpa"].max() <= features.attrs["preparation_report"]["salary_winsorization_upper_lpa"]
    assert set(features["source"]) == {"indian_tech_jobs_2026", "indian_fresher_salary_2025"}


def test_fresher_loader_resolves_filename_variant_and_normalizes_reviewed_role_aliases():
    plural_variant = DEFAULT_FRESHER_JOBS_FILE.with_name("Indian_Freshers_Salary_Skills_2025.csv")
    fresher_features = load_fresher_jobs(plural_variant)

    assert "Machine Learning Engineer" in set(fresher_features["role_name"])
    assert "Full Stack Developer" in set(fresher_features["role_name"])
    assert "AI/ML Engineer" not in set(fresher_features["role_name"])
    assert "Web Developer" not in set(fresher_features["role_name"])


def test_salary_predictor_retrains_when_cached_sklearn_version_is_stale(tmp_path):
    features_path = tmp_path / "features.csv"
    model_path = tmp_path / "model.joblib"
    training = sample_training_data()
    training.to_csv(features_path, index=False)
    stale = SalaryPredictor(model_type="ridge").fit(training)
    stale.sklearn_version = "different-version"
    stale.save(model_path)

    reloaded = SalaryPredictor.load_or_train(model_path=model_path, features_path=features_path)

    assert reloaded.is_fitted
    assert reloaded.sklearn_version == sklearn.__version__


def test_evaluator_cross_validation():
    # Expand sample df so KFold works
    base_df = sample_training_data()
    df = pd.concat([base_df] * 4, ignore_index=True)

    summary = evaluate_models_cv(df, n_splits=2)
    assert "models" in summary
    assert "Baseline (Role + Tier Median)" in summary["models"]
    assert "Ridge Regression (Linear L2)" in summary["models"]
    assert "Random Forest Regressor (100 Trees)" in summary["models"]

    for _, metrics in summary["models"].items():
        assert "mae_mean_lpa" in metrics
        assert "rmse_mean_lpa" in metrics
        assert "r2_mean" in metrics

    md_table = format_markdown_table(summary)
    assert "# Pathfinder AI — Machine Learning Benchmark Report" in md_table
    assert "| Model |" in md_table


def test_evaluator_grouped_cross_validation_holds_roles_out_of_training():
    df = pd.concat([sample_training_data()] * 4, ignore_index=True)
    summary = evaluate_models_grouped_cv(df, n_splits=3)

    assert summary["validation_strategy"] == "GroupKFold by role_name (held-out roles)"
    assert summary["role_group_count"] == 3
    assert summary["cv_folds"] == 3
    assert set(summary["models"]) == {
        "Baseline (Role + Tier Median)",
        "Ridge Regression (Linear L2)",
        "Random Forest Regressor (100 Trees)",
    }


def test_recommendation_service_enriches_verdict_with_ml():
    user = CareerIdentity(
        name="Candidate",
        education="BTech",
        branch="Computer Science",
        current_year="Final Year",
        cgpa=8.5,
        experience_years=0.0,
        timeline_months=6,
        learning_hours_week=20,
        skills={"python": "Advanced", "machine learning": "Intermediate", "sql": "Intermediate"},
        positive_preferences=["remote"],
        negative_preferences=[],
        career_interests=["Data Science"],
    )

    role = CareerRole(
        role_id=7,
        role_name="Data Scientist",
        industry="Information Technology",
        domain="Data Science",
        role_description="Data Science Specialist",
        entry_level="Yes",
        minimum_experience_years=0,
        average_salary_lpa=12.0,
        market_demand_score=80,
        competition_score=60,
        growth_score=85,
        automation_risk_score=25,
        preparation_months=4,
        coding_intensity=3,
        mathematics_intensity=3,
        communication_intensity=2,
        work_life_balance=3,
        work_mode="Hybrid",
        travel_required="Low",
        client_interaction="Low",
        leadership_required="No",
        networking_required="Low",
        shift_type="Day",
        remote_opportunity="High",
        required_skills=["Python", "Machine Learning", "SQL"],
        preferred_skills=["Deep Learning"],
        recommended_certifications=[],
        portfolio_required="Yes",
        future_growth_roles=[],
        role_characteristics=[],
    )

    service = RecommendationService()
    verdicts = service.evaluate_all_roles(user, [role])

    assert len(verdicts) == 1
    verdict = verdicts[0]
    assert verdict.role_name == "Data Scientist"
    # ML salary predictions must be populated
    assert verdict.predicted_salary_lpa > 0.0
    assert verdict.salary_range_lpa[0] <= verdict.predicted_salary_lpa <= verdict.salary_range_lpa[1]
    assert verdict.salary_model_confidence in ("High", "Medium", "Low")
    assert "Random Forest" in verdict.salary_model_name
