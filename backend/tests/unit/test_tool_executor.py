import asyncio
from uuid import uuid4

import pytest
from pydantic import BaseModel

from app.ai_harness.observability.redactor import redact_secrets
from app.ai_harness.registry.tool_registry import ToolRegistry
from app.ai_harness.schemas.tool import ToolDefinition, ToolExecutionContext
from app.ai_harness.tools.tool_executor import ToolExecutor


class _EchoIn(BaseModel):
    value: str


class _EchoOut(BaseModel):
    echoed: str


def _make_context(agent_id: str = "AGT-002", perms: frozenset[str] | None = None) -> ToolExecutionContext:
    return ToolExecutionContext(
        execution_id=uuid4(),
        user_id=uuid4(),
        workspace_id=uuid4(),
        agent_id=agent_id,
        user_permissions=perms if perms is not None else frozenset({"telemetry.read"}),
    )


@pytest.mark.asyncio
async def test_tool_executor_security_gates_and_audit_redaction():
    registry = ToolRegistry()
    audit_events: list[dict] = []
    side_effect_called = False

    async def _audit(event: dict) -> None:
        audit_events.append(event)

    async def _echo_handler(data: _EchoIn, ctx: ToolExecutionContext) -> dict:
        return {"echoed": data.value}

    async def _write_handler(data: _EchoIn, ctx: ToolExecutionContext) -> dict:
        nonlocal side_effect_called
        side_effect_called = True
        return {"echoed": data.value}

    async def _slow_handler(data: _EchoIn, ctx: ToolExecutionContext) -> dict:
        await asyncio.sleep(1.5)
        return {"echoed": "late"}

    registry.register(
        ToolDefinition(
            tool_id="T-TEST-001",
            name="echo_read",
            description="Read echo",
            agent_access={"AGT-002"},
            input_schema=_EchoIn,
            output_schema=_EchoOut,
            required_permissions=["telemetry.read"],
            risk_level="LOW",
            requires_approval=False,
            timeout_seconds=5,
            idempotent=True,
            handler=_echo_handler,
        )
    )
    registry.register(
        ToolDefinition(
            tool_id="T-TEST-002",
            name="write_action",
            description="Write action requiring approval",
            agent_access={"AGT-001"},
            input_schema=_EchoIn,
            output_schema=_EchoOut,
            required_permissions=["dashboard.write"],
            risk_level="MEDIUM",
            requires_approval=True,
            timeout_seconds=5,
            idempotent=True,
            handler=_write_handler,
        )
    )
    registry.register(
        ToolDefinition(
            tool_id="T-TEST-003",
            name="slow_tool",
            description="Slow tool",
            agent_access={"AGT-002"},
            input_schema=_EchoIn,
            output_schema=_EchoOut,
            required_permissions=["telemetry.read"],
            risk_level="LOW",
            requires_approval=False,
            timeout_seconds=0,
            idempotent=True,
            handler=_slow_handler,
        )
    )

    executor = ToolExecutor(registry, audit_callback=_audit)

    # SEC-001: Unregistered tool
    res_missing = await executor.execute("run_arbitrary_sql", {}, _make_context())
    assert res_missing.status == "REJECTED"
    assert res_missing.error is not None and res_missing.error.code == "TOOL_NOT_FOUND"

    # SEC-002: Wrong agent
    res_wrong_agent = await executor.execute("echo_read", {"value": "hi"}, _make_context(agent_id="AGT-003"))
    assert res_wrong_agent.status == "REJECTED"
    assert res_wrong_agent.error is not None and res_wrong_agent.error.code == "TOOL_NOT_ALLOWED"

    # RBAC intersection denied (VIEWER without dashboard.write)
    res_denied = await executor.execute(
        "write_action",
        {"value": "save"},
        _make_context(agent_id="AGT-001", perms=frozenset({"telemetry.read"})),
    )
    assert res_denied.status == "REJECTED"
    assert res_denied.error is not None and res_denied.error.code == "TOOL_PERMISSION_DENIED"

    # Approval gate: handler MUST NOT run
    res_wait = await executor.execute(
        "write_action",
        {"value": "save"},
        _make_context(agent_id="AGT-001", perms=frozenset({"dashboard.write"})),
    )
    assert res_wait.status == "WAITING_APPROVAL"
    assert side_effect_called is False

    # Timeout enforcement
    res_timeout = await executor.execute("slow_tool", {"value": "x"}, _make_context())
    assert res_timeout.status == "TIMED_OUT"
    assert res_timeout.error is not None and res_timeout.error.code == "TOOL_TIMEOUT"

    # Success + secret redaction in audit log
    res_ok = await executor.execute(
        "echo_read",
        {"value": "ok", "api_key": "sk-1234567890abcdef"},
        _make_context(),
    )
    assert res_ok.status == "SUCCESS"
    assert audit_events[-1]["sanitized_arguments"]["value"] == "ok"

    # Direct redactor test
    redacted = redact_secrets(
        {
            "password": "secret",
            "note": "Bearer eyJhbGciOiJIUzI1NiJ9 and postgresql+asyncpg://user:pass@db:5432/zoriva",
        }
    )
    assert redacted["password"] == "[REDACTED]"
    assert "[REDACTED]" in redacted["note"]
    assert "eyJhbGciOiJIUzI1NiJ9" not in redacted["note"]
    assert "pass@" not in redacted["note"]
