import hashlib
import json
from datetime import UTC, datetime, timedelta
from typing import Any, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from app.core.exceptions import AppError

ApprovalStatus = Literal["PENDING", "APPROVED", "REJECTED", "EXPIRED", "CANCELLED"]


def compute_approval_payload_hash(
    workspace_id: UUID,
    tool_id: str,
    target_resource_id: str | None,
    resource_version: int | None,
    action_arguments: dict[str, Any],
) -> str:
    """Compute deterministic SHA-256 hash binding approval to exact action payload (SEC-008 §4.2)."""
    canonical = json.dumps(
        {
            "workspace_id": str(workspace_id),
            "tool_id": tool_id,
            "target_resource_id": target_resource_id,
            "resource_version": resource_version,
            "action_arguments": action_arguments,
        },
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class ApprovalRecord(BaseModel):
    approval_id: UUID
    execution_id: UUID
    workspace_id: UUID
    tool_id: str
    tool_name: str
    requested_by: UUID
    approved_by: UUID | None = None
    action_summary: str
    risk_level: str
    target_resource_id: str | None = None
    resource_version: int | None = None
    action_arguments: dict[str, Any] = Field(default_factory=dict)
    payload_hash: str
    required_permissions: list[str] = Field(default_factory=list)
    status: ApprovalStatus = "PENDING"
    decision_reason: str | None = None
    expires_at: datetime
    decided_at: datetime | None = None
    created_at: datetime


class ApprovalEngine:
    """Cryptographically bound, TTL-enforced human approval engine (SEC-008 §4)."""

    def __init__(self, default_ttl_minutes: int = 15) -> None:
        self.default_ttl_minutes = default_ttl_minutes
        self._records: dict[UUID, ApprovalRecord] = {}

    def request_approval(
        self,
        execution_id: UUID,
        workspace_id: UUID,
        tool_id: str,
        tool_name: str,
        requested_by: UUID,
        action_summary: str,
        risk_level: str,
        action_arguments: dict[str, Any],
        required_permissions: list[str],
        target_resource_id: str | None = None,
        resource_version: int | None = None,
        now: datetime | None = None,
    ) -> ApprovalRecord:
        ref_now = (now or datetime.now(UTC)).astimezone(UTC)
        payload_hash = compute_approval_payload_hash(
            workspace_id=workspace_id,
            tool_id=tool_id,
            target_resource_id=target_resource_id,
            resource_version=resource_version,
            action_arguments=action_arguments,
        )
        record = ApprovalRecord(
            approval_id=uuid4(),
            execution_id=execution_id,
            workspace_id=workspace_id,
            tool_id=tool_id,
            tool_name=tool_name,
            requested_by=requested_by,
            action_summary=action_summary,
            risk_level=risk_level,
            target_resource_id=target_resource_id,
            resource_version=resource_version,
            action_arguments=action_arguments,
            payload_hash=payload_hash,
            required_permissions=list(required_permissions),
            status="PENDING",
            expires_at=ref_now + timedelta(minutes=self.default_ttl_minutes),
            created_at=ref_now,
        )
        self._records[record.approval_id] = record
        return record

    def _expire_if_needed(self, record: ApprovalRecord, ref_now: datetime) -> None:
        if record.status == "PENDING" and record.expires_at <= ref_now:
            record.status = "EXPIRED"

    def get_approval(
        self, workspace_id: UUID, approval_id: UUID, now: datetime | None = None
    ) -> ApprovalRecord | None:
        rec = self._records.get(approval_id)
        if rec is None or rec.workspace_id != workspace_id:
            return None
        self._expire_if_needed(rec, (now or datetime.now(UTC)).astimezone(UTC))
        return rec

    def list_pending(
        self, workspace_id: UUID, now: datetime | None = None
    ) -> list[ApprovalRecord]:
        ref_now = (now or datetime.now(UTC)).astimezone(UTC)
        out: list[ApprovalRecord] = []
        for rec in self._records.values():
            if rec.workspace_id != workspace_id:
                continue
            self._expire_if_needed(rec, ref_now)
            if rec.status == "PENDING":
                out.append(rec)
        out.sort(key=lambda r: r.created_at, reverse=True)
        return out

    def approve(
        self,
        workspace_id: UUID,
        approval_id: UUID,
        approver_id: UUID,
        approver_permissions: frozenset[str],
        expected_arguments: dict[str, Any] | None = None,
        expected_resource_version: int | None = None,
        reason: str | None = None,
        now: datetime | None = None,
    ) -> ApprovalRecord:
        ref_now = (now or datetime.now(UTC)).astimezone(UTC)
        rec = self.get_approval(workspace_id, approval_id, now=ref_now)
        if rec is None:
            raise AppError(code="RESOURCE_NOT_FOUND", message="Approval not found.", status_code=404)
        if rec.status == "EXPIRED":
            raise AppError(
                code="TOOL_APPROVAL_EXPIRED",
                message="Approval request has expired.",
                status_code=409,
            )
        if rec.status != "PENDING":
            raise AppError(
                code="APPROVAL_ALREADY_DECIDED",
                message=f"Approval is already in '{rec.status}' state.",
                status_code=409,
            )
        if not set(rec.required_permissions).issubset(approver_permissions):
            raise AppError(
                code="PERMISSION_DENIED",
                message="You lack required permissions to approve this action.",
                status_code=403,
            )

        if expected_arguments is not None or expected_resource_version is not None:
            recomputed = compute_approval_payload_hash(
                workspace_id=workspace_id,
                tool_id=rec.tool_id,
                target_resource_id=rec.target_resource_id,
                resource_version=(
                    expected_resource_version
                    if expected_resource_version is not None
                    else rec.resource_version
                ),
                action_arguments=(
                    expected_arguments if expected_arguments is not None else rec.action_arguments
                ),
            )
            if recomputed != rec.payload_hash:
                raise AppError(
                    code="APPROVAL_PAYLOAD_MISMATCH",
                    message="Action payload or resource version changed after approval request.",
                    status_code=409,
                )

        rec.status = "APPROVED"
        rec.approved_by = approver_id
        rec.decision_reason = reason
        rec.decided_at = ref_now
        return rec

    def reject(
        self,
        workspace_id: UUID,
        approval_id: UUID,
        approver_id: UUID,
        approver_permissions: frozenset[str],
        reason: str | None = None,
        now: datetime | None = None,
    ) -> ApprovalRecord:
        ref_now = (now or datetime.now(UTC)).astimezone(UTC)
        rec = self.get_approval(workspace_id, approval_id, now=ref_now)
        if rec is None:
            raise AppError(code="RESOURCE_NOT_FOUND", message="Approval not found.", status_code=404)
        if rec.status == "EXPIRED":
            raise AppError(
                code="TOOL_APPROVAL_EXPIRED",
                message="Approval request has expired.",
                status_code=409,
            )
        if rec.status != "PENDING":
            raise AppError(
                code="APPROVAL_ALREADY_DECIDED",
                message=f"Approval is already in '{rec.status}' state.",
                status_code=409,
            )
        if not set(rec.required_permissions).issubset(approver_permissions):
            raise AppError(
                code="PERMISSION_DENIED",
                message="You lack required permissions to reject this action.",
                status_code=403,
            )

        rec.status = "REJECTED"
        rec.approved_by = approver_id
        rec.decision_reason = reason
        rec.decided_at = ref_now
        return rec


approval_engine = ApprovalEngine(default_ttl_minutes=15)
