from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthenticatedWorkspaceContext, require_permissions
from app.core.rbac import Permission
from app.infrastructure.database.session import get_db_session
from app.modules.dashboards.schemas import (
    DashboardCreateRequest,
    DashboardUpdateRequest,
    DashboardValidateRequest,
)
from app.modules.dashboards.service import DashboardService

router = APIRouter(tags=["dashboards"])


@router.get("/dashboards")
async def list_dashboards(
    request: Request,
    search: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.DASHBOARD_READ)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    items = await DashboardService(session).list_dashboards(
        ctx.workspace_id, search=search, limit=limit, offset=offset
    )
    return {
        "data": [i.model_dump(mode="json") for i in items],
        "meta": {"request_id": request.state.request_id, "timestamp": datetime.now(UTC).isoformat()},
    }


@router.post("/dashboards", status_code=status.HTTP_201_CREATED)
async def create_dashboard(
    payload: DashboardCreateRequest,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.DASHBOARD_CREATE)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    item = await DashboardService(session).create_dashboard(ctx.workspace_id, ctx.user.id, payload)
    return {
        "data": item.model_dump(mode="json"),
        "meta": {"request_id": request.state.request_id, "timestamp": datetime.now(UTC).isoformat()},
    }


@router.post("/dashboards/validate")
async def validate_dashboard(
    payload: DashboardValidateRequest,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.DASHBOARD_VALIDATE)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    res = await DashboardService(session).validate_config(ctx.workspace_id, payload.dashboard_config)
    return {
        "data": {"valid": res.valid, "errors": res.errors, "warnings": res.warnings},
        "meta": {"request_id": request.state.request_id, "timestamp": datetime.now(UTC).isoformat()},
    }


@router.get("/dashboards/previews/{preview_id}")
async def get_dashboard_preview(
    preview_id: UUID,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.DASHBOARD_PREVIEW)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    preview = await DashboardService(session).get_preview(ctx.workspace_id, preview_id)
    return {
        "data": preview.model_dump(mode="json"),
        "meta": {"request_id": request.state.request_id, "timestamp": datetime.now(UTC).isoformat()},
    }


@router.get("/dashboards/{dashboard_id}")
async def get_dashboard(
    dashboard_id: UUID,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.DASHBOARD_READ)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    item = await DashboardService(session).get_dashboard(ctx.workspace_id, dashboard_id)
    return {
        "data": item.model_dump(mode="json"),
        "meta": {"request_id": request.state.request_id, "timestamp": datetime.now(UTC).isoformat()},
    }


@router.patch("/dashboards/{dashboard_id}")
async def update_dashboard(
    dashboard_id: UUID,
    payload: DashboardUpdateRequest,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.DASHBOARD_WRITE)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    item = await DashboardService(session).update_dashboard(
        ctx.workspace_id, ctx.user.id, dashboard_id, payload
    )
    return {
        "data": item.model_dump(mode="json"),
        "meta": {"request_id": request.state.request_id, "timestamp": datetime.now(UTC).isoformat()},
    }


@router.delete("/dashboards/{dashboard_id}")
async def delete_dashboard(
    dashboard_id: UUID,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.DASHBOARD_DELETE)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    await DashboardService(session).soft_delete_dashboard(ctx.workspace_id, dashboard_id)
    return {
        "data": {"deleted": True, "dashboard_id": str(dashboard_id)},
        "meta": {"request_id": request.state.request_id, "timestamp": datetime.now(UTC).isoformat()},
    }


@router.get("/widgets/types")
async def list_widget_types(
    request: Request,
    category: str | None = Query(default=None),
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.WIDGET_READ)),
) -> dict:
    return {
        "data": DashboardService.list_widget_types(category),
        "meta": {"request_id": request.state.request_id, "timestamp": datetime.now(UTC).isoformat()},
    }
