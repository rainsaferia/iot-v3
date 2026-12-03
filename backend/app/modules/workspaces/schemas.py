from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.core.rbac import WorkspaceRole


class WorkspaceCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    slug: str = Field(min_length=2, max_length=120, pattern=r"^[a-z0-9-]+$")
    timezone: str = Field(default="UTC", max_length=64)


class WorkspaceOut(BaseModel):
    id: UUID
    name: str
    slug: str
    timezone: str
    role: str
    created_at: datetime


class WorkspaceMemberAddRequest(BaseModel):
    user_id: UUID
    role: WorkspaceRole


class WorkspaceMemberOut(BaseModel):
    user_id: UUID
    email: str
    full_name: str
    role: str
    created_at: datetime
