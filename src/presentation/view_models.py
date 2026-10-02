"""Pure transformations from deterministic verdicts to rendering data."""

from dataclasses import dataclass
from src.models.career_verdict import CareerVerdict


@dataclass(frozen=True)
class VerdictView:
    role_name: str; verdict: str; score: float; metrics: tuple[tuple[str, str], ...]
    missing_skills: tuple[str, ...]; strengths: tuple[str, ...]; reasons: tuple[str, ...]
    limitations: tuple[str, ...]; risks: tuple[str, ...]; portfolio_required: str; short_explanation: str


def verdict_view(verdict: CareerVerdict) -> VerdictView:
    """Prepare only evidence already present in a CareerVerdict."""
    limitations, risks, missing = tuple(verdict.limitations), tuple(verdict.risks), tuple(verdict.missing_skills)
    summary = (limitations or risks or (("Current missing skills: " + ", ".join(missing[:3]) + ".",) if missing else tuple(verdict.reasons)) or ("Pathfinder has limited differentiating evidence for this path.",))[0]
    return VerdictView(verdict.role_name, verdict.verdict, verdict.final_score,
        (("Skill match", f"{verdict.skill_match:g}%"), ("Interest match", f"{verdict.career_interest_match:g}%"), ("Timeline match", f"{verdict.timeline_match_score:g}%"), ("Market demand", f"{verdict.market_demand_score:g}/100")),
        missing, tuple(verdict.strengths), tuple(verdict.reasons), limitations, risks, verdict.portfolio_required, summary)
