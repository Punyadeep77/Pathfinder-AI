import re

from config.constants import CAREER_INTEREST_FAMILIES, PROFICIENCY_VALUES, ROLE_SKILL_WEIGHTS
from src.models.career_identity import CareerIdentity
from src.models.career_role import CareerRole
from src.engines.skill_normalization import SkillNormalizer

class RealityEngine:
    """
    Compares a CareerIdentity with a CareerRole and
    produces evidence-based readiness metrics.
    """

    def skill_evidence(self, user: CareerIdentity, role: CareerRole, *, normalization: bool = True,
                       proficiency: bool = True) -> dict:
        """Weighted compatibility: required skills are Core, preferred are Optional."""
        if role.skill_stats:
            requirements = [(stat["skill_name"], stat["importance"]) for stat in role.skill_stats]
            sources = {stat.get("source_id") for stat in role.skill_stats}
            evidence_source = (
                "seed_fallback" if sources == {"seed_role_catalog"}
                else "curated_role_skill_stats"
            )
        else:
            requirements = [(skill, "Core") for skill in role.required_skills] + [
                (skill, "Optional") for skill in role.preferred_skills
            ]
            evidence_source = "seed_fallback"
        total = sum(ROLE_SKILL_WEIGHTS[importance] for _, importance in requirements)
        matched, partial, missing, core_missing, optional_missing = [], [], [], [], []
        core_total = len(role.required_skills)
        core_covered = 0
        earned = 0.0
        normalizer = SkillNormalizer()
        skills = normalizer.merge_profile_skills(user.skills, enabled=normalization)
        for skill, importance in requirements:
            lookup = normalizer.normalize(skill).canonical_name if normalization else " ".join(skill.strip().casefold().split())
            level = skills.get(lookup)
            weight = ROLE_SKILL_WEIGHTS[importance]
            if level is None:
                missing.append(skill)
                (core_missing if importance == "Core" else optional_missing).append(skill)
                continue
            if importance == "Core":
                core_covered += 1
            value = PROFICIENCY_VALUES.get(level, PROFICIENCY_VALUES["Unknown"]) if proficiency else 1.0
            earned += weight * value
            (matched if value >= 0.75 else partial).append(skill)
        return {
            "skill_match": round(earned / total * 100, 2) if total else 0.0,
            "core_skill_match": round(core_covered / core_total * 100, 2) if core_total else 0.0,
            "matched_skills": matched, "partially_matched_skills": partial,
            "missing_skills": missing, "core_missing_skills": core_missing,
            "optional_missing_skills": optional_missing,
            "skill_evidence_source": evidence_source,
        }

    def calculate_skill_match(self,
    user: CareerIdentity,
    role: CareerRole) -> float:
        return self.skill_evidence(user, role)["skill_match"]
    

    def missing_skills(self,
    user: CareerIdentity,
    role: CareerRole)-> list[str]:
        return self.skill_evidence(user, role)["missing_skills"]

    def estimated_preparation_months(self, user: CareerIdentity, role: CareerRole, options: dict | None = None) -> int:
        """Adjust controlled baseline preparation time for real skill deficits and capacity."""
        options = options or {}
        evidence = self.skill_evidence(user, role, normalization=options.get("normalization", True), proficiency=options.get("proficiency", True))
        deficit = len(evidence["core_missing_skills"]) + 0.5 * len(evidence["partially_matched_skills"])
        capacity_factor = 1.25 if user.learning_hours_week < 8 else 0.85 if user.learning_hours_week >= 20 else 1.0
        experience_factor = 0.85 if user.experience_years >= 1 else 1.0
        return max(1, round((role.preparation_months + deficit) * capacity_factor * experience_factor))
    

    def available_timeline_months(self, user: CareerIdentity) -> int:
        """Return the shortest window when a caller needs one conservative aggregate."""
        windows = user.timelines or [{"minimum_months": user.timeline_months}]
        return min(int(window["minimum_months"]) for window in windows)

    def timeline_assessments(
        self,
        user: CareerIdentity,
        role: CareerRole, options: dict | None = None,
    ) -> list[dict]:
        """Evaluate every stated timeline without collapsing contextual ones."""
        windows = user.timelines or [
            {
                "context": "general",
                "minimum_months": user.timeline_months,
                "maximum_months": user.timeline_months,
            }
        ]
        assessments = []

        for window in windows:
            minimum = int(window["minimum_months"])
            maximum = int(window["maximum_months"])
            available = minimum
            required_months = self.estimated_preparation_months(user, role, options)
            assessments.append(
                {
                    "context": window["context"],
                    "minimum_months": minimum,
                    "maximum_months": maximum,
                    "timeline_feasible": available >= required_months,
                    "timeline_gap_months": max(
                        0, required_months - available
                    ),
                    "timeline_match_score": self._timeline_match_score(
                        available, required_months
                    ),
                }
            )

        return assessments

    @staticmethod
    def _timeline_match_score(available: int, required: int) -> float:
        if required <= 0 or available >= required:
            return 100.0
        return round((available / required) * 100, 2)

    def timeline_gap_months(
    self,
    user: CareerIdentity,
        role: CareerRole, options: dict | None = None) -> int:
        """
        Returns the number of additional months required
        beyond the user's available preparation timeline.
        """

        return min(
            assessment["timeline_gap_months"]
            for assessment in self.timeline_assessments(user, role, options)
        )


    def timeline_match_score(
        self,
        user: CareerIdentity,
        role: CareerRole, options: dict | None = None) -> float:
        """
        Calculates how well the user's available timeline
        matches the role's preparation requirement.

        100 = fully feasible
        Lower values = increasing timeline gap
        """

        return max(
            assessment["timeline_match_score"]
            for assessment in self.timeline_assessments(user, role, options)
        )


    def timeline_feasible(
        self,
        user: CareerIdentity,
        role: CareerRole, options: dict | None = None) -> bool:

        return any(
            assessment["timeline_feasible"]
            for assessment in self.timeline_assessments(user, role, options)
        )


    def experience_gap_years(self, user: CareerIdentity, role: CareerRole) -> float:
        return round(
            max(0.0, role.minimum_experience_years - user.experience_years),
            1
        )


    def experience_match(self, user: CareerIdentity, role: CareerRole) -> bool:
        return self.experience_gap_years(user, role) == 0.0
    

    def market_demand(self, role: CareerRole) -> int:
        return role.market_demand_score
    

    def competition_level(self, role: CareerRole) -> int:
        return role.competition_score
    

    def growth_potential(self, role: CareerRole) -> int:
        return role.growth_score
    

    def automation_risk(self, role: CareerRole) -> int:
        return role.automation_risk_score


    def salary_range(self, role: CareerRole) -> float:
        return role.average_salary_lpa


    def portfolio_required(self, role: CareerRole) -> str:
        return role.portfolio_required

    def career_interest_match(self, user: CareerIdentity, role: CareerRole) -> float:
        """
        Measures how strongly the user's stated career
        interests align with the role.

        Returns:
            100.0 = direct role/domain match
            50.0  = related domain match
            0.0   = no detected interest match
        """

        if not user.career_interests:
            return 0.0

        interests = [
            str(interest).strip().lower()
            for interest in user.career_interests
            if interest
        ]

        role_name = role.role_name.lower()
        domain = role.domain.lower()

        # Direct role match
        for interest in interests:
            if interest == role_name:
                return 100.0

        # Domain match
        for interest in interests:
            if interest == domain:
                return 100.0

        # Controlled related-role relationship.
        for family in CAREER_INTEREST_FAMILIES.values():
            normalized_family = {value.casefold() for value in family}
            if role_name in normalized_family or domain in normalized_family:
                if any(interest in normalized_family for interest in interests):
                    return 50.0

        # Partial relationship, limited to whole words to avoid "ai" in
        # unrelated role names such as "Maintenance Engineer".
        for interest in interests:
            pattern = rf"\b{re.escape(interest)}\b"
            if re.search(pattern, role_name) or re.search(pattern, domain):
                return 50.0

        return 0.0

    def evaluate(self,
    user: CareerIdentity,
    role: CareerRole, options: dict | None = None) -> dict:
        options = options or {}
       
        skill_evidence = self.skill_evidence(user, role, normalization=options.get("normalization", True), proficiency=options.get("proficiency", True))
        skill_match = skill_evidence["skill_match"]
        missing = skill_evidence["missing_skills"]
        timeline = self.timeline_feasible(user,role, options)
        timeline_gap = self.timeline_gap_months(user, role, options)
        timeline_score = self.timeline_match_score(user, role, options)
        timeline_assessments = self.timeline_assessments(user, role, options)
        experience = self.experience_match(user,role)
        experience_gap = self.experience_gap_years(user, role)
        market_demand = self.market_demand(role)
        competition = self.competition_level(role)
        growth = self.growth_potential(role)
        automation = self.automation_risk(role)
        salary = self.salary_range(role)
        portfolio = self.portfolio_required(role)
        interest_match = self.career_interest_match(user,role)

        return {
            "skill_match": skill_match,
            "missing_skills": missing,
            "timeline_feasible": timeline,
            "timeline_gap_months": timeline_gap,
            "timeline_match_score": timeline_score,
            "timeline_assessments": timeline_assessments,
            "experience_match": experience,
            "experience_gap_years": experience_gap,
            "market_demand_score": market_demand,
            "competition_score": competition,
            "growth_score": growth,
            "automation_risk_score": automation,
            "average_salary_lpa": salary,
            "portfolio_required": portfolio,
            "career_interest_match": interest_match,
            "negative_preference_conflict": False,
            "negative_preference_conflicts": [],
            **skill_evidence,
            "estimated_preparation_months": self.estimated_preparation_months(user, role, options),
        }
            
