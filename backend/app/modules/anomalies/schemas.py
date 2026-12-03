from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.modules.analytics.schemas import TimeRangeInput


class DetectionRuleCreateRequest(BaseModel):
    device_id: UUID | None = None
    metric_name: str = Field(min_length=1, max_length=100)
    method: Literal["threshold", "moving_average", "zscore", "iqr"]
    params: dict[str, Any] = Field(default_factory=dict)
    severity_map: dict[str, str] = Field(default_factory=lambda: {"default": "HIGH"})


class DetectionRuleOut(BaseModel):
    id: UUID
    workspace_id: UUID
    device_id: UUID | None = None
    metric_name: str
    method: str
    params: dict[str, Any]
    severity_map: dict[str, Any]
    enabled: bool
    created_at: datetime


class AnomalyDetectRequest(BaseModel):
    device_id: UUID
    metric: str = Field(min_length=1, max_length=100)
    time_range: TimeRangeInput
    method: Literal["threshold", "moving_average", "zscore", "iqr"] = "threshold"
    lower_bound: float | None = None
    upper_bound: float | None = None
    zscore_threshold: float = Field(default=3.0, ge=1.0, le=10.0)
    iqr_multiplier: float = Field(default=1.5, ge=0.5, le=5.0)
    window_size: int = Field(default=5, ge=2, le=100)
    deviation_threshold: float = Field(default=2.0, ge=0.5, le=10.0)


class AnomalyOut(BaseModel):
    id: UUID
    workspace_id: UUID
    device_id: UUID
    metric_name: str
    method: str
    actual_value: float
    expected_range: dict[str, Any] | None = None
    score: float | None = None
    confidence: float | None = None
    severity: str
    evidence: dict[str, Any] = Field(default_factory=dict)
    detected_at: datetime
