from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthenticatedWorkspaceContext, require_permissions
from app.core.rbac import Permission
from app.infrastructure.database.session import get_db_session
from app.modules.analytics.schemas import (
    ComparePeriodsRequest,
    StatisticsRequest,
    TrendRequest,
)
from app.modules.analytics.service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.post("/statistics")
async def calculate_statistics(
    payload: StatisticsRequest,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.ANALYTICS_EXECUTE)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    service = AnalyticsService(session)
    result = await service.calculate_statistics(ctx.workspace_id, payload)
    return {
        "data": result,
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    }


@router.post("/compare")
async def compare_periods(
    payload: ComparePeriodsRequest,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.ANALYTICS_EXECUTE)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    service = AnalyticsService(session)
    result = await service.compare_periods(ctx.workspace_id, payload)
    return {
        "data": result,
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    }


@router.post("/trend")
async def calculate_trend(
    payload: TrendRequest,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.ANALYTICS_EXECUTE)),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    service = AnalyticsService(session)
    result = await service.calculate_trend(ctx.workspace_id, payload)
    return {
        "data": result,
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    }
