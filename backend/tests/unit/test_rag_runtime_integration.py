from uuid import uuid4

import pytest

from app.ai_harness.knowledge import InMemoryKnowledgeStore, KnowledgeDocument
from app.ai_harness.providers.gateway import ModelGateway
from app.ai_harness.providers.mock_provider import MockLLMProvider
from app.ai_harness.registry.agent_registry import AgentRegistry
from app.ai_harness.registry.tool_registry import ToolRegistry
from app.ai_harness.runtime.executor import AgentRuntime
from app.ai_harness.tools.tool_executor import ToolExecutor
from app.core.rbac import WorkspaceRole, get_effective_permissions


@pytest.mark.asyncio
async def test_agent_runtime_injects_workspace_rag_snippets_as_untrusted_data() -> None:
    store = InMemoryKnowledgeStore()
    ws_a = uuid4()
    ws_b = uuid4()

    await store.ingest_document(
        KnowledgeDocument(
            workspace_id=ws_a,
            title="Boiler DEV-01 Cooling SOP",
            source="sop/boiler.md",
            content="When DEV-01 temperature exceeds 85C, open bypass valve CV-02.",
        )
    )
    await store.ingest_document(
        KnowledgeDocument(
            workspace_id=ws_b,
            title="Plant B Secret SOP",
            source="sop/plant-b.md",
            content="Plant B secret chiller threshold is 4C.",
        )
    )

    provider = MockLLMProvider()
    runtime = AgentRuntime(
        model_gateway=ModelGateway(provider),
        agent_registry=AgentRegistry(preload_canonical=True),
        tool_registry=ToolRegistry(),
        tool_executor=ToolExecutor(ToolRegistry()),
        knowledge_retriever=store,
    )

    record = await runtime.execute(
        workspace_id=ws_a,
        user_id=uuid4(),
        user_permissions=get_effective_permissions(WorkspaceRole.VIEWER),
        message="What should I do when DEV-01 temperature exceeds 85C?",
        explicit_agent_id="AGT-002",
    )
    assert record.status == "COMPLETED"
    assert len(provider.recorded_calls) == 1
    system_prompt = provider.recorded_calls[0]["messages"][0]["content"]
    assert "Boiler DEV-01 Cooling SOP" in system_prompt
    assert "<UNTRUSTED_DATA>" in system_prompt
    assert "Plant B Secret SOP" not in system_prompt
