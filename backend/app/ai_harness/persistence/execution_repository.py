from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai_harness.observability.redactor import redact_secrets
from app.ai_harness.schemas.execution import ExecutionRecord
from app.infrastructure.database.models.ai_harness import AgentExecution, AIToolExecution


class ExecutionRepository:
    """PostgreSQL-backed workspace-scoped persistence for agent & tool executions."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def save_execution(
        self,
        record: ExecutionRecord,
        *,
        request_id: UUID | None = None,
        provider: str | None = None,
        model: str | None = None,
        context_summary: dict[str, Any] | None = None,
    ) -> AgentExecution:
        existing = await self.get_execution(record.workspace_id, record.execution_id)
        sanitized_resp = (
            redact_secrets(record.response.model_dump(mode="json"))
            if record.response is not None
            else None
        )
        sanitized_ctx = redact_secrets(context_summary) if context_summary is not None else None

        duration_ms: int | None = None
        if record.completed_at is not None and record.started_at is not None:
            duration_ms = max(0, int((record.completed_at - record.started_at).total_seconds() * 1000))

        if existing is None:
            row = AgentExecution(
                id=record.execution_id,
                request_id=request_id or uuid4(),
                workspace_id=record.workspace_id,
                user_id=record.user_id,
                conversation_id=record.conversation_id,
                agent_id=record.agent_id,
                provider=provider,
                model=model,
                input_message=record.input_message,
                status=record.status,
                outcome=record.outcome,
                response_payload=sanitized_resp,
                context_summary=sanitized_ctx,
                tool_calls_count=len(record.tool_calls),
                duration_ms=duration_ms,
                error_code=record.error_code,
                error_message=record.error_message,
                started_at=record.started_at,
                completed_at=record.completed_at,
            )
            self.session.add(row)
        else:
            row = existing
            row.status = record.status
            row.outcome = record.outcome
            row.response_payload = sanitized_resp
            if sanitized_ctx is not None:
                row.context_summary = sanitized_ctx
            row.tool_calls_count = len(record.tool_calls)
            row.duration_ms = duration_ms
            row.error_code = record.error_code
            row.error_message = record.error_message
            row.completed_at = record.completed_at

        await self.session.commit()
        return row

    async def get_execution(
        self, workspace_id: UUID, execution_id: UUID
    ) -> AgentExecution | None:
        res = await self.session.execute(
            select(AgentExecution).where(
                AgentExecution.id == execution_id,
                AgentExecution.workspace_id == workspace_id,
            )
        )
        return res.scalar_one_or_none()

    async def list_executions(
        self, workspace_id: UUID, limit: int = 50
    ) -> list[AgentExecution]:
        res = await self.session.execute(
            select(AgentExecution)
            .where(AgentExecution.workspace_id == workspace_id)
            .order_by(AgentExecution.started_at.desc())
            .limit(limit)
        )
        return list(res.scalars().all())

    async def record_tool_execution(
        self,
        *,
        execution_id: UUID,
        workspace_id: UUID,
        user_id: UUID,
        agent_id: str,
        tool_id: str,
        arguments: dict[str, Any],
        status: str,
        duration_ms: int | None = None,
        records_returned: int = 0,
        error_code: str | None = None,
    ) -> AIToolExecution:
        row = AIToolExecution(
            execution_id=execution_id,
            workspace_id=workspace_id,
            user_id=user_id,
            agent_id=agent_id,
            tool_id=tool_id,
            sanitized_arguments=redact_secrets(arguments),
            status=status,
            duration_ms=duration_ms,
            records_returned=records_returned,
            error_code=error_code,
            created_at=datetime.now(UTC),
        )
        self.session.add(row)
        await self.session.commit()
        return row
