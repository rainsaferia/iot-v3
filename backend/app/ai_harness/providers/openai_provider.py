import json
from typing import Any

import httpx

from app.ai_harness.providers.base import (
    LLMMessage,
    LLMProviderError,
    LLMResponse,
    LLMToolCall,
    LLMUsage,
)


class OpenAIProvider:
    """OpenAI-compatible Chat Completions adapter using httpx."""

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o-mini",
        base_url: str = "https://api.openai.com/v1",
        timeout_seconds: int = 60,
        temperature: float = 0.2,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.temperature = temperature

    async def generate(
        self,
        messages: list[LLMMessage],
        tools: list[dict[str, Any]] | None = None,
        response_schema: dict[str, Any] | None = None,
    ) -> LLMResponse:
        if not self.api_key:
            raise LLMProviderError("OPENAI_API_KEY is not configured.")

        payload: dict[str, Any] = {
            "model": self.model,
            "temperature": self.temperature,
            "messages": [m.model_dump(exclude_none=True) for m in messages],
        }
        if tools:
            payload["tools"] = tools
        if response_schema:
            payload["response_format"] = {"type": "json_object"}

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                resp = await client.post(
                    f"{self.base_url}/chat/completions", json=payload, headers=headers
                )
                resp.raise_for_status()
                body = resp.json()
        except httpx.HTTPError as exc:
            raise LLMProviderError(f"OpenAI request failed: {exc}") from exc

        choice = body["choices"][0]
        msg = choice["message"]
        tool_calls: list[LLMToolCall] = []
        for tc in msg.get("tool_calls") or []:
            fn = tc.get("function", {})
            raw_args = fn.get("arguments", "{}")
            args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
            tool_calls.append(
                LLMToolCall(id=tc.get("id", "call_1"), name=fn.get("name", ""), arguments=args)
            )

        usage_raw = body.get("usage", {})
        return LLMResponse(
            content=msg.get("content") or "",
            tool_calls=tool_calls,
            usage=LLMUsage(
                prompt_tokens=int(usage_raw.get("prompt_tokens", 0)),
                completion_tokens=int(usage_raw.get("completion_tokens", 0)),
                total_tokens=int(usage_raw.get("total_tokens", 0)),
            ),
            provider="openai",
            model=self.model,
            finish_reason=choice.get("finish_reason", "stop"),
        )

    async def health_check(self) -> bool:
        return bool(self.api_key)

    async def get_model_info(self) -> dict[str, Any]:
        return {"provider": "openai", "model": self.model, "base_url": self.base_url}
