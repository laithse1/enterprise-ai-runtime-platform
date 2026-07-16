import httpx
import pytest

from app.core.config import Settings
from app.models.request_models import ChatCompletionRequest
from app.providers.base import ProviderError
from app.providers.ollama_provider import OllamaProvider
from app.providers.router import ProviderRouter


def payload(model: str = "medgemma:4b") -> ChatCompletionRequest:
    return ChatCompletionRequest(
        tenant_id="tenant-a",
        user_id="user-1",
        model=model,
        messages=[{"role": "user", "content": "Explain cardiomegaly in plain language."}],
        temperature=0.1,
        max_tokens=128,
    )


@pytest.mark.asyncio
async def test_ollama_provider_maps_chat_request_and_usage() -> None:
    captured: dict = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["json"] = request.read().decode("utf-8")
        return httpx.Response(
            200,
            json={
                "message": {"role": "assistant", "content": "Cardiomegaly means the heart looks enlarged."},
                "prompt_eval_count": 12,
                "eval_count": 8,
            },
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OllamaProvider(Settings(ollama_base_url="http://ollama.local"), client=client)

    result = await provider.complete_chat(payload())

    assert captured["url"] == "http://ollama.local/api/chat"
    assert result.provider == "ollama"
    assert "enlarged" in result.output_text
    assert result.usage.input_tokens == 12
    assert result.usage.output_tokens == 8
    await client.aclose()


@pytest.mark.asyncio
async def test_ollama_provider_raises_retryable_error_on_5xx() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"error": "loading"})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OllamaProvider(Settings(ollama_base_url="http://ollama.local"), client=client)

    with pytest.raises(ProviderError) as exc:
        await provider.complete_chat(payload())

    assert exc.value.code == "provider_http_error"
    assert exc.value.retryable is True
    await client.aclose()


def test_provider_router_routes_medgemma_to_ollama_even_when_default_is_mock() -> None:
    router = ProviderRouter(Settings(default_provider="mock"))

    provider = router.route("medgemma:4b")

    assert provider.name == "ollama"


def test_provider_router_can_default_to_ollama() -> None:
    router = ProviderRouter(Settings(default_provider="ollama"))

    provider = router.route("custom-local-model")

    assert provider.name == "ollama"
