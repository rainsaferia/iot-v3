from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.infrastructure.database.models.dashboard import (
    Dashboard,
    DashboardPreview,
    DashboardWidget,
)
from app.infrastructure.database.models.iot import Device
from app.modules.dashboards.schemas import (
    MVP_WIDGET_CATALOG,
    DashboardCreateRequest,
    DashboardOut,
    DashboardPreviewOut,
    DashboardUpdateRequest,
)
from app.modules.dashboards.validator import DashboardValidationResult, validate_dashboard_config


def _to_dashboard_out(dash: Dashboard, widgets: list[DashboardWidget]) -> DashboardOut:
    return DashboardOut(
        id=dash.id,
        workspace_id=dash.workspace_id,
        name=dash.name,
        description=dash.description,
        layout=dash.layout,
        schema_version=dash.schema_version,
        version=dash.version,
        is_published=dash.is_published,
        widgets=[
            {
                "widget_key": w.widget_key,
                "type": w.widget_type,
                "title": w.title,
                "position": w.position,
                "data_binding": w.data_binding,
                "visual_config": w.visual_config,
            }
            for w in widgets
        ],
        created_at=dash.created_at,
        updated_at=dash.updated_at,
    )


class DashboardService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def _get_allowed_devices_map(self, workspace_id: UUID) -> dict[str, set[str]]:
        res = await self.session.execute(
            select(Device).where(Device.workspace_id == workspace_id, Device.deleted_at.is_(None))
        )
        mapping: dict[str, set[str]] = {}
        for dev in res.scalars().all():
            metrics = {
                str(m["name"])
                for m in (dev.available_metrics or [])
                if isinstance(m, dict) and "name" in m
            }
            mapping[dev.device_code] = metrics
        return mapping

    async def validate_config(
        self, workspace_id: UUID, raw_config: dict[str, Any]
    ) -> DashboardValidationResult:
        allowed = await self._get_allowed_devices_map(workspace_id)
        return validate_dashboard_config(raw_config, allowed_devices=allowed)

    async def list_dashboards(
        self,
        workspace_id: UUID,
        search: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[DashboardOut]:
        filters = [Dashboard.workspace_id == workspace_id, Dashboard.deleted_at.is_(None)]
        if search:
            filters.append(Dashboard.name.ilike(f"%{search.strip()}%"))
        rows = (
            await self.session.execute(
                select(Dashboard)
                .where(*filters)
                .order_by(Dashboard.updated_at.desc())
                .limit(limit)
                .offset(offset)
            )
        ).scalars().all()

        results: list[DashboardOut] = []
        for dash in rows:
            widgets = (
                await self.session.execute(
                    select(DashboardWidget).where(DashboardWidget.dashboard_id == dash.id)
                )
            ).scalars().all()
            results.append(_to_dashboard_out(dash, list(widgets)))
        return results

    async def get_dashboard(self, workspace_id: UUID, dashboard_id: UUID) -> DashboardOut:
        dash = (
            await self.session.execute(
                select(Dashboard).where(
                    Dashboard.workspace_id == workspace_id,
                    Dashboard.id == dashboard_id,
                    Dashboard.deleted_at.is_(None),
                )
            )
        ).scalar_one_or_none()
        if dash is None:
            raise AppError(code="RESOURCE_NOT_FOUND", message="Dashboard not found.", status_code=404)
        widgets = (
            await self.session.execute(
                select(DashboardWidget).where(DashboardWidget.dashboard_id == dash.id)
            )
        ).scalars().all()
        return _to_dashboard_out(dash, list(widgets))

    async def create_dashboard(
        self, workspace_id: UUID, user_id: UUID, payload: DashboardCreateRequest
    ) -> DashboardOut:
        cfg = payload.dashboard_config
        dash = Dashboard(
            workspace_id=workspace_id,
            name=cfg.name,
            description=cfg.description,
            layout=cfg.layout.model_dump(),
            schema_version=cfg.schema_version,
            version=1,
            is_published=payload.is_published,
            created_by=user_id,
        )
        self.session.add(dash)
        await self.session.flush()

        widgets: list[DashboardWidget] = []
        for w in cfg.widgets:
            dw = DashboardWidget(
                dashboard_id=dash.id,
                workspace_id=workspace_id,
                widget_key=w.widget_key,
                widget_type=w.type,
                title=w.title,
                position=w.position.model_dump(),
                data_binding=w.data_binding.model_dump(mode="json"),
                visual_config=w.visual_config,
            )
            self.session.add(dw)
            widgets.append(dw)

        await self.session.commit()
        await self.session.refresh(dash)
        return _to_dashboard_out(dash, widgets)

    async def update_dashboard(
        self,
        workspace_id: UUID,
        user_id: UUID,
        dashboard_id: UUID,
        payload: DashboardUpdateRequest,
    ) -> DashboardOut:
        dash = (
            await self.session.execute(
                select(Dashboard).where(
                    Dashboard.workspace_id == workspace_id,
                    Dashboard.id == dashboard_id,
                    Dashboard.deleted_at.is_(None),
                )
            )
        ).scalar_one_or_none()
        if dash is None:
            raise AppError(code="RESOURCE_NOT_FOUND", message="Dashboard not found.", status_code=404)
        if dash.version != payload.expected_version:
            raise AppError(
                code="VERSION_CONFLICT",
                message=f"Expected version {payload.expected_version}, found {dash.version}.",
                status_code=409,
            )

        cfg = payload.dashboard_config
        dash.name = cfg.name
        dash.description = cfg.description
        dash.layout = cfg.layout.model_dump()
        dash.version += 1
        dash.updated_by = user_id
        if payload.is_published is not None:
            dash.is_published = payload.is_published

        await self.session.execute(
            delete(DashboardWidget).where(DashboardWidget.dashboard_id == dash.id)
        )
        widgets: list[DashboardWidget] = []
        for w in cfg.widgets:
            dw = DashboardWidget(
                dashboard_id=dash.id,
                workspace_id=workspace_id,
                widget_key=w.widget_key,
                widget_type=w.type,
                title=w.title,
                position=w.position.model_dump(),
                data_binding=w.data_binding.model_dump(mode="json"),
                visual_config=w.visual_config,
            )
            self.session.add(dw)
            widgets.append(dw)

        await self.session.commit()
        await self.session.refresh(dash)
        return _to_dashboard_out(dash, widgets)

    async def soft_delete_dashboard(self, workspace_id: UUID, dashboard_id: UUID) -> None:
        dash = (
            await self.session.execute(
                select(Dashboard).where(
                    Dashboard.workspace_id == workspace_id,
                    Dashboard.id == dashboard_id,
                    Dashboard.deleted_at.is_(None),
                )
            )
        ).scalar_one_or_none()
        if dash is None:
            raise AppError(code="RESOURCE_NOT_FOUND", message="Dashboard not found.", status_code=404)
        dash.deleted_at = datetime.now(UTC)
        await self.session.commit()

    async def create_preview(
        self,
        workspace_id: UUID,
        user_id: UUID,
        raw_config: dict[str, Any],
        execution_id: UUID | None = None,
    ) -> DashboardPreviewOut:
        validation = validate_dashboard_config(raw_config)
        if not validation.valid:
            raise AppError(
                code="DASHBOARD_SCHEMA_INVALID",
                message="Dashboard preview configuration is invalid.",
                status_code=422,
                details={"errors": validation.errors},
            )
        preview = DashboardPreview(
            workspace_id=workspace_id,
            created_by=user_id,
            execution_id=execution_id,
            dashboard_config=raw_config,
            status="READY",
            expires_at=datetime.now(UTC) + timedelta(hours=24),
        )
        self.session.add(preview)
        await self.session.commit()
        await self.session.refresh(preview)
        return DashboardPreviewOut(
            preview_id=preview.id,
            workspace_id=preview.workspace_id,
            status=preview.status,
            dashboard_config=preview.dashboard_config,
            expires_at=preview.expires_at,
        )

    async def get_preview(self, workspace_id: UUID, preview_id: UUID) -> DashboardPreviewOut:
        preview = (
            await self.session.execute(
                select(DashboardPreview).where(
                    DashboardPreview.workspace_id == workspace_id,
                    DashboardPreview.id == preview_id,
                )
            )
        ).scalar_one_or_none()
        if preview is None:
            raise AppError(code="RESOURCE_NOT_FOUND", message="Preview not found.", status_code=404)
        return DashboardPreviewOut(
            preview_id=preview.id,
            workspace_id=preview.workspace_id,
            status=preview.status,
            dashboard_config=preview.dashboard_config,
            expires_at=preview.expires_at,
        )

    @staticmethod
    def list_widget_types(category: str | None = None) -> list[dict[str, Any]]:
        if category:
            return [w for w in MVP_WIDGET_CATALOG if w["category"] == category]
        return list(MVP_WIDGET_CATALOG)
