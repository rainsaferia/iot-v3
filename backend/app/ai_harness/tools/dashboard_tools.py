from typing import Any, Protocol
from uuid import UUID

from pydantic import BaseModel, Field

from app.ai_harness.policies.approval_engine import (
    ApprovalRecord,
    compute_approval_payload_hash,
)
from app.ai_harness.registry.tool_registry import ToolRegistry
from app.ai_harness.schemas.tool import ToolDefinition, ToolExecutionContext
from app.core.exceptions import AppError
from app.modules.dashboards.schemas import (
    DashboardCreateRequest,
    DashboardUpdateRequest,
    ZorivaDashboardConfig,
)


class ListDashboardsIn(BaseModel):
    search: str | None = None
    limit: int = Field(default=50, ge=1, le=200)
    offset: int = Field(default=0, ge=0)


class ListDashboardsOut(BaseModel):
    items: list[dict[str, Any]]
    total: int


class GetDashboardIn(BaseModel):
    dashboard_id: UUID


class GetDashboardOut(BaseModel):
    dashboard: dict[str, Any]


class ListDashboardDevicesIn(BaseModel):
    search: str | None = None
    limit: int = Field(default=100, ge=1, le=500)


class ListDashboardDevicesOut(BaseModel):
    items: list[dict[str, Any]]
    total: int


class ListDataSourcesIn(BaseModel):
    source_type: str | None = None
    active_only: bool = True


class ListDataSourcesOut(BaseModel):
    items: list[dict[str, Any]]


class ListWidgetTypesIn(BaseModel):
    category: str | None = None


class ListWidgetTypesOut(BaseModel):
    items: list[dict[str, Any]]


class ValidateDashboardIn(BaseModel):
    dashboard_config: dict[str, Any]


class ValidateDashboardOut(BaseModel):
    valid: bool
    errors: list[str]
    warnings: list[str]


class PreviewDashboardIn(BaseModel):
    dashboard_config: dict[str, Any]


class PreviewDashboardOut(BaseModel):
    preview_id: str
    status: str
    dashboard_config: dict[str, Any]


class SaveDashboardIn(BaseModel):
    dashboard_id: UUID | None = None
    expected_version: int | None = None
    dashboard_config: dict[str, Any]
    idempotency_key: str = Field(min_length=4, max_length=128)


class SaveDashboardOut(BaseModel):
    dashboard_id: str
    version: int
    status: str


class DashboardServicePort(Protocol):
    async def list_dashboards(self, workspace_id: UUID, **kwargs: Any) -> list[Any]: ...
    async def get_dashboard(self, workspace_id: UUID, dashboard_id: UUID) -> Any: ...
    async def validate_config(self, workspace_id: UUID, raw_config: dict[str, Any]) -> Any: ...
    async def create_preview(
        self, workspace_id: UUID, user_id: UUID, raw_config: dict[str, Any], execution_id: UUID | None = None
    ) -> Any: ...
    async def create_dashboard(
        self, workspace_id: UUID, user_id: UUID, payload: DashboardCreateRequest
    ) -> Any: ...
    async def update_dashboard(
        self, workspace_id: UUID, user_id: UUID, dashboard_id: UUID, payload: DashboardUpdateRequest
    ) -> Any: ...


class DevicePort(Protocol):
    async def list_devices(self, workspace_id: UUID, **kwargs: Any) -> tuple[list[Any], int]: ...


class DataSourcePort(Protocol):
    async def list_data_sources(self, workspace_id: UUID, **kwargs: Any) -> list[Any]: ...


def _as_dict(obj: Any) -> dict[str, Any]:
    return obj.model_dump(mode="json") if hasattr(obj, "model_dump") else dict(obj)


async def execute_approved_save_dashboard(
    approval_record: ApprovalRecord,
    dashboard_service: DashboardServicePort,
) -> dict[str, Any]:
    """Execute T-DB-008 save_dashboard only after cryptographic approval verification."""
    if approval_record.status != "APPROVED" or approval_record.approved_by is None:
        raise AppError(
            code="TOOL_APPROVAL_REQUIRED",
            message="Dashboard save requires an APPROVED record.",
            status_code=403,
        )

    expected_hash = compute_approval_payload_hash(
        workspace_id=approval_record.workspace_id,
        tool_id=approval_record.tool_id,
        target_resource_id=approval_record.target_resource_id,
        resource_version=approval_record.resource_version,
        action_arguments=approval_record.action_arguments,
    )
    if expected_hash != approval_record.payload_hash:
        raise AppError(
            code="APPROVAL_PAYLOAD_MISMATCH",
            message="Approved dashboard payload hash mismatch.",
            status_code=409,
        )

    parsed_in = SaveDashboardIn.model_validate(approval_record.action_arguments)
    validated_cfg = ZorivaDashboardConfig.model_validate(parsed_in.dashboard_config)

    if parsed_in.dashboard_id is None:
        saved = _as_dict(
            await dashboard_service.create_dashboard(
                approval_record.workspace_id,
                approval_record.approved_by,
                DashboardCreateRequest(dashboard_config=validated_cfg, is_published=True),
            )
        )
    else:
        if parsed_in.expected_version is None:
            raise AppError(
                code="VERSION_REQUIRED",
                message="expected_version is required when updating an existing dashboard.",
                status_code=400,
            )
        saved = _as_dict(
            await dashboard_service.update_dashboard(
                approval_record.workspace_id,
                approval_record.approved_by,
                parsed_in.dashboard_id,
                DashboardUpdateRequest(
                    expected_version=parsed_in.expected_version,
                    dashboard_config=validated_cfg,
                    is_published=True,
                ),
            )
        )
    return {
        "dashboard_id": str(saved["id"]),
        "version": int(saved["version"]),
        "status": "SAVED",
    }


def register_dashboard_tools(
    registry: ToolRegistry,
    dashboard_service: DashboardServicePort,
    device_service: DevicePort,
    data_source_service: DataSourcePort,
) -> None:
    """Register all 8 AGT-001 Dashboard Builder tools (TOOL-004 §6 + INDEX-000 §3.2)."""
    from app.modules.dashboards.service import DashboardService

    async def _list_dashboards(data: ListDashboardsIn, ctx: ToolExecutionContext) -> dict:
        items = await dashboard_service.list_dashboards(
            ctx.workspace_id, search=data.search, limit=data.limit, offset=data.offset
        )
        serialized = [_as_dict(i) for i in items]
        return {"items": serialized, "total": len(serialized)}

    async def _get_dashboard(data: GetDashboardIn, ctx: ToolExecutionContext) -> dict:
        dash = await dashboard_service.get_dashboard(ctx.workspace_id, data.dashboard_id)
        return {"dashboard": _as_dict(dash)}

    async def _list_dashboard_devices(data: ListDashboardDevicesIn, ctx: ToolExecutionContext) -> dict:
        items, total = await device_service.list_devices(
            ctx.workspace_id, search=data.search, limit=data.limit
        )
        return {"items": [_as_dict(i) for i in items], "total": total}

    async def _list_data_sources(data: ListDataSourcesIn, ctx: ToolExecutionContext) -> dict:
        items = await data_source_service.list_data_sources(
            ctx.workspace_id, source_type=data.source_type, active_only=data.active_only
        )
        return {"items": [_as_dict(i) for i in items]}

    async def _list_widget_types(data: ListWidgetTypesIn, ctx: ToolExecutionContext) -> dict:
        return {"items": DashboardService.list_widget_types(data.category)}

    async def _validate_dashboard(data: ValidateDashboardIn, ctx: ToolExecutionContext) -> dict:
        res = await dashboard_service.validate_config(ctx.workspace_id, data.dashboard_config)
        return {"valid": res.valid, "errors": res.errors, "warnings": res.warnings}

    async def _preview_dashboard(data: PreviewDashboardIn, ctx: ToolExecutionContext) -> dict:
        prev = await dashboard_service.create_preview(
            ctx.workspace_id, ctx.user_id, data.dashboard_config, execution_id=ctx.execution_id
        )
        d = _as_dict(prev)
        return {
            "preview_id": str(d["preview_id"]),
            "status": d["status"],
            "dashboard_config": d["dashboard_config"],
        }

    async def _save_dashboard_stub(data: SaveDashboardIn, ctx: ToolExecutionContext) -> dict:
        # Protected by requires_approval=True in ToolExecutor; actual save runs via execute_approved_save_dashboard
        raise AppError(
            code="TOOL_APPROVAL_REQUIRED",
            message="save_dashboard requires human approval.",
            status_code=403,
        )

    specs = [
        (
            "T-DB-001", "list_dashboards", "List dashboards in authorized workspace.",
            ListDashboardsIn, ListDashboardsOut, ["dashboard.read"], "LOW", False, 20, _list_dashboards,
        ),
        (
            "T-DB-002", "get_dashboard", "Get dashboard configuration by ID.",
            GetDashboardIn, GetDashboardOut, ["dashboard.read"], "LOW", False, 20, _get_dashboard,
        ),
        (
            "T-DB-003", "list_dashboard_devices",
            "List devices with available metrics for dashboard widgets.",
            ListDashboardDevicesIn, ListDashboardDevicesOut,
            ["device.read"], "LOW", False, 20, _list_dashboard_devices,
        ),
        (
            "T-DB-004", "list_data_sources", "List active data sources without secrets.",
            ListDataSourcesIn, ListDataSourcesOut, ["datasource.read"], "LOW", False, 20, _list_data_sources,
        ),
        (
            "T-DB-005", "list_widget_types", "List supported MVP widget types.",
            ListWidgetTypesIn, ListWidgetTypesOut, ["widget.read"], "LOW", False, 20, _list_widget_types,
        ),
        (
            "T-DB-006", "validate_dashboard",
            "Validate dashboard JSON against formal schema v1.0.",
            ValidateDashboardIn, ValidateDashboardOut,
            ["dashboard.validate"], "LOW", False, 20, _validate_dashboard,
        ),
        (
            "T-DB-007", "preview_dashboard", "Generate non-persistent dashboard preview snapshot.",
            PreviewDashboardIn, PreviewDashboardOut, ["dashboard.preview"], "LOW", False, 20, _preview_dashboard,
        ),
        (
            "T-DB-008", "save_dashboard", "Persist validated dashboard configuration (requires approval).",
            SaveDashboardIn, SaveDashboardOut, ["dashboard.write"], "MEDIUM", True, 30, _save_dashboard_stub,
        ),
    ]
    for tid, name, desc, in_sch, out_sch, perms, risk, req_app, timeout, handler in specs:
        registry.register(
            ToolDefinition(
                tool_id=tid,
                name=name,
                description=desc,
                agent_access={"AGT-001"},
                input_schema=in_sch,  # type: ignore[arg-type]
                output_schema=out_sch,  # type: ignore[arg-type]
                required_permissions=perms,
                risk_level=risk,  # type: ignore[arg-type]
                requires_approval=req_app,
                timeout_seconds=timeout,
                idempotent=True,
                handler=handler,  # type: ignore[arg-type]
            )
        )
