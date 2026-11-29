"""Golden natural-language personas for end-to-end decision coverage."""

import pytest

from src.context.context_engine import ContextEngine
from src.services.recommendation_service import RecommendationService


PERSONAS = {
    "student_python_sql_no_stated_career": (
        "I am a BTech third year CSE student. I know Python and SQL. "
        "I have no professional experience, can prepare for 8 months, and can study 20 hours per week."
    ),
    "fresher_java_sql_docker": (
        "I am a BTech Computer Science fresher with Java, SQL, and Docker. "
        "I have no professional experience and can prepare for 8 months at 20 hours per week."
    ),
    "mechanical_student_to_data": (
        "I am a BTech third year Mechanical Engineering student with AutoCAD, SolidWorks, and basic Python. "
        "I want to move into Data Engineering. I have no professional experience, can prepare for 10 months, "
        "and can study 20 hours per week."
    ),
    "working_professional_switching_to_data": (
        "I am a BTech Computer Science working professional with 2 years of experience in software support. "
        "I know Python, SQL, and Excel and want to switch to Data Analytics. I can prepare for 8 months "
        "and study 15 hours per week."
    ),
    "career_switcher_with_cloud_skills": (
        "I am a BTech Information Technology professional with 3 years of experience. I want a career switch "
        "into Cloud Engineering. I know Linux, Docker, AWS, and Python, can prepare for 9 months, and can study "
        "15 hours per week."
    ),
}


def _has_explicit_reasoned_empty_state(recommendations) -> bool:
    """A non-primary outcome is acceptable only when every evaluation explains itself."""
    primary, _ = RecommendationService.split_primary_and_exploration(recommendations)
    return bool(recommendations) and not primary and all(
        verdict.verdict and verdict.reasons for verdict in recommendations
    )


@pytest.mark.parametrize("persona,text", PERSONAS.items())
def test_persona_produces_primary_recommendation_or_reasoned_empty_state(persona, text):
    context_engine = ContextEngine()
    context = context_engine.understand(text)

    assert not context.has_missing_constraints(), (
        f"{persona} was not evaluable; missing {context.missing_required_constraints}"
    )
    identity = context_engine.build_identity(context)
    recommendations = RecommendationService().recommend(identity)
    primary, _ = RecommendationService.split_primary_and_exploration(recommendations)

    assert primary or _has_explicit_reasoned_empty_state(recommendations), (
        f"{persona} produced neither a primary recommendation nor a reasoned empty state"
    )
