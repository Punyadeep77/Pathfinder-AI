from src.models.career_verdict import CareerVerdict
from config.constants import (
    HIGHLY_RECOMMENDED_SKILL_MATCH_MINIMUM,
    INTERNSHIP_LEVEL_EXPERIENCE_GAP_MAXIMUM_YEARS,
    INTERNSHIP_LEVEL_USER_TYPES,
    RECOMMENDED_CORE_SKILL_MATCH_MINIMUM,
)


class VerdictEngine:
    """
    Converts evidence from the Reality Engine
    into an explainable career verdict.
    """

    def generate_verdict(
        self, role_name: str, evidence: dict, user_type: str = "unknown"
    ) -> CareerVerdict:

        skill_match = evidence["skill_match"]
        core_skill_match = evidence.get("core_skill_match", skill_match)
        missing_skills = evidence["missing_skills"]
        timeline_feasible = evidence["timeline_feasible"]
        timeline_gap_months = evidence["timeline_gap_months"]
        timeline_match_score = evidence["timeline_match_score"]
        estimated_preparation_months = evidence.get("estimated_preparation_months", 0)
        timeline_assessments = evidence.get("timeline_assessments", [])
        experience_match = evidence["experience_match"]
        experience_gap_years = evidence["experience_gap_years"]
        market_demand_score = evidence["market_demand_score"]
        competition_score = evidence["competition_score"]
        growth_score = evidence["growth_score"]
        automation_risk_score = evidence["automation_risk_score"]
        average_salary_lpa = evidence["average_salary_lpa"]
        portfolio_required = evidence["portfolio_required"]
        career_interest_match = evidence["career_interest_match"]
        negative_preference_conflict = evidence[
            "negative_preference_conflict"
        ]
        negative_preference_conflicts = evidence.get(
            "negative_preference_conflicts", []
        )
        matched_skills = evidence.get("matched_skills", [])
        partially_matched_skills = evidence.get("partially_matched_skills", [])
        core_missing_skills = evidence.get("core_missing_skills", [])
        optional_missing_skills = evidence.get("optional_missing_skills", [])
        internship_level_experience_gap = (
            not experience_match
            and user_type in INTERNSHIP_LEVEL_USER_TYPES
            and experience_gap_years <= INTERNSHIP_LEVEL_EXPERIENCE_GAP_MAXIMUM_YEARS
        )

        strengths = []
        limitations = []
        reasons = []
        risks = []

        # -------------------------
        # STRENGTHS
        # -------------------------

        if skill_match >= HIGHLY_RECOMMENDED_SKILL_MATCH_MINIMUM:
            strengths.append(
                "Strong technical skill match."
            )
        if portfolio_required == "Yes":
            limitations.append(
                "Portfolio required for this career."
            )

        if career_interest_match >= 80:
            strengths.append(
                "Strong alignment with your career interests."
            )

        elif career_interest_match >= 50:
            strengths.append(
                "Related to your career interests."
            )

        if timeline_feasible:
            strengths.append(
                "Preparation timeline is realistic."
            )
        elif timeline_match_score >= 75:
            limitations.append(
                f"Timeline is slightly short by {timeline_gap_months} month(s)."
            )
        elif timeline_match_score >= 50:
            limitations.append(
                f"Timeline is short by {timeline_gap_months} month(s)."
            )
        else:
            risks.append(
                f"Timeline is significantly short by {timeline_gap_months} month(s)."
            )

        if experience_match:
            strengths.append(
                "Experience requirement satisfied."
            )

        if market_demand_score >= 70:
            strengths.append(
                "High market demand."
            )

        if growth_score >= 70:
            strengths.append(
                "Strong future growth potential."
            )

        # -------------------------
        # LIMITATIONS
        # -------------------------

        if missing_skills:
            limitations.append(
                f"Missing Skills: {', '.join(missing_skills)}"
            )

        if internship_level_experience_gap:
            limitations.append(
                "Internship-level experience is expected for this career."
            )
        elif not experience_match:
            limitations.append(
                f"Experience gap: {experience_gap_years} year(s)."
            )

        # -------------------------
        # RISKS
        # -------------------------

        if automation_risk_score >= 70:
            risks.append(
                "High automation risk."
            )

        if competition_score >= 80:
            risks.append(
                "Very high competition."
            )

        if negative_preference_conflict:
            risks.extend(negative_preference_conflicts)

        # -------------------------
        # REASONS
        # -------------------------

        reasons.append(
            f"Technical skill match is {skill_match}%."
        )

        reasons.append(
            f"Explicit core-skill coverage is {core_skill_match}%."
        )

        reasons.append(
            f"Career interest alignment is "
            f"{career_interest_match}%."
        )

        reasons.append(
            f"Market demand is {market_demand_score}/100."
        )

        reasons.append(
            f"Growth potential is {growth_score}/100."
        )
        reasons.append(
            f"Timeline match is {timeline_match_score}%."
        )
        for assessment in timeline_assessments:
            context = assessment["context"].replace("_", " ")
            maximum = assessment["maximum_months"]
            reasons.append(
                f"{context.capitalize()} timeline provides up to {maximum} month(s)."
            )

        # -------------------------
        # VERDICT
        # -------------------------

        if negative_preference_conflict:
            verdict = "Not Recommended Currently"

        elif not timeline_feasible and timeline_match_score < 50:
            verdict = "High Risk"

        elif (
            skill_match >= HIGHLY_RECOMMENDED_SKILL_MATCH_MINIMUM
            and experience_match
            and timeline_feasible
        ):
            verdict = "Highly Recommended"

        elif (
            core_skill_match >= RECOMMENDED_CORE_SKILL_MATCH_MINIMUM
            and timeline_feasible
            and (experience_match or internship_level_experience_gap)
        ):
            verdict = "Recommended"

        elif (
            timeline_feasible
            and experience_match
            and (core_skill_match >= 25 or career_interest_match >= 50)
        ):
            verdict = "Reachable With Preparation"

        elif skill_match >= 40 or career_interest_match >= 50:
            verdict = "Neutral"

        else:
            verdict = "Not Recommended Currently"

        return CareerVerdict(
            role_name=role_name,
            skill_match=skill_match,
            core_skill_match=core_skill_match,
            missing_skills=missing_skills,
            timeline_feasible=timeline_feasible,
            timeline_gap_months=timeline_gap_months,
            timeline_match_score=timeline_match_score,
            estimated_preparation_months=estimated_preparation_months,
            timeline_assessments=timeline_assessments,
            experience_match=experience_match,
            experience_gap_years=experience_gap_years,
            market_demand_score=market_demand_score,
            competition_score=competition_score,
            growth_score=growth_score,
            automation_risk_score=automation_risk_score,
            career_interest_match=career_interest_match,
            average_salary_lpa=average_salary_lpa,
            portfolio_required=portfolio_required,
            verdict=verdict,
            strengths=strengths,
            limitations=limitations,
            reasons=reasons,
            risks=risks
            ,matched_skills=matched_skills, partially_matched_skills=partially_matched_skills,
            core_missing_skills=core_missing_skills, optional_missing_skills=optional_missing_skills,
        )
