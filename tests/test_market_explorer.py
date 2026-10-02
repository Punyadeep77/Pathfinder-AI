from copy import deepcopy

from streamlit.testing.v1 import AppTest

from src.presentation.view_models import career_detail_view
from src.services.market_explorer_service import MarketExplorerService


def test_catalogue_and_filter_options_come_from_database():
    service = MarketExplorerService()
    roles = service.load_roles()

    assert roles
    assert service.domains(roles) == sorted({role.industry for role in roles})
    assert service.subdomains(roles) == sorted({role.domain for role in roles})
    assert all(role.role_name for role in roles)


def test_search_filters_and_non_it_roles_are_discoverable():
    service = MarketExplorerService()
    roles = service.load_roles()
    mechanical = next(role for role in roles if role.role_name == "Mechanical Design Engineer")

    assert service.filter_roles(roles, "mEcHaNiCaL dEsIgN") == [mechanical]
    assert mechanical in service.filter_roles(roles, industry=mechanical.industry)
    assert mechanical in service.filter_roles(roles, domain=mechanical.domain)
    combined = service.filter_roles(roles, "mechanical", mechanical.industry, mechanical.domain)
    assert mechanical in combined
    assert all(role.industry == mechanical.industry and role.domain == mechanical.domain for role in combined)


def test_missing_optional_role_data_has_neutral_view_values():
    role = deepcopy(MarketExplorerService().load_roles()[0])
    role.role_description = ""; role.required_skills = []; role.preferred_skills = []
    role.average_salary_lpa = None; role.market_demand_score = None; role.growth_score = None
    role.recommended_certifications = []; role.future_growth_roles = []

    view = career_detail_view(role)

    assert view.description == ""
    assert view.required_skills == ()
    assert view.average_salary_lpa is None
    assert view.market_demand_score is None


def test_market_explorer_is_available_before_analysis_and_filters_in_ui():
    app = AppTest.from_file("app.py").run()
    app.button[3].click().run()

    assert any(item.value == "# Market Explorer" for item in app.markdown)
    assert "Manufacturing and Engineering" in app.selectbox[0].options
    app.text_input[0].set_value("mEcHaNiCaL dEsIgN").run()
    assert [item.value for item in app.subheader] == ["Mechanical Design Engineer"]
