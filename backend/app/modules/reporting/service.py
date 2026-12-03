from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.infrastructure.database.models.analytics import (
    AnalyticsResult,
    Anomaly,
    Report,
    ReportExport,
)
from app.infrastructure.database.models.iot import Device
from app.modules.reporting.exporter import (
    MIME_TYPES,
    ManagedExportStore,
    render_report_export,
)
from app.modules.reporting.schemas import (
    ReportExportOut,
    ReportExportRequest,
    ReportGenerateRequest,
    ReportOut,
)


class ReportingService:
    def __init__(
        self, session: AsyncSession, export_store: ManagedExportStore | None = None
    ) -> None:
        self.session = session
        self.export_store = export_store or ManagedExportStore()

    async def list_reports(self, workspace_id: UUID, limit: int = 50) -> list[ReportOut]:
        rows = (
            await self.session.execute(
                select(Report)
                .where(Report.workspace_id == workspace_id)
                .order_by(Report.created_at.desc())
                .limit(limit)
            )
        ).scalars().all()
        return [
            ReportOut(
                id=r.id,
                workspace_id=r.workspace_id,
                report_type=r.report_type,
                title=r.title,
                period_start=r.period_start,
                period_end=r.period_end,
                status=r.status,
                sections=r.sections,
                evidence_references=r.evidence_references,
                created_at=r.created_at,
            )
            for r in rows
        ]

    async def get_report(self, workspace_id: UUID, report_id: UUID) -> ReportOut:
        row = (
            await self.session.execute(
                select(Report).where(Report.workspace_id == workspace_id, Report.id == report_id)
            )
        ).scalar_one_or_none()
        if row is None:
            raise AppError(code="RESOURCE_NOT_FOUND", message="Report not found.", status_code=404)
        return ReportOut(
            id=row.id,
            workspace_id=row.workspace_id,
            report_type=row.report_type,
            title=row.title,
            period_start=row.period_start,
            period_end=row.period_end,
            status=row.status,
            sections=row.sections,
            evidence_references=row.evidence_references,
            created_at=row.created_at,
        )

    async def generate_report_draft(
        self, workspace_id: UUID, user_id: UUID, payload: ReportGenerateRequest
    ) -> ReportOut:
        report = Report(
            workspace_id=workspace_id,
            report_type=payload.report_type,
            title=payload.title,
            period_start=payload.period.start,
            period_end=payload.period.end,
            status="DRAFT",
            sections=payload.sections,
            evidence_references=payload.evidence_references,
            created_by=user_id,
        )
        self.session.add(report)
        await self.session.commit()
        await self.session.refresh(report)
        return await self.get_report(workspace_id, report.id)

    async def export_report(
        self,
        workspace_id: UUID,
        user_id: UUID,
        report_id: UUID,
        payload: ReportExportRequest,
    ) -> ReportExportOut:
        report = await self.get_report(workspace_id, report_id)
        export_id = uuid4()
        content, _ = render_report_export(report.title, report.sections, payload.format)
        file_ref = self.export_store.save_export(workspace_id, export_id, payload.format, content)
        expires_at = datetime.now(UTC) + timedelta(days=7)

        exp = ReportExport(
            id=export_id,
            workspace_id=workspace_id,
            report_id=report.id,
            format=payload.format,
            status="READY",
            file_reference=file_ref,
            file_size_bytes=len(content),
            expires_at=expires_at,
            created_by=user_id,
        )
        self.session.add(exp)
        await self.session.commit()
        return ReportExportOut(
            export_id=exp.id,
            report_id=exp.report_id,
            format=exp.format,
            status=exp.status,
            file_reference=file_ref,
            expires_at=exp.expires_at,
        )

    async def get_export_file(
        self, workspace_id: UUID, export_id: UUID
    ) -> tuple[bytes, str, str]:
        exp = (
            await self.session.execute(
                select(ReportExport).where(
                    ReportExport.workspace_id == workspace_id, ReportExport.id == export_id
                )
            )
        ).scalar_one_or_none()
        if exp is None:
            raise AppError(code="RESOURCE_NOT_FOUND", message="Export not found.", status_code=404)
        content = self.export_store.read_export(workspace_id, export_id, exp.format)
        return content, MIME_TYPES[exp.format], f"report-{export_id}.{exp.format}"

    async def get_monitoring_summary(self, workspace_id: UUID) -> dict[str, int]:
        rows = (
            await self.session.execute(
                select(Device.status, func.count())
                .where(Device.workspace_id == workspace_id, Device.deleted_at.is_(None))
                .group_by(Device.status)
            )
        ).all()
        counts = {status: int(cnt) for status, cnt in rows}
        return {
            "total_devices": sum(counts.values()),
            "online": counts.get("ONLINE", 0),
            "offline": counts.get("OFFLINE", 0),
            "degraded": counts.get("DEGRADED", 0),
            "stale": counts.get("STALE", 0),
        }

    async def get_anomaly_summary(
        self, workspace_id: UUID, start: datetime, end: datetime
    ) -> dict[str, Any]:
        rows = (
            await self.session.execute(
                select(Anomaly.severity, func.count())
                .where(
                    Anomaly.workspace_id == workspace_id,
                    Anomaly.detected_at >= start,
                    Anomaly.detected_at <= end,
                )
                .group_by(Anomaly.severity)
            )
        ).all()
        by_sev = {sev: int(cnt) for sev, cnt in rows}
        return {"total": sum(by_sev.values()), "by_severity": by_sev}

    async def get_analytics_result(self, workspace_id: UUID, analysis_id: UUID) -> dict[str, Any]:
        row = (
            await self.session.execute(
                select(AnalyticsResult).where(
                    AnalyticsResult.workspace_id == workspace_id,
                    AnalyticsResult.id == analysis_id,
                )
            )
        ).scalar_one_or_none()
        if row is None:
            raise AppError(code="RESOURCE_NOT_FOUND", message="Analysis result not found.", status_code=404)
        return {
            "analysis_id": str(row.id),
            "metric": row.metric_name,
            "result": row.result_payload,
        }
