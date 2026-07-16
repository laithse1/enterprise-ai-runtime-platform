import pytest

from app.models.request_models import ChatCompletionRequest
from app.providers.mock_provider import MockProvider


@pytest.mark.asyncio
async def test_mock_provider_returns_usage() -> None:
    provider = MockProvider()
    payload = ChatCompletionRequest(
        tenant_id="tenant-a",
        user_id="user-1",
        model="mock-chat",
        messages=[{"role": "user", "content": "Summarize platform engineering"}],
    )

    result = await provider.complete_chat(payload)

    assert result.provider == "mock"
    assert "tenant-a" in result.output_text
    assert result.usage.total_tokens == result.usage.input_tokens + result.usage.output_tokens
