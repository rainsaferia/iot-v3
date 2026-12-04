from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.ai_harness.prompt_engine.prompt_assembler import PromptAssembler
from app.ai_harness.providers.gateway import ModelGateway
from app.ai_harness.registry.agent_registry import AgentRegistry
from app.ai_harness.registry.tool_registry import ToolRegistry
from app.ai_harness.runtime.event_bus import ExecutionEventBus
from app.ai_harness.runtime.executor import AgentRuntime, ExecutionStore
from app.ai_harness.tools.tool_executor import ToolExecutor
from app.api.deps import AuthenticatedWorkspaceContext, require_permissions
from app.api.v1.knowledge import knowledge_store
from app.core.config import settings
from app.core.exceptions import AppError
from app.core.rate_limit import AI_CHAT_LIMIT, rate_limiter
from app.core.rbac import Permission

router = APIRouter(prefix="/ai", tags=["ai-harness"])

_shared_agent_registry = AgentRegistry()
_shared_tool_registry = ToolRegistry()
_shared_tool_executor = ToolExecutor(_shared_tool_registry)
_shared_event_bus = ExecutionEventBus()
_shared_execution_store = ExecutionStore()


def get_ai_runtime() -> AgentRuntime:
    return AgentRuntime(
        model_gateway=ModelGateway.from_settings(settings),
        agent_registry=_shared_agent_registry,
        tool_registry=_shared_tool_registry,
        tool_executor=_shared_tool_executor,
        prompt_assembler=PromptAssembler(),
        event_bus=_shared_event_bus,
        execution_store=_shared_execution_store,
        knowledge_retriever=knowledge_store,
    )


class AIChatRequest(BaseModel):
    conversation_id: UUID | None = None
    message: str = Field(min_length=1, max_length=4000)
    agent_id: str | None = None
    context: dict[str, Any] = Field(default_factory=dict)


@router.post("/chat", status_code=status.HTTP_202_ACCEPTED)
async def ai_chat(
    payload: AIChatRequest,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.AI_CHAT)),
    runtime: AgentRuntime = Depends(get_ai_runtime),
) -> dict:
    rate_limiter.check("ai_chat", str(ctx.user.id), *AI_CHAT_LIMIT)
    record = await runtime.execute(
        workspace_id=ctx.workspace_id,
        user_id=ctx.user.id,
        user_permissions=ctx.permissions,
        message=payload.message,
        conversation_id=payload.conversation_id,
        task_context=payload.context,
        explicit_agent_id=payload.agent_id,
    )
    return {
        "data": record.model_dump(mode="json"),
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    }


@router.get("/executions")
async def list_executions(
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.AI_EXECUTION_READ)),
) -> dict:
    items = _shared_execution_store.list_for_workspace(ctx.workspace_id)
    return {
        "data": [item.model_dump(mode="json") for item in items],
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    }


@router.get("/executions/{execution_id}")
async def get_execution(
    execution_id: UUID,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.AI_EXECUTION_READ)),
) -> dict:
    record = _shared_execution_store.get(ctx.workspace_id, execution_id)
    if record is None:
        raise AppError(code="RESOURCE_NOT_FOUND", message="Execution not found.", status_code=404)
    return {
        "data": record.model_dump(mode="json"),
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    }


@router.get("/executions/{execution_id}/stream")
async def stream_execution(
    execution_id: UUID,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.AI_EXECUTION_READ)),
) -> StreamingResponse:
    record = _shared_execution_store.get(ctx.workspace_id, execution_id)
    if record is None:
        raise AppError(code="RESOURCE_NOT_FOUND", message="Execution not found.", status_code=404)
    return StreamingResponse(
        _shared_event_bus.subscribe(execution_id),
        media_type="text/event-stream",
    )


@router.post("/executions/{execution_id}/cancel")
async def cancel_execution(
    execution_id: UUID,
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.AI_CHAT)),
) -> dict:
    record = _shared_execution_store.get(ctx.workspace_id, execution_id)
    if record is None:
        raise AppError(code="RESOURCE_NOT_FOUND", message="Execution not found.", status_code=404)
    if record.status in ("PENDING", "CONTEXT_LOADING", "RUNNING", "WAITING_APPROVAL"):
        record.status = "CANCELLED"
        record.completed_at = datetime.now(UTC)
        _shared_execution_store.save(record)
    return {
        "data": record.model_dump(mode="json"),
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    }


@router.get("/conversations")
async def list_conversations(
    request: Request,
    ctx: AuthenticatedWorkspaceContext = Depends(require_permissions(Permission.AI_CHAT)),
) -> dict:
    execs = _shared_execution_store.list_for_workspace(ctx.workspace_id)
    seen: dict[UUID, dict[str, Any]] = {}
    for rec in execs:
        if rec.user_id != ctx.user.id:
            continue
        if rec.conversation_id not in seen:
            seen[rec.conversation_id] = {
                "conversation_id": str(rec.conversation_id),
                "last_message": rec.input_message,
                "updated_at": rec.started_at.isoformat(),
            }
    return {
        "data": list(seen.values()),
        "meta": {
            "request_id": request.state.request_id,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    }
