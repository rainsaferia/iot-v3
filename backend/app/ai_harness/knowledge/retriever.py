from typing import Any, Protocol
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from app.ai_harness.prompt_engine.prompt_assembler import wrap_untrusted_data


class KnowledgeDocument(BaseModel):
    document_id: UUID = Field(default_factory=uuid4)
    workspace_id: UUID
    title: str
    source: str
    content: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class KnowledgeChunk(BaseModel):
    chunk_id: UUID = Field(default_factory=uuid4)
    document_id: UUID
    workspace_id: UUID
    title: str
    source: str
    chunk_index: int
    text: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class RetrievedSnippet(BaseModel):
    document_id: UUID
    title: str
    source: str
    chunk_index: int
    text: str
    score: float


def chunk_text(text: str, max_chars: int = 500, overlap: int = 80) -> list[str]:
    """Deterministic sliding-window text chunker for SOPs and device manuals."""
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    if len(cleaned) <= max_chars:
        return [cleaned]

    step = max(1, max_chars - overlap)
    chunks: list[str] = []
    start = 0
    while start < len(cleaned):
        end = min(len(cleaned), start + max_chars)
        chunks.append(cleaned[start:end].strip())
        if end >= len(cleaned):
            break
        start += step
    return chunks


def format_as_untrusted_context(
    snippets: list[RetrievedSnippet],
    max_bytes: int = 20_000,
) -> tuple[str, bool]:
    """Wrap retrieved RAG snippets inside <UNTRUSTED_DATA> delimiters (MEM-009 §5)."""
    payload = [
        {
            "title": s.title,
            "source": s.source,
            "score": round(s.score, 4),
            "text": s.text,
        }
        for s in snippets
    ]
    return wrap_untrusted_data("knowledge_base", payload, max_bytes=max_bytes, max_records=20)


class KnowledgeRetriever(Protocol):
    async def ingest_document(self, doc: KnowledgeDocument) -> list[KnowledgeChunk]: ...

    async def retrieve(
        self,
        workspace_id: UUID,
        query: str,
        *,
        top_k: int = 5,
        min_score: float = 0.05,
    ) -> list[RetrievedSnippet]: ...
