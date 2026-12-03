from typing import Any, Literal, Protocol
from uuid import UUID

from pydantic import BaseModel, Field

from app.ai_harness.registry.tool_registry import ToolRegistry
from app.ai_harness.schemas.tool import ToolDefinition, ToolExecutionContext
from app.modules.analytics.schemas import TimeRangeInput
from app.modules.reporting.schemas import ReportExportRequest, ReportGenerateRequest


class MonitoringSummaryIn(BaseModel):
    time_range: TimeRangeInput | None = None


class MonitoringSummaryOut(BaseModel):
    total_devices: int
    online: int
    offline: int
    degraded: int
    stale: int


class AnalyticsResultIn(BaseModel):
    analysis_id: UUID


class AnalyticsResultOut(BaseModel):
    analysis_id: str
    metric: str
    result: dict[str, Any]


class AnomalySummaryIn(BaseModel):
    time_range: TimeRangeInput


class AnomalySummaryOut(BaseModel):
    total: int
    by_severity: dict[str, int]


class DeviceHealthSummaryIn(BaseModel):
    device_group: str | None = None


class DeviceHealthSummaryOut(BaseModel):
    total_devices: int
    healthy: int
    degraded: int
    unhealthy: int


class GenerateReportIn(BaseModel):
    report_type: str
    title: str
    period: TimeRangeInput
    sections: list[dict[str, Any]] = Field(default_factory=list)


class GenerateReportOut(BaseModel):
    report_id: str
    status: str
    sections: list[dict[str, Any]]


class ExportReportIn(BaseModel):
    report_id: UUID
    format: Literal["pdf", "csv", "xlsx"] = "csv"


class ExportReportOut(BaseModel):
    export_id: str
    status: str
    file_reference: str


class PreviewReportIn(BaseModel):
    report_id: UUID


class PreviewReportOut(BaseModel):
    report_id: str
    status: str
    sections: list[dict[str, Any]]


class ReportingServicePort(Protocol):
    async def get_monitoring_summary(self, workspace_id: UUID) -> dict[str, int]: ...
    async def get_analytics_result(self, workspace_id: UUID, analysis_id: UUID) -> dict[str, Any]: ...
    async def get_anomaly_summary(self, workspace_id: UUID, start: Any, end: Any) -> dict[str, Any]: ...
    async def generate_report_draft(
        self, workspace_id: UUID, user_id: UUID, payload: ReportGenerateRequest
    ) -> Any: ...
    async def export_report(
        self, workspace_id: UUID, user_id: UUID, report_id: UUID, payload: ReportExportRequest
    ) -> Any: ...
    async def get_report(self, workspace_id: UUID, report_id: UUID) -> Any: ...


def _as_dict(obj: Any) -> dict[str, Any]:
    return obj.model_dump(mode="json") if hasattr(obj, "model_dump") else dict(obj)


def register_reporting_tools(registry: ToolRegistry, reporting_service: ReportingServicePort) -> None:
    """Register all 7 AGT-005 Insight & Reporting tools (TOOL-004 §10)."""

    async def _get_monitoring_summary(data: MonitoringSummaryIn, ctx: ToolExecutionContext) -> dict:
        return await reporting_service.get_monitoring_summary(ctx.workspace_id)

    async def _get_analytics_results(data: AnalyticsResultIn, ctx: ToolExecutionContext) -> dict:
        return await reporting_service.get_analytics_result(ctx.workspace_id, data.analysis_id)

    async def _get_anomaly_summary(data: AnomalySummaryIn, ctx: ToolExecutionContext) -> dict:
        return await reporting_service.get_anomaly_summary(
            ctx.workspace_id, data.time_range.start, data.time_range.end
        )

    async def _get_device_health_summary(data: DeviceHealthSummaryIn, ctx: ToolExecutionContext) -> dict:
        summary = await reporting_service.get_monitoring_summary(ctx.workspace_id)
        return {
            "total_devices": summary["total_devices"],
            "healthy": summary["online"],
            "degraded": summary["degraded"] + summary["stale"],
            "unhealthy": summary["offline"],
        }

    async def _generate_report(data: GenerateReportIn, ctx: ToolExecutionContext) -> dict:
        rpt = _as_dict(
            await reporting_service.generate_report_draft(
                ctx.workspace_id,
                ctx.user_id,
                ReportGenerateRequest(
                    report_type=data.report_type,
                    title=data.title,
                    period=data.period,
                    sections=data.sections,
                ),
            )
        )
        return {
            "report_id": str(rpt["id"]),
            "status": rpt["status"],
            "sections": rpt["sections"],
        }

    async def _export_report(data: ExportReportIn, ctx: ToolExecutionContext) -> dict:
        exp = _as_dict(
            await reporting_service.export_report(
                ctx.workspace_id,
                ctx.user_id,
                data.report_id,
                ReportExportRequest(format=data.format),
            )
        )
        return {
            "export_id": str(exp["export_id"]),
            "status": exp["status"],
            "file_reference": exp["file_reference"],
        }

    async def _preview_report(data: PreviewReportIn, ctx: ToolExecutionContext) -> dict:
        rpt = _as_dict(await reporting_service.get_report(ctx.workspace_id, data.report_id))
        return {
            "report_id": str(rpt["id"]),
            "status": rpt["status"],
            "sections": rpt["sections"],
        }

    specs = [
        (
            "T-IR-001", "get_monitoring_summary", "Retrieve workspace device monitoring summary.",
            MonitoringSummaryIn, MonitoringSummaryOut, ["monitoring.read"], "LOW", 20, _get_monitoring_summary,
        ),
        (
            "T-IR-002", "get_analytics_results", "Retrieve saved deterministic analytics results.",
            AnalyticsResultIn, AnalyticsResultOut, ["analytics.read"], "LOW", 20, _get_analytics_results,
        ),
        (
            "T-IR-003", "get_anomaly_summary", "Retrieve anomaly count summary by severity.",
            AnomalySummaryIn, AnomalySummaryOut, ["anomaly.read"], "LOW", 20, _get_anomaly_summary,
        ),
        (
            "T-IR-004", "get_device_health_summary", "Retrieve device health summary.",
            DeviceHealthSummaryIn, DeviceHealthSummaryOut, ["device.read"], "LOW", 20, _get_device_health_summary,
        ),
        (
            "T-IR-005", "generate_report", "Create a structured report draft artifact.",
            GenerateReportIn, GenerateReportOut, ["report.create"], "MEDIUM", 30, _generate_report,
        ),
        (
            "T-IR-006", "export_report", "Export report to PDF, CSV, or XLSX.",
            ExportReportIn, ExportReportOut, ["report.export"], "MEDIUM", 30, _export_report,
        ),
        (
            "T-IR-007", "preview_report", "Preview report draft before export.",
            PreviewReportIn, PreviewReportOut, ["report.read"], "LOW", 20, _preview_report,
        ),
    ]
    for tid, name, desc, in_sch, out_sch, perms, risk, timeout, handler in specs:
        registry.register(
            ToolDefinition(
                tool_id=tid,
                name=name,
                description=desc,
                agent_access={"AGT-005"},
                input_schema=in_sch,  # type: ignore[arg-type]
                output_schema=out_sch,  # type: ignore[arg-type]
                required_permissions=perms,
                risk_level=risk,  # type: ignore[arg-type]
                requires_approval=False,
                timeout_seconds=timeout,
                idempotent=True,
                handler=handler,  # type: ignore[arg-type]
            )
        )
