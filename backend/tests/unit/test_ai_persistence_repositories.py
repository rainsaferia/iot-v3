from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import pytest

from app.ai_harness.persistence.approval_repository import ApprovalRepository
from app.ai_harness.persistence.execution_repository import ExecutionRepository
from app.ai_harness.schemas.agent import AgentResponse
from app.ai_harness.schemas.execution import ExecutionRecord
from app.core.exceptions import AppError
from app.core.rbac import Permission


class _FakeResult:
    def __init__(self, items: list[Any]) -> None:
        self._items = items

    def scalar_one_or_none(self) -> Any:
        return self._items[0] if self._items else None

    def scalars(self) -> "_FakeResult":
        return self

    def all(self) -> list[Any]:
        return list(self._items)


class _FakeAsyncSession:
    def __init__(self) -> None:
        self.added: list[Any] = []
        self.commits: int = 0
        self.next_results: list[list[Any]] = []

    def add(self, obj: Any) -> None:
        self.added.append(obj)

    async def commit(self) -> None:
        self.commits += 1

    async def execute(self, stmt: Any) -> _FakeResult:
        items = self.next_results.pop(0) if self.next_results else []
        return _FakeResult(items)


@pytest.mark.asyncio
async def test_execution_repository_persists_and_redacts_secrets() -> None:
    session = _FakeAsyncSession()
    repo = ExecutionRepository(session)  # type: ignore[arg-type]
    ws_id = uuid4()
    user_id = uuid4()
    started = datetime(2026, 12, 4, 10, 0, tzinfo=UTC)
    record = ExecutionRecord(
        execution_id=uuid4(),
        workspace_id=ws_id,
        user_id=user_id,
        conversation_id=uuid4(),
        agent_id="AGT-002",
        input_message="Analyze temperature",
        status="COMPLETED",
        outcome="success",
        response=AgentResponse(
            outcome="success",
            agent_id="AGT-002",
            summary="Done",
            data={"api_key": "sk-secret-value", "avg": 24.5},
        ),
        started_at=started,
        completed_at=started + timedelta(seconds=2),
    )

    row = await repo.save_execution(
        record,
        provider="mock",
        model="mock-v1",
        context_summary={"password": "hidden", "device_count": 6},
    )
    assert session.commits == 1
    assert row.duration_ms == 2000
    assert row.response_payload is not None
    assert row.response_payload["data"]["api_key"] == "[REDACTED]"
    assert row.context_summary is not None
    assert row.context_summary["password"] == "[REDACTED]"

    tool_row = await repo.record_tool_execution(
        execution_id=record.execution_id,
        workspace_id=ws_id,
        user_id=user_id,
        agent_id="AGT-002",
        tool_id="T-DA-001",
        arguments={"device_code": "DEV-01", "token": "bearer-xyz"},
        status="SUCCESS",
        duration_ms=42,
        records_returned=10,
    )
    assert session.commits == 2
    assert tool_row.sanitized_arguments["token"] == "[REDACTED]"
    assert tool_row.sanitized_arguments["device_code"] == "DEV-01"


@pytest.mark.asyncio
async def test_approval_repository_enforces_hash_ttl_and_rbac() -> None:
    session = _FakeAsyncSession()
    repo = ApprovalRepository(session, default_ttl_minutes=15)  # type: ignore[arg-type]
    ws_id = uuid4()
    t0 = datetime(2026, 12, 4, 10, 0, tzinfo=UTC)

    approval = await repo.create_approval(
        execution_id=uuid4(),
        workspace_id=ws_id,
        tool_id="T-DB-006",
        requested_by=uuid4(),
        action_summary="Save dashboard",
        risk_level="MEDIUM",
        action_arguments={"title": "Plant A"},
        now=t0,
    )
    assert approval.status == "PENDING"
    assert len(approval.payload_hash) == 64

    # 1. Tampered payload rejected
    session.next_results.append([approval])
    with pytest.raises(AppError) as exc_tamper:
        await repo.decide_approval(
            workspace_id=ws_id,
            approval_id=approval.id,
            approver_id=uuid4(),
            approver_permissions=frozenset({Permission.DASHBOARD_WRITE.value}),
            required_permissions=[Permission.DASHBOARD_WRITE.value],
            decision="APPROVED",
            expected_arguments={"title": "Tampered"},
            now=t0 + timedelta(minutes=2),
        )
    assert exc_tamper.value.code == "APPROVAL_PAYLOAD_MISMATCH"

    # 2. Expired approval rejected
    session.next_results.append([approval])
    with pytest.raises(AppError) as exc_exp:
        await repo.decide_approval(
            workspace_id=ws_id,
            approval_id=approval.id,
            approver_id=uuid4(),
            approver_permissions=frozenset({Permission.DASHBOARD_WRITE.value}),
            required_permissions=[Permission.DASHBOARD_WRITE.value],
            decision="APPROVED",
            expected_arguments={"title": "Plant A"},
            now=t0 + timedelta(minutes=16),
        )
    assert exc_exp.value.code == "TOOL_APPROVAL_EXPIRED"
    assert approval.status == "EXPIRED"

    # 3. Cross-workspace not found
    session.next_results.append([])
    with pytest.raises(AppError) as exc_ws:
        await repo.decide_approval(
            workspace_id=uuid4(),
            approval_id=approval.id,
            approver_id=uuid4(),
            approver_permissions=frozenset({Permission.DASHBOARD_WRITE.value}),
            required_permissions=[Permission.DASHBOARD_WRITE.value],
            decision="APPROVED",
            now=t0,
        )
    assert exc_ws.value.code == "RESOURCE_NOT_FOUND"
