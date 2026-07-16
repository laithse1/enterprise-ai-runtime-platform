import pytest
from fastapi import HTTPException

from app.core.config import Settings
from app.models.request_models import ChatCompletionRequest
from app.models.response_models import Usage
from app.providers.base import LLMProvider, ProviderError, ProviderResult
from app.providers.mock_provider import MockProvider
from app.services.gateway_service import GatewayService


class FailingProvider(LLMProvider):
    name = "failing"

    async def complete_chat(self, payload: ChatCompletionRequest) -> ProviderResult:
        raise ProviderError("temporary outage", code="provider_timeout", retryable=True)


class FakeRouter:
    def __init__(self) -> None:
        self.primary = FailingProvider()
        self.mock = MockProvider()

    def route(self, model: str) -> LLMProvider:
        return self.primary

    def fallback(self) -> LLMProvider:
        return self.mock


def payload() -> ChatCompletionRequest:
    return ChatCompletionRequest(
        tenant_id="tenant-a",
        user_id="user-1",
        model="gpt-demo",
        messages=[{"role": "user", "content": "Hello"}],
    )


@pytest.mark.asyncio
async def test_gateway_falls_back_to_mock_when_enabled() -> None:
    service = GatewayService(Settings(enable_provider_fallback=True, provider_retry_backoff_seconds=0))
    service.router = FakeRouter()

    response = await service.complete_chat(payload())

    assert response.provider == "mock"
    assert response.usage.total_tokens > 0


@pytest.mark.asyncio
async def test_gateway_returns_provider_error_when_fallback_disabled() -> None:
    service = GatewayService(Settings(enable_provider_fallback=False, provider_retry_backoff_seconds=0))
    service.router = FakeRouter()

    with pytest.raises(HTTPException) as exc:
        await service.complete_chat(payload())

    assert exc.value.status_code == 502
    assert exc.value.detail["code"] == "provider_timeout"
