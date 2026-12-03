from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

MVP_WIDGET_TYPES = (
    "metric_card",
    "line_chart",
    "area_chart",
    "bar_chart",
    "pie_chart",
    "gauge",
    "data_table",
    "status_indicator",
    "historical_trend",
    "device_list",
)

MVP_WIDGET_CATALOG: list[dict[str, Any]] = [
    {"type": "metric_card", "label": "Metric Card", "category": "kpi", "default_w": 3, "default_h": 2},
    {"type": "line_chart", "label": "Line Chart", "category": "charts", "default_w": 6, "default_h": 4},
    {"type": "area_chart", "label": "Area Chart", "category": "charts", "default_w": 6, "default_h": 4},
    {"type": "bar_chart", "label": "Bar Chart", "category": "charts", "default_w": 6, "default_h": 4},
    {"type": "pie_chart", "label": "Pie Chart", "category": "charts", "default_w": 4, "default_h": 4},
    {"type": "gauge", "label": "Gauge", "category": "charts", "default_w": 3, "default_h": 3},
    {"type": "data_table", "label": "Data Table", "category": "tables", "default_w": 12, "default_h": 4},
    {
        "type": "status_indicator",
        "label": "Status Indicator",
        "category": "devices",
        "default_w": 3,
        "default_h": 2,
    },
    {
        "type": "historical_trend",
        "label": "Historical Trend",
        "category": "charts",
        "default_w": 6,
        "default_h": 4,
    },
    {"type": "device_list", "label": "Device List", "category": "devices", "default_w": 6, "default_h": 4},
]

_FORBIDDEN_JS_PATTERNS = ("<script", "javascript:", "onerror=", "onload=", "eval(", "new function", "=>")


def _scan_for_executable_js(value: Any, path: str = "root") -> None:
    if isinstance(value, str):
        lowered = value.lower()
        for pat in _FORBIDDEN_JS_PATTERNS:
            if pat in lowered:
                raise ValueError(f"Executable code pattern '{pat}' is not allowed at {path}")
    elif isinstance(value, dict):
        for k, v in value.items():
            _scan_for_executable_js(k, f"{path}.{k}")
            _scan_for_executable_js(v, f"{path}.{k}")
    elif isinstance(value, list):
        for idx, item in enumerate(value):
            _scan_for_executable_js(item, f"{path}[{idx}]")


class DashboardLayout(BaseModel):
    model_config = ConfigDict(extra="forbid")

    columns: Literal[12] = 12
    row_height: int = Field(default=80, ge=40, le=160)
    gap: int = Field(default=16, ge=4, le=32)


class WidgetPosition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    x: int = Field(ge=0, le=11)
    y: int = Field(ge=0)
    w: int = Field(ge=2, le=12)
    h: int = Field(ge=2, le=12)

    @model_validator(mode="after")
    def validate_grid_bounds(self) -> "WidgetPosition":
        if self.x + self.w > 12:
            raise ValueError("Widget position x + w must not exceed 12 columns")
        return self


class WidgetDataBinding(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_kind: Literal["telemetry", "device_status", "alerts"]
    device_ids: list[str] = Field(default_factory=list)
    device_group: str | None = None
    metrics: list[str] = Field(default_factory=list)
    aggregation: Literal["raw", "avg", "min", "max", "sum", "count", "latest"] | None = None
    interval: Literal["1m", "5m", "15m", "1h", "6h", "1d"] | None = None
    time_range_override: Literal["15m", "1h", "6h", "24h", "7d", "30d"] | None = None


class WidgetConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    widget_key: str = Field(pattern=r"^W-[0-9]{3}$")
    type: Literal[
        "metric_card",
        "line_chart",
        "area_chart",
        "bar_chart",
        "pie_chart",
        "gauge",
        "data_table",
        "status_indicator",
        "historical_trend",
        "device_list",
    ]
    title: str = Field(min_length=1, max_length=120)
    position: WidgetPosition
    data_binding: WidgetDataBinding
    visual_config: dict[str, Any] = Field(default_factory=dict)


class ZorivaDashboardConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"] = "1.0"
    name: str = Field(min_length=2, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    default_time_range: Literal["15m", "1h", "6h", "24h", "7d", "30d"] = "24h"
    refresh_interval_seconds: Literal[0, 5, 10, 30, 60, 300] = 30
    layout: DashboardLayout = Field(default_factory=DashboardLayout)
    widgets: list[WidgetConfig] = Field(default_factory=list, max_length=30)

    @model_validator(mode="after")
    def validate_widgets_and_security(self) -> "ZorivaDashboardConfig":
        seen_keys: set[str] = set()
        for w in self.widgets:
            if w.widget_key in seen_keys:
                raise ValueError(f"Duplicate widget_key '{w.widget_key}'")
            seen_keys.add(w.widget_key)

        _scan_for_executable_js(self.model_dump(mode="json"))
        return self


class DashboardCreateRequest(BaseModel):
    dashboard_config: ZorivaDashboardConfig
    is_published: bool = False


class DashboardUpdateRequest(BaseModel):
    expected_version: int = Field(ge=1)
    dashboard_config: ZorivaDashboardConfig
    is_published: bool | None = None


class DashboardValidateRequest(BaseModel):
    dashboard_config: dict[str, Any]


class DashboardOut(BaseModel):
    id: UUID
    workspace_id: UUID
    name: str
    description: str | None = None
    layout: dict[str, Any]
    schema_version: str
    version: int
    is_published: bool
    widgets: list[dict[str, Any]] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class DashboardPreviewOut(BaseModel):
    preview_id: UUID
    workspace_id: UUID
    status: str
    dashboard_config: dict[str, Any]
    expires_at: datetime
