"""Data models for RAG retrieval and generation."""

from dataclasses import dataclass, field
from typing import Any, List, Optional


@dataclass(frozen=True)
class KnowledgeChunk:
    """An atomic verified evidence chunk from the market database or taxonomy."""
    chunk_id: str
    title: str
    content: str
    source: str
    role_name: str
    category: str  # "role_profile", "market_evidence", "blueprint"
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class RetrievedContext:
    """Retrieved evidence context assembled for grounding answers."""
    query: str
    target_role: Optional[str]
    chunks: List[KnowledgeChunk]
    citations: List[str]

    def formatted_evidence(self) -> str:
        """Format retrieved chunks with explicit citation tags."""
        blocks = []
        for index, chunk in enumerate(self.chunks, start=1):
            blocks.append(
                f"[Chunk {index}] Source: {chunk.source} | Role: {chunk.role_name}\n"
                f"{chunk.content}"
            )
        return "\n\n".join(blocks)
