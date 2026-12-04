from datetime import UTC, datetime, timedelta
from typing import Any, Literal
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai_harness.observability.redactor import redact_secrets
from app.ai_harness.policies.approval_engine import compute_approval_payload_hash
from app.core.exceptions import AppError
from app.infrastructure.database.models.ai_harness import AIActionApproval


class ApprovalRepository:
    """PostgreSQL-backed human-in-the-loop approval store with SHA-256 binding & TTL."""

    def __init__(self, session: AsyncSession, default_ttl_minutes: int = 15) -> None:
        self.session = session
        self.default_ttl_minutes = default_ttl_minutes

    async def create_approval(
        self,
        *,
        execution_id: UUID,
        workspace_id: UUID,
        tool_id: str,
        requested_by: UUID,
        action_summary: str,
        risk_level: str,
        action_arguments: dict[str, Any],
        target_resource_id: str | None = None,
        resource_version: int | None = None,
        now: datetime | None = None,
    ) -> AIActionApproval:
        ref_now = (now or datetime.now(UTC)).astimezone(UTC)
        payload_hash = compute_approval_payload_hash(
            workspace_id=workspace_id,
            tool_id=tool_id,
            target_resource_id=target_resource_id,
            resource_version=resource_version,
            action_arguments=action_arguments,
        )
        row = AIActionApproval(
            id=uuid4(),
            execution_id=execution_id,
            workspace_id=workspace_id,
            tool_id=tool_id,
            requested_by=requested_by,
            action_summary=action_summary,
            risk_level=risk_level,
            target_resource_id=target_resource_id,
            resource_version=resource_version,
            action_arguments=redact_secrets(action_arguments),
            payload_hash=payload_hash,
            status="PENDING",
            expires_at=ref_now + timedelta(minutes=self.default_ttl_minutes),
            created_at=ref_now,
        )
        self.session.add(row)
        await self.session.commit()
        return row

    async def get_approval(
        self, workspace_id: UUID, approval_id: UUID
    ) -> AIActionApproval | None:
        res = await self.session.execute(
            select(AIActionApproval).where(
                AIActionApproval.id == approval_id,
                AIActionApproval.workspace_id == workspace_id,
            )
        )
        return res.scalar_one_or_none()

    async def list_pending(self, workspace_id: UUID) -> list[AIActionApproval]:
        res = await self.session.execute(
            select(AIActionApproval)
            .where(
                AIActionApproval.workspace_id == workspace_id,
                AIActionApproval.status == "PENDING",
            )
            .order_by(AIActionApproval.created_at.desc())
        )
        return list(res.scalars().all())

    async def decide_approval(
        self,
        *,
        workspace_id: UUID,
        approval_id: UUID,
        approver_id: UUID,
        approver_permissions: frozenset[str],
        required_permissions: list[str],
        decision: Literal["APPROVED", "REJECTED"],
        expected_arguments: dict[str, Any] | None = None,
        reason: str | None = None,
        now: datetime | None = None,
    ) -> AIActionApproval:
        ref_now = (now or datetime.now(UTC)).astimezone(UTC)
        row = await self.get_approval(workspace_id, approval_id)
        if row is None:
            raise AppError(
                code="RESOURCE_NOT_FOUND",
                message="Approval request not found in this workspace.",
                status_code=404,
            )

        if row.status == "PENDING" and row.expires_at <= ref_now:
            row.status = "EXPIRED"
            await self.session.commit()
            raise AppError(
                code="TOOL_APPROVAL_EXPIRED",
                message="Approval request has expired.",
                status_code=409,
            )

        if row.status != "PENDING":
            raise AppError(
                code="APPROVAL_ALREADY_DECIDED",
                message=f"Approval is already in terminal status '{row.status}'.",
                status_code=409,
            )

        if not set(required_permissions).issubset(approver_permissions):
            raise AppError(
                code="PERMISSION_DENIED",
                message="Approver lacks required permissions for this action.",
                status_code=403,
            )

        if decision == "APPROVED" and expected_arguments is not None:
            expected_hash = compute_approval_payload_hash(
                workspace_id=workspace_id,
                tool_id=row.tool_id,
                target_resource_id=row.target_resource_id,
                resource_version=row.resource_version,
                action_arguments=expected_arguments,
            )
            if expected_hash != row.payload_hash:
                raise AppError(
                    code="APPROVAL_PAYLOAD_MISMATCH",
                    message="Approval payload hash does not match the approved action.",
                    status_code=409,
                )

        row.status = decision
        row.approved_by = approver_id
        row.decision_reason = reason
        row.decided_at = ref_now
        await self.session.commit()
        return row
