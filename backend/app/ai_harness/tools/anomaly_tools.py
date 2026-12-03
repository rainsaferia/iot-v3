from datetime import datetime, timedelta
from typing import Any, Protocol
from uuid import UUID

from pydantic import BaseModel, Field

from app.ai_harness.registry.tool_registry import ToolRegistry
from app.ai_harness.schemas.tool import ToolDefinition, ToolExecutionContext
from app.modules.analytics.schemas import TimeRangeInput
from app.modules.anomalies.schemas import AnomalyDetectRequest


class GetRulesIn(BaseModel):
    device_id: UUID | None = None
    metric: str | None = None


class GetRulesOut(BaseModel):
    rules: list[dict[str, Any]]


class RunThresholdIn(BaseModel):
    device_id: UUID
    metric: str
    time_range: TimeRangeInput
    lower_bound: float | None = None
    upper_bound: float | None = None


class RunZScoreIn(BaseModel):
    device_id: UUID
    metric: str
    time_range: TimeRangeInput
    zscore_threshold: float = Field(default=3.0, ge=1.0, le=10.0)


class RunIQRIn(BaseModel):
    device_id: UUID
    metric: str
    time_range: TimeRangeInput
    multiplier: float = Field(default=1.5, ge=0.5, le=5.0)


class DetectionOut(BaseModel):
    anomaly_count: int
    method: str
    items: list[dict[str, Any]]


class GetAnomalyHistoryIn(BaseModel):
    device_id: UUID | None = None
    severity: str | None = None
    time_range: TimeRangeInput | None = None


class GetAnomalyHistoryOut(BaseModel):
    items: list[dict[str, Any]]


class GetAnomalyEvidenceIn(BaseModel):
    anomaly_id: UUID


class GetAnomalyEvidenceOut(BaseModel):
    anomaly_id: str
    method: str
    actual_value: float
    expected_range: dict[str, Any] | None = None
    severity: str
    evidence: dict[str, Any] = Field(default_factory=dict)


class GetTelemetryWindowIn(BaseModel):
    device_id: UUID
    metric: str
    center_time: datetime
    before_seconds: int = Field(default=300, ge=1, le=3600)
    after_seconds: int = Field(default=300, ge=1, le=3600)


class GetTelemetryWindowOut(BaseModel):
    items: list[dict[str, Any]]
    sample_count: int


class AnomalyServicePort(Protocol):
    async def list_rules(self, workspace_id: UUID, **kwargs: Any) -> list[Any]: ...
    async def run_detection(self, workspace_id: UUID, payload: AnomalyDetectRequest) -> dict[str, Any]: ...
    async def list_anomalies(self, workspace_id: UUID, **kwargs: Any) -> list[Any]: ...
    async def get_anomaly_evidence(self, workspace_id: UUID, anomaly_id: UUID) -> dict[str, Any]: ...


class TelemetryWindowPort(Protocol):
    async def query(self, **kwargs: Any) -> tuple[list[Any], int]: ...


def _as_dict(obj: Any) -> dict[str, Any]:
    return obj.model_dump(mode="json") if hasattr(obj, "model_dump") else dict(obj)


def register_anomaly_tools(
    registry: ToolRegistry,
    anomaly_service: AnomalyServicePort,
    telemetry_service: TelemetryWindowPort,
) -> None:
    """Register all 7 AGT-004 Anomaly Detection tools (TOOL-004 §9)."""

    async def _get_rules(data: GetRulesIn, ctx: ToolExecutionContext) -> dict:
        rules = await anomaly_service.list_rules(
            ctx.workspace_id, device_id=data.device_id, metric=data.metric
        )
        return {"rules": [_as_dict(r) for r in rules]}

    async def _run_threshold(data: RunThresholdIn, ctx: ToolExecutionContext) -> dict:
        req = AnomalyDetectRequest(
            device_id=data.device_id,
            metric=data.metric,
            time_range=data.time_range,
            method="threshold",
            lower_bound=data.lower_bound,
            upper_bound=data.upper_bound,
        )
        return await anomaly_service.run_detection(ctx.workspace_id, req)

    async def _run_zscore(data: RunZScoreIn, ctx: ToolExecutionContext) -> dict:
        req = AnomalyDetectRequest(
            device_id=data.device_id,
            metric=data.metric,
            time_range=data.time_range,
            method="zscore",
            zscore_threshold=data.zscore_threshold,
        )
        return await anomaly_service.run_detection(ctx.workspace_id, req)

    async def _run_iqr(data: RunIQRIn, ctx: ToolExecutionContext) -> dict:
        req = AnomalyDetectRequest(
            device_id=data.device_id,
            metric=data.metric,
            time_range=data.time_range,
            method="iqr",
            iqr_multiplier=data.multiplier,
        )
        return await anomaly_service.run_detection(ctx.workspace_id, req)

    async def _get_history(data: GetAnomalyHistoryIn, ctx: ToolExecutionContext) -> dict:
        items = await anomaly_service.list_anomalies(
            ctx.workspace_id,
            device_id=data.device_id,
            severity=data.severity,
            start=data.time_range.start if data.time_range else None,
            end=data.time_range.end if data.time_range else None,
        )
        return {"items": [_as_dict(i) for i in items]}

    async def _get_evidence(data: GetAnomalyEvidenceIn, ctx: ToolExecutionContext) -> dict:
        return await anomaly_service.get_anomaly_evidence(ctx.workspace_id, data.anomaly_id)

    async def _get_window(data: GetTelemetryWindowIn, ctx: ToolExecutionContext) -> dict:
        start = data.center_time - timedelta(seconds=data.before_seconds)
        end = data.center_time + timedelta(seconds=data.after_seconds)
        items, _ = await telemetry_service.query(
            workspace_id=ctx.workspace_id,
            device_ids=[data.device_id],
            metric=data.metric,
            start=start,
            end=end,
            limit=500,
            offset=0,
        )
        serialized = [_as_dict(i) for i in items]
        return {"items": serialized, "sample_count": len(serialized)}

    specs = [
        (
            "T-AD-001", "get_detection_rules", "Retrieve configured anomaly detection rules.",
            GetRulesIn, GetRulesOut, ["anomaly.read"], _get_rules,
        ),
        (
            "T-AD-002", "run_threshold_detection", "Execute deterministic threshold anomaly detection.",
            RunThresholdIn, DetectionOut, ["anomaly.execute"], _run_threshold,
        ),
        (
            "T-AD-003", "run_zscore_detection", "Execute statistical Z-score anomaly detection.",
            RunZScoreIn, DetectionOut, ["anomaly.execute"], _run_zscore,
        ),
        (
            "T-AD-004", "run_iqr_detection", "Execute IQR statistical outlier detection.",
            RunIQRIn, DetectionOut, ["anomaly.execute"], _run_iqr,
        ),
        (
            "T-AD-005", "get_anomaly_history", "Retrieve historical anomaly records.",
            GetAnomalyHistoryIn, GetAnomalyHistoryOut, ["anomaly.read"], _get_history,
        ),
        (
            "T-AD-006", "get_anomaly_evidence", "Retrieve supporting evidence for an anomaly.",
            GetAnomalyEvidenceIn, GetAnomalyEvidenceOut, ["anomaly.read"], _get_evidence,
        ),
        (
            "T-AD-007", "get_telemetry_window", "Retrieve telemetry window around an anomaly timestamp.",
            GetTelemetryWindowIn, GetTelemetryWindowOut, ["telemetry.read"], _get_window,
        ),
    ]
    for tid, name, desc, in_sch, out_sch, perms, handler in specs:
        registry.register(
            ToolDefinition(
                tool_id=tid,
                name=name,
                description=desc,
                agent_access={"AGT-004"},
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
