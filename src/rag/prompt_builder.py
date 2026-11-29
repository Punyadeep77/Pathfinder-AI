"""Prompt formatting and context augmentation for Grounded RAG."""

from typing import Optional
from src.models.career_blueprint import CareerBlueprint
from src.models.career_identity import CareerIdentity
from src.models.career_verdict import CareerVerdict
from src.rag.models import RetrievedContext

SYSTEM_INSTRUCTION = (
    "You are Pathfinder AI's Career Decision Intelligence Advisor. "
    "Your objective is to provide objective, evidence-based career guidance. "
    "Rules you MUST follow:\n"
    "1. Answer strictly using the verified evidence and candidate verdict provided below.\n"
    "2. Never hallucinate technologies, salaries, or hiring statistics not present in the evidence.\n"
    "3. Prioritize reality over motivation: if a timeline is tight or skills are missing, clearly state the trade-offs.\n"
    "4. Always cite your evidence sources in brackets, e.g. [Source: Indian Tech Jobs 2026] or [Source: Pathfinder Verified Role Taxonomy].\n"
    "5. Keep responses concise, structured, and immediately actionable."
)


def build_rag_prompt(
    question: str,
    user: CareerIdentity,
    verdict: CareerVerdict,
    retrieved: RetrievedContext,
    blueprint: Optional[CareerBlueprint] = None,
) -> str:
    """Construct an augmented, hallucination-resistant prompt."""
    candidate_summary = (
        f"- Target Role: {verdict.role_name}\n"
        f"- Verdict: {verdict.verdict} (Score: {verdict.final_score}/100)\n"
        f"- Candidate Profile: {user.education} in {user.branch}, Year: {user.current_year}, CGPA: {user.cgpa}\n"
        f"- Experience: {user.experience_years} years\n"
        f"- Available Timeline: {user.timeline_months} months ({user.learning_hours_week} hrs/week study)\n"
        f"- Verified Skills: {', '.join(user.skills.keys()) if user.skills else 'None stated'}\n"
        f"- Skill Match: {verdict.skill_match}%\n"
        f"- Missing Core Skills: {', '.join(verdict.core_missing_skills) or 'None'}\n"
        f"- Missing Optional Skills: {', '.join(verdict.optional_missing_skills) or 'None'}\n"
        f"- Timeline Feasible: {verdict.timeline_feasible} (Gap: {verdict.timeline_gap_months} months)\n"
    )

    if verdict.predicted_salary_lpa is not None and verdict.salary_range_lpa is not None:
        benchmark_mae = (
            f"₹{verdict.salary_model_mae_lpa:.1f} LPA"
            if verdict.salary_model_mae_lpa is not None else "not available"
        )
        candidate_summary += (
            f"- Empirical ML Salary Range: ₹{verdict.salary_range_lpa[0]:.1f} - ₹{verdict.salary_range_lpa[1]:.1f} LPA "
            f"(Confidence: {verdict.salary_model_confidence or 'Medium'}; benchmark MAE: "
            f"{benchmark_mae})\n"
        )
    elif verdict.salary_model_confidence == "Insufficient data":
        candidate_summary += "- Empirical ML Salary Prediction: no role-specific model evidence.\n"
    candidate_summary += f"- Controlled Market Baseline Salary: ₹{verdict.average_salary_lpa:.1f} LPA\n"

    blueprint_summary = ""
    if blueprint:
        blueprint_summary = (
            f"\n### Candidate Learning Blueprint:\n"
            f"- Feasibility: {blueprint.feasibility_status}\n"
            f"- Study Hours: {blueprint.total_study_hours} available vs {blueprint.estimated_required_hours} required\n"
            f"- Milestones: {', '.join(m.phase_name for m in blueprint.milestones)}\n"
        )

    evidence_text = retrieved.formatted_evidence()

    prompt = (
        f"{SYSTEM_INSTRUCTION}\n\n"
        f"### Evaluated Candidate Context:\n{candidate_summary}{blueprint_summary}\n"
        f"### Retrieved Knowledge & Market Evidence:\n{evidence_text}\n\n"
        f"### User Question:\n{question}\n\n"
        f"### Grounded Response:"
    )
    return prompt
