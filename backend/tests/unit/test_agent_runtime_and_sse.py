import json
from uuid import uuid4

import pytest
from pydantic import BaseModel

from app.ai_harness.providers.base import (
    LLMProviderError,
    LLMResponse,
    LLMToolCall,
)
from app.ai_harness.providers.gateway import ModelGateway
from app.ai_harness.providers.mock_provider import MockLLMProvider
from app.ai_harness.registry.agent_registry import AgentRegistry
from app.ai_harness.registry.tool_registry import ToolRegistry
from app.ai_harness.runtime.event_bus import ExecutionEventBus
from app.ai_harness.runtime.executor import AgentRuntime
from app.ai_harness.runtime.intent_router import IntentRouter
from app.ai_harness.schemas.tool import ToolDefinition, ToolExecutionContext
from app.ai_harness.tools.tool_executor import ToolExecutor


class _PingIn(BaseModel):
    target: str


class _PingOut(BaseModel):
    ok: bool


def test_intent_router_routes_to_all_6_agents():
    router = IntentRouter(AgentRegistry())
    assert router.route("Create a temperature dashboard with line chart").agent_id == "AGT-001"
    assert router.route("Calculate average temperature today").agent_id == "AGT-002"
    assert router.route("Show all offline devices and heartbeat").agent_id == "AGT-003"
    assert router.route("Detect temperature anomaly spikes").agent_id == "AGT-004"
    assert router.route("Generate a daily monitoring report").agent_id == "AGT-005"
    assert router.route("Create an alert workflow when temp > 70").agent_id == "AGT-006"


@pytest.mark.asyncio
async def test_agent_runtime_tool_loop_sse_events_and_approval_pause():
    agent_reg = AgentRegistry()
    tool_reg = ToolRegistry()
    event_bus = ExecutionEventBus()

    async def _ping_handler(data: _PingIn, ctx: ToolExecutionContext) -> dict:
        return {"ok": True}

    tool_reg.register(
        ToolDefinition(
            tool_id="T-DM-001",
            name="list_monitored_devices",
            description="List devices",
            agent_access={"AGT-003"},
            input_schema=_PingIn,
            output_schema=_PingOut,
            required_permissions=["device.read"],
            risk_level="LOW",
            requires_approval=False,
            timeout_seconds=5,
            idempotent=True,
            handler=_ping_handler,
        )
    )
    tool_reg.register(
        ToolDefinition(
            tool_id="T-DB-008",
            name="save_dashboard",
            description="Save dashboard",
            agent_access={"AGT-001"},
            input_schema=_PingIn,
            output_schema=_PingOut,
            required_permissions=["dashboard.write"],
            risk_level="MEDIUM",
            requires_approval=True,
            timeout_seconds=5,
            idempotent=True,
            handler=_ping_handler,
        )
    )

    # 1. Normal tool-call loop + SSE events
    mock_ok = MockLLMProvider(
        scripted_responses=[
            LLMResponse(
                content="",
                tool_calls=[
                    LLMToolCall(
                        id="c1",
                        name="list_monitored_devices",
                        arguments={"target": "all"},
                    )
                ],
                provider="mock",
                model="mock-v1",
            ),
            LLMResponse(
                content=json.dumps(
                    {
                        "outcome": "success",
                        "summary": "All devices checked.",
                        "evidence": [{"tool": "list_monitored_devices"}],
                    }
                ),
                provider="mock",
                model="mock-v1",
            ),
        ]
    )
    runtime_ok = AgentRuntime(
        model_gateway=ModelGateway(mock_ok),
        agent_registry=agent_reg,
        tool_registry=tool_reg,
        tool_executor=ToolExecutor(tool_reg),
        event_bus=event_bus,
    )
    rec = await runtime_ok.execute(
        workspace_id=uuid4(),
        user_id=uuid4(),
        user_permissions=frozenset({"device.read"}),
        message="Check offline devices",
    )
    assert rec.status == "COMPLETED"
    assert rec.agent_id == "AGT-003"
    assert len(rec.tool_calls) == 1
    history_events = [e.event for e in event_bus.get_history(rec.execution_id)]
    assert history_events == [
        "execution.started",
        "step.context_loaded",
        "tool.started",
        "tool.completed",
        "execution.completed",
    ]

    # 2. Approval pause
    mock_approval = MockLLMProvider(
        scripted_responses=[
            LLMResponse(
                content="",
                tool_calls=[LLMToolCall(id="c2", name="save_dashboard", arguments={"target": "d1"})],
                provider="mock",
                model="mock-v1",
            )
        ]
    )
    runtime_wait = AgentRuntime(
        model_gateway=ModelGateway(mock_approval),
        agent_registry=agent_reg,
        tool_registry=tool_reg,
        tool_executor=ToolExecutor(tool_reg),
    )
    rec_wait = await runtime_wait.execute(
        workspace_id=uuid4(),
        user_id=uuid4(),
        user_permissions=frozenset({"dashboard.write"}),
        message="Create dashboard",
    )
    assert rec_wait.status == "WAITING_APPROVAL"
    assert rec_wait.response is not None and rec_wait.response.requires_approval is True

    # 3. Graceful LLM provider failure
    runtime_fail = AgentRuntime(
        model_gateway=ModelGateway(MockLLMProvider(fail_with=LLMProviderError("Timeout"))),
        agent_registry=agent_reg,
        tool_registry=tool_reg,
        tool_executor=ToolExecutor(tool_reg),
    )
    rec_fail = await runtime_fail.execute(
        workspace_id=uuid4(),
        user_id=uuid4(),
        user_permissions=frozenset({"device.read"}),
        message="Check temperature",
    )
    assert rec_fail.status == "FAILED"
    assert rec_fail.error_code == "LLM_PROVIDER_UNAVAILABLE"
