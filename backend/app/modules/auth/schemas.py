from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)
    full_name: str = Field(min_length=2, max_length=150)
    timezone: str = Field(default="UTC", max_length=64)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=16)


class LogoutRequest(BaseModel):
    refresh_token: str = Field(min_length=16)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in_seconds: int


class WorkspaceMembershipOut(BaseModel):
    workspace_id: UUID
    workspace_name: str
    workspace_slug: str
    role: str
    permissions: list[str]


class UserProfileResponse(BaseModel):
    id: UUID
    email: EmailStr
    full_name: str
    timezone: str
    is_active: bool
    last_login_at: datetime | None = None
    workspaces: list[WorkspaceMembershipOut] = []
