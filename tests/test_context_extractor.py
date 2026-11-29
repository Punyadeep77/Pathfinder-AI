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


def test_extracts_direct_skill_proficiency_without_leaking_to_nearby_skills():
    extracted = ContextExtractor().extract(
        "advanced Python, beginner in SQL, intermediate Java, basic Excel, and expert in Pandas"
    )

    assert {"Python", "SQL", "Java", "Excel", "Pandas"} <= set(extracted["skills"])
    assert {skill: extracted["skills"][skill] for skill in ("Python", "SQL", "Java", "Excel", "Pandas")} == {
        "Python": "Advanced", "SQL": "Beginner", "Java": "Intermediate", "Excel": "Beginner", "Pandas": "Expert",
    }


def test_explicit_knowledge_list_is_intermediate_but_basic_wording_still_wins():
    extracted = ContextExtractor().extract("I know Python, SQL, and Pandas, but have basic Excel.")

    assert {skill: extracted["skills"][skill] for skill in ("Python", "SQL", "Pandas", "Excel")} == {
        "Python": "Intermediate", "SQL": "Intermediate", "Pandas": "Intermediate", "Excel": "Beginner",
    }


def test_labelled_skill_list_defaults_to_intermediate():
    extracted = ContextExtractor().extract("Skills: Python, SQL")

    assert {skill: extracted["skills"][skill] for skill in ("Python", "SQL")} == {
        "Python": "Intermediate", "SQL": "Intermediate",
    }


def test_education_ignores_lowercase_be_and_prefers_btech():
    extracted = ContextExtractor().extract(
        "I want to be a data scientist. B.Tech 3rd year, Python, 6 months"
    )

    assert extracted["education"] == "B.Tech"


@pytest.mark.parametrize(
    ("text", "expected_interest"),
    [
        ("I want to be a data scientist.", "Data Scientist"),
        ("I want to work in AI.", "Artificial Intelligence"),
        ("I am aiming for a Cloud Engineer role.", "Cloud Engineer"),
        ("I want to work as a Data Analyst.", "Data Analyst"),
    ],
)
def test_extracts_career_interests_from_goal_variations(text, expected_interest):
    assert expected_interest in ContextExtractor().extract(text)["career_interests"]


def test_extracts_reviewed_behavioural_interest_without_misreading_education():
    extracted = ContextExtractor().extract(
        "I am a BTech student in Computer Science and Data Science. "
        "I like working with data and building dashboards."
    )

    assert extracted["career_interests"] == ["Data Analytics"]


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
        (
            "I have 6 months or 2 years to prepare",
            [
                {"context": "general", "minimum_months": 6, "maximum_months": 6},
                {"context": "general", "minimum_months": 24, "maximum_months": 24},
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


def test_experience_duration_is_not_treated_as_a_preparation_timeline():
    extracted = ContextExtractor().extract(
        "I have 2 years of experience. I have 8 months to prepare."
    )

    assert extracted["experience_years"] == 2
    assert extracted["timelines"] == [
        {"context": "general", "minimum_months": 8, "maximum_months": 8}
    ]
    assert extracted["timeline_months"] == 8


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
    # Each stated window is assessed using its own availability.
    assert evidence["timeline_feasible"] is False
    assert evidence["timeline_assessments"] == [
        {
            "context": "campus", "minimum_months": 2, "maximum_months": 2,
            "timeline_feasible": False, "timeline_gap_months": 6,
            "timeline_match_score": 25.0,
        },
        {
            "context": "off_campus", "minimum_months": 7, "maximum_months": 7,
            "timeline_feasible": False, "timeline_gap_months": 1,
            "timeline_match_score": 87.5,
        },
    ]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("I don't want sales or night shifts.", {"no_sales", "no_night_shifts"}),
        ("I don't like networking and prefer non-client-facing work.", {"no_networking", "no_client_facing"}),
        ("I don't want to code at all, hate travel, and don't want to work nights.", {"no_heavy_coding", "no_travel", "no_night_shifts"}),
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
