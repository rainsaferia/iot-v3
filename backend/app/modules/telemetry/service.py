from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import func, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.infrastructure.database.models.iot import Device, Telemetry
from app.modules.telemetry.normalizer import normalize_telemetry_payload, parse_csv_telemetry
from app.modules.telemetry.schemas import (
    TelemetryAggregateItem,
    TelemetryIngestRequest,
    TelemetryPointOut,
)

INTERVAL_SQL_MAP: dict[str, str] = {
    "1m": "1 minute",
    "5m": "5 minutes",
    "15m": "15 minutes",
    "1h": "1 hour",
    "6h": "6 hours",
    "1d": "1 day",
}

AGG_SQL_MAP: dict[str, str] = {
    "avg": "AVG(value_numeric)",
    "min": "MIN(value_numeric)",
    "max": "MAX(value_numeric)",
    "sum": "SUM(value_numeric)",
    "count": "COUNT(value_numeric)",
}


class TelemetryService:
    def __init__(self, session: AsyncSession, ws_hub: Any = None) -> None:
        self.session = session
        self.ws_hub = ws_hub

    async def ingest_batch(
        self, workspace_id: UUID, payload: TelemetryIngestRequest
    ) -> dict[str, int]:
        codes = list({item.device_code for item in payload.items})
        res = await self.session.execute(
            select(Device).where(
                Device.workspace_id == workspace_id,
                Device.device_code.in_(codes),
                Device.deleted_at.is_(None),
            )
        )
        device_map = {d.device_code: d for d in res.scalars().all()}

        rows_to_insert: list[dict[str, Any]] = []
        touched_devices: dict[UUID, datetime] = {}
        quarantined = 0
        unknown_devices = 0
        now = datetime.now(UTC)

        for item in payload.items:
            device = device_map.get(item.device_code)
            if device is None:
                unknown_devices += 1
                continue

            normalized = normalize_telemetry_payload(
                metrics=item.metrics,
                units=item.units,
                timestamp=item.timestamp,
                source=payload.source,
                metadata=item.metadata,
                now=now,
            )
            for rec in normalized:
                if rec.quality == "quarantined":
                    quarantined += 1
                rows_to_insert.append(
                    {
                        "workspace_id": workspace_id,
                        "device_id": device.id,
                        "metric_name": rec.metric_name,
                        "value_numeric": rec.value_numeric,
                        "value_text": rec.value_text,
                        "unit": rec.unit,
                        "quality": rec.quality,
                        "source": rec.source,
                        "recorded_at": rec.recorded_at,
                        "raw_metadata": rec.raw_metadata,
                    }
                )
                prev = touched_devices.get(device.id)
                if prev is None or rec.recorded_at > prev:
                    touched_devices[device.id] = rec.recorded_at

            if self.ws_hub is not None and normalized:
                await self.ws_hub.broadcast(
                    workspace_id=workspace_id,
                    device_code=device.device_code,
                    payload={
                        "event": "telemetry.update",
                        "device_id": device.device_code,
                        "timestamp": normalized[0].recorded_at.isoformat(),
                        "metrics": item.metrics,
                        "units": item.units,
                    },
                )

        inserted = 0
        for start_idx in range(0, len(rows_to_insert), 500):
            chunk = rows_to_insert[start_idx : start_idx + 500]
            stmt = (
                insert(Telemetry)
                .values(chunk)
                .on_conflict_do_nothing(
                    index_elements=["workspace_id", "device_id", "metric_name", "recorded_at"]
                )
            )
            result = await self.session.execute(stmt)
            inserted += result.rowcount or 0

        for dev_id, latest_ts in touched_devices.items():
            await self.session.execute(
                update(Device)
                .where(Device.id == dev_id, Device.workspace_id == workspace_id)
                .values(last_seen_at=latest_ts, last_heartbeat_at=now)
            )

        await self.session.commit()
        return {
            "received": len(rows_to_insert),
            "inserted": inserted,
            "duplicates_skipped": max(0, len(rows_to_insert) - inserted),
            "quarantined": quarantined,
            "unknown_devices": unknown_devices,
        }

    async def import_csv(self, workspace_id: UUID, csv_bytes: bytes) -> dict[str, Any]:
        try:
            valid_rows, errors = parse_csv_telemetry(csv_bytes)
        except ValueError as exc:
            raise AppError(code="INVALID_CSV", message=str(exc), status_code=400) from exc

        if not valid_rows:
            return {
                "inserted": 0,
                "duplicates_skipped": 0,
                "invalid_rows": len(errors),
                "sample_errors": errors[:10],
            }

        items_payload = [
            {
                "device_code": r["device_code"],
                "timestamp": r["timestamp"],
                "metrics": {r["metric_name"]: r["value"]},
                "units": {r["metric_name"]: r["unit"]} if r["unit"] else {},
            }
            for r in valid_rows
        ]
        summary = await self.ingest_batch(
            workspace_id,
            TelemetryIngestRequest.model_validate({"source": "rest_api", "items": items_payload}),
        )
        return {
            "inserted": summary["inserted"],
            "duplicates_skipped": summary["duplicates_skipped"],
            "invalid_rows": len(errors),
            "sample_errors": errors[:10],
        }

    async def query(
        self,
        workspace_id: UUID,
        device_ids: list[UUID],
        metric: str,
        start: datetime,
        end: datetime,
        limit: int = 500,
        offset: int = 0,
    ) -> tuple[list[TelemetryPointOut], int]:
        if start >= end:
            raise AppError(
                code="INVALID_TIME_RANGE",
                message="start must be earlier than end.",
                status_code=400,
            )

        filters = [
            Telemetry.workspace_id == workspace_id,
            Telemetry.device_id.in_(device_ids),
            Telemetry.metric_name == metric,
            Telemetry.recorded_at >= start,
            Telemetry.recorded_at <= end,
            Telemetry.quality == "valid",
        ]
        total = (
            await self.session.execute(select(func.count()).select_from(Telemetry).where(*filters))
        ).scalar_one()

        stmt = (
            select(Telemetry)
            .where(*filters)
            .order_by(Telemetry.recorded_at.asc())
            .limit(limit)
            .offset(offset)
        )
        rows = (await self.session.execute(stmt)).scalars().all()
        items = [
            TelemetryPointOut(
                timestamp=r.recorded_at,
                device_id=r.device_id,
                metric=r.metric_name,
                value=r.value_numeric if r.value_numeric is not None else r.value_text,
                unit=r.unit,
                quality=r.quality,
            )
            for r in rows
        ]
        return items, total

    async def aggregate(
        self,
        workspace_id: UUID,
        device_id: UUID,
        metric: str,
        start: datetime,
        end: datetime,
        interval: str = "1h",
        aggregation: str = "avg",
    ) -> list[TelemetryAggregateItem]:
        if start >= end:
            raise AppError(
                code="INVALID_TIME_RANGE",
                message="start must be earlier than end.",
                status_code=400,
            )
        pg_interval = INTERVAL_SQL_MAP.get(interval)
        agg_expr = AGG_SQL_MAP.get(aggregation)
        if pg_interval is None or agg_expr is None:
            raise AppError(
                code="INVALID_AGGREGATION",
                message="Unsupported interval or aggregation method.",
                status_code=400,
            )

        sql = text(
            f"""
            SELECT
                date_bin(
                    CAST(:pg_interval AS interval),
                    recorded_at,
                    TIMESTAMPTZ '2000-01-01 00:00:00+00'
                ) AS bucket,
                {agg_expr} AS agg_value,
                COUNT(value_numeric) AS sample_count
            FROM telemetry
            WHERE workspace_id = :workspace_id
              AND device_id = :device_id
              AND metric_name = :metric
              AND recorded_at >= :start_ts
              AND recorded_at <= :end_ts
              AND quality = 'valid'
              AND value_numeric IS NOT NULL
            GROUP BY bucket
            ORDER BY bucket ASC
            """
        )
        rows = (
            await self.session.execute(
                sql,
                {
                    "pg_interval": pg_interval,
                    "workspace_id": workspace_id,
                    "device_id": device_id,
                    "metric": metric,
                    "start_ts": start,
                    "end_ts": end,
                },
            )
        ).fetchall()

        return [
            TelemetryAggregateItem(
                timestamp=row[0],
                value=round(float(row[1]), 4),
                sample_count=int(row[2]),
            )
            for row in rows
            if row[1] is not None
        ]
