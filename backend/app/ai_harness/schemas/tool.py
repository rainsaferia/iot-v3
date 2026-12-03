from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field


class ToolExecutionContext(BaseModel):
    execution_id: UUID
    user_id: UUID
    workspace_id: UUID
    agent_id: str
    user_permissions: frozenset[str] = Field(default_factory=frozenset)
    request_id: UUID | None = None


class ToolError(BaseModel):
    code: str
    message: str
    retryable: bool = False
    details: dict[str, Any] = Field(default_factory=dict)


class ToolMetadata(BaseModel):
    execution_time_ms: int = 0
    records_returned: int = 0
    truncated: bool = False


class ToolResult(BaseModel):
    tool_id: str
    tool_name: str
    status: Literal["SUCCESS", "FAILED", "REJECTED", "WAITING_APPROVAL", "TIMED_OUT"]
    data: dict[str, Any] | None = None
    metadata: ToolMetadata | None = None
    error: ToolError | None = None


ToolHandler = Callable[[BaseModel, ToolExecutionContext], Awaitable[dict[str, Any]]]


@dataclass
class ToolDefinition:
    tool_id: str
    name: str
    description: str
    agent_access: set[str]
    input_schema: type[BaseModel]
    output_schema: type[BaseModel]
    required_permissions: list[str]
    risk_level: Literal["LOW", "MEDIUM", "HIGH"]
    requires_approval: bool
    timeout_seconds: int
    idempotent: bool
    handler: ToolHandler
    enabled: bool = True
