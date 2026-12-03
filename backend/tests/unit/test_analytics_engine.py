from datetime import UTC, datetime, timedelta

import pytest

from app.main import app
from app.modules.analytics.engine import (
    build_echarts_series,
    compute_descriptive_statistics,
    compute_linear_trend,
    compute_period_comparison,
)


def test_descriptive_statistics_and_missing_data_handling():
    res = compute_descriptive_statistics([10.0, 20.0, 30.0, 40.0], expected_samples=5, unit="°C")
    assert res.mean == 25.0
    assert res.min == 10.0
    assert res.max == 40.0
    assert res.median == 25.0
    assert res.sample_count == 4
    assert res.missing_count == 1
    assert res.completeness_percent == 80.0
    assert res.unit == "°C"

    with pytest.raises(ValueError, match="NO_DATA"):
        compute_descriptive_statistics([])


def test_period_comparison_handles_normal_and_zero_baseline():
    normal = compute_period_comparison([100.0, 100.0], [110.0, 110.0], aggregation="avg", unit="kWh")
    assert normal.period_a_value == 100.0
    assert normal.period_b_value == 110.0
    assert normal.absolute_change == 10.0
    assert normal.percentage_change == 10.0

    zero_base = compute_period_comparison([0.0], [50.0], aggregation="sum")
    assert zero_base.absolute_change == 50.0
    assert zero_base.percentage_change is None


def test_linear_trend_increasing_decreasing_and_stable():
    t0 = datetime(2026, 12, 1, 0, 0, tzinfo=UTC)

    inc = compute_linear_trend(
        [(t0 + timedelta(days=i), 20.0 + 2.0 * i) for i in range(5)], unit="°C"
    )
    assert inc.direction == "INCREASING"
    assert inc.slope == 2.0
    assert inc.r_squared == 1.0
    assert inc.unit == "°C/day"

    dec = compute_linear_trend([(t0 + timedelta(days=i), 30.0 - 1.5 * i) for i in range(4)])
    assert dec.direction == "DECREASING"
    assert dec.slope == -1.5

    flat = compute_linear_trend([(t0 + timedelta(days=i), 25.0) for i in range(4)])
    assert flat.direction == "STABLE"
    assert flat.slope == 0.0


def test_echarts_series_and_phase2_routes_registered():
    t0 = datetime(2026, 12, 1, 0, 0, tzinfo=UTC)
    chart = build_echarts_series("Temperature", "°C", [(t0, 28.5)])
    assert chart["chart_type"] == "line"
    assert chart["series"][0]["name"] == "Temperature"
    assert chart["series"][0]["data"][0][1] == 28.5

    from fastapi.testclient import TestClient
    from starlette.websockets import WebSocketDisconnect

    paths = set(app.openapi()["paths"].keys())
    expected_http_paths = {
        "/api/v1/devices",
        "/api/v1/gateways",
        "/api/v1/data-sources",
        "/api/v1/telemetry/ingest",
        "/api/v1/telemetry/import",
        "/api/v1/telemetry",
        "/api/v1/telemetry/aggregate",
        "/api/v1/auth/ws-ticket",
        "/api/v1/analytics/statistics",
        "/api/v1/analytics/compare",
        "/api/v1/analytics/trend",
    }
    assert expected_http_paths.issubset(paths)

    client = TestClient(app)
    with pytest.raises(WebSocketDisconnect) as exc_info:
        with client.websocket_connect(
            "/api/v1/ws/telemetry?token=invalid&workspace_id=00000000-0000-0000-0000-000000000000"
        ):
            pass
    assert exc_info.value.code == 4401
