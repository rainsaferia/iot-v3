from typing import Any

import httpx

from app.ai_harness.providers.base import (
    LLMMessage,
    LLMProviderError,
    LLMResponse,
    LLMToolCall,
    LLMUsage,
)


class OllamaProvider:
    """Local Ollama /api/chat adapter."""

    def __init__(
        self,
        base_url: str = "http://host.docker.internal:11434",
        model: str = "llama3.1",
        timeout_seconds: int = 60,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_seconds = timeout_seconds

    async def generate(
        self,
        messages: list[LLMMessage],
        tools: list[dict[str, Any]] | None = None,
        response_schema: dict[str, Any] | None = None,
    ) -> LLMResponse:
        payload: dict[str, Any] = {
            "model": self.model,
            "stream": False,
            "messages": [m.model_dump(exclude_none=True) for m in messages],
        }
        if tools:
            payload["tools"] = tools

        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                resp = await client.post(f"{self.base_url}/api/chat", json=payload)
                resp.raise_for_status()
                body = resp.json()
        except httpx.HTTPError as exc:
            raise LLMProviderError(f"Ollama request failed: {exc}") from exc

        msg = body.get("message", {})
        tool_calls: list[LLMToolCall] = []
        for idx, tc in enumerate(msg.get("tool_calls") or []):
            fn = tc.get("function", {})
            tool_calls.append(
                LLMToolCall(
                    id=f"ollama_call_{idx}",
                    name=fn.get("name", ""),
                    arguments=fn.get("arguments") or {},
                )
            )

        return LLMResponse(
            content=msg.get("content") or "",
            tool_calls=tool_calls,
            usage=LLMUsage(
                prompt_tokens=int(body.get("prompt_eval_count", 0)),
                completion_tokens=int(body.get("eval_count", 0)),
                total_tokens=int(body.get("prompt_eval_count", 0)) + int(body.get("eval_count", 0)),
            ),
            provider="ollama",
            model=self.model,
        )

    async def health_check(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                return resp.status_code == 200
        except httpx.HTTPError:
            return False

    async def get_model_info(self) -> dict[str, Any]:
        return {"provider": "ollama", "model": self.model, "base_url": self.base_url}
