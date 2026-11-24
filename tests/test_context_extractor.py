import pytest

from src.context.context_engine import ContextEngine
from src.context.extractor import ContextExtractor
from src.context.clarification import ClarificationGenerator
from src.engines.reality.reality_engine import RealityEngine
from src.models.career_identity import CareerIdentity
from src.models.career_role import CareerRole


@pytest.mark.parametrize(
    ("text", "expected_branch"),
    [
        ("I am a BTech CSE AIML student.", "Computer Science and Engineering (AI/ML)"),
        ("I study B.Tech computer science with AI ML.", "Computer Science and Engineering (AI/ML)"),
        ("I am a CSE data science student.", "Computer Science and Engineering (Data Science)"),
        ("I am a BTech student in Computer Science and Data Science.", "Computer Science and Engineering (Data Science)"),
    ],
)
def test_extracts_common_cse_branch_variations(text, expected_branch):
    assert ContextExtractor().extract(text)["branch"] == expected_branch


@pytest.mark.parametrize(
    ("text", "expected_stage"),
    [
        ("I'm in 4th year.", "4th Year"),
        ("I am a final year student.", "Final Year"),
        ("third year student", "3rd Year"),
        ("I am in 6th semester.", "6th Semester"),
    ],
)
def test_extracts_year_and_semester_variations(text, expected_stage):
    assert ContextExtractor().extract(text)["current_year"] == expected_stage


def test_extracts_taxonomy_skills_and_local_proficiency():
    extracted = ContextExtractor().extract(
        "I know Python, OOPs, NumPy, Pandas and basic DSA. "
        "I'm comfortable with Python but just started DSA."
    )

    assert {"Python", "NumPy", "Pandas"} <= set(extracted["skills"])
    assert extracted["skills"]["Python"] == "Intermediate"


@pytest.mark.parametrize(
    ("text", "expected_timeline"),
    [
        ("I have around 3 months to prepare.", [{"context": "general", "minimum_months": 3, "maximum_months": 3}]),
        (
            "2 months for campus and 7 months off campus",
            [
                {"context": "campus", "minimum_months": 2, "maximum_months": 2},
                {"context": "off_campus", "minimum_months": 7, "maximum_months": 7},
            ],
        ),
        (
            "2 months for in-campus and 7 months for off-campus",
            [
                {"context": "campus", "minimum_months": 2, "maximum_months": 2},
                {"context": "off_campus", "minimum_months": 7, "maximum_months": 7},
            ],
        ),
    ],
)
def test_extracts_single_and_contextual_timelines_without_collapsing(text, expected_timeline):
    extracted = ContextExtractor().extract(text)

    assert extracted["timelines"] == expected_timeline
    if len(expected_timeline) == 1:
        assert extracted["timeline_months"] == 3
    else:
        assert extracted["timeline_months"] is None


def test_contextual_timeline_satisfies_clarification_and_reaches_reality_engine():
    context = ContextEngine().understand(
        "I am a BTech CSE student in final year. I know Python. "
        "I have 2 months for in-campus and 7 months for off-campus."
    )

    assert context.is_ready()
    identity = ContextEngine().build_identity(context)
    role = CareerRole(
        role_id=1, role_name="Test Role", industry="IT", domain="Testing",
        role_description="", entry_level="Yes", minimum_experience_years=0,
        average_salary_lpa=1.0, market_demand_score=50, competition_score=50,
        growth_score=50, automation_risk_score=50, preparation_months=6,
        coding_intensity=1, mathematics_intensity=1, communication_intensity=1,
        work_life_balance=1, work_mode="Office", travel_required="No",
        client_interaction="Low", leadership_required="No", networking_required="Low",
        shift_type="Day", remote_opportunity="Low", required_skills=[],
        preferred_skills=[], recommended_certifications=[], portfolio_required="No",
        future_growth_roles=[], role_characteristics=[],
    )

    evidence = RealityEngine().evaluate(identity, role)
    # Conservative policy: each stated window must independently be feasible.
    assert evidence["timeline_feasible"] is False
    assert evidence["timeline_assessments"] == [
        {
            "context": "campus", "minimum_months": 2, "maximum_months": 2,
            "timeline_feasible": False, "timeline_gap_months": 6,
            "timeline_match_score": 25.0,
        },
        {
            "context": "off_campus", "minimum_months": 7, "maximum_months": 7,
            "timeline_feasible": False, "timeline_gap_months": 6,
            "timeline_match_score": 25.0,
        },
    ]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("I don't want sales or night shifts.", {"no_sales", "no_night_shifts"}),
        ("I don't like networking and prefer non-client-facing work.", {"no_networking", "no_client_facing"}),
    ],
)
def test_extracts_negative_preference_variations(text, expected):
    assert set(ContextExtractor().extract(text)["negative_preferences"]) == expected


def test_positive_travel_and_networking_language_does_not_create_hard_preferences():
    assert ContextExtractor().extract("I accept frequent travel and want heavy networking work.")["negative_preferences"] == []
    assert ContextExtractor().extract("I do not want shift work.")["negative_preferences"] == ["no_night_shifts"]


def test_missing_information_remains_missing_and_uses_existing_clarification():
    context = ContextEngine().understand("I am a BTech student in final year with Python.")

    assert context.missing_required_constraints == ["branch", "timeline_months"]
    assert ContextEngine().get_clarification(context) == ClarificationGenerator.QUESTIONS["branch"]


def test_existing_work_experience_and_fresher_detection_are_preserved():
    experienced = ContextExtractor().extract("I have 2 years of work experience as a developer.")
    fresher = ContextExtractor().extract("I am a fresher looking for my first job.")

    assert experienced["experience_years"] == 2.0
    assert experienced["user_type"] == "experienced_professional"
    assert fresher["user_type"] == "fresher"
