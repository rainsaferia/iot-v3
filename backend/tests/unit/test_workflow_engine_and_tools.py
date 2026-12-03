from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest

from app.ai_harness.registry.tool_registry import ToolRegistry
from app.ai_harness.tools.workflow_tools import register_workflow_tools
from app.core.exceptions import AppError
from app.modules.workflows.idempotency import IdempotencyGuard, NotificationRateLimiter
from app.modules.workflows.validator import validate_workflow_config


class _DummyWorkflowSvc:
    async def list_workflows(self, workspace_id: UUID, status: str | None = None):
        return []

    async def get_workflow(self, workspace_id: UUID, workflow_id: UUID):
        return {}

    async def create_workflow_draft(self, workspace_id: UUID, user_id: UUID, payload):
        return {"id": str(uuid4()), "status": "DRAFT", "version": 1}

    async def update_workflow_draft(self, workspace_id: UUID, user_id: UUID, workflow_id: UUID, payload):
        return {"id": str(workflow_id), "status": "DRAFT", "version": payload.expected_version + 1}

    async def list_workflow_history(self, workspace_id: UUID, workflow_id: UUID):
        return []


def test_workflow_validator_allows_alerts_and_blocks_plc_control():
    valid_wf = {
        "trigger": {"type": "TELEMETRY_THRESHOLD", "metric": "temperature"},
        "conditions": [{"operator": "GREATER_THAN", "value": 70.0}],
        "actions": [{"type": "IN_APP_NOTIFICATION", "message": "Overheat"}],
    }
    assert validate_workflow_config(valid_wf).valid is True

    plc_wf = {
        "trigger": {"type": "TELEMETRY_THRESHOLD", "metric": "temperature"},
        "conditions": [{"operator": "GREATER_THAN", "value": 70.0}],
        "actions": [{"type": "DEVICE_COMMAND", "command": "SHUTDOWN_PLC"}],
    }
    res = validate_workflow_config(plc_wf)
    assert res.valid is False
    assert "PROHIBITED" in res.errors[0]


def test_idempotency_guard_and_notification_rate_limiter():
    guard = IdempotencyGuard()
    ws_id = uuid4()
    calls = 0

    def _produce():
        nonlocal calls
        calls += 1
        return {"status": "ACTIVE", "count": calls}

    r1 = guard.check_or_record(ws_id, "T-WF-006", "idem-1", {"v": 1}, _produce)
    r2 = guard.check_or_record(ws_id, "T-WF-006", "idem-1", {"v": 1}, _produce)
    assert r1 == r2
    assert calls == 1

    with pytest.raises(AppError) as exc_conflict:
        guard.check_or_record(ws_id, "T-WF-006", "idem-1", {"v": 2}, _produce)
    assert exc_conflict.value.code == "IDEMPOTENCY_CONFLICT"

    limiter = NotificationRateLimiter(cooldown_seconds=300, max_per_hour=2)
    t0 = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)
    limiter.check_and_record(ws_id, "rule-1", now=t0)
    with pytest.raises(AppError) as exc_cd:
        limiter.check_and_record(ws_id, "rule-1", now=t0 + timedelta(seconds=60))
    assert exc_cd.value.code == "NOTIFICATION_COOLDOWN_ACTIVE"

    limiter.check_and_record(ws_id, "rule-2", now=t0 + timedelta(seconds=60))
    with pytest.raises(AppError) as exc_rl:
        limiter.check_and_record(ws_id, "rule-3", now=t0 + timedelta(seconds=120))
    assert exc_rl.value.code == "TOOL_RATE_LIMITED"


def test_register_workflow_tools_registers_all_9_and_approval_flags():
    reg = ToolRegistry()
    register_workflow_tools(reg, _DummyWorkflowSvc())
    tools = reg.list_for_agent("AGT-006")
    assert len(tools) == 9
    assert {t.tool_id for t in tools} == {f"T-WF-00{i}" for i in range(1, 10)}
    for tid in ("T-WF-006", "T-WF-007", "T-WF-009"):
        t = reg.get_by_id(tid)
        assert t is not None and t.requires_approval is True
