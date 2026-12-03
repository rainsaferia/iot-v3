from datetime import UTC, datetime
from typing import Any, Literal, Protocol
from uuid import UUID

from pydantic import BaseModel, Field

from app.ai_harness.registry.tool_registry import ToolRegistry
from app.ai_harness.schemas.tool import ToolDefinition, ToolExecutionContext
from app.modules.analytics.engine import build_echarts_series


class TimeRangeArg(BaseModel):
    start: datetime
    end: datetime


class QueryTelemetryIn(BaseModel):
    device_ids: list[UUID] = Field(min_length=1, max_length=20)
    metric: str = Field(min_length=1, max_length=100)
    time_range: TimeRangeArg
    limit: int = Field(default=100, ge=1, le=500)
    offset: int = Field(default=0, ge=0)


class QueryTelemetryOut(BaseModel):
    items: list[dict[str, Any]]
    total: int
    truncated: bool


class AggregateTelemetryIn(BaseModel):
    device_id: UUID
    metric: str
    time_range: TimeRangeArg
    interval: Literal["1m", "5m", "15m", "1h", "6h", "1d"] = "1h"
    aggregation: Literal["avg", "min", "max", "sum", "count"] = "avg"


class AggregateTelemetryOut(BaseModel):
    metric: str
    interval: str
    items: list[dict[str, Any]]


class CalculateStatisticsIn(BaseModel):
    device_id: UUID
    metric: str
    time_range: TimeRangeArg
    expected_samples: int | None = None


class CalculateStatisticsOut(BaseModel):
    mean: float
    min: float
    max: float
    stddev: float
    median: float
    sample_count: int
    missing_count: int
    completeness_percent: float
    unit: str | None = None


class ComparePeriodsIn(BaseModel):
    device_id: UUID
    metric: str
    period_a: TimeRangeArg
    period_b: TimeRangeArg
    aggregation: Literal["avg", "sum", "min", "max", "count"] = "avg"


class ComparePeriodsOut(BaseModel):
    period_a_value: float
    period_b_value: float
    absolute_change: float
    percentage_change: float | None = None
    unit: str | None = None


class CalculateTrendIn(BaseModel):
    device_id: UUID
    metric: str
    time_range: TimeRangeArg


class CalculateTrendOut(BaseModel):
    direction: str
    slope: float
    r_squared: float
    sample_count: int
    unit: str | None = None


class GetDeviceMetadataIn(BaseModel):
    device_id: UUID


class GetDeviceMetadataOut(BaseModel):
    device_id: str
    device_code: str
    name: str
    device_type: str
    location: str | None = None
    available_metrics: list[dict[str, Any]] = Field(default_factory=list)


class GenerateChartDataIn(BaseModel):
    device_id: UUID
    metric: str
    time_range: TimeRangeArg
    chart_type: Literal["line", "area", "bar"] = "line"
    interval: Literal["1m", "5m", "15m", "1h", "6h", "1d"] = "1h"


class GenerateChartDataOut(BaseModel):
    chart_type: str
    x_key: str
    series: list[dict[str, Any]]


class TelemetryServicePort(Protocol):
    async def query(self, **kwargs: Any) -> tuple[list[Any], int]: ...
    async def aggregate(self, **kwargs: Any) -> list[Any]: ...


class AnalyticsServicePort(Protocol):
    async def calculate_statistics(self, workspace_id: UUID, payload: Any) -> dict[str, Any]: ...
    async def compare_periods(self, workspace_id: UUID, payload: Any) -> dict[str, Any]: ...
    async def calculate_trend(self, workspace_id: UUID, payload: Any) -> dict[str, Any]: ...


class DeviceMetadataPort(Protocol):
    async def get_device(self, workspace_id: UUID, device_id: UUID) -> Any: ...


def register_analytics_tools(
    registry: ToolRegistry,
    telemetry_service: TelemetryServicePort,
    analytics_service: AnalyticsServicePort,
    device_service: DeviceMetadataPort,
) -> None:
    """Register all 7 AGT-002 Data Analyst read-only tools (TOOL-004 §7)."""

    async def _query_telemetry(data: QueryTelemetryIn, ctx: ToolExecutionContext) -> dict:
        items, total = await telemetry_service.query(
            workspace_id=ctx.workspace_id,
            device_ids=data.device_ids,
            metric=data.metric,
            start=data.time_range.start,
            end=data.time_range.end,
            limit=data.limit,
            offset=data.offset,
        )
        serialized = [i.model_dump(mode="json") if hasattr(i, "model_dump") else dict(i) for i in items]
        return {"items": serialized, "total": total, "truncated": total > data.offset + len(serialized)}

    async def _aggregate_telemetry(data: AggregateTelemetryIn, ctx: ToolExecutionContext) -> dict:
        items = await telemetry_service.aggregate(
            workspace_id=ctx.workspace_id,
            device_id=data.device_id,
            metric=data.metric,
            start=data.time_range.start,
            end=data.time_range.end,
            interval=data.interval,
            aggregation=data.aggregation,
        )
        serialized = [i.model_dump(mode="json") if hasattr(i, "model_dump") else dict(i) for i in items]
        return {"metric": data.metric, "interval": data.interval, "items": serialized}

    async def _calculate_statistics(data: CalculateStatisticsIn, ctx: ToolExecutionContext) -> dict:
        return await analytics_service.calculate_statistics(ctx.workspace_id, data)

    async def _compare_periods(data: ComparePeriodsIn, ctx: ToolExecutionContext) -> dict:
        return await analytics_service.compare_periods(ctx.workspace_id, data)

    async def _calculate_trend(data: CalculateTrendIn, ctx: ToolExecutionContext) -> dict:
        return await analytics_service.calculate_trend(ctx.workspace_id, data)

    async def _get_device_metadata(data: GetDeviceMetadataIn, ctx: ToolExecutionContext) -> dict:
        dev = await device_service.get_device(ctx.workspace_id, data.device_id)
        d = dev.model_dump(mode="json") if hasattr(dev, "model_dump") else dict(dev)
        return {
            "device_id": str(d["id"]),
            "device_code": d["device_code"],
            "name": d["name"],
            "device_type": d["device_type"],
            "location": d.get("location"),
            "available_metrics": d.get("available_metrics", []),
        }

    async def _generate_chart_data(data: GenerateChartDataIn, ctx: ToolExecutionContext) -> dict:
        items = await telemetry_service.aggregate(
            workspace_id=ctx.workspace_id,
            device_id=data.device_id,
            metric=data.metric,
            start=data.time_range.start,
            end=data.time_range.end,
            interval=data.interval,
            aggregation="avg",
        )
        points = [
            (
                i.timestamp
                if hasattr(i, "timestamp")
                else datetime.fromisoformat(str(i["timestamp"])).astimezone(UTC),
                float(i.value if hasattr(i, "value") else i["value"]),
            )
            for i in items
        ]
        return build_echarts_series(data.metric, None, points, chart_type=data.chart_type)

    specs = [
        (
            "T-DA-001", "query_telemetry", "Retrieve authorized IoT telemetry data.",
            QueryTelemetryIn, QueryTelemetryOut, ["telemetry.read"], _query_telemetry,
        ),
        (
            "T-DA-002", "aggregate_telemetry", "Aggregate telemetry by time interval.",
            AggregateTelemetryIn, AggregateTelemetryOut, ["telemetry.read"], _aggregate_telemetry,
        ),
        (
            "T-DA-003", "calculate_statistics", "Compute descriptive statistics deterministically.",
            CalculateStatisticsIn, CalculateStatisticsOut, ["analytics.execute"], _calculate_statistics,
        ),
        (
            "T-DA-004", "compare_periods", "Compare telemetry across two time windows.",
            ComparePeriodsIn, ComparePeriodsOut, ["analytics.execute"], _compare_periods,
        ),
        (
            "T-DA-005", "calculate_trend", "Compute linear trend over time range.",
            CalculateTrendIn, CalculateTrendOut, ["analytics.execute"], _calculate_trend,
        ),
        (
            "T-DA-006", "get_device_metadata", "Retrieve device metadata and metric units.",
            GetDeviceMetadataIn, GetDeviceMetadataOut, ["device.read"], _get_device_metadata,
        ),
        (
            "T-DA-007", "generate_chart_data", "Format telemetry series for Apache ECharts.",
            GenerateChartDataIn, GenerateChartDataOut, ["analytics.execute"], _generate_chart_data,
        ),
    ]
    for tid, name, desc, in_sch, out_sch, perms, handler in specs:
        registry.register(
            ToolDefinition(
                tool_id=tid,
                name=name,
                description=desc,
                agent_access={"AGT-002"},
                input_schema=in_sch,  # type: ignore[arg-type]
                output_schema=out_sch,  # type: ignore[arg-type]
                required_permissions=perms,
                risk_level="LOW",
                requires_approval=False,
                timeout_seconds=20,
                idempotent=True,
                handler=handler,  # type: ignore[arg-type]
            )
        )
