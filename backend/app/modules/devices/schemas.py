from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class GeoCoords(BaseModel):
    lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    lng: float | None = Field(default=None, ge=-180.0, le=180.0)
    floor_x: float | None = Field(default=None, ge=0.0, le=100.0)
    floor_y: float | None = Field(default=None, ge=0.0, le=100.0)
    floor_label: str | None = Field(default=None, max_length=80)


class DeviceCreateRequest(BaseModel):
    device_code: str = Field(min_length=2, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    name: str = Field(min_length=2, max_length=150)
    device_type: str = Field(min_length=2, max_length=64)
    location: str | None = Field(default=None, max_length=200)
    site_zone: str | None = Field(default=None, max_length=120)
    geo_coords: GeoCoords | None = None
    gateway_id: UUID | None = None
    device_group_id: UUID | None = None
    data_source_id: UUID | None = None
    heartbeat_interval_seconds: int = Field(default=60, gt=0, le=86400)
    expected_reporting_seconds: int = Field(default=300, gt=0, le=86400)
    available_metrics: list[dict[str, Any]] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class DeviceUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    device_type: str | None = Field(default=None, min_length=2, max_length=64)
    location: str | None = Field(default=None, max_length=200)
    site_zone: str | None = Field(default=None, max_length=120)
    geo_coords: GeoCoords | None = None
    gateway_id: UUID | None = None
    device_group_id: UUID | None = None
    data_source_id: UUID | None = None
    heartbeat_interval_seconds: int | None = Field(default=None, gt=0, le=86400)
    expected_reporting_seconds: int | None = Field(default=None, gt=0, le=86400)
    available_metrics: list[dict[str, Any]] | None = None
    metadata: dict[str, Any] | None = None


class DeviceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workspace_id: UUID
    device_code: str
    name: str
    device_type: str
    location: str | None = None
    site_zone: str | None = None
    geo_coords: GeoCoords | None = None
    gateway_id: UUID | None = None
    device_group_id: UUID | None = None
    data_source_id: UUID | None = None
    status: str
    status_reason: str | None = None
    heartbeat_interval_seconds: int
    expected_reporting_seconds: int
    last_seen_at: datetime | None = None
    last_heartbeat_at: datetime | None = None
    available_metrics: list[dict[str, Any]] = Field(default_factory=list)
    health_indicators: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict, validation_alias="metadata_")
    created_at: datetime
    updated_at: datetime


class DeviceEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workspace_id: UUID
    device_id: UUID
    event_type: str
    severity: str
    description: str
    details: dict[str, Any] = Field(default_factory=dict)
    occurred_at: datetime


class GatewayOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workspace_id: UUID
    gateway_code: str
    name: str
    status: str
    last_seen_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict, validation_alias="metadata_")
    created_at: datetime
    updated_at: datetime
