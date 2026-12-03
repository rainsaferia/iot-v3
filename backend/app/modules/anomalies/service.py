from dataclasses import asdict
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.infrastructure.database.models.analytics import Anomaly, DetectionRule
from app.infrastructure.database.models.iot import Telemetry
from app.modules.anomalies.engine import (
    detect_iqr,
    detect_moving_average,
    detect_threshold,
    detect_zscore,
)
from app.modules.anomalies.schemas import (
    AnomalyDetectRequest,
    AnomalyOut,
    DetectionRuleCreateRequest,
    DetectionRuleOut,
)


class AnomalyService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_rules(
        self,
        workspace_id: UUID,
        device_id: UUID | None = None,
        metric: str | None = None,
    ) -> list[DetectionRuleOut]:
        filters = [DetectionRule.workspace_id == workspace_id, DetectionRule.enabled.is_(True)]
        if device_id:
            filters.append(DetectionRule.device_id == device_id)
        if metric:
            filters.append(DetectionRule.metric_name == metric)
        rows = (await self.session.execute(select(DetectionRule).where(*filters))).scalars().all()
        return [
            DetectionRuleOut(
                id=r.id,
                workspace_id=r.workspace_id,
                device_id=r.device_id,
                metric_name=r.metric_name,
                method=r.method,
                params=r.params,
                severity_map=r.severity_map,
                enabled=r.enabled,
                created_at=r.created_at,
            )
            for r in rows
        ]

    async def create_rule(
        self, workspace_id: UUID, user_id: UUID, payload: DetectionRuleCreateRequest
    ) -> DetectionRuleOut:
        rule = DetectionRule(
            workspace_id=workspace_id,
            device_id=payload.device_id,
            metric_name=payload.metric_name,
            method=payload.method,
            params=payload.params,
            severity_map=payload.severity_map,
            created_by=user_id,
        )
        self.session.add(rule)
        await self.session.commit()
        await self.session.refresh(rule)
        return DetectionRuleOut(
            id=rule.id,
            workspace_id=rule.workspace_id,
            device_id=rule.device_id,
            metric_name=rule.metric_name,
            method=rule.method,
            params=rule.params,
            severity_map=rule.severity_map,
            enabled=rule.enabled,
            created_at=rule.created_at,
        )

    async def list_anomalies(
        self,
        workspace_id: UUID,
        device_id: UUID | None = None,
        severity: str | None = None,
        start: datetime | None = None,
        end: datetime | None = None,
        limit: int = 100,
    ) -> list[AnomalyOut]:
        filters = [Anomaly.workspace_id == workspace_id]
        if device_id:
            filters.append(Anomaly.device_id == device_id)
        if severity:
            filters.append(Anomaly.severity == severity.upper())
        if start:
            filters.append(Anomaly.detected_at >= start)
        if end:
            filters.append(Anomaly.detected_at <= end)
        rows = (
            await self.session.execute(
                select(Anomaly).where(*filters).order_by(Anomaly.detected_at.desc()).limit(limit)
            )
        ).scalars().all()
        return [
            AnomalyOut(
                id=a.id,
                workspace_id=a.workspace_id,
                device_id=a.device_id,
                metric_name=a.metric_name,
                method=a.method,
                actual_value=a.actual_value,
                expected_range=a.expected_range,
                score=a.score,
                confidence=a.confidence,
                severity=a.severity,
                evidence=a.evidence,
                detected_at=a.detected_at,
            )
            for a in rows
        ]

    async def get_anomaly_evidence(self, workspace_id: UUID, anomaly_id: UUID) -> dict[str, Any]:
        row = (
            await self.session.execute(
                select(Anomaly).where(Anomaly.workspace_id == workspace_id, Anomaly.id == anomaly_id)
            )
        ).scalar_one_or_none()
        if row is None:
            raise AppError(code="RESOURCE_NOT_FOUND", message="Anomaly not found.", status_code=404)
        return {
            "anomaly_id": str(row.id),
            "method": row.method,
            "actual_value": row.actual_value,
            "expected_range": row.expected_range,
            "severity": row.severity,
            "evidence": row.evidence,
            "detected_at": row.detected_at.isoformat(),
        }

    async def run_detection(self, workspace_id: UUID, payload: AnomalyDetectRequest) -> dict[str, Any]:
        rows = (
            await self.session.execute(
                select(Telemetry.recorded_at, Telemetry.value_numeric)
                .where(
                    Telemetry.workspace_id == workspace_id,
                    Telemetry.device_id == payload.device_id,
                    Telemetry.metric_name == payload.metric,
                    Telemetry.recorded_at >= payload.time_range.start,
                    Telemetry.recorded_at <= payload.time_range.end,
                    Telemetry.quality == "valid",
                    Telemetry.value_numeric.is_not(None),
                )
                .order_by(Telemetry.recorded_at.asc())
            )
        ).all()
        points = [(r[0], float(r[1])) for r in rows]
        if not points:
            return {"anomaly_count": 0, "method": payload.method, "items": []}

        try:
            if payload.method == "threshold":
                detected = detect_threshold(
                    points, lower_bound=payload.lower_bound, upper_bound=payload.upper_bound
                )
            elif payload.method == "moving_average":
                detected = detect_moving_average(
                    points,
                    window_size=payload.window_size,
                    deviation_threshold=payload.deviation_threshold,
                )
            elif payload.method == "zscore":
                detected = detect_zscore(points, zscore_threshold=payload.zscore_threshold)
            elif payload.method == "iqr":
                _, _, detected = detect_iqr(points, multiplier=payload.iqr_multiplier)
            else:
                raise ValueError(f"Unsupported detection method: {payload.method}")
        except ValueError as exc:
            raise AppError(code="INVALID_DETECTION_PARAMS", message=str(exc), status_code=400) from exc

        return {
            "anomaly_count": len(detected),
            "method": payload.method,
            "items": [asdict(item) for item in detected],
        }
