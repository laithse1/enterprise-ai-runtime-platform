from openai import APIConnectionError, APIStatusError, APITimeoutError, AsyncOpenAI

from app.core.config import Settings
from app.models.request_models import ChatCompletionRequest
from app.models.response_models import Usage
from app.providers.base import LLMProvider, ProviderError, ProviderResult


class OpenAIProvider(LLMProvider):
    name = "openai"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.client = AsyncOpenAI(api_key=settings.openai_api_key, timeout=settings.provider_timeout_seconds)

    async def complete_chat(self, payload: ChatCompletionRequest) -> ProviderResult:
        try:
            response = await self.client.chat.completions.create(
                model=payload.model,
                messages=[message.model_dump() for message in payload.messages],
                temperature=payload.temperature,
                max_tokens=payload.max_tokens,
            )
        except APITimeoutError as exc:
            raise ProviderError("OpenAI request timed out.", code="provider_timeout", retryable=True) from exc
        except APIConnectionError as exc:
            raise ProviderError("OpenAI connection failed.", code="provider_connection_error", retryable=True) from exc
        except APIStatusError as exc:
            retryable = exc.status_code >= 500
            raise ProviderError(
                f"OpenAI returned HTTP {exc.status_code}.",
                code="provider_http_error",
                retryable=retryable,
            ) from exc
        output_text = response.choices[0].message.content or ""
        usage = response.usage
        input_tokens = usage.prompt_tokens if usage else 0
        output_tokens = usage.completion_tokens if usage else 0
        return ProviderResult(
            provider=self.name,
            output_text=output_text,
            usage=Usage(
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=input_tokens + output_tokens,
            ),
        )
