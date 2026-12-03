from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthenticatedWorkspaceContext, require_permissions
from app.core.rbac import Permission
from app.infrastructure.database.session import get_db_session
from app.modules.anomalies.schemas import (
    AnomalyDetectRequest,
    DetectionRuleCreateRequest,
)
from app.modules.anomalies.service import AnomalyService

router = APIRouter(prefix="/anomalies", tags=["anomalies"])


@router.get("")
async def list_anomalies(
    request: Request,
    device_id: UUID | None = Query(default=None),
    severity: str | None = Query(default=None),
    start: datetime | None = Query(default=None),
    end: datetime | None = Query(default=None),
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.ANOMALY_READ)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    items = await AnomalyService(session).list_anomalies(
        ctx.workspace_id, device_id=device_id, severity=severity, start=start, end=end
    )
    return {
        "data": [i.model_dump(mode="json") for i in items],
        "meta": {"request_id": request.state.request_id, "timestamp": datetime.now(UTC).isoformat()},
    }


@router.post("/detect")
async def detect_anomalies(
    payload: AnomalyDetectRequest,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.ANOMALY_EXECUTE)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    result = await AnomalyService(session).run_detection(ctx.workspace_id, payload)
    return {
        "data": result,
        "meta": {"request_id": request.state.request_id, "timestamp": datetime.now(UTC).isoformat()},
    }


@router.get("/rules")
async def list_detection_rules(
    request: Request,
    device_id: UUID | None = Query(default=None),
    metric: str | None = Query(default=None),
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.ANOMALY_READ)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    items = await AnomalyService(session).list_rules(
        ctx.workspace_id, device_id=device_id, metric=metric
    )
    return {
        "data": [i.model_dump(mode="json") for i in items],
        "meta": {"request_id": request.state.request_id, "timestamp": datetime.now(UTC).isoformat()},
    }


@router.post("/rules", status_code=status.HTTP_201_CREATED)
async def create_detection_rule(
    payload: DetectionRuleCreateRequest,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.ANOMALY_WRITE)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    item = await AnomalyService(session).create_rule(ctx.workspace_id, ctx.user.id, payload)
    return {
        "data": item.model_dump(mode="json"),
        "meta": {"request_id": request.state.request_id, "timestamp": datetime.now(UTC).isoformat()},
    }
