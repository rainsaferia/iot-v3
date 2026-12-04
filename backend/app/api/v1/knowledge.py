from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, Query, Request, status
from pydantic import BaseModel, Field

from app.ai_harness.knowledge import InMemoryKnowledgeStore, KnowledgeDocument
from app.api.deps import AuthenticatedWorkspaceContext, require_permissions
from app.core.rbac import Permission

router = APIRouter(prefix="/ai/knowledge", tags=["ai-knowledge"])

knowledge_store = InMemoryKnowledgeStore()


class KnowledgeDocumentIngestRequest(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    source: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=50_000)
    metadata: dict[str, Any] = Field(default_factory=dict)


@router.post("/documents", status_code=status.HTTP_201_CREATED)
async def ingest_knowledge_document(
    payload: KnowledgeDocumentIngestRequest,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.DEVICE_WRITE)),
) -> dict:
    doc = KnowledgeDocument(
        workspace_id=ctx.workspace_id,
        title=payload.title,
        source=payload.source,
        content=payload.content,
        metadata=payload.metadata,
    )
    chunks = await knowledge_store.ingest_document(doc)
    return {
        "data": {
            "document_id": str(doc.document_id),
            "title": doc.title,
            "source": doc.source,
            "chunks_indexed": len(chunks),
        },
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    }


@router.get("/search")
async def search_knowledge(
    request: Request,
    q: str = Query(..., min_length=1, max_length=500),
    top_k: int = Query(default=5, ge=1, le=20),
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.AI_CHAT)),
) -> dict:
    snippets = await knowledge_store.retrieve(ctx.workspace_id, q, top_k=top_k)
    return {
        "data": [s.model_dump(mode="json") for s in snippets],
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    }
