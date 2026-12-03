from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest

from app.ai_harness.registry.tool_registry import ToolRegistry
from app.ai_harness.tools.anomaly_tools import register_anomaly_tools
from app.modules.anomalies.engine import (
    detect_iqr,
    detect_moving_average,
    detect_threshold,
    detect_zscore,
)


class _DummyAnomalySvc:
    async def list_rules(self, workspace_id: UUID, **kwargs):
        return []

    async def run_detection(self, workspace_id: UUID, payload):
        return {"anomaly_count": 0, "method": payload.method, "items": []}

    async def list_anomalies(self, workspace_id: UUID, **kwargs):
        return []

    async def get_anomaly_evidence(self, workspace_id: UUID, anomaly_id: UUID):
        return {}


class _DummyTelemetrySvc:
    async def query(self, **kwargs):
        return [], 0


def test_deterministic_anomaly_engines():
    t0 = datetime(2026, 12, 3, 8, 0, tzinfo=UTC)
    normal_vals = [28.0, 28.2, 27.9, 28.1, 28.3, 28.0, 28.1, 28.2, 27.8, 28.0]
    points = [(t0 + timedelta(minutes=5 * i), v) for i, v in enumerate(normal_vals)]
    points.append((t0 + timedelta(minutes=50), 88.5))

    # Threshold
    th = detect_threshold(points, lower_bound=0.0, upper_bound=70.0)
    assert len(th) == 1
    assert th[0].actual_value == 88.5
    assert th[0].confidence is None

    # Z-Score
    zs = detect_zscore(points, zscore_threshold=2.5)
    assert len(zs) == 1
    assert zs[0].actual_value == 88.5
    assert zs[0].score is not None and zs[0].score > 2.5

    with pytest.raises(ValueError, match="between 1.0 and 10.0"):
        detect_zscore(points, zscore_threshold=15.0)

    # IQR
    lower, upper, iqr_res = detect_iqr(points, multiplier=1.5)
    assert lower < upper
    assert len(iqr_res) == 1
    assert iqr_res[0].actual_value == 88.5

    # Moving Average
    ma_res = detect_moving_average(points, window_size=5, deviation_threshold=3.5)
    assert len(ma_res) == 1
    assert ma_res[0].actual_value == 88.5


def test_register_anomaly_tools_registers_all_7_agt004_tools():
    reg = ToolRegistry()
    register_anomaly_tools(reg, _DummyAnomalySvc(), _DummyTelemetrySvc())
    tools = reg.list_for_agent("AGT-004")
    assert len(tools) == 7
    assert {t.tool_id for t in tools} == {f"T-AD-00{i}" for i in range(1, 8)}
