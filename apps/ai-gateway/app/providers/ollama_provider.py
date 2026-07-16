import httpx

from app.core.config import Settings
from app.models.request_models import ChatCompletionRequest
from app.models.response_models import Usage
from app.providers.base import LLMProvider, ProviderError, ProviderResult


class OllamaProvider(LLMProvider):
    name = "ollama"

    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None) -> None:
        self.settings = settings
        self.base_url = settings.ollama_base_url.rstrip("/")
        self.client = client

    async def complete_chat(self, payload: ChatCompletionRequest) -> ProviderResult:
        request_body = {
            "model": payload.model,
            "messages": [message.model_dump() for message in payload.messages],
            "stream": False,
            "options": {
                "temperature": payload.temperature,
                "num_predict": payload.max_tokens,
            },
        }
        try:
            if self.client is not None:
                response = await self.client.post(f"{self.base_url}/api/chat", json=request_body)
                response.raise_for_status()
            else:
                async with httpx.AsyncClient(timeout=self.settings.provider_timeout_seconds) as client:
                    response = await client.post(f"{self.base_url}/api/chat", json=request_body)
                    response.raise_for_status()
        except httpx.TimeoutException as exc:
            raise ProviderError("Ollama request timed out.", code="provider_timeout", retryable=True) from exc
        except httpx.ConnectError as exc:
            raise ProviderError("Ollama is unavailable.", code="provider_connection_error", retryable=True) from exc
        except httpx.HTTPStatusError as exc:
            retryable = exc.response.status_code >= 500
            raise ProviderError(
                f"Ollama returned HTTP {exc.response.status_code}.",
                code="provider_http_error",
                retryable=retryable,
            ) from exc
        except httpx.HTTPError as exc:
            raise ProviderError("Ollama request failed.", code="provider_error", retryable=True) from exc

        body = response.json()
        message = body.get("message") or {}
        output_text = message.get("content") or body.get("response") or ""
        input_tokens = int(body.get("prompt_eval_count") or 0)
        output_tokens = int(body.get("eval_count") or 0)
        return ProviderResult(
            provider=self.name,
            output_text=output_text,
            usage=Usage(
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=input_tokens + output_tokens,
            ),
        )
