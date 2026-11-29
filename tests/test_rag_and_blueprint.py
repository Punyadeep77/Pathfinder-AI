"""Comprehensive test suite for Phase 3: Career Blueprint Engine & Grounded RAG."""

import pytest

from src.engines.blueprint.blueprint_engine import BlueprintEngine
from src.models.career_blueprint import CareerBlueprint
from src.models.career_identity import CareerIdentity
from src.models.career_role import CareerRole
from src.models.career_verdict import CareerVerdict
from src.rag.generator import DeterministicFallbackGenerator, GroundedCareerGenerator
from src.rag.prompt_builder import build_rag_prompt
from src.rag.retriever import MarketKnowledgeRetriever
from src.services.discussion_service import EvidenceDiscussionService
from src.services.recommendation_service import RecommendationService


@pytest.fixture
def sample_user():
    return CareerIdentity(
        name="Ananya Sharma",
        education="BTech",
        branch="Computer Science",
        current_year="3rd Year",
        cgpa=8.2,
        experience_years=0.0,
        timeline_months=6,
        learning_hours_week=18,
        skills={"python": "Intermediate", "sql": "Beginner"},
        positive_preferences=["remote"],
        negative_preferences=[],
        career_interests=["Data Science"],
    )


@pytest.fixture
def sample_role():
    return CareerRole(
        role_id=7,
        role_name="Data Scientist",
        industry="Information Technology",
        domain="Data Science",
        role_description="Extracts insights using statistical and machine learning models.",
        entry_level="Yes",
        minimum_experience_years=0,
        average_salary_lpa=12.0,
        market_demand_score=85,
        competition_score=65,
        growth_score=80,
        automation_risk_score=20,
        preparation_months=6,
        coding_intensity=3,
        mathematics_intensity=4,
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
        preferred_skills=["Deep Learning", "Docker"],
        recommended_certifications=["AWS Certified Machine Learning - Specialty"],
        portfolio_required="Yes",
        future_growth_roles=["Lead Data Scientist", "AI Architect"],
        role_characteristics=["Analytical", "Research-oriented"],
    )


@pytest.fixture
def sample_verdict():
    return CareerVerdict(
        role_name="Data Scientist",
        skill_match=50.0,
        core_missing_skills=["Machine Learning"],
        optional_missing_skills=["Deep Learning", "Docker"],
        matched_skills=["Python"],
        partially_matched_skills=["SQL"],
        timeline_feasible=True,
        timeline_gap_months=0,
        timeline_match_score=100.0,
        average_salary_lpa=12.0,
        predicted_salary_lpa=7.8,
        salary_range_lpa=(6.4, 9.4),
        salary_model_confidence="High",
        salary_model_name="Random Forest",
        final_score=76.5,
        verdict="Recommended",
        portfolio_required="Yes",
        reasons=["Foundational math and programming align well with Data Science requirements."],
        strengths=["Strong programming fundamentals"],
        limitations=["Requires intermediate portfolio"],
        risks=[],
    )


def test_blueprint_engine_calibrates_milestones_and_deliverables(sample_user, sample_role, sample_verdict):
    engine = BlueprintEngine()
    blueprint = engine.generate_blueprint(sample_user, sample_role, sample_verdict)

    assert isinstance(blueprint, CareerBlueprint)
    assert blueprint.role_name == "Data Scientist"
    assert blueprint.target_timeline_months == 6
    assert blueprint.weekly_hours_available == 18
    assert blueprint.total_study_hours == 6 * 4 * 18  # 432 hours
    assert blueprint.estimated_required_hours > 0
    assert blueprint.feasibility_status in ("Comfortable Pace", "Feasible & Balanced")
    assert len(blueprint.milestones) == 4

    # Milestone 1: Foundations
    m1 = blueprint.milestones[0]
    assert m1.phase_number == 1
    assert "Machine Learning" in m1.focus_skills
    assert m1.duration_weeks > 0

    # Milestone 4: Placement & interviews
    m4 = blueprint.milestones[3]
    assert m4.phase_number == 4
    assert any("interview" in obj.lower() for obj in m4.key_objectives)

    assert len(blueprint.portfolio_strategy) > 0
    assert len(blueprint.interview_prep_strategy) > 0
    assert len(blueprint.resume_action_items) > 0


def test_retriever_hybrid_retrieval(sample_role):
    retriever = MarketKnowledgeRetriever()
    assert retriever.is_indexed
    assert len(retriever.chunks) > 0

    # Test exact role retrieval
    context = retriever.retrieve(query="What is the market salary and demand?", target_role="Data Scientist", top_k=3)
    assert len(context.chunks) >= 1
    assert any(c.role_name == "Data Scientist" for c in context.chunks)
    assert len(context.citations) >= 1

    # Test semantic retrieval
    sem_context = retriever.retrieve(query="Kubernetes Docker cloud terraform infrastructure", top_k=3)
    assert len(sem_context.chunks) >= 1
    assert len(sem_context.citations) >= 1


def test_prompt_builder_constructs_evidence_and_context(sample_user, sample_verdict):
    retriever = MarketKnowledgeRetriever()
    context = retriever.retrieve(query="Why should I become a Data Scientist?", target_role="Data Scientist", top_k=2)
    prompt = build_rag_prompt(
        question="Why should I become a Data Scientist?",
        user=sample_user,
        verdict=sample_verdict,
        retrieved=context,
    )

    assert "Pathfinder AI's Career Decision Intelligence Advisor" in prompt
    assert "Data Scientist" in prompt
    assert "6.4 - ₹9.4" in prompt  # ML salary range
    assert "Machine Learning" in prompt  # Missing skill
    assert "[Chunk" in prompt  # Evidence chunks injected


def test_deterministic_fallback_generator_answers(sample_user, sample_verdict):
    retriever = MarketKnowledgeRetriever()
    context = retriever.retrieve(query="why", target_role="Data Scientist", top_k=2)

    # Question 1: Why
    ans_why = DeterministicFallbackGenerator.generate("Why was this role recommended for me?", sample_user, sample_verdict, context)
    assert "Verdict for Data Scientist" in ans_why
    assert "Foundational math and programming" in ans_why
    assert "[Sources:" in ans_why

    # Question 2: Salary
    ans_sal = DeterministicFallbackGenerator.generate("What is my expected compensation in LPA?", sample_user, sample_verdict, context)
    assert "₹6.4 – ₹9.4 LPA" in ans_sal
    assert "12.0 LPA" in ans_sal

    # Question 3: Skills
    ans_skills = DeterministicFallbackGenerator.generate("What skills am I missing?", sample_user, sample_verdict, context)
    assert "Machine Learning" in ans_skills
    assert "50" in ans_skills

    # Question 4: Timeline
    ans_time = DeterministicFallbackGenerator.generate("Is my timeline feasible?", sample_user, sample_verdict, context)
    assert "6-month preparation window is feasible" in ans_time


def test_evidence_discussion_service_e2e(sample_user, sample_verdict):
    service = EvidenceDiscussionService()

    # Backwards-compatible call with 2 arguments
    text = service.answer("What are my missing skills?", sample_verdict)
    assert "Machine Learning" in text
    assert len(text) > 20

    # Rich grounded discussion call
    grounded = service.discuss(
        question="What is my predicted salary and confidence?",
        verdict=sample_verdict,
        user=sample_user,
    )
    assert "₹6.4 – ₹9.4 LPA" in grounded.answer_text
    assert len(grounded.citations) > 0
    assert grounded.generator_mode in ("ollama_local", "deterministic_fallback")


def test_recommendation_service_generates_blueprint(sample_user, sample_verdict):
    rec_service = RecommendationService()
    blueprint = rec_service.generate_blueprint_for_verdict(sample_user, sample_verdict)

    assert blueprint is not None
    assert blueprint.role_name == "Data Scientist"
    assert len(blueprint.milestones) == 4
    assert blueprint.total_study_hours == 432
