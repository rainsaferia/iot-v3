import json
from uuid import uuid4

import pytest

from app.ai_harness.providers.base import LLMResponse
from app.ai_harness.providers.gateway import ModelGateway
from app.ai_harness.providers.mock_provider import MockLLMProvider
from app.ai_harness.registry.agent_registry import AgentRegistry
from app.ai_harness.registry.tool_registry import ToolRegistry
from app.ai_harness.runtime.executor import AgentRuntime
from app.ai_harness.runtime.orchestrator import (
    READ_ONLY_PERMISSIONS,
    HandoffConstraints,
    HandoffContract,
    HarnessOrchestrator,
)
from app.ai_harness.tools.analytics_tools import register_analytics_tools
from app.ai_harness.tools.anomaly_tools import register_anomaly_tools
from app.ai_harness.tools.dashboard_tools import register_dashboard_tools
from app.ai_harness.tools.device_tools import register_device_tools
from app.ai_harness.tools.reporting_tools import register_reporting_tools
from app.ai_harness.tools.tool_executor import ToolExecutor
from app.ai_harness.tools.workflow_tools import register_workflow_tools
from app.core.exceptions import AppError
from app.core.rbac import WorkspaceRole, get_effective_permissions
from app.infrastructure.database.seeds.ai_catalog import CANONICAL_TOOLS
from app.main import app


class _StubService:
    def __getattr__(self, name: str):
        async def _noop(*args, **kwargs):
            return []

        return _noop


def test_complete_45_tool_canonical_catalog_registration():
    registry = ToolRegistry()
    stub = _StubService()

    register_dashboard_tools(registry, stub, stub, stub)
    register_analytics_tools(registry, stub, stub, stub)
    register_device_tools(registry, stub)
    register_anomaly_tools(registry, stub, stub)
    register_reporting_tools(registry, stub)
    register_workflow_tools(registry, stub)

    expected_ids = {t["tool_id"] for t in CANONICAL_TOOLS}
    expected_names = {t["name"] for t in CANONICAL_TOOLS}

    registered_all = [
        t
        for agent_id in ("AGT-001", "AGT-002", "AGT-003", "AGT-004", "AGT-005", "AGT-006")
        for t in registry.list_for_agent(agent_id)
    ]
    assert len(registered_all) == 45
    assert {t.tool_id for t in registered_all} == expected_ids
    assert {t.name for t in registered_all} == expected_names


@pytest.mark.asyncio
async def test_orchestrator_handoff_bounds_and_no_privilege_escalation():
    mock_llm = MockLLMProvider(
        scripted_responses=[
            LLMResponse(
                content=json.dumps({"outcome": "success", "summary": "Telemetry verified."}),
                provider="mock",
                model="mock-v1",
            )
        ]
    )
    runtime = AgentRuntime(
        model_gateway=ModelGateway(mock_llm),
        agent_registry=AgentRegistry(),
        tool_registry=ToolRegistry(),
        tool_executor=ToolExecutor(ToolRegistry()),
    )
    orch = HarnessOrchestrator(runtime, max_handoffs=3)

    ws_id = uuid4()
    uid = uuid4()
    exec_id = uuid4()
    editor_perms = get_effective_permissions(WorkspaceRole.EDITOR)

    contract = HandoffContract(
        handoff_id=uuid4(),
        execution_id=exec_id,
        from_agent="AGT-001",
        to_agent="AGT-002",
        task_type="DATA_AVAILABILITY_CHECK",
        description="Check temperature telemetry availability",
        input={"device_ids": ["DEV-001"], "metric": "temperature"},
        constraints=HandoffConstraints(read_only=True, timeout_seconds=20),
    )
    rec = await orch.execute_handoff(
        contract=contract,
        workspace_id=ws_id,
        user_id=uid,
        caller_permissions=editor_perms,
        current_handoff_count=0,
    )
    assert rec.status == "COMPLETED"
    assert rec.agent_id == "AGT-002"
    assert "dashboard.write" not in READ_ONLY_PERMISSIONS
    assert any(e.event == "handoff.started" for e in runtime.event_bus.get_history(exec_id))

    # Exceeding max handoffs (3) -> 429 MAX_HANDOFFS_REACHED
    with pytest.raises(AppError) as exc_max:
        await orch.execute_handoff(contract, ws_id, uid, editor_perms, current_handoff_count=3)
    assert exc_max.value.code == "MAX_HANDOFFS_REACHED"

    # Self handoff -> 400 INVALID_HANDOFF
    self_contract = contract.model_copy(update={"to_agent": "AGT-001"})
    with pytest.raises(AppError) as exc_self:
        await orch.execute_handoff(self_contract, ws_id, uid, editor_perms, current_handoff_count=0)
    assert exc_self.value.code == "INVALID_HANDOFF"


def test_phase5_openapi_routes_registered():
    paths = set(app.openapi()["paths"].keys())
    expected = {
        "/api/v1/anomalies",
        "/api/v1/anomalies/detect",
        "/api/v1/anomalies/rules",
        "/api/v1/reports",
        "/api/v1/reports/{report_id}/export",
        "/api/v1/workflows",
        "/api/v1/workflows/{workflow_id}/activate",
        "/api/v1/workflows/{workflow_id}/deactivate",
        "/api/v1/alerts",
    }
    assert expected.issubset(paths)
