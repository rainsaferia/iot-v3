from datetime import UTC, datetime, timedelta

import pytest

from app.modules.telemetry.normalizer import (
    normalize_telemetry_payload,
    parse_csv_telemetry,
    parse_mqtt_topic,
)


def test_parse_mqtt_topic_valid_and_invalid():
    parsed = parse_mqtt_topic("zoriva/demo-plant-a/devices/DEV-001/telemetry")
    assert parsed.workspace_slug == "demo-plant-a"
    assert parsed.device_code == "DEV-001"
    assert parsed.channel == "telemetry"

    hb = parse_mqtt_topic("zoriva/demo-plant-a/devices/DEV-001/heartbeat")
    assert hb.channel == "heartbeat"

    with pytest.raises(ValueError):
        parse_mqtt_topic("zoriva/+/devices/DEV-001/telemetry")
    with pytest.raises(ValueError):
        parse_mqtt_topic("invalid/topic/structure")


def test_normalize_telemetry_utc_imputation_and_quarantine():
    now = datetime(2026, 12, 3, 12, 0, 0, tzinfo=UTC)

    # Missing timestamp -> imputed to now
    imputed = normalize_telemetry_payload(
        metrics={"temperature": 28.5, "status_msg": "ok\x00"},
        units={"temperature": "°C"},
        timestamp=None,
        source="mqtt",
        metadata={"note": "line1\x07"},
        now=now,
    )
    assert len(imputed) == 2
    temp_rec = next(r for r in imputed if r.metric_name == "temperature")
    msg_rec = next(r for r in imputed if r.metric_name == "status_msg")
    assert temp_rec.recorded_at == now
    assert temp_rec.raw_metadata["timestamp_imputed"] is True
    assert temp_rec.quality == "valid"
    assert temp_rec.value_numeric == 28.5
    assert msg_rec.value_text == "ok"
    assert msg_rec.raw_metadata["note"] == "line1"

    # Future timestamp > 5 minutes -> quarantined
    future_ts = (now + timedelta(minutes=10)).isoformat()
    quarantined = normalize_telemetry_payload(
        metrics={"temperature": 99.9},
        timestamp=future_ts,
        source="rest_api",
        now=now,
    )
    assert quarantined[0].quality == "quarantined"
    assert quarantined[0].raw_metadata["quarantine_reason"] == "FUTURE_TIMESTAMP"


def test_parse_csv_telemetry_handles_valid_and_invalid_rows():
    csv_content = (
        "device_code,timestamp,metric_name,value,unit\n"
        "DEV-001,2026-12-03T10:00:00Z,temperature,28.5,°C\n"
        "DEV-001,bad-timestamp,temperature,29.0,°C\n"
        ",2026-12-03T10:05:00Z,temperature,30.0,°C\n"
    ).encode()

    valid_rows, errors = parse_csv_telemetry(csv_content)
    assert len(valid_rows) == 1
    assert valid_rows[0]["device_code"] == "DEV-001"
    assert valid_rows[0]["value"] == 28.5
    assert len(errors) == 2
