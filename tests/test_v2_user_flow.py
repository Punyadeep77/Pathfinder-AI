from src.context.context_engine import ContextEngine
from src.engines.reality.reality_engine import RealityEngine
from src.models.career_identity import CareerIdentity
from src.models.career_role import CareerRole
from src.models.career_verdict import CareerVerdict
from src.services.recommendation_service import RecommendationService


def role(**overrides):
    values = {
        "role_id": 1,
        "role_name": "Network Engineer",
        "industry": "Information Technology",
        "domain": "Networking",
        "role_description": "Builds and maintains networks.",
        "entry_level": "Yes",
        "minimum_experience_years": 0,
        "average_salary_lpa": 6.8,
        "market_demand_score": 70,
        "competition_score": 65,
        "growth_score": 68,
        "automation_risk_score": 40,
        "preparation_months": 6,
        "coding_intensity": 1,
        "mathematics_intensity": 1,
        "communication_intensity": 3,
        "work_life_balance": 4,
        "work_mode": "Office",
        "travel_required": "Medium",
        "client_interaction": "Low",
        "leadership_required": "No",
        "networking_required": "Medium",
        "shift_type": "Day",
        "remote_opportunity": "Low",
        "required_skills": ["Networking"],
        "preferred_skills": [],
        "recommended_certifications": [],
        "portfolio_required": "No",
        "future_growth_roles": [],
        "role_characteristics": ["Networking"],
    }
    values.update(overrides)
    return CareerRole(**values)


def identity(**overrides):
    values = {
        "name": "User", "education": "BTech", "branch": "CSE",
        "current_year": "3rd Year", "cgpa": 8.0, "experience_years": 0,
        "timeline_months": 8, "learning_hours_week": 20,
        "skills": {"Networking": "Intermediate"},
        "positive_preferences": [], "negative_preferences": [],
        "career_interests": ["Networking"],
    }
    values.update(overrides)
    return CareerIdentity(**values)


def test_networking_constraint_is_a_fundamental_conflict():
    allowed = role(role_id=2, role_name="Data Analyst", networking_required="Low")
    results = RecommendationService().evaluate_all_roles(
        identity(negative_preferences=["no_networking"], skills={"Networking": "Advanced"}, career_interests=["Data Analyst"]), [role(), allowed]
    )
    primary, _ = RecommendationService.split_primary_and_exploration(results)
    assert [item.role_name for item in RecommendationService.excluded(results)] == ["Network Engineer"]
    assert [item.role_name for item in primary] == ["Data Analyst"]


def test_clarification_values_are_converted_to_model_types():
    engine = ContextEngine()
    context = engine.understand(
        "I have a BTech and Python. I want to switch career to Data Analyst in 8 months."
    )
    resolved = engine.resolve_missing_constraints(context, {"experience_years": "2"})
    assert resolved.extracted_information["experience_years"] == 2.0


def test_final_year_mechanical_profile_preserves_placement_timelines():
    context = ContextEngine().understand(
        "I am a BTech Mechanical student in VII semester. I have 1 month for "
        "campus placement and 6-7 months off campus. I have a TCS Ninja offer "
        "of 3.46 LPA."
    )
    assert context.extracted_information["branch"] == "Mechanical"
    assert context.extracted_information["current_year"] == "Final Year"
    assert context.extracted_information["timeline_months"] is None
    assert context.extracted_information["timelines"] == [
        {"context": "campus", "minimum_months": 1, "maximum_months": 1},
        {"context": "off_campus", "minimum_months": 6, "maximum_months": 7},
    ]
    assert "timeline_months" not in context.missing_required_constraints
    assert context.extracted_information["existing_offer_lpa"] == 3.46
    assert "Mechanical Engineering" in context.extracted_information["career_interests"]


def test_primary_and_exploration_are_separate():
    service = RecommendationService()
    approved = service.evaluate_role(identity(), role(role_name="Approved Role"))
    approved.verdict = "Recommended"
    rejected = service.evaluate_role(
        identity(negative_preferences=["no_networking"]), role()
    )
    rejected.verdict = "Neutral"
    primary, exploration = service.split_primary_and_exploration([approved, rejected])
    assert primary == [approved]
    assert exploration == [rejected]


def test_reachable_with_preparation_is_not_primary_or_generic_exploration():
    service = RecommendationService()
    reachable = recommendation("Reachable", "Reachable With Preparation", 55)

    primary, exploration = service.split_primary_and_exploration([reachable])

    assert primary == []
    assert exploration == []
    assert service.reachable_with_preparation([reachable]) == [reachable]


def recommendation(role_name, verdict, final_score):
    return CareerVerdict(
        role_name=role_name,
        skill_match=0,
        verdict=verdict,
        final_score=final_score,
    )


def test_primary_recommendations_include_only_available_eligible_roles_up_to_five():
    service = RecommendationService()
    neutral = recommendation("Neutral", "Neutral", 99)
    high_risk = recommendation("High Risk", "High Risk", 98)
    not_recommended = recommendation("Not Recommended", "Not Recommended Currently", 97)

    one_primary, one_exploration = service.split_primary_and_exploration([
        neutral, recommendation("One", "Recommended", 10), high_risk,
    ])
    assert [item.role_name for item in one_primary] == ["One"]
    assert one_exploration == [neutral, high_risk]

    three_primary, _ = service.split_primary_and_exploration([
        recommendation("First", "Recommended", 30),
        recommendation("Second", "Highly Recommended", 20),
        recommendation("Third", "Recommended", 10),
        not_recommended,
    ])
    assert [item.role_name for item in three_primary] == ["First", "Second", "Third"]

    seven_primary, seven_exploration = service.split_primary_and_exploration([
        recommendation(f"Eligible {score}", "Recommended", score)
        for score in range(7)
    ] + [neutral, high_risk, not_recommended])
    assert [item.final_score for item in seven_primary] == [6, 5, 4, 3, 2]
    assert seven_exploration == [neutral, high_risk, not_recommended]

    no_primary, no_exploration = service.split_primary_and_exploration(
        [neutral, high_risk, not_recommended]
    )
    assert no_primary == []
    assert no_exploration == [neutral, high_risk, not_recommended]
