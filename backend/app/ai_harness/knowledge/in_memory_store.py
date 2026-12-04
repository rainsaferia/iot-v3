import math
import re
from collections import Counter
from uuid import UUID

from app.ai_harness.knowledge.retriever import (
    KnowledgeChunk,
    KnowledgeDocument,
    RetrievedSnippet,
    chunk_text,
)
from app.ai_harness.observability.redactor import redact_secrets

_TOKEN_RE = re.compile(r"[a-z0-9_]+")


def _tokenize(text: str) -> Counter[str]:
    return Counter(_TOKEN_RE.findall(text.lower()))


def _cosine_similarity(a: Counter[str], b: Counter[str]) -> float:
    if not a or not b:
        return 0.0
    common = set(a.keys()) & set(b.keys())
    if not common:
        return 0.0
    dot = sum(a[t] * b[t] for t in common)
    norm_a = math.sqrt(sum(v * v for v in a.values()))
    norm_b = math.sqrt(sum(v * v for v in b.values()))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


class InMemoryKnowledgeStore:
    """Workspace-isolated deterministic RAG store (offline-ready, swappable with pgvector)."""

    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 80) -> None:
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self._chunks: dict[UUID, list[tuple[KnowledgeChunk, Counter[str]]]] = {}

    async def ingest_document(self, doc: KnowledgeDocument) -> list[KnowledgeChunk]:
        sanitized_meta = redact_secrets(doc.metadata)
        sanitized_content = str(redact_secrets({"content": doc.content})["content"])
        pieces = chunk_text(
            sanitized_content,
            max_chars=self.chunk_size,
            overlap=self.chunk_overlap,
        )
        created: list[KnowledgeChunk] = []
        bucket = self._chunks.setdefault(doc.workspace_id, [])
        for idx, piece in enumerate(pieces):
            chunk = KnowledgeChunk(
                document_id=doc.document_id,
                workspace_id=doc.workspace_id,
                title=doc.title,
                source=doc.source,
                chunk_index=idx,
                text=piece,
                metadata=sanitized_meta,
            )
            bucket.append((chunk, _tokenize(f"{doc.title} {piece}")))
            created.append(chunk)
        return created

    async def retrieve(
        self,
        workspace_id: UUID,
        query: str,
        *,
        top_k: int = 5,
        min_score: float = 0.05,
    ) -> list[RetrievedSnippet]:
        q_vec = _tokenize(query)
        bucket = self._chunks.get(workspace_id, [])
        scored: list[RetrievedSnippet] = []
        for chunk, c_vec in bucket:
            score = _cosine_similarity(q_vec, c_vec)
            if score >= min_score:
                scored.append(
                    RetrievedSnippet(
                        document_id=chunk.document_id,
                        title=chunk.title,
                        source=chunk.source,
                        chunk_index=chunk.chunk_index,
                        text=chunk.text,
                        score=score,
                    )
                )
        scored.sort(key=lambda s: s.score, reverse=True)
        return scored[:top_k]
