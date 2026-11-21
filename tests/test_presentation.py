from streamlit.testing.v1 import AppTest

from src.models.career_verdict import CareerVerdict
from src.presentation.view_models import verdict_view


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


def test_guest_clarification_and_results_flow():
    app = AppTest.from_file("app.py").run()
    assert [button.label for button in app.button][:3] == [
        "Continue with Google — Coming soon", "Continue with Email — Coming soon", "Skip for now",
    ]
    assert app.button[0].disabled and app.button[1].disabled

    app.button[2].click().run()
    profile = (
        "I am a BTech 3rd year student in Computer Science and Data Science. "
        "I know Python, SQL, Pandas, NumPy, and basic data analysis. "
        "I have no professional experience. I am interested in Data Analytics and want "
        "to start a career as a Data Analyst. I can prepare for about 8 months and study "
        "around 20 hours per week. I am comfortable with office work, communication, and "
        "working with data. I do not have any major career restrictions."
    )
    app.chat_input[0].set_value(profile).run()
    assert any("branch or specialization" in message.markdown[0].value.lower() for message in app.chat_message)

    app.chat_input[0].set_value("Data Science").run()
    assert app.error == []
    assert app.subheader[0].value == "Data Analyst"
    # Proficiency-aware scoring may classify this partial profile as exploration.
    assert any("Explore more options" in item.value for item in app.markdown)
    assert any("Explore more options" in item.value for item in app.markdown)
