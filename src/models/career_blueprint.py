"""Career Blueprint Data Model.

Structured representation of a personalized, evidence-driven learning and
placement blueprint generated for a candidate's evaluated career path.
"""

from dataclasses import dataclass, field
from typing import List


@dataclass
class BlueprintMilestone:
    """A distinct sequential phase in the candidate's career preparation roadmap."""
    phase_number: int
    phase_name: str
    duration_weeks: int
    estimated_hours: int
    focus_skills: List[str]
    key_objectives: List[str]
    milestone_deliverable: str
    suggested_project: str = ""


@dataclass
class CareerBlueprint:
    """The complete personalized career blueprint tailored to timeline and skill gaps."""
    role_name: str
    target_timeline_months: int
    weekly_hours_available: int
    total_study_hours: int
    estimated_required_hours: int
    feasibility_status: str
    milestones: List[BlueprintMilestone] = field(default_factory=list)
    portfolio_strategy: List[str] = field(default_factory=list)
    recommended_certifications: List[str] = field(default_factory=list)
    interview_prep_strategy: List[str] = field(default_factory=list)
    resume_action_items: List[str] = field(default_factory=list)
