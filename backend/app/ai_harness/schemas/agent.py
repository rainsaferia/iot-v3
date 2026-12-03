from typing import Any, Literal

from pydantic import BaseModel, Field


class AgentDefinition(BaseModel):
    agent_id: str
    slug: str
    name: str
    description: str
    risk_level: Literal["LOW", "MEDIUM", "HIGH"] = "LOW"
    max_iterations: int = 5
    max_tool_calls: int = 10
    timeout_seconds: int = 60
    enabled: bool = True


class AgentResponse(BaseModel):
    outcome: Literal["success", "needs_clarification", "partial", "rejected", "failed"]
    agent_id: str
    summary: str
    findings: list[dict[str, Any]] = Field(default_factory=list)
    evidence: list[dict[str, Any]] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    requires_approval: bool = False
    data: dict[str, Any] = Field(default_factory=dict)
