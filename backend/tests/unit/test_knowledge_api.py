from uuid import uuid4

import pytest

from app.ai_harness.knowledge import KnowledgeDocument
from app.api.v1.knowledge import knowledge_store
from app.main import app


def test_knowledge_api_routes_registered() -> None:
    paths = set(app.openapi()["paths"].keys())
    assert "/api/v1/ai/knowledge/documents" in paths
    assert "/api/v1/ai/knowledge/search" in paths


@pytest.mark.asyncio
async def test_shared_knowledge_store_workspace_isolation() -> None:
    ws_1 = uuid4()
    ws_2 = uuid4()

    chunks = await knowledge_store.ingest_document(
        KnowledgeDocument(
            workspace_id=ws_1,
            title="Compressor Maintenance SOP",
            source="manuals/compressor-v1.md",
            content="Check oil pressure every 24 hours on compressor CMP-04.",
        )
    )
    assert len(chunks) == 1

    hits_1 = await knowledge_store.retrieve(ws_1, "compressor oil pressure CMP-04")
    assert len(hits_1) == 1
    assert hits_1[0].title == "Compressor Maintenance SOP"

    hits_2 = await knowledge_store.retrieve(ws_2, "compressor oil pressure CMP-04")
    assert hits_2 == []
