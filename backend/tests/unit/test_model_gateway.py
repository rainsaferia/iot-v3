import pytest

from app.ai_harness.providers.base import (
    LLMMessage,
    LLMProviderError,
    LLMResponse,
    LLMToolCall,
)
from app.ai_harness.providers.gateway import ModelGateway
from app.ai_harness.providers.mock_provider import MockLLMProvider
from app.core.config import Settings


@pytest.mark.asyncio
async def test_model_gateway_supports_mock_openai_ollama_and_rejects_unknown():
    gw_mock = ModelGateway.from_settings(Settings(llm_provider="mock"))
    assert (await gw_mock.get_model_info())["provider"] == "mock"

    gw_openai = ModelGateway.from_settings(Settings(llm_provider="openai", openai_api_key="sk-test"))
    assert (await gw_openai.get_model_info())["provider"] == "openai"

    gw_ollama = ModelGateway.from_settings(Settings(llm_provider="ollama"))
    assert (await gw_ollama.get_model_info())["provider"] == "ollama"

    with pytest.raises(ValueError, match="Unsupported LLM provider"):
        ModelGateway.from_settings(Settings(llm_provider="unknown_vendor"))


@pytest.mark.asyncio
async def test_mock_provider_scripted_sequence_and_failure():
    scripted = [
        LLMResponse(
            content="",
            tool_calls=[LLMToolCall(id="tc-1", name="query_telemetry", arguments={"metric": "temp"})],
            provider="mock",
            model="mock-v1",
        ),
        LLMResponse(content='{"outcome":"success","summary":"Done"}', provider="mock", model="mock-v1"),
    ]
    gw = ModelGateway(MockLLMProvider(scripted_responses=scripted))

    r1 = await gw.generate([LLMMessage(role="user", content="check temp")])
    assert len(r1.tool_calls) == 1
    assert r1.tool_calls[0].name == "query_telemetry"

    r2 = await gw.generate([LLMMessage(role="user", content="summarize")])
    assert "Done" in r2.content

    failing = ModelGateway(MockLLMProvider(fail_with=LLMProviderError("Provider timeout")))
    with pytest.raises(LLMProviderError) as exc_info:
        await failing.generate([LLMMessage(role="user", content="hello")])
    assert exc_info.value.code == "LLM_PROVIDER_UNAVAILABLE"
    assert exc_info.value.status_code == 503
