"""Pure transformations from deterministic verdicts to rendering data."""

from dataclasses import dataclass
from src.models.career_verdict import CareerVerdict


@dataclass(frozen=True)
class VerdictView:
    role_name: str; verdict: str; score: float; metrics: tuple[tuple[str, str], ...]
    missing_skills: tuple[str, ...]; strengths: tuple[str, ...]; reasons: tuple[str, ...]
    limitations: tuple[str, ...]; risks: tuple[str, ...]; portfolio_required: str; short_explanation: str
    confidence: str; evidence_completeness: float; counterfactuals: tuple[str, ...]; best_alternative: str | None
    predicted_salary_lpa: float = 0.0
    salary_range_lpa: tuple[float, float] = (0.0, 0.0)
    salary_model_confidence: str = ""


@dataclass(frozen=True)
class CareerDetailView:
    role_name: str; industry: str; domain: str; description: str
    characteristics: tuple[str, ...]; required_skills: tuple[str, ...]; preferred_skills: tuple[str, ...]
    minimum_experience_years: float | None; average_salary_lpa: float | None
    market_demand_score: int | None; competition_score: int | None; growth_score: int | None
    automation_risk_score: int | None; portfolio_required: str; certifications: tuple[str, ...]; future_growth_roles: tuple[str, ...]


def verdict_view(verdict: CareerVerdict) -> VerdictView:
    """Prepare only evidence already present in a CareerVerdict."""
    limitations, risks, missing = tuple(verdict.limitations), tuple(verdict.risks), tuple(verdict.missing_skills)
    summary = (limitations or risks or (("Current missing skills: " + ", ".join(missing[:3]) + ".",) if missing else tuple(verdict.reasons)) or ("Pathfinder has limited differentiating evidence for this path.",))[0]
    return VerdictView(verdict.role_name, verdict.verdict, verdict.final_score,
        (("Skill match", f"{verdict.skill_match:g}%"), ("Interest match", f"{verdict.career_interest_match:g}%"), ("Timeline match", f"{verdict.timeline_match_score:g}%"), ("Market demand", f"{verdict.market_demand_score:g}/100")),
        missing, tuple(verdict.strengths), tuple(verdict.reasons), limitations, risks, verdict.portfolio_required, summary,
        verdict.confidence, verdict.evidence_completeness, tuple(verdict.counterfactuals), verdict.best_alternative,
        getattr(verdict, "predicted_salary_lpa", 0.0),
        getattr(verdict, "salary_range_lpa", (0.0, 0.0)),
        getattr(verdict, "salary_model_confidence", ""))


def career_detail_view(role) -> CareerDetailView:
    """Prepare database role fields for display without adding catalogue data."""
    return CareerDetailView(
        role.role_name, role.industry or "Not available", role.domain or "Not available", role.role_description or "",
        tuple(role.role_characteristics), tuple(role.required_skills), tuple(role.preferred_skills),
        role.minimum_experience_years, role.average_salary_lpa, role.market_demand_score,
        role.competition_score, role.growth_score, role.automation_risk_score,
        role.portfolio_required or "Not available", tuple(role.recommended_certifications), tuple(role.future_growth_roles),
    )
