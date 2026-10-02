from src.models.career_identity import CareerIdentity
from src.models.career_role import CareerRole

class RealityEngine:
    """
    Compares a CareerIdentity with a CareerRole and
    produces evidence-based readiness metrics.
    """

    def calculate_skill_match(self,
    user: CareerIdentity,
    role: CareerRole) -> float:
        required = role.required_skills
        matched = 0
        for skill in required:
            if user.has_skill(skill):
                matched += 1
        if not required:
            return 0.0
        return round(
            (matched / len(required)) * 100,2)
    

    def missing_skills(self,
    user: CareerIdentity,
    role: CareerRole)-> list[str]:
        missing = []
        for skill in role.required_skills:
            if not user.has_skill(skill):
                missing.append(skill)
        return missing
    

    def timeline_assessments(
        self,
        user: CareerIdentity,
        role: CareerRole,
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
            assessments.append(
                {
                    "context": window["context"],
                    "minimum_months": minimum,
                    "maximum_months": maximum,
                    "timeline_feasible": minimum >= role.preparation_months,
                    "timeline_gap_months": max(
                        0, role.preparation_months - maximum
                    ),
                    "timeline_match_score": self._timeline_match_score(
                        maximum, role.preparation_months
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
    role: CareerRole) -> int:
        """
        Returns the number of additional months required
        beyond the user's available preparation timeline.
        """

        return min(
            assessment["timeline_gap_months"]
            for assessment in self.timeline_assessments(user, role)
        )


    def timeline_match_score(
        self,
        user: CareerIdentity,
        role: CareerRole) -> float:
        """
        Calculates how well the user's available timeline
        matches the role's preparation requirement.

        100 = fully feasible
        Lower values = increasing timeline gap
        """

        return max(
            assessment["timeline_match_score"]
            for assessment in self.timeline_assessments(user, role)
        )


    def timeline_feasible(
        self,
        user: CareerIdentity,
        role: CareerRole) -> bool:

        return any(
            assessment["timeline_feasible"]
            for assessment in self.timeline_assessments(user, role)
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

        # Partial relationship
        for interest in interests:
            if interest in role_name or interest in domain:
                return 50.0

        return 0.0

    def negative_preference_conflicts(self, user: CareerIdentity, role: CareerRole) -> list[str]:
        """Return fundamental user/role conflicts, not small score penalties."""
        conflicts = []
        high_or_medium = {"medium", "high", "yes"}

        for preference in user.negative_preferences:
            if preference == "no_networking" and role.networking_required.lower() in high_or_medium:
                conflicts.append("Requires meaningful networking")
            elif preference == "no_client_facing" and role.client_interaction.lower() in high_or_medium:
                conflicts.append("Requires client-facing work")
            elif preference == "no_travel" and role.travel_required.lower() in high_or_medium:
                conflicts.append("Requires travel")
            elif preference == "no_night_shifts" and role.shift_type.lower() != "day":
                conflicts.append("May require non-day shifts")
            elif preference == "no_heavy_coding" and role.coding_intensity >= 4:
                conflicts.append("Requires heavy coding")
            elif role.has_characteristic(preference):
                conflicts.append(f"Conflicts with preference: {preference}")

        return conflicts


    def evaluate(self,
    user: CareerIdentity,
    role: CareerRole) -> dict:        
       
        skill_match = self.calculate_skill_match(user,role)
        missing = self.missing_skills(user,role)
        timeline = self.timeline_feasible(user,role)
        timeline_gap = self.timeline_gap_months(user, role)
        timeline_score = self.timeline_match_score(user, role)
        timeline_assessments = self.timeline_assessments(user, role)
        experience = self.experience_match(user,role)
        experience_gap = self.experience_gap_years(user, role)
        market_demand = self.market_demand(role)
        competition = self.competition_level(role)
        growth = self.growth_potential(role)
        automation = self.automation_risk(role)
        salary = self.salary_range(role)
        portfolio = self.portfolio_required(role)
        interest_match = self.career_interest_match(user,role)
        negative_conflicts = self.negative_preference_conflicts(user, role)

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
            "negative_preference_conflict": bool(negative_conflicts),
            "negative_preference_conflicts": negative_conflicts,
        }
            
