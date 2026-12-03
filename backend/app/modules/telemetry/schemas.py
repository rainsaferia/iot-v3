from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field


class TelemetryIngestItem(BaseModel):
    device_code: str = Field(min_length=2, max_length=64)
    timestamp: datetime | None = None
    metrics: dict[str, Any] = Field(min_length=1)
    units: dict[str, str] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)


class TelemetryIngestRequest(BaseModel):
    source: Literal["rest_api", "mqtt", "simulator"] = "rest_api"
    items: list[TelemetryIngestItem] = Field(min_length=1, max_length=1000)


class TelemetryPointOut(BaseModel):
    timestamp: datetime
    device_id: UUID
    device_code: str | None = None
    metric: str
    value: float | str | None
    unit: str | None = None
    quality: str


class TelemetryAggregateItem(BaseModel):
    timestamp: datetime
    value: float
    sample_count: int
