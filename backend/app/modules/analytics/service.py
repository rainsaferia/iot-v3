from dataclasses import asdict
from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.infrastructure.database.models.iot import Telemetry
from app.modules.analytics.engine import (
    compute_descriptive_statistics,
    compute_linear_trend,
    compute_period_comparison,
)
from app.modules.analytics.schemas import (
    ComparePeriodsRequest,
    StatisticsRequest,
    TrendRequest,
)


class AnalyticsService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def _fetch_numeric_points(
        self,
        workspace_id: UUID,
        device_id: UUID,
        metric: str,
        start: datetime,
        end: datetime,
    ) -> tuple[list[tuple[datetime, float]], str | None]:
        stmt = (
            select(Telemetry.recorded_at, Telemetry.value_numeric, Telemetry.unit)
            .where(
                Telemetry.workspace_id == workspace_id,
                Telemetry.device_id == device_id,
                Telemetry.metric_name == metric,
                Telemetry.recorded_at >= start,
                Telemetry.recorded_at <= end,
                Telemetry.quality == "valid",
                Telemetry.value_numeric.is_not(None),
            )
            .order_by(Telemetry.recorded_at.asc())
        )
        rows = (await self.session.execute(stmt)).all()
        points = [(r[0], float(r[1])) for r in rows]
        unit = next((r[2] for r in rows if r[2] is not None), None)
        return points, unit

    async def calculate_statistics(self, workspace_id: UUID, payload: StatisticsRequest) -> dict:
        points, unit = await self._fetch_numeric_points(
            workspace_id,
            payload.device_id,
            payload.metric,
            payload.time_range.start,
            payload.time_range.end,
        )
        try:
            result = compute_descriptive_statistics(
                values=[v for _, v in points],
                expected_samples=payload.expected_samples,
                unit=unit,
            )
        except ValueError as exc:
            raise AppError(
                code="INSUFFICIENT_TELEMETRY_DATA",
                message="No valid telemetry samples found for the requested period.",
                status_code=404,
            ) from exc
        return asdict(result)

    async def compare_periods(self, workspace_id: UUID, payload: ComparePeriodsRequest) -> dict:
        pts_a, unit_a = await self._fetch_numeric_points(
            workspace_id,
            payload.device_id,
            payload.metric,
            payload.period_a.start,
            payload.period_a.end,
        )
        pts_b, unit_b = await self._fetch_numeric_points(
            workspace_id,
            payload.device_id,
            payload.metric,
            payload.period_b.start,
            payload.period_b.end,
        )
        try:
            result = compute_period_comparison(
                values_a=[v for _, v in pts_a],
                values_b=[v for _, v in pts_b],
                aggregation=payload.aggregation,
                unit=unit_b or unit_a,
            )
        except ValueError as exc:
            raise AppError(
                code="INSUFFICIENT_TELEMETRY_DATA",
                message="Both periods must contain valid telemetry samples.",
                status_code=404,
            ) from exc
        return asdict(result)

    async def calculate_trend(self, workspace_id: UUID, payload: TrendRequest) -> dict:
        points, unit = await self._fetch_numeric_points(
            workspace_id,
            payload.device_id,
            payload.metric,
            payload.time_range.start,
            payload.time_range.end,
        )
        try:
            result = compute_linear_trend(points, unit=unit)
        except ValueError as exc:
            raise AppError(
                code="INSUFFICIENT_TELEMETRY_DATA",
                message="At least two distinct telemetry points are required for trend calculation.",
                status_code=404,
            ) from exc
        return asdict(result)
