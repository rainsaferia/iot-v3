from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DataSourceCreateRequest(BaseModel):
    source_code: str = Field(min_length=2, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    name: str = Field(min_length=2, max_length=150)
    source_type: Literal["mqtt", "rest_api", "csv", "excel", "simulator"]
    config: dict[str, Any] = Field(default_factory=dict)
    secrets: dict[str, Any] | None = None


class DataSourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workspace_id: UUID
    source_code: str
    name: str
    source_type: str
    status: str
    config: dict[str, Any] = Field(default_factory=dict)
    has_secrets: bool = False
    last_ingested_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
