from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthenticatedWorkspaceContext, require_permissions
from app.core.rbac import Permission
from app.infrastructure.database.session import get_db_session
from app.modules.workflows.schemas import (
    WorkflowActivateRequest,
    WorkflowDraftCreateRequest,
    WorkflowDraftUpdateRequest,
)
from app.modules.workflows.service import WorkflowService

router = APIRouter(tags=["workflows"])


@router.get("/workflows")
async def list_workflows(
    request: Request,
    wf_status: str | None = Query(default=None, alias="status"),
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.WORKFLOW_READ)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    items = await WorkflowService(session).list_workflows(ctx.workspace_id, status=wf_status)
    return {
        "data": [i.model_dump(mode="json") for i in items],
        "meta": {"request_id": request.state.request_id, "timestamp": datetime.now(UTC).isoformat()},
    }


@router.post("/workflows", status_code=status.HTTP_201_CREATED)
async def create_workflow_draft(
    payload: WorkflowDraftCreateRequest,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.WORKFLOW_CREATE)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    item = await WorkflowService(session).create_workflow_draft(
        ctx.workspace_id, ctx.user.id, payload
    )
    return {
        "data": item.model_dump(mode="json"),
        "meta": {"request_id": request.state.request_id, "timestamp": datetime.now(UTC).isoformat()},
    }


@router.patch("/workflows/{workflow_id}")
async def update_workflow_draft(
    workflow_id: UUID,
    payload: WorkflowDraftUpdateRequest,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.WORKFLOW_UPDATE)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    item = await WorkflowService(session).update_workflow_draft(
        ctx.workspace_id, ctx.user.id, workflow_id, payload
    )
    return {
        "data": item.model_dump(mode="json"),
        "meta": {"request_id": request.state.request_id, "timestamp": datetime.now(UTC).isoformat()},
    }


@router.post("/workflows/{workflow_id}/activate")
async def activate_workflow(
    workflow_id: UUID,
    payload: WorkflowActivateRequest,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.WORKFLOW_ACTIVATE)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    item = await WorkflowService(session).activate_workflow(
        ctx.workspace_id, ctx.user.id, workflow_id, payload
    )
    return {
        "data": item.model_dump(mode="json"),
        "meta": {"request_id": request.state.request_id, "timestamp": datetime.now(UTC).isoformat()},
    }


@router.post("/workflows/{workflow_id}/deactivate")
async def deactivate_workflow(
    workflow_id: UUID,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.WORKFLOW_DEACTIVATE)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    item = await WorkflowService(session).deactivate_workflow(
        ctx.workspace_id, ctx.user.id, workflow_id
    )
    return {
        "data": item.model_dump(mode="json"),
        "meta": {"request_id": request.state.request_id, "timestamp": datetime.now(UTC).isoformat()},
    }


@router.get("/alerts")
async def list_alerts(
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.MONITORING_READ)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    items = await WorkflowService(session).list_alerts(ctx.workspace_id)
    return {
        "data": [i.model_dump(mode="json") for i in items],
        "meta": {"request_id": request.state.request_id, "timestamp": datetime.now(UTC).isoformat()},
    }
