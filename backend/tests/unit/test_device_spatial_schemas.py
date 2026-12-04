from datetime import UTC, datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.infrastructure.database.models.iot import Device
from app.modules.devices.schemas import (
    DeviceCreateRequest,
    DeviceOut,
    DeviceUpdateRequest,
    GeoCoords,
)


def test_device_spatial_columns_exist_on_model() -> None:
    cols = set(Device.__table__.columns.keys())
    assert "site_zone" in cols
    assert "geo_coords" in cols


def test_device_create_and_update_with_gis_and_floor_coords() -> None:
    req_gis = DeviceCreateRequest(
        device_code="AG-001",
        name="North Field Soil Sensor",
        device_type="soil_moisture",
        site_zone="North Field / Block A",
        geo_coords=GeoCoords(lat=-6.2088, lng=106.8456),
    )
    assert req_gis.site_zone == "North Field / Block A"
    assert req_gis.geo_coords is not None
    assert req_gis.geo_coords.lat == pytest.approx(-6.2088)

    upd_floor = DeviceUpdateRequest(
        site_zone="Boiler Bay 01",
        geo_coords=GeoCoords(floor_x=24.5, floor_y=62.0, floor_label="Level 1"),
    )
    dumped = upd_floor.model_dump(exclude_unset=True)
    assert dumped["site_zone"] == "Boiler Bay 01"
    assert dumped["geo_coords"]["floor_x"] == pytest.approx(24.5)
    assert dumped["geo_coords"]["floor_label"] == "Level 1"

    now = datetime.now(UTC)
    out = DeviceOut(
        id=uuid4(),
        workspace_id=uuid4(),
        device_code="DEV-001",
        name="Boiler Core Sensor",
        device_type="temperature",
        site_zone="Boiler Bay 01",
        geo_coords=GeoCoords(floor_x=18.0, floor_y=45.0),
        status="ONLINE",
        heartbeat_interval_seconds=60,
        expected_reporting_seconds=300,
        created_at=now,
        updated_at=now,
    )
    assert out.site_zone == "Boiler Bay 01"
    assert out.geo_coords is not None and out.geo_coords.floor_x == 18.0


def test_geo_coords_rejects_out_of_range_values() -> None:
    with pytest.raises(ValidationError):
        GeoCoords(lat=95.0, lng=10.0)
    with pytest.raises(ValidationError):
        GeoCoords(lat=0.0, lng=190.0)
    with pytest.raises(ValidationError):
        GeoCoords(floor_x=105.0, floor_y=50.0)
