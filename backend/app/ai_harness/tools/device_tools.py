from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import UUID

from pydantic import BaseModel, Field

from app.ai_harness.registry.tool_registry import ToolRegistry
from app.ai_harness.schemas.tool import ToolDefinition, ToolExecutionContext


class ListMonitoredDevicesIn(BaseModel):
    status: str | None = None
    device_group_id: UUID | None = None
    limit: int = Field(default=100, ge=1, le=500)
    offset: int = Field(default=0, ge=0)


class ListMonitoredDevicesOut(BaseModel):
    items: list[dict[str, Any]]
    total: int


class DeviceIdIn(BaseModel):
    device_id: UUID


class GetDeviceStatusOut(BaseModel):
    device_id: str
    device_code: str
    name: str
    status: str
    status_reason: str | None = None
    observed_at: datetime


class GetLastSeenOut(BaseModel):
    device_id: str
    last_seen: datetime | None = None
    seconds_since_last_seen: int | None = None


class GetHeartbeatStatusOut(BaseModel):
    device_id: str
    heartbeat_interval_seconds: int
    last_heartbeat: datetime | None = None
    heartbeat_status: str


class GetGatewayStatusIn(BaseModel):
    gateway_code: str | None = None


class GetGatewayStatusOut(BaseModel):
    items: list[dict[str, Any]]


class GetDeviceHealthOut(BaseModel):
    device_id: str
    health_status: str
    indicators: dict[str, Any]


class GetDeviceEventsIn(BaseModel):
    device_id: UUID
    limit: int = Field(default=50, ge=1, le=500)
    offset: int = Field(default=0, ge=0)


class GetDeviceEventsOut(BaseModel):
    items: list[dict[str, Any]]
    total: int


class DeviceServicePort(Protocol):
    async def list_devices(self, **kwargs: Any) -> tuple[list[Any], int]: ...
    async def get_device(self, workspace_id: UUID, device_id: UUID) -> Any: ...
    async def list_device_events(self, **kwargs: Any) -> tuple[list[Any], int]: ...
    async def list_gateways(self, workspace_id: UUID) -> list[Any]: ...


def _as_dict(obj: Any) -> dict[str, Any]:
    return obj.model_dump(mode="json") if hasattr(obj, "model_dump") else dict(obj)


def register_device_tools(registry: ToolRegistry, device_service: DeviceServicePort) -> None:
    """Register all 7 AGT-003 Device Monitoring read-only tools (TOOL-004 §8)."""

    async def _list_monitored_devices(data: ListMonitoredDevicesIn, ctx: ToolExecutionContext) -> dict:
        items, total = await device_service.list_devices(
            workspace_id=ctx.workspace_id,
            status=data.status,
            device_group_id=data.device_group_id,
            limit=data.limit,
            offset=data.offset,
        )
        return {"items": [_as_dict(i) for i in items], "total": total}

    async def _get_device_status(data: DeviceIdIn, ctx: ToolExecutionContext) -> dict:
        dev = _as_dict(await device_service.get_device(ctx.workspace_id, data.device_id))
        return {
            "device_id": str(dev["id"]),
            "device_code": dev["device_code"],
            "name": dev["name"],
            "status": dev["status"],
            "status_reason": dev.get("status_reason"),
            "observed_at": datetime.now(UTC),
        }

    async def _get_last_seen(data: DeviceIdIn, ctx: ToolExecutionContext) -> dict:
        dev = _as_dict(await device_service.get_device(ctx.workspace_id, data.device_id))
        last_seen_raw = dev.get("last_seen_at")
        last_seen = (
            datetime.fromisoformat(str(last_seen_raw).replace("Z", "+00:00"))
            if last_seen_raw
            else None
        )
        elapsed = int((datetime.now(UTC) - last_seen).total_seconds()) if last_seen else None
        return {
            "device_id": str(dev["id"]),
            "last_seen": last_seen,
            "seconds_since_last_seen": elapsed,
        }

    async def _get_heartbeat_status(data: DeviceIdIn, ctx: ToolExecutionContext) -> dict:
        dev = _as_dict(await device_service.get_device(ctx.workspace_id, data.device_id))
        hb_status = "OK" if dev["status"] in ("ONLINE", "STALE") else "TIMEOUT"
        return {
            "device_id": str(dev["id"]),
            "heartbeat_interval_seconds": int(dev["heartbeat_interval_seconds"]),
            "last_heartbeat": dev.get("last_heartbeat_at"),
            "heartbeat_status": hb_status,
        }

    async def _get_gateway_status(data: GetGatewayStatusIn, ctx: ToolExecutionContext) -> dict:
        gws = [_as_dict(g) for g in await device_service.list_gateways(ctx.workspace_id)]
        if data.gateway_code:
            gws = [g for g in gws if g.get("gateway_code") == data.gateway_code]
        return {"items": gws}

    async def _get_device_health(data: DeviceIdIn, ctx: ToolExecutionContext) -> dict:
        dev = _as_dict(await device_service.get_device(ctx.workspace_id, data.device_id))
        return {
            "device_id": str(dev["id"]),
            "health_status": dev["status"],
            "indicators": dev.get("health_indicators") or {"connectivity": dev["status"]},
        }

    async def _get_device_events(data: GetDeviceEventsIn, ctx: ToolExecutionContext) -> dict:
        items, total = await device_service.list_device_events(
            workspace_id=ctx.workspace_id,
            device_id=data.device_id,
            limit=data.limit,
            offset=data.offset,
        )
        return {"items": [_as_dict(i) for i in items], "total": total}

    specs = [
        (
            "T-DM-001", "list_monitored_devices",
            "List devices filtered by monitoring status or group.",
            ListMonitoredDevicesIn, ListMonitoredDevicesOut, ["device.read"], _list_monitored_devices,
        ),
        (
            "T-DM-002", "get_device_status", "Get current authoritative status of a device.",
            DeviceIdIn, GetDeviceStatusOut, ["device.read"], _get_device_status,
        ),
        (
            "T-DM-003", "get_last_seen", "Get last-seen timestamp and elapsed seconds.",
            DeviceIdIn, GetLastSeenOut, ["device.read"], _get_last_seen,
        ),
        (
            "T-DM-004", "get_heartbeat_status", "Inspect device heartbeat status.",
            DeviceIdIn, GetHeartbeatStatusOut, ["device.read"], _get_heartbeat_status,
        ),
        (
            "T-DM-005", "get_gateway_status", "Inspect IoT gateway status.",
            GetGatewayStatusIn, GetGatewayStatusOut, ["gateway.read"], _get_gateway_status,
        ),
        (
            "T-DM-006", "get_device_health", "Retrieve device health indicators.",
            DeviceIdIn, GetDeviceHealthOut, ["device.read"], _get_device_health,
        ),
        (
            "T-DM-007", "get_device_events", "Retrieve connectivity event history for a device.",
            GetDeviceEventsIn, GetDeviceEventsOut, ["device.read"], _get_device_events,
        ),
    ]
    for tid, name, desc, in_sch, out_sch, perms, handler in specs:
        registry.register(
            ToolDefinition(
                tool_id=tid,
                name=name,
                description=desc,
                agent_access={"AGT-003"},
                input_schema=in_sch,  # type: ignore[arg-type]
                output_schema=out_sch,  # type: ignore[arg-type]
                required_permissions=perms,
                risk_level="LOW",
                requires_approval=False,
                timeout_seconds=20,
                idempotent=True,
                handler=handler,  # type: ignore[arg-type]
            )
        )
