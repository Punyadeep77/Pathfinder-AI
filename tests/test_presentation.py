from streamlit.testing.v1 import AppTest

from src.context.context_engine import ContextEngine
from src.models.career_verdict import CareerVerdict
from src.presentation.view_models import comparison_views, score_component_view, verdict_view
from src.services.recommendation_service import RecommendationService


EXACT_PROFILE = (
    "I am a BTech 3rd year student in Computer Science and Data Science. "
    "I know Python, SQL, Pandas, NumPy, and basic data analysis. "
    "I have no professional experience. I am interested in Data Analytics and want "
    "to start a career as a Data Analyst. I can prepare for about 8 months and study "
    "around 20 hours per week. I am comfortable with office work, communication, and "
    "working with data. I do not have any major career restrictions."
)


def test_verdict_view_uses_only_verdict_evidence():
    verdict = CareerVerdict(
        role_name="<Untrusted role>", skill_match=60, career_interest_match=100,
        timeline_match_score=100, market_demand_score=75, final_score=78.2,
        verdict="Recommended", missing_skills=["Excel"],
        reasons=["Interest aligns"], limitations=["Needs a portfolio"],
    )

    view = verdict_view(verdict)

    assert view.role_name == "<Untrusted role>"
    assert view.score == 78.2
    assert view.metrics[0] == ("Skill match", "60%")
    assert view.short_explanation == "Needs a portfolio"


def test_score_and_comparison_views_preserve_stored_verdict_evidence():
    verdict = CareerVerdict(
        role_name="Evidence role", skill_match=72, career_interest_match=80,
        timeline_match_score=90, market_demand_score=65, growth_score=70,
        competition_score=30, automation_risk_score=20, final_score=71,
        component_scores={"skill": 72, "market": 80},
    )

    assert score_component_view(verdict) == (("Skill", 72.0, 35.0), ("Market", 80.0, 20.0))
    view = comparison_views([verdict])[0]
    assert view.market_dimensions == (("Demand", 65.0), ("Growth", 70.0), ("Competition advantage", 70.0), ("Automation resilience", 80.0))


def test_guest_clarification_and_results_flow():
    app = AppTest.from_file("app.py").run()
    assert [button.label for button in app.button][:3] == [
        "Continue with Google — Coming soon", "Continue with Email — Coming soon", "Skip for now",
    ]
    assert app.button[0].disabled and app.button[1].disabled

    app.button[2].click().run()
    app.chat_input[0].set_value(EXACT_PROFILE).run()
    assert app.error == []
    assert app.subheader[0].value == "Data Analyst"
    assert not any("branch or specialization" in message.markdown[0].value.lower() for message in app.chat_message)
    assert any(metric.label == "Skill match" and metric.value != "0%" for metric in app.metric)


def test_exact_profile_stays_primary_with_or_without_redundant_branch_reply():
    def data_analyst_verdict(profile):
        engine = ContextEngine()
        context = engine.understand(profile)
        assert context.missing_required_constraints == []
        if profile == EXACT_PROFILE:
            assert "Data Science" not in context.extracted_information["career_interests"]
        results = RecommendationService().recommend(engine.build_identity(context))
        primary, _ = RecommendationService.split_primary_and_exploration(results)
        verdict = next(item for item in results if item.role_name == "Data Analyst")
        assert verdict in primary
        assert verdict.reasons
        assert verdict.skill_match > 0
        assert verdict.salary_range_lpa[0] > 0
        assert verdict.salary_range_lpa[1] >= verdict.salary_range_lpa[0]
        return verdict

    initial = data_analyst_verdict(EXACT_PROFILE)
    repeated = data_analyst_verdict(EXACT_PROFILE + " Data Science")
    assert repeated.verdict == initial.verdict == "Recommended"
