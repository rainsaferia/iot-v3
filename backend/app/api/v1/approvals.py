from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from app.ai_harness.policies.approval_engine import approval_engine
from app.api.deps import (
    AuthenticatedWorkspaceContext,
    get_workspace_context,
    require_permissions,
)
from app.core.exceptions import AppError
from app.core.rbac import Permission

router = APIRouter(prefix="/ai/approvals", tags=["ai-approvals"])


class ApprovalDecisionRequest(BaseModel):
    reason: str | None = None


@router.get("")
async def list_pending_approvals(
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.APPROVAL_READ)),
) -> dict:
    items = approval_engine.list_pending(ctx.workspace_id)
    return {
        "data": [i.model_dump(mode="json") for i in items],
        "meta": {"request_id": request.state.request_id, "timestamp": datetime.now(UTC).isoformat()},
    }


@router.get("/{approval_id}")
async def get_approval_detail(
    approval_id: UUID,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.APPROVAL_READ)),
) -> dict:
    rec = approval_engine.get_approval(ctx.workspace_id, approval_id)
    if rec is None:
        raise AppError(code="RESOURCE_NOT_FOUND", message="Approval not found.", status_code=404)
    return {
        "data": rec.model_dump(mode="json"),
        "meta": {"request_id": request.state.request_id, "timestamp": datetime.now(UTC).isoformat()},
    }


@router.post("/{approval_id}/approve")
async def approve_action(
    approval_id: UUID,
    request: Request,
    payload: ApprovalDecisionRequest | None = None,
    ctx: AuthenticatedWorkspaceContext = Depends(get_workspace_context),
) -> dict:
    rec = approval_engine.approve(
        workspace_id=ctx.workspace_id,
        approval_id=approval_id,
        approver_id=ctx.user.id,
        approver_permissions=ctx.permissions,
        reason=payload.reason if payload else None,
    )
    return {
        "data": rec.model_dump(mode="json"),
        "meta": {"request_id": request.state.request_id, "timestamp": datetime.now(UTC).isoformat()},
    }


@router.post("/{approval_id}/reject")
async def reject_action(
    approval_id: UUID,
    request: Request,
    payload: ApprovalDecisionRequest | None = None,
    ctx: AuthenticatedWorkspaceContext = Depends(get_workspace_context),
) -> dict:
    rec = approval_engine.reject(
        workspace_id=ctx.workspace_id,
        approval_id=approval_id,
        approver_id=ctx.user.id,
        approver_permissions=ctx.permissions,
        reason=payload.reason if payload else None,
    )
    return {
        "data": rec.model_dump(mode="json"),
        "meta": {"request_id": request.state.request_id, "timestamp": datetime.now(UTC).isoformat()},
    }
