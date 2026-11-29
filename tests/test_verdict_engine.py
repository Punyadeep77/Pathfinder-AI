from src.engines.verdict.verdict_engine import VerdictEngine
from src.engines.reality.reality_engine import RealityEngine
from src.models.career_identity import CareerIdentity
from src.models.career_role import CareerRole


def _evidence(**overrides):
    """Return complete, valid verdict evidence with explicit defaults."""
    evidence = {
        "skill_match": 60,
        "core_skill_match": 60,
        "missing_skills": [],
        "timeline_feasible": True,
        "timeline_gap_months": 0,
        "timeline_match_score": 100,
        "experience_match": True,
        "experience_gap_years": 0,
        "market_demand_score": 50,
        "competition_score": 50,
        "growth_score": 50,
        "automation_risk_score": 20,
        "average_salary_lpa": 6.0,
        "portfolio_required": "No",
        "career_interest_match": 0,
        "negative_preference_conflict": False,
    }
    evidence.update(overrides)
    return evidence


def test_recommended_does_not_require_career_interest_match():
    """Interest affects final scoring, not the Recommended eligibility gate."""
    verdict = VerdictEngine().generate_verdict(
        "Data Analyst", _evidence(career_interest_match=0)
    )

    assert verdict.verdict == "Recommended"


def test_highly_recommended_requires_high_total_skill_match():
    """Highly Recommended remains stricter than Recommended."""
    verdict = VerdictEngine().generate_verdict(
        "Data Analyst", _evidence(skill_match=80, career_interest_match=0)
    )

    assert verdict.verdict == "Highly Recommended"


def test_student_internship_level_gap_can_be_recommended_with_limitation():
    """A one-year gap for a student is internship-level, not a recommendation block."""
    verdict = VerdictEngine().generate_verdict(
        "Data Analyst",
        _evidence(experience_match=False, experience_gap_years=1),
        user_type="student",
    )

    assert verdict.verdict == "Recommended"
    assert "Internship-level experience is expected for this career." in verdict.limitations


def test_experience_gap_above_one_year_still_blocks_student_recommendation():
    verdict = VerdictEngine().generate_verdict(
        "Data Analyst",
        _evidence(experience_match=False, experience_gap_years=1.5),
        user_type="student",
    )

    assert verdict.verdict == "Neutral"


def test_verdict_engine():

    user = CareerIdentity(
        name="Punyadeep",
        education="B.Tech",
        branch="Data Science",
        current_year="3rd Year",
        cgpa=7.92,
        experience_years=0,
        
        skills={
            "Python":"Intermediate",
            "SQL":"Intermediate",
            "Pandas":"Intermediate"
        },
        
        timeline_months=8,
        learning_hours_week=20,
        positive_preferences=[
            "Analytics",
            "AI"
        ],
        
        negative_preferences=[
            "DevOps",
            "Networking"
        ],
        
        career_interests=[
            "Data Science",
            "Machine Learning"
        ]
    )

    role = CareerRole(
        role_id=1,
        role_name="Data Analyst",
        industry="IT",
        domain="Analytics",
        role_description="Analyze business data",
        entry_level="Yes",
        minimum_experience_years=0,
        average_salary_lpa=6.5,
        market_demand_score=88,
        competition_score=75,
        growth_score=90,
        automation_risk_score=25,
        preparation_months=6,
        coding_intensity=3,
        mathematics_intensity=3,
        communication_intensity=4,
        work_life_balance=4,
        remote_opportunity="High",
        work_mode="Hybrid",
        travel_required="Low",
        client_interaction="Medium",
        leadership_required="No",
        networking_required="Low",
        shift_type="Day",

        role_characteristics=[
            "Analytical Thinking",
            "Office Work",
            "Low Travel"
        ],

        required_skills=[
            "Python",
            "SQL",
            "Pandas"
        ],

        preferred_skills=[],

        recommended_certifications=[
            "Google Data Analytics"
        ],

        portfolio_required="Yes",

        future_growth_roles=[
            "Senior Data Analyst",
            "Analytics Engineer"
        ]

    )

    reality = RealityEngine()

    evidence = reality.evaluate(user, role)

    # Regression: Intermediate fully meets every entry-level core requirement.
    assert evidence["core_skill_match"] == 100
    assert evidence["skill_match"] == 100

    engine = VerdictEngine()

    verdict = engine.generate_verdict(
        role.role_name,
        evidence
    )

    assert verdict.verdict == "Highly Recommended"


if __name__ == "__main__":
    test_verdict_engine()
