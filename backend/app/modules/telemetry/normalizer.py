import csv
import io
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

MAX_CSV_BYTES = 10 * 1024 * 1024
MAX_CSV_ROWS = 50_000
_MQTT_TOPIC_RE = re.compile(
    r"^zoriva/([a-z0-9-]+)/devices/([A-Za-z0-9_-]+)/(telemetry|heartbeat)$"
)
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")


@dataclass(frozen=True)
class ParsedMQTTTopic:
    workspace_slug: str
    device_code: str
    channel: Literal["telemetry", "heartbeat"]


@dataclass(frozen=True)
class NormalizedTelemetryRecord:
    metric_name: str
    value_numeric: float | None
    value_text: str | None
    unit: str | None
    quality: str
    source: str
    recorded_at: datetime
    raw_metadata: dict[str, Any]


def parse_mqtt_topic(topic: str) -> ParsedMQTTTopic:
    """Parse canonical MQTT topic zoriva/{workspace_slug}/devices/{device_code}/{channel}."""
    match = _MQTT_TOPIC_RE.match(topic.strip())
    if not match:
        raise ValueError(f"Invalid MQTT topic format: {topic}")
    ws_slug, device_code, channel = match.groups()
    return ParsedMQTTTopic(
        workspace_slug=ws_slug,
        device_code=device_code,
        channel=channel,  # type: ignore[arg-type]
    )


def _sanitize_metadata(metadata: dict[str, Any] | None) -> dict[str, Any]:
    if not metadata:
        return {}
    clean: dict[str, Any] = {}
    for k, v in metadata.items():
        key = _CONTROL_CHARS_RE.sub("", str(k))[:64]
        if isinstance(v, str):
            clean[key] = _CONTROL_CHARS_RE.sub("", v)[:500]
        elif isinstance(v, (int, float, bool)) or v is None:
            clean[key] = v
        else:
            clean[key] = _CONTROL_CHARS_RE.sub("", str(v))[:500]
    return clean


def _parse_utc_timestamp(ts: datetime | str | None, now: datetime) -> tuple[datetime, bool]:
    if ts is None or (isinstance(ts, str) and not ts.strip()):
        return now, True
    if isinstance(ts, str):
        parsed = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    else:
        parsed = ts
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    else:
        parsed = parsed.astimezone(UTC)
    return parsed, False


def normalize_telemetry_payload(
    metrics: dict[str, Any],
    units: dict[str, str] | None = None,
    timestamp: datetime | str | None = None,
    source: str = "mqtt",
    metadata: dict[str, Any] | None = None,
    now: datetime | None = None,
) -> list[NormalizedTelemetryRecord]:
    """Normalize incoming telemetry payload to UTC, impute missing timestamps, and quarantine future ts."""
    ref_now = (now or datetime.now(UTC)).astimezone(UTC)
    recorded_at, imputed = _parse_utc_timestamp(timestamp, ref_now)

    base_meta = _sanitize_metadata(metadata)
    if imputed:
        base_meta["timestamp_imputed"] = True

    quality = "valid"
    if recorded_at > ref_now + timedelta(minutes=5):
        quality = "quarantined"
        base_meta["quarantine_reason"] = "FUTURE_TIMESTAMP"

    unit_map = units or {}
    records: list[NormalizedTelemetryRecord] = []
    for raw_metric, raw_value in metrics.items():
        metric_name = _CONTROL_CHARS_RE.sub("", str(raw_metric)).strip()[:100]
        if not metric_name or raw_value is None:
            continue

        val_num: float | None = None
        val_txt: str | None = None
        if isinstance(raw_value, (int, float)) and not isinstance(raw_value, bool):
            val_num = float(raw_value)
        else:
            val_txt = _CONTROL_CHARS_RE.sub("", str(raw_value))[:500]

        records.append(
            NormalizedTelemetryRecord(
                metric_name=metric_name,
                value_numeric=val_num,
                value_text=val_txt,
                unit=unit_map.get(metric_name),
                quality=quality,
                source=source,
                recorded_at=recorded_at,
                raw_metadata=dict(base_meta),
            )
        )
    return records


def parse_csv_telemetry(
    csv_bytes: bytes, max_rows: int = MAX_CSV_ROWS
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Parse long-format CSV (device_code,timestamp,metric_name,value,unit) within MVP bounds."""
    if len(csv_bytes) > MAX_CSV_BYTES:
        raise ValueError("CSV file exceeds 10 MB limit.")

    text_data = csv_bytes.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text_data))
    required_cols = {"device_code", "timestamp", "metric_name", "value"}
    if not reader.fieldnames or not required_cols.issubset(set(reader.fieldnames)):
        raise ValueError("CSV must include columns: device_code, timestamp, metric_name, value")

    valid_rows: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []

    for idx, row in enumerate(reader, start=2):
        if idx - 1 > max_rows:
            raise ValueError(f"CSV exceeds maximum {max_rows} rows limit.")
        device_code = (row.get("device_code") or "").strip()
        metric_name = (row.get("metric_name") or "").strip()
        raw_val = (row.get("value") or "").strip()
        raw_ts = (row.get("timestamp") or "").strip() or None
        unit = (row.get("unit") or "").strip() or None

        if not device_code or not metric_name or raw_val == "":
            errors.append({"row": idx, "reason": "Missing device_code, metric_name, or value"})
            continue

        try:
            parsed_val: float | str = float(raw_val)
        except ValueError:
            parsed_val = raw_val

        if raw_ts:
            try:
                _parse_utc_timestamp(raw_ts, datetime.now(UTC))
            except ValueError:
                errors.append({"row": idx, "reason": f"Invalid ISO timestamp: {raw_ts}"})
                continue

        valid_rows.append(
            {
                "device_code": device_code,
                "timestamp": raw_ts,
                "metric_name": metric_name,
                "value": parsed_val,
                "unit": unit,
            }
        )

    return valid_rows, errors
