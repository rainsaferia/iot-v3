from typing import Any

from app.ai_harness.providers.base import LLMMessage, LLMProvider, LLMResponse
from app.ai_harness.providers.mock_provider import MockLLMProvider
from app.ai_harness.providers.ollama_provider import OllamaProvider
from app.ai_harness.providers.openai_provider import OpenAIProvider
from app.core.config import Settings


class ModelGateway:
    """Centralized provider-independent LLM gateway."""

    def __init__(self, provider: LLMProvider) -> None:
        self.provider = provider

    @classmethod
    def from_settings(cls, cfg: Settings) -> "ModelGateway":
        name = cfg.llm_provider.lower().strip()
        if name == "openai":
            return cls(
                OpenAIProvider(
                    api_key=cfg.openai_api_key,
                    model=cfg.llm_model,
                    base_url=cfg.openai_base_url,
                    timeout_seconds=cfg.llm_timeout_seconds,
                    temperature=cfg.llm_temperature,
                )
            )
        if name == "ollama":
            return cls(
                OllamaProvider(
                    base_url=cfg.ollama_base_url,
                    model=cfg.ollama_model,
                    timeout_seconds=cfg.llm_timeout_seconds,
                )
            )
        if name == "mock":
            return cls(MockLLMProvider())
        raise ValueError(f"Unsupported LLM provider: {cfg.llm_provider}")

    async def generate(
        self,
        messages: list[LLMMessage],
        tools: list[dict[str, Any]] | None = None,
        response_schema: dict[str, Any] | None = None,
    ) -> LLMResponse:
        return await self.provider.generate(
            messages=messages,
            tools=tools,
            response_schema=response_schema,
        )

    async def health_check(self) -> bool:
        return await self.provider.health_check()

    async def get_model_info(self) -> dict[str, Any]:
        return await self.provider.get_model_info()
