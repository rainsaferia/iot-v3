from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.modules.analytics.schemas import TimeRangeInput


class ReportGenerateRequest(BaseModel):
    report_type: str = Field(min_length=2, max_length=48)
    title: str = Field(min_length=2, max_length=200)
    period: TimeRangeInput
    sections: list[dict[str, Any]] = Field(default_factory=list)
    evidence_references: list[dict[str, Any]] = Field(default_factory=list)


class ReportExportRequest(BaseModel):
    format: Literal["pdf", "csv", "xlsx"] = "csv"


class ReportOut(BaseModel):
    id: UUID
    workspace_id: UUID
    report_type: str
    title: str
    period_start: datetime
    period_end: datetime
    status: str
    sections: list[dict[str, Any]]
    evidence_references: list[dict[str, Any]]
    created_at: datetime


class ReportExportOut(BaseModel):
    export_id: UUID
    report_id: UUID
    format: str
    status: str
    file_reference: str
    expires_at: datetime | None = None
