from config.logging_config import get_logger
from config.constants import (DECISION_CONFIGURATIONS, EMPIRICAL_DEMAND_FLOOR,
                              EMPIRICAL_MARKET_SOURCE_ID, SCORING_WEIGHTS)
import math

from src.exceptions.recommendation_exceptions import (
    RecommendationError,
)
from src.engines.reality.reality_engine import RealityEngine
from src.engines.verdict.verdict_engine import VerdictEngine
from src.engines.constraint_filter import HardConstraintFilter

from src.models.career_identity import CareerIdentity
from src.models.career_role import CareerRole
from src.models.career_verdict import CareerVerdict

from src.database.models import get_all_roles, get_role_skill_stats
from src.database.models import get_empirical_market_demand, get_market_observations
from src.ml.salary_predictor import SalaryPredictor

logger = get_logger(__name__)

MAX_PRIMARY_RECOMMENDATIONS = 5

class RecommendationService:
    """
    Coordinates the Reality Engine and Verdict Engine
    to evaluate multiple careers and return ranked results.
    """
    def __init__(self, configuration: str = "full_pathfinder"):
        self.reality_engine = RealityEngine()
        self.verdict_engine = VerdictEngine()
        if configuration not in DECISION_CONFIGURATIONS:
            raise ValueError(f"Unknown decision configuration: {configuration}")
        self.configuration = DECISION_CONFIGURATIONS[configuration]
        self.constraint_filter = HardConstraintFilter()
        self.salary_predictor = None

    def evaluate_role(self, user: CareerIdentity, role: CareerRole):
        """Low-level diagnostic evaluation; callers needing constraints use recommend/evaluate_all_roles."""
        evidence = self.reality_engine.evaluate(user, role, self.configuration)
        verdict = self.verdict_engine.generate_verdict(
            role.role_name, evidence, user.user_type
        )

        return verdict
    
    def evaluate_all_roles(self,
    user: CareerIdentity,
    roles: list[CareerRole],
    include_ml_predictions: bool = True):
        results = []

        for role in roles:
            exclusions = self.constraint_filter.exclusions(user, role) if self.configuration["constraints"] else []
            verdict = self.evaluate_role(user, role)
            if exclusions:
                verdict.hard_constraint_status = "excluded"
                verdict.exclusion_reasons = [item.reason for item in exclusions]
                verdict.risks.extend(verdict.exclusion_reasons)
                verdict.verdict = "Not Recommended Currently"
                verdict.final_score = 0.0
            else:
                self._apply_empirical_market_evidence(verdict)
                verdict.final_score = self.calculate_final_score(verdict)
            if include_ml_predictions:
                self._apply_ml_predictions(verdict, user, role)
            self._attach_evidence_quality(verdict)
            results.append(verdict)

        results.sort(key=lambda verdict: verdict.final_score,reverse=True)
        
        return results

    def _get_salary_predictor(self) -> SalaryPredictor:
        if self.salary_predictor is None:
            try:
                self.salary_predictor = SalaryPredictor.load_or_train()
            except Exception as error:
                logger.warning(f"Could not load ML salary predictor: {error}")
                self.salary_predictor = SalaryPredictor()
        return self.salary_predictor

    def _apply_ml_predictions(self, verdict, user: CareerIdentity, role: CareerRole) -> None:
        """Enrich verdict with empirical ML predictions (salary estimate, confidence interval)."""
        try:
            predictor = self._get_salary_predictor()
            prediction = predictor.predict_profile(
                role_name=role.role_name,
                skills=user.skills,
                experience_years=user.experience_years,
            )
            verdict.predicted_salary_lpa = prediction.predicted_salary_lpa
            verdict.salary_range_lpa = (
                (prediction.salary_min_lpa, prediction.salary_max_lpa)
                if prediction.salary_min_lpa is not None and prediction.salary_max_lpa is not None
                else None
            )
            verdict.salary_model_confidence = prediction.confidence
            verdict.salary_model_name = prediction.model_name
            verdict.salary_model_mae_lpa = prediction.benchmark_mae_lpa
            if prediction.predicted_salary_lpa is None:
                verdict.uncertainty.append(
                    f"The salary model has no training evidence for {role.role_name}; the controlled entry-level reference remains available."
                )
        except Exception as error:
            logger.debug(f"ML salary prediction skipped for {role.role_name}: {error}")

    @staticmethod
    def _apply_empirical_market_evidence(verdict):
        """Use validated mapped Kaggle postings as the demand source when available."""
        try:
            observations = get_market_observations(verdict.role_name)
            verdict.market_evidence = [dict(row) for row in observations]
            signal = get_empirical_market_demand(
                verdict.role_name, EMPIRICAL_MARKET_SOURCE_ID
            )
            if signal:
                maximum = signal["maximum_posting_count"]
                count = signal["posting_count"]
                # Validated postings are ranked with log scaling, specified in
                # config rather than hidden as an arbitrary engine constant.
                verdict.market_demand_score = round(
                    EMPIRICAL_DEMAND_FLOOR
                    + (100.0 - EMPIRICAL_DEMAND_FLOOR)
                    * math.log1p(count) / math.log1p(maximum),
                    2,
                )
                verdict.uncertainty.append(
                    f"Market demand uses {signal['source_id']} posting evidence "
                    f"({count:g} mapped postings; collected {signal['collected_at']})."
                )
            elif observations:
                verdict.uncertainty.append(
                    "No reviewed mapping exists in the priority market source; controlled role metadata remains the fallback."
                )
        except Exception:
            verdict.uncertainty.append("Priority market evidence is unavailable; controlled role metadata remains the fallback.")

    @staticmethod
    def split_primary_and_exploration(recommendations):
        """Keep decision-system recommendations distinct from exploration."""
        eligible_primary = [
            verdict for verdict in recommendations
            if verdict.is_recommended()
        ]
        primary = sorted(
            eligible_primary,
            key=lambda verdict: verdict.final_score,
            reverse=True,
        )[:MAX_PRIMARY_RECOMMENDATIONS]
        exploration = [
            verdict for verdict in recommendations
            if (
                not verdict.is_recommended()
                and verdict.verdict != "Reachable With Preparation"
                and verdict.hard_constraint_status != "excluded"
            )
        ]
        return primary, exploration

    @staticmethod
    def reachable_with_preparation(recommendations):
        """Return viable non-primary paths separately from generic exploration."""
        return [
            verdict for verdict in recommendations
            if verdict.verdict == "Reachable With Preparation"
            and verdict.hard_constraint_status != "excluded"
        ]

    @staticmethod
    def excluded(recommendations):
        return [item for item in recommendations if item.hard_constraint_status == "excluded"]
    
    def calculate_final_score(self, verdict):
        components = {
            "skill": verdict.skill_match,
            "interest": verdict.career_interest_match,
            "market": (verdict.market_demand_score + verdict.growth_score + (100 - verdict.competition_score) + (100 - verdict.automation_risk_score)) / 4,
            "timeline": verdict.timeline_match_score,
            "experience": 100.0 if verdict.experience_match else max(0.0, 100 - verdict.experience_gap_years * 25),
        }
        enabled = {
            "skill": self.configuration.get("skill", True),
            "interest": self.configuration["interest"], "market": self.configuration["market"],
            "timeline": self.configuration["timeline"], "experience": self.configuration["experience"],
        }
        weights = {name: weight for name, weight in SCORING_WEIGHTS.items() if enabled[name]}
        verdict.component_scores = {name: round(components[name], 2) for name in weights}
        return round(sum(components[name] * weight for name, weight in weights.items()) / sum(weights.values()), 2)

    @staticmethod
    def _attach_evidence_quality(verdict):
        available = [verdict.skill_match >= 0, verdict.timeline_match_score >= 0,
                     bool(verdict.market_evidence), verdict.average_salary_lpa > 0,
                     verdict.experience_gap_years >= 0]
        verdict.evidence_completeness = round(sum(available) / len(available) * 100, 1)
        verdict.confidence = "High" if verdict.evidence_completeness >= 80 else "Medium" if verdict.evidence_completeness >= 60 else "Low"
        if not verdict.market_evidence:
            verdict.uncertainty.append("No empirical market observation is available for this role; controlled reference data is used.")

    @staticmethod
    def add_alternatives_and_counterfactuals(recommendations):
        eligible = [item for item in recommendations if item.hard_constraint_status != "excluded"]
        for verdict in eligible:
            alternatives = [item for item in eligible if item is not verdict and item.timeline_feasible]
            if alternatives:
                best = max(alternatives, key=lambda item: item.final_score)
                verdict.best_alternative = best.role_name
            if verdict.core_missing_skills:
                verdict.counterfactuals.append("Build core skills to at least Intermediate: " + ", ".join(verdict.core_missing_skills) + ".")
            if not verdict.timeline_feasible:
                needed = verdict.timeline_gap_months
                verdict.counterfactuals.append(f"Add at least {needed} month(s) of preparation time.")
            if not verdict.experience_match:
                verdict.counterfactuals.append(f"Gain {verdict.experience_gap_years:g} year(s) of relevant experience.")
        return recommendations

    def build_role(self, row):
        stats_by_skill = {}
        for stat in get_role_skill_stats(row["role_id"]):
            stats_by_skill.setdefault(stat["skill_name"].casefold(), dict(stat))
        return CareerRole(
            role_id=row["role_id"],
            role_name=row["role_name"],
            industry=row["industry"],
            domain=row["domain"],
            role_description=row["role_description"],
            entry_level=row["entry_level"],
            minimum_experience_years=row["minimum_experience_years"],
            average_salary_lpa=row["average_salary_lpa"],
            market_demand_score=row["market_demand_score"],
            competition_score=row["competition_score"],     
            growth_score=row["growth_score"],
            automation_risk_score=row["automation_risk_score"],
            preparation_months=row["preparation_months"],
            coding_intensity=row["coding_intensity"],
            mathematics_intensity=row["mathematics_intensity"],
            communication_intensity=row["communication_intensity"],
            work_life_balance=row["work_life_balance"],
            work_mode=row["work_mode"],
            travel_required=row["travel_required"],
            client_interaction=row["client_interaction"],
            leadership_required=row["leadership_required"],
            networking_required=row["networking_required"],
            shift_type=row["shift_type"],
            remote_opportunity=row["remote_opportunity"],
            required_skills=(row["required_skills"] or "").split("|"),
            preferred_skills=(row["preferred_skills"] or "").split("|"),
            recommended_certifications=(row["recommended_certifications"] or "").split("|"),
            portfolio_required=row["portfolio_required"],
            future_growth_roles=(row["future_growth_roles"] or "").split("|"),
            role_characteristics=self._parts(row["role_characteristics"]),
            skill_stats=list(stats_by_skill.values()),
        )

    @staticmethod
    def _parts(value):
        value = (value or "").strip()
        delimiter = "|" if "|" in value else ","
        value = value.strip("[]").replace("'", "").replace('"', "")
        return [item.strip() for item in value.split(delimiter) if item.strip()]
    
    def load_roles(self):
        rows = get_all_roles()
        roles = []

        for row in rows:
            roles.append(self.build_role(row))

        return roles
    
    def recommend(self, user: CareerIdentity):
        """
        Generates ranked career recommendations.
        """

        logger.info("Generating career recommendations...")

        try:
            roles = self.load_roles()
            recommendations = self.add_alternatives_and_counterfactuals(self.evaluate_all_roles(user, roles))

            logger.info(
                f"Generated {len(recommendations)} career recommendations."
            )

            return recommendations

        except Exception as e:
            logger.exception("Recommendation generation failed.")
            raise RecommendationError(str(e)) from e

    def generate_blueprint_for_verdict(self, user: CareerIdentity, verdict: CareerVerdict):
        """Generate a personalized learning blueprint for an evaluated career verdict."""
        from src.engines.blueprint.blueprint_engine import BlueprintEngine
        roles = self.load_roles()
        matched_role = next((r for r in roles if r.role_name == verdict.role_name), None)
        if matched_role is None:
            return None
        return BlueprintEngine().generate_blueprint(user, matched_role, verdict)

