"""Hybrid Knowledge Retriever for Pathfinder RAG.

Indexes verified role definitions, empirical labor market observations,
and curriculum blueprints into a local TF-IDF vector index for sub-5ms retrieval.
"""

from pathlib import Path
import sqlite3
from typing import List, Optional
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from config.logging_config import get_logger
from config.settings import DATABASE_PATH
from src.engines.blueprint.blueprint_engine import ROLE_PROJECT_BLUEPRINTS
from src.rag.models import KnowledgeChunk, RetrievedContext

logger = get_logger(__name__)


class MarketKnowledgeRetriever:
    """Local hybrid knowledge retriever for labor market and career intelligence."""

    def __init__(self, database_path: Path = DATABASE_PATH):
        self.database_path = Path(database_path)
        self.chunks: List[KnowledgeChunk] = []
        self.chunks_by_role: dict[str, List[KnowledgeChunk]] = {}
        self.vectorizer: Optional[TfidfVectorizer] = None
        self.tfidf_matrix = None
        self.is_indexed: bool = False
        self._initialize_knowledge_base()

    def _initialize_knowledge_base(self) -> None:
        """Load database records and build TF-IDF search index."""
        if not self.database_path.exists():
            logger.warning(f"Database not found at {self.database_path}. Knowledge base empty.")
            return

        try:
            with sqlite3.connect(self.database_path) as conn:
                self._load_role_chunks(conn)
                self._load_market_evidence_chunks(conn)
                self._load_blueprint_chunks()

            if self.chunks:
                texts = [f"{c.title} {c.role_name} {c.content}" for c in self.chunks]
                self.vectorizer = TfidfVectorizer(max_features=400, token_pattern=r"(?u)\b\w+\b")
                self.tfidf_matrix = self.vectorizer.fit_transform(texts)
                self.is_indexed = True
                logger.info(f"Indexed {len(self.chunks)} knowledge chunks in local RAG retriever.")
        except Exception as error:
            logger.error(f"Error initializing knowledge base: {error}")

    def _load_role_chunks(self, conn: sqlite3.Connection) -> None:
        cursor = conn.cursor()
        query = """
            SELECT role_name, industry, domain, role_description,
                   required_skills, preferred_skills, recommended_certifications,
                   average_salary_lpa, market_demand_score, competition_score,
                   growth_score, automation_risk_score, preparation_months,
                   coding_intensity, mathematics_intensity, portfolio_required
            FROM roles
        """
        rows = cursor.execute(query).fetchall()
        for row in rows:
            role_name = row[0]
            content = (
                f"Role: {role_name} ({row[1]} / {row[2]})\n"
                f"Overview: {row[3]}\n"
                f"Core Required Skills: {row[4]}\n"
                f"Preferred Skills: {row[5]}\n"
                f"Certifications: {row[6]}\n"
                f"Market Profile: Avg Salary {row[7]} LPA, Demand {row[8]}/100, Competition {row[9]}/100, Growth {row[10]}/100\n"
                f"Preparation: {row[12]} months typical, Coding intensity: {row[13]}/5, Math: {row[14]}/5, Portfolio required: {row[15]}"
            )
            chunk = KnowledgeChunk(
                chunk_id=f"role_{role_name.lower().replace(' ', '_')}",
                title=f"{role_name} Career Profile",
                content=content,
                source="Pathfinder Verified Role Taxonomy",
                role_name=role_name,
                category="role_profile",
                metadata={"salary_lpa": row[7], "demand": row[8], "domain": row[2]},
            )
            self.chunks.append(chunk)
            self.chunks_by_role.setdefault(role_name, []).append(chunk)

    def _load_market_evidence_chunks(self, conn: sqlite3.Connection) -> None:
        cursor = conn.cursor()
        # Check if market_observations table exists
        tables = [t[0] for t in cursor.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        if "market_observations" not in tables:
            return

        query = """
            SELECT role_name, source_id, metric, value, geography, collected_at
            FROM market_observations
        """
        rows = cursor.execute(query).fetchall()
        by_role: dict[str, dict] = {}
        for role_name, source_id, metric, val, geo, date in rows:
            by_role.setdefault(role_name, {"source": source_id, "geo": geo, "date": date, "metrics": {}})
            by_role[role_name]["metrics"][metric] = val

        for role_name, data in by_role.items():
            metrics = data["metrics"]
            metrics_summary = ", ".join(f"{k}: {v}" for k, v in list(metrics.items())[:6])
            content = (
                f"Empirical Indian Labor Market Evidence for {role_name}:\n"
                f"Observed metrics: {metrics_summary}.\n"
                f"Geography: {data['geo']}, Date collected: {data['date']}."
            )
            chunk = KnowledgeChunk(
                chunk_id=f"market_{role_name.lower().replace(' ', '_')}",
                title=f"{role_name} Empirical Market Evidence",
                content=content,
                source=f"Market Ingestion ({data['source']})",
                role_name=role_name,
                category="market_evidence",
                metadata=metrics,
            )
            self.chunks.append(chunk)
            self.chunks_by_role.setdefault(role_name, []).append(chunk)

    def _load_blueprint_chunks(self) -> None:
        for role_name, projects in ROLE_PROJECT_BLUEPRINTS.items():
            content = (
                f"Recommended Applied Projects & Portfolio Strategy for {role_name}:\n"
                + "\n".join(f"• {p}" for p in projects)
            )
            chunk = KnowledgeChunk(
                chunk_id=f"blueprint_{role_name.lower().replace(' ', '_')}",
                title=f"{role_name} Project Blueprint",
                content=content,
                source="Pathfinder Project Curriculum",
                role_name=role_name,
                category="blueprint",
            )
            self.chunks.append(chunk)
            self.chunks_by_role.setdefault(role_name, []).append(chunk)

    def retrieve(
        self,
        query: str,
        target_role: Optional[str] = None,
        top_k: int = 4,
    ) -> RetrievedContext:
        """Retrieve the most relevant knowledge chunks using hybrid matching."""
        selected_chunks: List[KnowledgeChunk] = []
        seen_ids: set[str] = set()

        # 1. Exact Role Matching (high precision)
        if target_role and target_role in self.chunks_by_role:
            for chunk in self.chunks_by_role[target_role]:
                if chunk.chunk_id not in seen_ids:
                    selected_chunks.append(chunk)
                    seen_ids.add(chunk.chunk_id)

        # 2. Semantic TF-IDF similarity search over all chunks
        if query and self.is_indexed and self.vectorizer is not None and self.tfidf_matrix is not None:
            try:
                query_vec = self.vectorizer.transform([query])
                sims = cosine_similarity(query_vec, self.tfidf_matrix).flatten()
                ranked_indices = np.argsort(sims)[::-1]

                for idx in ranked_indices:
                    if len(selected_chunks) >= top_k:
                        break
                    score = sims[idx]
                    if score < 0.05 and len(selected_chunks) >= 2:
                        break
                    candidate = self.chunks[idx]
                    if candidate.chunk_id not in seen_ids:
                        selected_chunks.append(candidate)
                        seen_ids.add(candidate.chunk_id)
            except Exception as error:
                logger.warning(f"Semantic search error: {error}")

        # Fallback if no chunks selected
        if not selected_chunks and self.chunks:
            selected_chunks = self.chunks[:min(top_k, len(self.chunks))]

        citations = list({chunk.source for chunk in selected_chunks})

        return RetrievedContext(
            query=query,
            target_role=target_role,
            chunks=selected_chunks[:top_k],
            citations=citations,
        )
