"""Database-backed career catalogue; it does not evaluate recommendations."""

from src.database.models import get_all_roles
from src.models.career_role import CareerRole


def _parts(value: str | None) -> list[str]:
    text = (value or "").strip().strip("[]").replace("'", "").replace('"', "")
    delimiter = "|" if "|" in text else ","
    return [item.strip() for item in text.split(delimiter) if item.strip()]


class MarketExplorerService:
    """Loads every existing role and exposes deterministic catalogue filtering."""

    @staticmethod
    def _role(row) -> CareerRole:
        return CareerRole(
            role_id=row["role_id"], role_name=row["role_name"], industry=row["industry"],
            domain=row["domain"], role_description=row["role_description"], entry_level=row["entry_level"],
            minimum_experience_years=row["minimum_experience_years"], average_salary_lpa=row["average_salary_lpa"],
            market_demand_score=row["market_demand_score"], competition_score=row["competition_score"],
            growth_score=row["growth_score"], automation_risk_score=row["automation_risk_score"],
            preparation_months=row["preparation_months"], coding_intensity=row["coding_intensity"],
            mathematics_intensity=row["mathematics_intensity"], communication_intensity=row["communication_intensity"],
            work_life_balance=row["work_life_balance"], work_mode=row["work_mode"], travel_required=row["travel_required"],
            client_interaction=row["client_interaction"], leadership_required=row["leadership_required"],
            networking_required=row["networking_required"], shift_type=row["shift_type"], remote_opportunity=row["remote_opportunity"],
            required_skills=_parts(row["required_skills"]), preferred_skills=_parts(row["preferred_skills"]),
            recommended_certifications=_parts(row["recommended_certifications"]), portfolio_required=row["portfolio_required"],
            future_growth_roles=_parts(row["future_growth_roles"]), role_characteristics=_parts(row["role_characteristics"]),
        )

    def load_roles(self) -> list[CareerRole]:
        return [self._role(row) for row in get_all_roles()]

    @staticmethod
    def domains(roles: list[CareerRole]) -> list[str]:
        return sorted({role.industry for role in roles if role.industry})

    @staticmethod
    def subdomains(roles: list[CareerRole], industry: str | None = None) -> list[str]:
        candidates = (role for role in roles if not industry or role.industry == industry)
        return sorted({role.domain for role in candidates if role.domain})

    @staticmethod
    def filter_roles(
        roles: list[CareerRole], search: str = "", industry: str | None = None, domain: str | None = None,
    ) -> list[CareerRole]:
        query = search.strip().casefold()
        return [
            role for role in roles
            if (not query or query in role.role_name.casefold())
            and (not industry or role.industry == industry)
            and (not domain or role.domain == domain)
        ]
