from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, File, Query, Request, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthenticatedWorkspaceContext, require_permissions
from app.core.rate_limit import TELEMETRY_INGEST_LIMIT, rate_limiter
from app.core.rbac import Permission
from app.infrastructure.database.session import get_db_session
from app.modules.telemetry.schemas import TelemetryIngestRequest
from app.modules.telemetry.service import TelemetryService

router = APIRouter(prefix="/telemetry", tags=["telemetry"])


@router.post("/ingest")
async def ingest_telemetry(
    payload: TelemetryIngestRequest,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.TELEMETRY_INGEST)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    rate_limiter.check(
        "telemetry_ingest",
        f"{ctx.workspace_id}:{payload.device_code}",
        *TELEMETRY_INGEST_LIMIT,
    )
    service = TelemetryService(session)
    summary = await service.ingest_batch(ctx.workspace_id, payload)
    return {
        "data": summary,
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    }


@router.post("/import")
async def import_telemetry_csv(
    request: Request,
    file: UploadFile = File(...),
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.TELEMETRY_INGEST)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    raw_bytes = await file.read()
    service = TelemetryService(session)
    summary = await service.import_csv(ctx.workspace_id, raw_bytes)
    return {
        "data": summary,
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    }


@router.get("")
async def query_telemetry(
    request: Request,
    device_id: list[UUID] = Query(...),
    metric: str = Query(...),
    start: datetime = Query(...),
    end: datetime = Query(...),
    limit: int = Query(default=500, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.TELEMETRY_READ)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    service = TelemetryService(session)
    items, total = await service.query(
        workspace_id=ctx.workspace_id,
        device_ids=device_id,
        metric=metric,
        start=start,
        end=end,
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


@router.get("/aggregate")
async def aggregate_telemetry(
    request: Request,
    device_id: UUID = Query(...),
    metric: str = Query(...),
    start: datetime = Query(...),
    end: datetime = Query(...),
    interval: str = Query(default="1h"),
    aggregation: str = Query(default="avg"),
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.TELEMETRY_READ)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    service = TelemetryService(session)
    items = await service.aggregate(
        workspace_id=ctx.workspace_id,
        device_id=device_id,
        metric=metric,
        start=start,
        end=end,
        interval=interval,
        aggregation=aggregation,
    )
    return {
        "data": [item.model_dump(mode="json") for item in items],
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    }
