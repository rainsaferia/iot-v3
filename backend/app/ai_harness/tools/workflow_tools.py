from typing import Any, Literal, Protocol
from uuid import UUID

from pydantic import BaseModel, Field

from app.ai_harness.registry.tool_registry import ToolRegistry
from app.ai_harness.schemas.tool import ToolDefinition, ToolExecutionContext
from app.core.exceptions import AppError
from app.modules.workflows.schemas import (
    WorkflowDraftCreateRequest,
    WorkflowDraftUpdateRequest,
)
from app.modules.workflows.validator import validate_workflow_config


class ListWorkflowsIn(BaseModel):
    status: str | None = None


class ListWorkflowsOut(BaseModel):
    items: list[dict[str, Any]]


class GetWorkflowIn(BaseModel):
    workflow_id: UUID


class GetWorkflowOut(BaseModel):
    workflow: dict[str, Any]


class ValidateWorkflowIn(BaseModel):
    workflow_config: dict[str, Any]


class ValidateWorkflowOut(BaseModel):
    valid: bool
    errors: list[str]
    warnings: list[str]


class CreateWorkflowDraftIn(BaseModel):
    name: str
    trigger: dict[str, Any]
    conditions: list[dict[str, Any]] = Field(default_factory=list)
    actions: list[dict[str, Any]] = Field(min_length=1)


class UpdateWorkflowDraftIn(BaseModel):
    workflow_id: UUID
    expected_version: int = Field(ge=1)
    changes: dict[str, Any]


class WorkflowDraftOut(BaseModel):
    workflow_id: str
    status: str
    version: int = 1


class ActivateWorkflowIn(BaseModel):
    workflow_id: UUID
    expected_version: int = Field(ge=1)
    idempotency_key: str = Field(min_length=4, max_length=128)


class WorkflowStateOut(BaseModel):
    workflow_id: str
    status: str


class GetWorkflowHistoryIn(BaseModel):
    workflow_id: UUID


class GetWorkflowHistoryOut(BaseModel):
    items: list[dict[str, Any]]


class SendNotificationIn(BaseModel):
    channel: Literal["IN_APP", "EMAIL"] = "EMAIL"
    recipient_reference: str
    subject: str = Field(min_length=1, max_length=200)
    message: str = Field(min_length=1, max_length=2000)
    idempotency_key: str = Field(min_length=4, max_length=128)


class SendNotificationOut(BaseModel):
    notification_id: str
    status: str


class WorkflowServicePort(Protocol):
    async def list_workflows(self, workspace_id: UUID, status: str | None = None) -> list[Any]: ...
    async def get_workflow(self, workspace_id: UUID, workflow_id: UUID) -> Any: ...
    async def create_workflow_draft(
        self, workspace_id: UUID, user_id: UUID, payload: WorkflowDraftCreateRequest
    ) -> Any: ...
    async def update_workflow_draft(
        self, workspace_id: UUID, user_id: UUID, workflow_id: UUID, payload: WorkflowDraftUpdateRequest
    ) -> Any: ...
    async def list_workflow_history(self, workspace_id: UUID, workflow_id: UUID) -> list[dict[str, Any]]: ...


def _as_dict(obj: Any) -> dict[str, Any]:
    return obj.model_dump(mode="json") if hasattr(obj, "model_dump") else dict(obj)


def register_workflow_tools(
    registry: ToolRegistry, workflow_service: WorkflowServicePort
) -> None:
    """Register all 9 AGT-006 Workflow Agent tools (TOOL-004 §11)."""

    async def _list_workflows(data: ListWorkflowsIn, ctx: ToolExecutionContext) -> dict:
        items = await workflow_service.list_workflows(ctx.workspace_id, status=data.status)
        return {"items": [_as_dict(i) for i in items]}

    async def _get_workflow(data: GetWorkflowIn, ctx: ToolExecutionContext) -> dict:
        wf = await workflow_service.get_workflow(ctx.workspace_id, data.workflow_id)
        return {"workflow": _as_dict(wf)}

    async def _validate_workflow(data: ValidateWorkflowIn, ctx: ToolExecutionContext) -> dict:
        res = validate_workflow_config(data.workflow_config)
        return {"valid": res.valid, "errors": res.errors, "warnings": res.warnings}

    async def _create_draft(data: CreateWorkflowDraftIn, ctx: ToolExecutionContext) -> dict:
        wf = _as_dict(
            await workflow_service.create_workflow_draft(
                ctx.workspace_id,
                ctx.user_id,
                WorkflowDraftCreateRequest(
                    name=data.name,
                    trigger=data.trigger,
                    conditions=data.conditions,
                    actions=data.actions,
                ),
            )
        )
        return {"workflow_id": str(wf["id"]), "status": wf["status"], "version": int(wf["version"])}

    async def _update_draft(data: UpdateWorkflowDraftIn, ctx: ToolExecutionContext) -> dict:
        wf = _as_dict(
            await workflow_service.update_workflow_draft(
                ctx.workspace_id,
                ctx.user_id,
                data.workflow_id,
                WorkflowDraftUpdateRequest(
                    expected_version=data.expected_version,
                    name=data.changes.get("name"),
                    description=data.changes.get("description"),
                    trigger=data.changes.get("trigger"),
                    conditions=data.changes.get("conditions"),
                    actions=data.changes.get("actions"),
                ),
            )
        )
        return {"workflow_id": str(wf["id"]), "status": wf["status"], "version": int(wf["version"])}

    async def _protected_approval_stub(data: BaseModel, ctx: ToolExecutionContext) -> dict:
        raise AppError(
            code="TOOL_APPROVAL_REQUIRED",
            message="Protected workflow action requires explicit human approval.",
            status_code=403,
        )

    async def _get_history(data: GetWorkflowHistoryIn, ctx: ToolExecutionContext) -> dict:
        items = await workflow_service.list_workflow_history(ctx.workspace_id, data.workflow_id)
        return {"items": items}

    specs = [
        (
            "T-WF-001", "list_workflows", "List workflows in workspace.",
            ListWorkflowsIn, ListWorkflowsOut, ["workflow.read"], "LOW", False, 20, _list_workflows,
        ),
        (
            "T-WF-002", "get_workflow", "Get workflow configuration details.",
            GetWorkflowIn, GetWorkflowOut, ["workflow.read"], "LOW", False, 20, _get_workflow,
        ),
        (
            "T-WF-003", "validate_workflow", "Validate workflow trigger, conditions, and actions.",
            ValidateWorkflowIn, ValidateWorkflowOut, ["workflow.validate"], "LOW", False, 20, _validate_workflow,
        ),
        (
            "T-WF-004", "create_workflow_draft", "Create a new workflow in DRAFT status.",
            CreateWorkflowDraftIn, WorkflowDraftOut, ["workflow.create"], "MEDIUM", False, 30, _create_draft,
        ),
        (
            "T-WF-005", "update_workflow_draft", "Update an existing DRAFT workflow.",
            UpdateWorkflowDraftIn, WorkflowDraftOut, ["workflow.update"], "MEDIUM", False, 30, _update_draft,
        ),
        (
            "T-WF-006", "activate_workflow", "Activate a validated workflow (requires approval).",
            ActivateWorkflowIn, WorkflowStateOut,
            ["workflow.activate"], "HIGH", True, 30, _protected_approval_stub,
        ),
        (
            "T-WF-007", "deactivate_workflow", "Deactivate an active workflow (requires approval).",
            ActivateWorkflowIn, WorkflowStateOut,
            ["workflow.deactivate"], "HIGH", True, 30, _protected_approval_stub,
        ),
        (
            "T-WF-008", "get_workflow_history", "Retrieve workflow execution history.",
            GetWorkflowHistoryIn, GetWorkflowHistoryOut, ["workflow.read"], "LOW", False, 20, _get_history,
        ),
        (
            "T-WF-009", "send_notification",
            "Send notification via authorized channel (requires approval).",
            SendNotificationIn, SendNotificationOut,
            ["notification.send"], "HIGH", True, 30, _protected_approval_stub,
        ),
    ]
    for tid, name, desc, in_sch, out_sch, perms, risk, req_app, timeout, handler in specs:
        registry.register(
            ToolDefinition(
                tool_id=tid,
                name=name,
                description=desc,
                agent_access={"AGT-006"},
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
