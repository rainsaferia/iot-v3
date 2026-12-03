from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class WorkflowDraftCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    trigger: dict[str, Any]
    conditions: list[dict[str, Any]] = Field(default_factory=list)
    actions: list[dict[str, Any]] = Field(min_length=1)


class WorkflowDraftUpdateRequest(BaseModel):
    expected_version: int = Field(ge=1)
    name: str | None = Field(default=None, min_length=2, max_length=150)
    description: str | None = None
    trigger: dict[str, Any] | None = None
    conditions: list[dict[str, Any]] | None = None
    actions: list[dict[str, Any]] | None = None


class WorkflowActivateRequest(BaseModel):
    expected_version: int = Field(ge=1)
    idempotency_key: str = Field(min_length=4, max_length=128)


class WorkflowOut(BaseModel):
    id: UUID
    workspace_id: UUID
    name: str
    description: str | None = None
    status: str
    version: int
    trigger_config: dict[str, Any]
    conditions: list[dict[str, Any]]
    actions: list[dict[str, Any]]
    activated_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class AlertOut(BaseModel):
    id: UUID
    workspace_id: UUID
    workflow_id: UUID | None = None
    device_id: UUID | None = None
    severity: str
    title: str
    message: str
    status: str
    triggered_at: datetime
