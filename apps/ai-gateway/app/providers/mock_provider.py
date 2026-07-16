from app.models.request_models import ChatCompletionRequest
from app.models.response_models import Usage
from app.providers.base import LLMProvider, ProviderResult


class MockProvider(LLMProvider):
    name = "mock"

    async def complete_chat(self, payload: ChatCompletionRequest) -> ProviderResult:
        last_user_message = next((m.content for m in reversed(payload.messages) if m.role == "user"), "")
        output_text = f"Mock response for tenant {payload.tenant_id}: {last_user_message}"
        input_tokens = sum(max(1, len(message.content.split())) for message in payload.messages)
        output_tokens = max(1, len(output_text.split()))
        return ProviderResult(
            provider=self.name,
            output_text=output_text,
            usage=Usage(
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=input_tokens + output_tokens,
            ),
        )
