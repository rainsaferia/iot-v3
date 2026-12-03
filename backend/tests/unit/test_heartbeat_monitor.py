from datetime import UTC, datetime, timedelta

from app.workers.heartbeat_monitor import evaluate_device_status


def test_evaluate_device_status_transitions_and_boundaries():
    now = datetime(2026, 12, 3, 12, 0, 0, tzinfo=UTC)

    # Never seen -> UNKNOWN
    unknown = evaluate_device_status(now, None, None, 60, 300)
    assert unknown.status == "UNKNOWN"
    assert unknown.reason == "NO_DATA_RECEIVED"

    # Fresh heartbeat & telemetry -> ONLINE
    online = evaluate_device_status(
        now,
        last_heartbeat_at=now - timedelta(seconds=30),
        last_seen_at=now - timedelta(seconds=120),
        heartbeat_interval_seconds=60,
        expected_reporting_seconds=300,
    )
    assert online.status == "ONLINE"
    assert online.reason is None

    # Boundary: exactly 2x heartbeat interval -> still ONLINE
    boundary_online = evaluate_device_status(
        now,
        last_heartbeat_at=now - timedelta(seconds=120),
        last_seen_at=now - timedelta(seconds=300),
        heartbeat_interval_seconds=60,
        expected_reporting_seconds=300,
    )
    assert boundary_online.status == "ONLINE"

    # Heartbeat > 2x interval -> OFFLINE
    offline = evaluate_device_status(
        now,
        last_heartbeat_at=now - timedelta(seconds=121),
        last_seen_at=now - timedelta(seconds=121),
        heartbeat_interval_seconds=60,
        expected_reporting_seconds=300,
    )
    assert offline.status == "OFFLINE"
    assert offline.reason == "HEARTBEAT_TIMEOUT"

    # Heartbeat fresh, telemetry > expected_reporting_seconds -> STALE
    stale = evaluate_device_status(
        now,
        last_heartbeat_at=now - timedelta(seconds=30),
        last_seen_at=now - timedelta(seconds=301),
        heartbeat_interval_seconds=60,
        expected_reporting_seconds=300,
    )
    assert stale.status == "STALE"
    assert stale.reason == "TELEMETRY_STALE"
