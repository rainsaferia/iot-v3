from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models.iot import Device, DeviceEvent

_EVENT_TYPE_BY_STATUS: dict[str, tuple[str, str]] = {
    "ONLINE": ("DEVICE_ONLINE", "INFO"),
    "OFFLINE": ("DEVICE_OFFLINE", "HIGH"),
    "STALE": ("STALE_TELEMETRY", "MEDIUM"),
    "UNKNOWN": ("DEVICE_UNKNOWN", "INFO"),
}


@dataclass(frozen=True)
class DeviceStatusDecision:
    status: str
    reason: str | None


def evaluate_device_status(
    now: datetime,
    last_heartbeat_at: datetime | None,
    last_seen_at: datetime | None,
    heartbeat_interval_seconds: int = 60,
    expected_reporting_seconds: int = 300,
) -> DeviceStatusDecision:
    """Deterministically evaluate device ONLINE / OFFLINE / STALE / UNKNOWN status."""
    ref_now = now.astimezone(UTC)
    if last_heartbeat_at is None and last_seen_at is None:
        return DeviceStatusDecision(status="UNKNOWN", reason="NO_DATA_RECEIVED")

    if last_heartbeat_at is None:
        return DeviceStatusDecision(status="OFFLINE", reason="HEARTBEAT_TIMEOUT")

    hb_elapsed = (ref_now - last_heartbeat_at.astimezone(UTC)).total_seconds()
    if hb_elapsed > 2 * heartbeat_interval_seconds:
        return DeviceStatusDecision(status="OFFLINE", reason="HEARTBEAT_TIMEOUT")

    if last_seen_at is None:
        return DeviceStatusDecision(status="STALE", reason="TELEMETRY_STALE")

    tel_elapsed = (ref_now - last_seen_at.astimezone(UTC)).total_seconds()
    if tel_elapsed > expected_reporting_seconds:
        return DeviceStatusDecision(status="STALE", reason="TELEMETRY_STALE")

    return DeviceStatusDecision(status="ONLINE", reason=None)


async def run_heartbeat_sweep(session: AsyncSession, now: datetime | None = None) -> int:
    """Evaluate all active devices and record DeviceEvent on status transitions."""
    ref_now = (now or datetime.now(UTC)).astimezone(UTC)
    res = await session.execute(select(Device).where(Device.deleted_at.is_(None)))
    devices = res.scalars().all()

    transitioned = 0
    for device in devices:
        decision = evaluate_device_status(
            now=ref_now,
            last_heartbeat_at=device.last_heartbeat_at,
            last_seen_at=device.last_seen_at,
            heartbeat_interval_seconds=device.heartbeat_interval_seconds,
            expected_reporting_seconds=device.expected_reporting_seconds,
        )
        if decision.status != device.status or decision.reason != device.status_reason:
            prev_status = device.status
            device.status = decision.status
            device.status_reason = decision.reason
            event_type, severity = _EVENT_TYPE_BY_STATUS.get(
                decision.status, ("STATUS_CHANGED", "INFO")
            )
            session.add(
                DeviceEvent(
                    workspace_id=device.workspace_id,
                    device_id=device.id,
                    event_type=event_type,
                    severity=severity,
                    description=f"Status changed from {prev_status} to {decision.status}",
                    details={"previous_status": prev_status, "reason": decision.reason},
                    occurred_at=ref_now,
                )
            )
            transitioned += 1

    if transitioned:
        await session.commit()
    return transitioned
