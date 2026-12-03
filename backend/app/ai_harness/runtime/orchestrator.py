import asyncio
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from app.ai_harness.runtime.executor import AgentRuntime
from app.ai_harness.schemas.execution import ExecutionRecord
from app.core.exceptions import AppError
from app.core.rbac import Permission

READ_ONLY_PERMISSIONS: frozenset[str] = frozenset(
    {
        Permission.AI_CHAT.value,
        Permission.AI_EXECUTION_READ.value,
        Permission.DASHBOARD_READ.value,
        Permission.DASHBOARD_VALIDATE.value,
        Permission.DASHBOARD_PREVIEW.value,
        Permission.WIDGET_READ.value,
        Permission.DEVICE_READ.value,
        Permission.GATEWAY_READ.value,
        Permission.DATASOURCE_READ.value,
        Permission.TELEMETRY_READ.value,
        Permission.ANALYTICS_READ.value,
        Permission.ANALYTICS_EXECUTE.value,
        Permission.ANOMALY_READ.value,
        Permission.ANOMALY_EXECUTE.value,
        Permission.MONITORING_READ.value,
        Permission.REPORT_READ.value,
        Permission.WORKFLOW_READ.value,
        Permission.WORKFLOW_VALIDATE.value,
        Permission.APPROVAL_READ.value,
    }
)


class HandoffConstraints(BaseModel):
    workspace_scoped: bool = True
    read_only: bool = True
    timeout_seconds: int = Field(default=20, ge=1, le=60)


class HandoffContract(BaseModel):
    handoff_id: UUID
    execution_id: UUID
    from_agent: str
    to_agent: str
    task_type: str
    description: str
    input: dict[str, Any] = Field(default_factory=dict)
    constraints: HandoffConstraints = Field(default_factory=HandoffConstraints)


class HarnessOrchestrator:
    """Bounded multi-agent handoff coordinator with zero privilege escalation (AGENT-003 §10)."""

    def __init__(self, runtime: AgentRuntime, max_handoffs: int = 3) -> None:
        self.runtime = runtime
        self.max_handoffs = max_handoffs

    async def execute_handoff(
        self,
        contract: HandoffContract,
        workspace_id: UUID,
        user_id: UUID,
        caller_permissions: frozenset[str],
        current_handoff_count: int = 0,
    ) -> ExecutionRecord:
        if current_handoff_count >= self.max_handoffs:
            raise AppError(
                code="MAX_HANDOFFS_REACHED",
                message=f"Exceeded maximum handoff limit ({self.max_handoffs}).",
                status_code=429,
            )

        if contract.from_agent == contract.to_agent:
            raise AppError(
                code="INVALID_HANDOFF",
                message="Agent cannot hand off to itself.",
                status_code=400,
            )

        # Zero permission escalation: target agent only receives intersection of caller_permissions
        delegated_permissions = (
            caller_permissions & READ_ONLY_PERMISSIONS
            if contract.constraints.read_only
            else caller_permissions
        )

        await self.runtime.event_bus.publish(
            contract.execution_id,
            "handoff.started",
            {
                "execution_id": str(contract.execution_id),
                "handoff_id": str(contract.handoff_id),
                "from_agent": contract.from_agent,
                "to_agent": contract.to_agent,
                "task_type": contract.task_type,
            },
        )

        return await asyncio.wait_for(
            self.runtime.execute(
                workspace_id=workspace_id,
                user_id=user_id,
                user_permissions=delegated_permissions,
                message=contract.description,
                task_context={"handoff_input": contract.input, "from_agent": contract.from_agent},
                explicit_agent_id=contract.to_agent,
            ),
            timeout=contract.constraints.timeout_seconds,
        )
