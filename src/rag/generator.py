"""Grounded RAG Generation Engine with Local-First Fallback.

Supports local LLMs (via Ollama) with seamless fallback to deterministic,
evidence-grounded generation when offline.
"""

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import List, Optional
import urllib.error
import urllib.request

from config.logging_config import get_logger
from src.models.career_blueprint import CareerBlueprint
from src.models.career_identity import CareerIdentity
from src.models.career_verdict import CareerVerdict
from src.rag.models import KnowledgeChunk, RetrievedContext
from src.rag.prompt_builder import SYSTEM_INSTRUCTION, build_rag_prompt
from src.rag.retriever import MarketKnowledgeRetriever

logger = get_logger(__name__)


@dataclass(frozen=True)
class GroundedAnswer:
    """An evidence-backed answer to a user's career follow-up question."""
    answer_text: str
    citations: List[str]
    generator_mode: str
    retrieved_chunks: List[KnowledgeChunk]


class DeterministicFallbackGenerator:
    """Deterministic, grounded template generator when no LLM is running."""

    @staticmethod
    def generate(
        question: str,
        user: CareerIdentity,
        verdict: CareerVerdict,
        retrieved: RetrievedContext,
        blueprint: Optional[CareerBlueprint] = None,
    ) -> str:
        q = question.lower()
        citations_str = f" [Sources: {', '.join(retrieved.citations)}]" if retrieved.citations else ""

        # 1. Why / Reasons / Verdict
        if any(w in q for w in ("why", "reason", "verdict", "recommend", "fit", "status")):
            parts = [f"**Verdict for {verdict.role_name}**: {verdict.verdict} (Score: {verdict.final_score}/100)."]
            if verdict.verdict == "Reachable With Preparation":
                parts.append(
                    f"This path is feasible with focused preparation over approximately {verdict.estimated_preparation_months} month(s)."
                )
            if verdict.reasons:
                parts.append("Key reasons: " + "; ".join(verdict.reasons) + ".")
            if verdict.strengths:
                parts.append("Profile strengths: " + "; ".join(verdict.strengths) + ".")
            if verdict.limitations or verdict.risks:
                parts.append("Identified trade-offs & risks: " + "; ".join((*verdict.limitations, *verdict.risks)) + ".")
            return " ".join(parts) + citations_str

        # 2. Skills / Gaps / What to learn
        if any(w in q for w in ("skill", "learn", "gap", "missing", "curriculum", "study")):
            parts = [f"**Skill Gap Analysis for {verdict.role_name}**:"]
            parts.append(f"Technical match: {verdict.skill_match}%.")
            if verdict.core_missing_skills:
                parts.append(f"Core missing skills to prioritize: {', '.join(verdict.core_missing_skills)}.")
            elif verdict.missing_skills:
                parts.append(f"Missing skills: {', '.join(verdict.missing_skills)}.")
            else:
                parts.append("All primary required skills are matched.")

            if verdict.optional_missing_skills:
                parts.append(f"Secondary skills for competitive advantage: {', '.join(verdict.optional_missing_skills)}.")
            return " ".join(parts) + citations_str

        # 3. Salary / Compensation / Pay
        if any(w in q for w in ("salary", "pay", "compensation", "lpa", "money", "package", "earn")):
            parts = [f"**Compensation Intelligence for {verdict.role_name}**:"]
            if verdict.predicted_salary_lpa is not None and verdict.salary_range_lpa is not None:
                parts.append(
                    f"Personalized ML Range: **₹{verdict.salary_range_lpa[0]:.1f} – ₹{verdict.salary_range_lpa[1]:.1f} LPA** "
                    f"(Model Confidence: {verdict.salary_model_confidence or 'Medium'})."
                )
            elif verdict.salary_model_confidence == "Insufficient data":
                parts.append("No role-specific salary-model evidence is available for this role.")
            parts.append(f"General Market Reference: ₹{verdict.average_salary_lpa:.1f} LPA.")
            return " ".join(parts) + citations_str

        # 4. Timeline / Time / Feasibility
        if any(w in q for w in ("time", "timeline", "month", "feasible", "hour", "schedule", "pace")):
            parts = [f"**Timeline Feasibility for {verdict.role_name}**:"]
            parts.append(f"Timeline Match: {verdict.timeline_match_score}%.")
            if verdict.timeline_feasible:
                parts.append(f"Your stated {user.timeline_months}-month preparation window is feasible for this role.")
            else:
                parts.append(f"There is a timeline gap of {verdict.timeline_gap_months} month(s) between your deadline and typical readiness.")

            if blueprint:
                parts.append(f"Study Pace: {blueprint.feasibility_status} ({blueprint.weekly_hours_available} hrs/week).")
            return " ".join(parts) + citations_str

        # 5. Blueprint / Projects / Roadmap
        if any(w in q for w in ("project", "blueprint", "roadmap", "portfolio", "milestone", "plan")):
            if blueprint and blueprint.milestones:
                parts = [f"**Personalized Preparation Roadmap for {verdict.role_name}**:"]
                for m in blueprint.milestones:
                    parts.append(f"\n• **{m.phase_name}** ({m.duration_weeks} wks): {m.milestone_deliverable}")
                if blueprint.portfolio_strategy:
                    parts.append(f"\nPortfolio Recommendation: {blueprint.portfolio_strategy[0]}")
                return "\n".join(parts) + citations_str

        # 6. Market Demand / Competition
        if any(w in q for w in ("demand", "market", "competition", "future", "growth", "automation")):
            parts = [
                f"**Market Dynamics for {verdict.role_name}**:",
                f"Demand score: {verdict.market_demand_score}/100 | Growth: {verdict.growth_score}/100 | Competition: {verdict.competition_score}/100 | Automation risk: {verdict.automation_risk_score}/100.",
            ]
            if verdict.market_evidence:
                parts.append(f"Empirical observations available from {len(verdict.market_evidence)} labor market metrics.")
            return " ".join(parts) + citations_str

        # Default overview
        overview = f"**{verdict.role_name} Overview**: Verdict is {verdict.verdict} with a score of {verdict.final_score}/100. "
        if verdict.reasons:
            overview += " ".join(verdict.reasons) + " "
        return overview.strip() + citations_str


class GroundedCareerGenerator:
    """End-to-end RAG service connecting knowledge retrieval with grounded generation."""

    def __init__(
        self,
        retriever: Optional[MarketKnowledgeRetriever] = None,
        ollama_url: str = "http://localhost:11434/api/generate",
        model_name: str = "llama3.2",
        timeout_seconds: float = 30.0,
    ):
        self.retriever = retriever or MarketKnowledgeRetriever()
        self.ollama_url = ollama_url
        self.model_name = model_name
        self.timeout_seconds = timeout_seconds

    def _call_ollama(self, prompt: str) -> Optional[str]:
        """Attempt to call local Ollama endpoint with strict timeout."""
        payload = {
            "model": self.model_name,
            "prompt": prompt,
            "system": SYSTEM_INSTRUCTION,
            "stream": False,
            "options": {"temperature": 0.2, "top_p": 0.9},
        }
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            self.ollama_url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=self.timeout_seconds) as response:
                if response.status == 200:
                    result = json.loads(response.read().decode("utf-8"))
                    return result.get("response", "").strip()
        except Exception:
            # Fall back silently to deterministic generator
            return None

        return None

    def generate_answer(
        self,
        question: str,
        user: CareerIdentity,
        verdict: CareerVerdict,
        blueprint: Optional[CareerBlueprint] = None,
    ) -> GroundedAnswer:
        """Retrieve verified evidence and generate grounded explanation."""
        # 1. Retrieve relevant knowledge chunks
        retrieved = self.retriever.retrieve(
            query=question,
            target_role=verdict.role_name,
            top_k=4,
        )

        # 2. Build hallucination-guarded prompt
        prompt = build_rag_prompt(
            question=question,
            user=user,
            verdict=verdict,
            retrieved=retrieved,
            blueprint=blueprint,
        )

        # 3. Attempt local LLM execution
        llm_response = self._call_ollama(prompt)
        if llm_response:
            return GroundedAnswer(
                answer_text=llm_response,
                citations=retrieved.citations,
                generator_mode="ollama_local",
                retrieved_chunks=retrieved.chunks,
            )

        # 4. Fallback to deterministic grounded template
        fallback_text = DeterministicFallbackGenerator.generate(
            question=question,
            user=user,
            verdict=verdict,
            retrieved=retrieved,
            blueprint=blueprint,
        )

        return GroundedAnswer(
            answer_text=fallback_text,
            citations=retrieved.citations,
            generator_mode="deterministic_fallback",
            retrieved_chunks=retrieved.chunks,
        )
