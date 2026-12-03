from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.ai_harness.policies.approval_engine import ApprovalEngine
from app.core.exceptions import AppError


def test_approval_engine_happy_path_and_security_invariants():
    engine = ApprovalEngine(default_ttl_minutes=15)
    ws_a = uuid4()
    ws_b = uuid4()
    requester = uuid4()
    approver = uuid4()
    now = datetime(2026, 12, 3, 12, 0, 0, tzinfo=UTC)

    args = {"name": "Plant A Overview", "widgets": []}
    rec = engine.request_approval(
        execution_id=uuid4(),
        workspace_id=ws_a,
        tool_id="T-DB-008",
        tool_name="save_dashboard",
        requested_by=requester,
        action_summary="Save dashboard 'Plant A Overview'",
        risk_level="MEDIUM",
        action_arguments=args,
        required_permissions=["dashboard.write"],
        target_resource_id="dash-1",
        resource_version=1,
        now=now,
    )
    assert rec.status == "PENDING"
    assert len(engine.list_pending(ws_a, now=now)) == 1

    # Cross-workspace isolation
    assert engine.get_approval(ws_b, rec.approval_id, now=now) is None

    # Unauthorized approver (VIEWER) -> 403 PERMISSION_DENIED
    with pytest.raises(AppError) as exc_perm:
        engine.approve(
            ws_a,
            rec.approval_id,
            approver,
            frozenset({"dashboard.read"}),
            now=now + timedelta(minutes=1),
        )
    assert exc_perm.value.code == "PERMISSION_DENIED"

    # Payload tamper -> 409 APPROVAL_PAYLOAD_MISMATCH
    with pytest.raises(AppError) as exc_tamper:
        engine.approve(
            ws_a,
            rec.approval_id,
            approver,
            frozenset({"dashboard.write"}),
            expected_arguments={"name": "Tampered Name", "widgets": []},
            now=now + timedelta(minutes=1),
        )
    assert exc_tamper.value.code == "APPROVAL_PAYLOAD_MISMATCH"

    # Valid approve
    approved = engine.approve(
        ws_a,
        rec.approval_id,
        approver,
        frozenset({"dashboard.write"}),
        expected_arguments=args,
        expected_resource_version=1,
        now=now + timedelta(minutes=2),
    )
    assert approved.status == "APPROVED"

    # Double approve -> 409 APPROVAL_ALREADY_DECIDED
    with pytest.raises(AppError) as exc_double:
        engine.approve(
            ws_a,
            rec.approval_id,
            approver,
            frozenset({"dashboard.write"}),
            now=now + timedelta(minutes=3),
        )
    assert exc_double.value.code == "APPROVAL_ALREADY_DECIDED"

    # SEC-008: Expired approval cannot be used
    rec_exp = engine.request_approval(
        execution_id=uuid4(),
        workspace_id=ws_a,
        tool_id="T-DB-008",
        tool_name="save_dashboard",
        requested_by=requester,
        action_summary="Expired save",
        risk_level="MEDIUM",
        action_arguments=args,
        required_permissions=["dashboard.write"],
        now=now,
    )
    with pytest.raises(AppError) as exc_exp:
        engine.approve(
            ws_a,
            rec_exp.approval_id,
            approver,
            frozenset({"dashboard.write"}),
            now=now + timedelta(minutes=16),
        )
    assert exc_exp.value.code == "TOOL_APPROVAL_EXPIRED"

    # Reject flow
    rec_rej = engine.request_approval(
        execution_id=uuid4(),
        workspace_id=ws_a,
        tool_id="T-DB-008",
        tool_name="save_dashboard",
        requested_by=requester,
        action_summary="Reject test",
        risk_level="MEDIUM",
        action_arguments=args,
        required_permissions=["dashboard.write"],
        now=now,
    )
    rejected = engine.reject(
        ws_a, rec_rej.approval_id, approver, frozenset({"dashboard.write"}), reason="Not ready", now=now
    )
    assert rejected.status == "REJECTED"
    assert rejected.decision_reason == "Not ready"
