from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.infrastructure.database.models.workflow import (
    Alert,
    Workflow,
    WorkflowExecution,
)
from app.modules.workflows.idempotency import idempotency_guard
from app.modules.workflows.schemas import (
    AlertOut,
    WorkflowActivateRequest,
    WorkflowDraftCreateRequest,
    WorkflowDraftUpdateRequest,
    WorkflowOut,
)
from app.modules.workflows.validator import validate_workflow_config


def _to_workflow_out(wf: Workflow) -> WorkflowOut:
    return WorkflowOut(
        id=wf.id,
        workspace_id=wf.workspace_id,
        name=wf.name,
        description=wf.description,
        status=wf.status,
        version=wf.version,
        trigger_config=wf.trigger_config,
        conditions=wf.conditions,
        actions=wf.actions,
        activated_at=wf.activated_at,
        created_at=wf.created_at,
        updated_at=wf.updated_at,
    )


class WorkflowService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_workflows(
        self, workspace_id: UUID, status: str | None = None, limit: int = 100
    ) -> list[WorkflowOut]:
        filters = [Workflow.workspace_id == workspace_id, Workflow.deleted_at.is_(None)]
        if status:
            filters.append(Workflow.status == status.upper())
        rows = (
            await self.session.execute(
                select(Workflow).where(*filters).order_by(Workflow.updated_at.desc()).limit(limit)
            )
        ).scalars().all()
        return [_to_workflow_out(w) for w in rows]

    async def _get_wf_model(self, workspace_id: UUID, workflow_id: UUID) -> Workflow:
        wf = (
            await self.session.execute(
                select(Workflow).where(
                    Workflow.workspace_id == workspace_id,
                    Workflow.id == workflow_id,
                    Workflow.deleted_at.is_(None),
                )
            )
        ).scalar_one_or_none()
        if wf is None:
            raise AppError(code="RESOURCE_NOT_FOUND", message="Workflow not found.", status_code=404)
        return wf

    async def get_workflow(self, workspace_id: UUID, workflow_id: UUID) -> WorkflowOut:
        return _to_workflow_out(await self._get_wf_model(workspace_id, workflow_id))

    async def create_workflow_draft(
        self, workspace_id: UUID, user_id: UUID, payload: WorkflowDraftCreateRequest
    ) -> WorkflowOut:
        val = validate_workflow_config(
            {
                "trigger": payload.trigger,
                "conditions": payload.conditions,
                "actions": payload.actions,
            }
        )
        if not val.valid:
            raise AppError(
                code="WORKFLOW_INVALID",
                message="Workflow validation failed.",
                status_code=422,
                details={"errors": val.errors},
            )
        wf = Workflow(
            workspace_id=workspace_id,
            name=payload.name,
            description=payload.description,
            status="DRAFT",
            version=1,
            trigger_config=payload.trigger,
            conditions=payload.conditions,
            actions=payload.actions,
            created_by=user_id,
        )
        self.session.add(wf)
        await self.session.commit()
        await self.session.refresh(wf)
        return _to_workflow_out(wf)

    async def update_workflow_draft(
        self,
        workspace_id: UUID,
        user_id: UUID,
        workflow_id: UUID,
        payload: WorkflowDraftUpdateRequest,
    ) -> WorkflowOut:
        wf = await self._get_wf_model(workspace_id, workflow_id)
        if wf.status != "DRAFT":
            raise AppError(
                code="WORKFLOW_NOT_DRAFT",
                message="Only DRAFT workflows can be updated via draft editor.",
                status_code=409,
            )
        if wf.version != payload.expected_version:
            raise AppError(
                code="VERSION_CONFLICT",
                message=f"Expected version {payload.expected_version}, found {wf.version}.",
                status_code=409,
            )

        new_trigger = payload.trigger if payload.trigger is not None else wf.trigger_config
        new_conds = payload.conditions if payload.conditions is not None else wf.conditions
        new_actions = payload.actions if payload.actions is not None else wf.actions
        val = validate_workflow_config(
            {"trigger": new_trigger, "conditions": new_conds, "actions": new_actions}
        )
        if not val.valid:
            raise AppError(
                code="WORKFLOW_INVALID",
                message="Workflow validation failed.",
                status_code=422,
                details={"errors": val.errors},
            )

        if payload.name is not None:
            wf.name = payload.name
        if payload.description is not None:
            wf.description = payload.description
        wf.trigger_config = new_trigger
        wf.conditions = new_conds
        wf.actions = new_actions
        wf.version += 1
        wf.updated_by = user_id
        await self.session.commit()
        await self.session.refresh(wf)
        return _to_workflow_out(wf)

    async def activate_workflow(
        self,
        workspace_id: UUID,
        user_id: UUID,
        workflow_id: UUID,
        payload: WorkflowActivateRequest,
    ) -> WorkflowOut:
        wf = await self._get_wf_model(workspace_id, workflow_id)

        def _do_activate() -> dict[str, Any]:
            if wf.version != payload.expected_version:
                raise AppError(
                    code="VERSION_CONFLICT",
                    message=f"Expected version {payload.expected_version}, found {wf.version}.",
                    status_code=409,
                )
            return {"workflow_id": str(wf.id), "status": "ACTIVE"}

        idempotency_guard.check_or_record(
            workspace_id=workspace_id,
            tool_id="T-WF-006",
            idempotency_key=payload.idempotency_key,
            payload={"workflow_id": str(workflow_id), "expected_version": payload.expected_version},
            result_producer=_do_activate,
        )
        wf.status = "ACTIVE"
        wf.activated_at = datetime.now(UTC)
        wf.updated_by = user_id
        await self.session.commit()
        await self.session.refresh(wf)
        return _to_workflow_out(wf)

    async def deactivate_workflow(
        self, workspace_id: UUID, user_id: UUID, workflow_id: UUID
    ) -> WorkflowOut:
        wf = await self._get_wf_model(workspace_id, workflow_id)
        wf.status = "INACTIVE"
        wf.updated_by = user_id
        await self.session.commit()
        await self.session.refresh(wf)
        return _to_workflow_out(wf)

    async def list_workflow_history(
        self, workspace_id: UUID, workflow_id: UUID, limit: int = 50
    ) -> list[dict[str, Any]]:
        rows = (
            await self.session.execute(
                select(WorkflowExecution)
                .where(
                    WorkflowExecution.workspace_id == workspace_id,
                    WorkflowExecution.workflow_id == workflow_id,
                )
                .order_by(WorkflowExecution.triggered_at.desc())
                .limit(limit)
            )
        ).scalars().all()
        return [
            {
                "execution_id": str(r.id),
                "status": r.status,
                "triggered_at": r.triggered_at.isoformat(),
            }
            for r in rows
        ]

    async def list_alerts(self, workspace_id: UUID, limit: int = 100) -> list[AlertOut]:
        rows = (
            await self.session.execute(
                select(Alert)
                .where(Alert.workspace_id == workspace_id)
                .order_by(Alert.triggered_at.desc())
                .limit(limit)
            )
        ).scalars().all()
        return [
            AlertOut(
                id=a.id,
                workspace_id=a.workspace_id,
                workflow_id=a.workflow_id,
                device_id=a.device_id,
                severity=a.severity,
                title=a.title,
                message=a.message,
                status=a.status,
                triggered_at=a.triggered_at,
            )
            for a in rows
        ]
