from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthenticatedWorkspaceContext, require_permissions
from app.core.rbac import Permission
from app.infrastructure.database.session import get_db_session
from app.modules.devices.schemas import DeviceCreateRequest, DeviceUpdateRequest
from app.modules.devices.service import DeviceService

router = APIRouter(tags=["devices"])


@router.get("/devices")
async def list_devices(
    request: Request,
    device_status: str | None = Query(default=None, alias="status"),
    device_group_id: UUID | None = Query(default=None),
    site_zone: str | None = Query(default=None),
    search: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.DEVICE_READ)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    service = DeviceService(session)
    items, total = await service.list_devices(
        workspace_id=ctx.workspace_id,
        status=device_status,
        device_group_id=device_group_id,
        site_zone=site_zone,
        search=search,
        limit=limit,
        offset=offset,
    )
    return {
        "data": [item.model_dump(mode="json") for item in items],
        "pagination": {
            "limit": limit,
            "offset": offset,
            "total": total,
            "has_more": offset + len(items) < total,
        },
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    }


@router.post("/devices", status_code=status.HTTP_201_CREATED)
async def create_device(
    payload: DeviceCreateRequest,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.DEVICE_WRITE)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    service = DeviceService(session)
    item = await service.create_device(ctx.workspace_id, payload)
    return {
        "data": item.model_dump(mode="json"),
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    }


@router.get("/devices/{device_id}")
async def get_device(
    device_id: UUID,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.DEVICE_READ)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    service = DeviceService(session)
    item = await service.get_device(ctx.workspace_id, device_id)
    return {
        "data": item.model_dump(mode="json"),
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    }


@router.patch("/devices/{device_id}")
async def update_device(
    device_id: UUID,
    payload: DeviceUpdateRequest,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.DEVICE_WRITE)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    service = DeviceService(session)
    item = await service.update_device(ctx.workspace_id, device_id, payload)
    return {
        "data": item.model_dump(mode="json"),
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    }


@router.delete("/devices/{device_id}")
async def delete_device(
    device_id: UUID,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.DEVICE_DELETE)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    service = DeviceService(session)
    await service.soft_delete_device(ctx.workspace_id, device_id)
    return {
        "data": {"deleted": True, "device_id": str(device_id)},
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    }


@router.get("/devices/{device_id}/events")
async def list_device_events(
    device_id: UUID,
    request: Request,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.DEVICE_READ)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    service = DeviceService(session)
    items, total = await service.list_device_events(
        ctx.workspace_id, device_id, limit=limit, offset=offset
    )
    return {
        "data": [item.model_dump(mode="json") for item in items],
        "pagination": {
            "limit": limit,
            "offset": offset,
            "total": total,
            "has_more": offset + len(items) < total,
        },
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    }


@router.get("/gateways")
async def list_gateways(
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.GATEWAY_READ)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    service = DeviceService(session)
    items = await service.list_gateways(ctx.workspace_id)
    return {
        "data": [item.model_dump(mode="json") for item in items],
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    }
