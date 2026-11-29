from dataclasses import dataclass, field
from typing import Any, List

@dataclass
class CareerVerdict:
    """
    Represents the evidence produced after evaluating
    a CareerIdentity against a CareerRole.
    """
    
    role_name: str
    skill_match: float
    core_skill_match: float = 0.0
    missing_skills: List[str] = field(default_factory=list)

    timeline_feasible: bool = False
    timeline_gap_months: int = 0
    timeline_match_score: float = 100.0
    estimated_preparation_months: int = 0
    timeline_assessments: List[dict[str, Any]] = field(default_factory=list)
    experience_match: bool = False
    experience_gap_years: float = 0.0
    market_demand_score: int = 0
    competition_score: int = 0
    growth_score: int = 0
    automation_risk_score: int = 0
    career_interest_match: float = 0.0
    average_salary_lpa: float = 0.0
    predicted_salary_lpa: float | None = None
    salary_range_lpa: tuple[float, float] | None = None
    salary_model_confidence: str = ""
    salary_model_name: str = ""
    salary_model_mae_lpa: float | None = None
    final_score: float = 0.0

    verdict: str = ""
    portfolio_required: str = ""

    strengths: List[str] = field(default_factory=list)
    limitations: List[str] = field(default_factory=list)
    reasons: List[str] = field(default_factory=list)
    risks: List[str] = field(default_factory=list)
    matched_skills: List[str] = field(default_factory=list)
    partially_matched_skills: List[str] = field(default_factory=list)
    core_missing_skills: List[str] = field(default_factory=list)
    optional_missing_skills: List[str] = field(default_factory=list)
    component_scores: dict[str, float] = field(default_factory=dict)
    hard_constraint_status: str = "clear"
    exclusion_reasons: List[str] = field(default_factory=list)
    confidence: str = "Low"
    evidence_completeness: float = 0.0
    uncertainty: List[str] = field(default_factory=list)
    market_evidence: List[dict[str, Any]] = field(default_factory=list)
    counterfactuals: List[str] = field(default_factory=list)
    best_alternative: str | None = None

    def is_recommended(self) -> bool:
        return self.hard_constraint_status != "excluded" and self.verdict in ("Highly Recommended","Recommended")
    
    def total_missing_skills(self) -> int:
        return len(self.missing_skills)
    
    def has_risks(self) -> bool:
        return len(self.risks) > 0
