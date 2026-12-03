from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.ai_harness.providers.base import LLMProviderError
from app.ai_harness.providers.gateway import ModelGateway
from app.ai_harness.providers.mock_provider import MockLLMProvider
from app.ai_harness.registry.agent_registry import AgentRegistry
from app.ai_harness.registry.tool_registry import ToolRegistry
from app.ai_harness.runtime.executor import AgentRuntime
from app.ai_harness.tools.tool_executor import ToolExecutor
from app.core.rbac import Permission, WorkspaceRole, get_effective_permissions
from app.main import app
from app.modules.analytics.engine import compute_descriptive_statistics
from app.modules.anomalies.engine import detect_threshold
from app.modules.dashboards.validator import validate_dashboard_config
from app.workers.heartbeat_monitor import evaluate_device_status


def test_prompt_admin_routes_registered_and_rbac_enforced() -> None:
    paths = set(app.openapi()["paths"].keys())
    assert "/api/v1/ai/prompts" in paths
    assert "/api/v1/ai/prompts/{prompt_id}/activate" in paths

    assert Permission.PROMPT_MANAGE not in get_effective_permissions(WorkspaceRole.VIEWER)
    assert Permission.PROMPT_MANAGE not in get_effective_permissions(WorkspaceRole.EDITOR)
    assert Permission.PROMPT_MANAGE in get_effective_permissions(WorkspaceRole.ADMIN)
    assert Permission.PROMPT_MANAGE in get_effective_permissions(WorkspaceRole.OWNER)


@pytest.mark.asyncio
async def test_graceful_degradation_when_llm_unavailable() -> None:
    gateway = ModelGateway(MockLLMProvider(fail_with=LLMProviderError("OpenAI unreachable")))
    assert await gateway.health_check() is False

    runtime = AgentRuntime(
        model_gateway=gateway,
        agent_registry=AgentRegistry(preload_canonical=True),
        tool_registry=ToolRegistry(),
        tool_executor=ToolExecutor(ToolRegistry()),
    )
    record = await runtime.execute(
        workspace_id=uuid4(),
        user_id=uuid4(),
        user_permissions=get_effective_permissions(WorkspaceRole.VIEWER),
        message="Analyze temperature stats",
        explicit_agent_id="AGT-002",
    )
    assert record.status == "FAILED"
    assert record.error_code == "LLM_PROVIDER_UNAVAILABLE"

    # Deterministic platform endpoints & engines remain 100% functional without LLM
    client = TestClient(app)
    health_res = client.get("/health")
    assert health_res.status_code == 200
    assert health_res.json()["status"] == "ok"

    stats = compute_descriptive_statistics([20.0, 22.0, 24.0])
    assert stats.sample_count == 3
    assert stats.mean == 22.0

    now = datetime.now(UTC)
    anomalies = detect_threshold(
        [
            (now - timedelta(minutes=2), 20.0),
            (now - timedelta(minutes=1), 95.0),
        ],
        lower_bound=0.0,
        upper_bound=70.0,
    )
    assert len(anomalies) == 1

    online = evaluate_device_status(
        now, now - timedelta(seconds=10), now - timedelta(seconds=10), 60, 300
    )
    offline = evaluate_device_status(
        now, now - timedelta(seconds=400), now - timedelta(seconds=400), 60, 300
    )
    assert online.status == "ONLINE"
    assert offline.status == "OFFLINE"

    dash_res = validate_dashboard_config(
        {
            "schema_version": "1.0",
            "name": "Plant A",
            "widgets": [],
        }
    )
    assert dash_res.valid is True
