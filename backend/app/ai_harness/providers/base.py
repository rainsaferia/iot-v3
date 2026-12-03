from typing import Any, Literal, Protocol

from pydantic import BaseModel, Field

from app.core.exceptions import AppError


class LLMMessage(BaseModel):
    role: Literal["system", "user", "assistant", "tool"]
    content: str
    tool_call_id: str | None = None
    name: str | None = None


class LLMToolCall(BaseModel):
    id: str
    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)


class LLMUsage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class LLMResponse(BaseModel):
    content: str = ""
    tool_calls: list[LLMToolCall] = Field(default_factory=list)
    usage: LLMUsage = Field(default_factory=LLMUsage)
    provider: str
    model: str
    finish_reason: str = "stop"


class LLMProviderError(AppError):
    """Raised when an external/local LLM provider fails or is unreachable."""

    def __init__(
        self,
        message: str = "LLM provider is currently unavailable.",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            code="LLM_PROVIDER_UNAVAILABLE",
            message=message,
            status_code=503,
            retryable=True,
            details=details,
        )


class LLMProvider(Protocol):
    async def generate(
        self,
        messages: list[LLMMessage],
        tools: list[dict[str, Any]] | None = None,
        response_schema: dict[str, Any] | None = None,
    ) -> LLMResponse: ...

    async def health_check(self) -> bool: ...

    async def get_model_info(self) -> dict[str, Any]: ...
