from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    AuthenticatedWorkspaceContext,
    get_current_user,
    require_permissions,
)
from app.core.exceptions import AppError
from app.core.rbac import Permission
from app.infrastructure.database.models.identity import User
from app.infrastructure.database.session import get_db_session
from app.modules.workspaces.schemas import (
    WorkspaceCreateRequest,
    WorkspaceMemberAddRequest,
)
from app.modules.workspaces.service import WorkspaceService

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


@router.get("")
async def list_workspaces(
    request: Request,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    service = WorkspaceService(session)
    items = await service.list_for_user(user.id)
    return {
        "data": [item.model_dump(mode="json") for item in items],
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
    }


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_workspace(
    payload: WorkspaceCreateRequest,
    request: Request,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    service = WorkspaceService(session)
    ws = await service.create_workspace(user.id, payload)
    return {
        "data": ws.model_dump(mode="json"),
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
    }


@router.get("/{workspace_id}/members")
async def list_members(
    workspace_id: UUID,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.WORKSPACE_MANAGE)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    if ctx.workspace_id != workspace_id:
        raise AppError(
            code="WORKSPACE_ACCESS_DENIED",
            message="Path workspace does not match authorized workspace header.",
            status_code=403,
        )
    service = WorkspaceService(session)
    members = await service.list_members(workspace_id)
    return {
        "data": [m.model_dump(mode="json") for m in members],
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
    }


@router.post("/{workspace_id}/members", status_code=status.HTTP_201_CREATED)
async def add_member(
    workspace_id: UUID,
    payload: WorkspaceMemberAddRequest,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.WORKSPACE_MANAGE)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    if ctx.workspace_id != workspace_id:
        raise AppError(
            code="WORKSPACE_ACCESS_DENIED",
            message="Path workspace does not match authorized workspace header.",
            status_code=403,
        )
    service = WorkspaceService(session)
    member = await service.add_member(workspace_id, payload)
    return {
        "data": member.model_dump(mode="json"),
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
    }
