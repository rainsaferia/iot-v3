from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.ai_harness.schemas.agent import AgentResponse

ExecutionStatus = Literal[
    "PENDING",
    "CONTEXT_LOADING",
    "RUNNING",
    "WAITING_APPROVAL",
    "APPROVED",
    "COMPLETED",
    "FAILED",
    "CANCELLED",
    "TIMED_OUT",
]


class ExecutionEvent(BaseModel):
    event: str
    data: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime


class ExecutionRecord(BaseModel):
    execution_id: UUID
    workspace_id: UUID
    user_id: UUID
    conversation_id: UUID
    agent_id: str
    input_message: str
    status: ExecutionStatus
    outcome: Literal["success", "needs_clarification", "partial", "rejected", "failed"] | None = None
    response: AgentResponse | None = None
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)
    error_code: str | None = None
    error_message: str | None = None
    started_at: datetime
    completed_at: datetime | None = None
