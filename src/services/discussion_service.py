"""Evidence Discussion Service powered by Grounded RAG.

Answers follow-up questions using verified verdict evidence, empirical labor
market observations, and personalized preparation blueprints.
Never creates or overrides career verdicts.
"""

from typing import Optional
from src.models.career_blueprint import CareerBlueprint
from src.models.career_identity import CareerIdentity
from src.models.career_verdict import CareerVerdict
from src.rag.generator import GroundedAnswer, GroundedCareerGenerator


class EvidenceDiscussionService:
    """Answers follow-up questions using verified verdict evidence and market data."""

    def __init__(self, generator: Optional[GroundedCareerGenerator] = None):
        self.generator = generator or GroundedCareerGenerator()

    def _default_identity(self) -> CareerIdentity:
        return CareerIdentity(
            name="Candidate",
            education="Not Specified",
            branch="Not Specified",
            current_year="Not Specified",
            cgpa=0.0,
            experience_years=0.0,
            timeline_months=6,
            learning_hours_week=15,
            skills={},
            positive_preferences=[],
            negative_preferences=[],
            career_interests=[],
        )

    def discuss(
        self,
        question: str,
        verdict: CareerVerdict,
        user: Optional[CareerIdentity] = None,
        blueprint: Optional[CareerBlueprint] = None,
    ) -> GroundedAnswer:
        """Return full grounded answer with citations and retrieved chunks."""
        effective_user = user or self._default_identity()
        return self.generator.generate_answer(
            question=question,
            user=effective_user,
            verdict=verdict,
            blueprint=blueprint,
        )

    def answer(
        self,
        question: str,
        verdict: CareerVerdict,
        user: Optional[CareerIdentity] = None,
        blueprint: Optional[CareerBlueprint] = None,
    ) -> str:
        """Return the grounded answer text directly."""
        grounded = self.discuss(question, verdict, user, blueprint)
        return grounded.answer_text

