from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.infrastructure.database.models.iot import Device, DeviceEvent, Gateway
from app.modules.devices.schemas import (
    DeviceCreateRequest,
    DeviceEventOut,
    DeviceOut,
    DeviceUpdateRequest,
    GatewayOut,
)


class DeviceService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_devices(
        self,
        workspace_id: UUID,
        status: str | None = None,
        device_group_id: UUID | None = None,
        site_zone: str | None = None,
        search: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[DeviceOut], int]:
        filters = [Device.workspace_id == workspace_id, Device.deleted_at.is_(None)]
        if status:
            filters.append(Device.status == status.upper())
        if device_group_id:
            filters.append(Device.device_group_id == device_group_id)
        if site_zone:
            filters.append(Device.site_zone == site_zone.strip())
        if search:
            pattern = f"%{search.strip()}%"
            filters.append(or_(Device.name.ilike(pattern), Device.device_code.ilike(pattern)))

        total = (
            await self.session.execute(select(func.count()).select_from(Device).where(*filters))
        ).scalar_one()

        stmt = (
            select(Device)
            .where(*filters)
            .order_by(Device.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        rows = (await self.session.execute(stmt)).scalars().all()
        return [DeviceOut.model_validate(row) for row in rows], total

    async def create_device(self, workspace_id: UUID, payload: DeviceCreateRequest) -> DeviceOut:
        existing = await self.session.execute(
            select(Device).where(
                Device.workspace_id == workspace_id,
                Device.device_code == payload.device_code,
            )
        )
        if existing.scalar_one_or_none() is not None:
            raise AppError(
                code="DEVICE_CODE_EXISTS",
                message=f"Device code '{payload.device_code}' already exists in this workspace.",
                status_code=409,
            )

        device = Device(
            workspace_id=workspace_id,
            device_code=payload.device_code,
            name=payload.name,
            device_type=payload.device_type,
            location=payload.location,
            site_zone=payload.site_zone,
            geo_coords=(
                payload.geo_coords.model_dump(exclude_none=True)
                if payload.geo_coords
                else None
            ),
            gateway_id=payload.gateway_id,
            device_group_id=payload.device_group_id,
            data_source_id=payload.data_source_id,
            heartbeat_interval_seconds=payload.heartbeat_interval_seconds,
            expected_reporting_seconds=payload.expected_reporting_seconds,
            available_metrics=payload.available_metrics,
            metadata_=payload.metadata,
        )
        self.session.add(device)
        await self.session.commit()
        await self.session.refresh(device)
        return DeviceOut.model_validate(device)

    async def _get_device_model(self, workspace_id: UUID, device_id: UUID) -> Device:
        res = await self.session.execute(
            select(Device).where(
                Device.workspace_id == workspace_id,
                Device.id == device_id,
                Device.deleted_at.is_(None),
            )
        )
        device = res.scalar_one_or_none()
        if device is None:
            raise AppError(
                code="RESOURCE_NOT_FOUND",
                message="Device not found.",
                status_code=404,
            )
        return device

    async def get_device(self, workspace_id: UUID, device_id: UUID) -> DeviceOut:
        device = await self._get_device_model(workspace_id, device_id)
        return DeviceOut.model_validate(device)

    async def update_device(
        self, workspace_id: UUID, device_id: UUID, payload: DeviceUpdateRequest
    ) -> DeviceOut:
        device = await self._get_device_model(workspace_id, device_id)
        updates = payload.model_dump(exclude_unset=True)
        if "metadata" in updates:
            updates["metadata_"] = updates.pop("metadata")
        for key, value in updates.items():
            setattr(device, key, value)
        await self.session.commit()
        await self.session.refresh(device)
        return DeviceOut.model_validate(device)

    async def soft_delete_device(self, workspace_id: UUID, device_id: UUID) -> None:
        device = await self._get_device_model(workspace_id, device_id)
        device.deleted_at = datetime.now(UTC)
        await self.session.commit()

    async def list_device_events(
        self,
        workspace_id: UUID,
        device_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[DeviceEventOut], int]:
        await self._get_device_model(workspace_id, device_id)
        filters = [DeviceEvent.workspace_id == workspace_id, DeviceEvent.device_id == device_id]
        total = (
            await self.session.execute(
                select(func.count()).select_from(DeviceEvent).where(*filters)
            )
        ).scalar_one()
        stmt = (
            select(DeviceEvent)
            .where(*filters)
            .order_by(DeviceEvent.occurred_at.desc())
            .limit(limit)
            .offset(offset)
        )
        rows = (await self.session.execute(stmt)).scalars().all()
        return [DeviceEventOut.model_validate(row) for row in rows], total

    async def list_gateways(self, workspace_id: UUID) -> list[GatewayOut]:
        stmt = (
            select(Gateway)
            .where(Gateway.workspace_id == workspace_id, Gateway.deleted_at.is_(None))
            .order_by(Gateway.created_at.desc())
        )
        rows = (await self.session.execute(stmt)).scalars().all()
        return [GatewayOut.model_validate(row) for row in rows]
