from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthenticatedWorkspaceContext, require_permissions
from app.core.rbac import Permission
from app.infrastructure.database.session import get_db_session
from app.modules.data_sources.schemas import DataSourceCreateRequest
from app.modules.data_sources.service import DataSourceService

router = APIRouter(prefix="/data-sources", tags=["data-sources"])


@router.get("")
async def list_data_sources(
    request: Request,
    source_type: str | None = Query(default=None),
    active_only: bool = Query(default=False),
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.DATASOURCE_READ)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    service = DataSourceService(session)
    items = await service.list_data_sources(
        workspace_id=ctx.workspace_id,
        source_type=source_type,
        active_only=active_only,
    )
    return {
        "data": [item.model_dump(mode="json") for item in items],
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    }


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_data_source(
    payload: DataSourceCreateRequest,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.DATASOURCE_WRITE)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    service = DataSourceService(session)
    item = await service.create_data_source(ctx.workspace_id, payload)
    return {
        "data": item.model_dump(mode="json"),
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    }
