"""Untracked Phase-1 diagnostic for Pathfinder profile evaluation."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.context.context_engine import ContextEngine
from src.services.recommendation_service import RecommendationService


PROFILES = {
    "a_exact_data_analyst": (
        "I am a BTech 3rd year student in Computer Science and Data Science. "
        "I know Python, SQL, Pandas, NumPy, and basic data analysis. "
        "I have no professional experience. I am interested in Data Analytics and want "
        "to start a career as a Data Analyst. I can prepare for about 8 months and study "
        "around 20 hours per week. I am comfortable with office work, communication, and "
        "working with data. I do not have any major career restrictions."
    ),
    "b_data_profile_without_interest_sentence": (
        "I am a BTech 3rd year student in Computer Science and Data Science. "
        "I know Python, SQL, Pandas, NumPy, and basic data analysis. "
        "I have no professional experience. I can prepare for about 8 months and study "
        "around 20 hours per week. I am comfortable with office work, communication, and "
        "working with data. I do not have any major career restrictions."
    ),
    "c_data_profile_differently_worded_interest": (
        "I am a BTech 3rd year student in Computer Science and Data Science. "
        "I know Python, SQL, Pandas, NumPy, and basic data analysis. "
        "I have no professional experience. I like working with data and dashboards. "
        "I can prepare for about 8 months and study around 20 hours per week. "
        "I am comfortable with office work and communication."
    ),
    "d_mechanical_to_data_engineering": (
        "I am a BTech Mechanical student in VII semester. I know AutoCAD, SolidWorks, "
        "and basic Python. I have no professional experience. I am interested in Data "
        "Engineering and want to become a Data Engineer. I can prepare for 8 months and "
        "study 20 hours per week. I am comfortable with office work and communication."
    ),
    "e_fresher_to_cloud_engineering": (
        "I am a BTech in Computer Science and Engineering, and a fresher with Java, SQL, and Docker. I have no "
        "professional experience. I want to become a Cloud Engineer in 8 months and can "
        "study 20 hours per week. I am comfortable with office work and communication."
    ),
    "f_cse_to_data_science": (
        "I am a BTech 3rd year CSE student with Python, Machine Learning, Pandas, NumPy, "
        "and SQL. I have no professional experience. I want to become a Data Scientist in "
        "12 months and can study 20 hours per week. I am comfortable with office work and "
        "communication."
    ),
}


def non_primary_reason(verdict) -> str:
    if verdict.hard_constraint_status == "excluded":
        return "hard constraint exclusion: " + "; ".join(verdict.exclusion_reasons)
    if verdict.is_recommended():
        return "PRIMARY: verdict is Recommended or Highly Recommended"
    if verdict.verdict == "High Risk":
        return f"timeline infeasible and timeline_match_score {verdict.timeline_match_score} < 50"
    if verdict.verdict == "Neutral":
        return (
            "fails Recommended predicates: "
            f"core_skill_match {verdict.core_skill_match} < 60 or interest {verdict.career_interest_match} < 80; "
            f"and skill_match {verdict.skill_match} < 60; Neutral because skill >= 40 or interest >= 50"
        )
    return (
        "fails every recommendation predicate: "
        f"skill_match {verdict.skill_match} < 40 and interest {verdict.career_interest_match} < 50 "
        "(or a preceding hard/timeline rule applied)"
    )


def print_profile(name: str, text: str) -> None:
    engine = ContextEngine()
    context = engine.understand(text)
    extracted = context.extracted_information
    print(f"\n{'=' * 100}\nPROFILE: {name}")
    print("extracted:", {
        key: extracted.get(key)
        for key in ("skills", "career_interests", "timeline_months", "timelines", "experience_years",
                    "positive_preferences", "negative_preferences", "education", "branch", "current_year")
    })
    print("clarification requested:", context.has_missing_constraints(), context.missing_required_constraints)
    if context.has_missing_constraints():
        return

    identity = engine.build_identity(context)
    service = RecommendationService()
    evaluations = service.recommend(identity)
    primary, _ = service.split_primary_and_exploration(evaluations)
    print("primary:", [(item.role_name, item.verdict, item.final_score) for item in primary])
    for verdict in evaluations[:5]:
        print({
            "role": verdict.role_name,
            "skill": verdict.skill_match,
            "core_skill": verdict.core_skill_match,
            "interest": verdict.career_interest_match,
            "demand": verdict.market_demand_score,
            "growth": verdict.growth_score,
            "timeline": verdict.timeline_match_score,
            "experience": 100.0 if verdict.experience_match else max(0.0, 100 - verdict.experience_gap_years * 25),
            "competition": verdict.competition_score,
            "automation": verdict.automation_risk_score,
            "final": verdict.final_score,
            "verdict": verdict.verdict,
            "not_primary_reason": non_primary_reason(verdict),
        })


if __name__ == "__main__":
    for profile_name, profile_text in PROFILES.items():
        print_profile(profile_name, profile_text)
