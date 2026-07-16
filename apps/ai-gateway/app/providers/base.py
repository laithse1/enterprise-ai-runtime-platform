from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.models.request_models import ChatCompletionRequest
from app.models.response_models import Usage


@dataclass(frozen=True)
class ProviderResult:
    provider: str
    output_text: str
    usage: Usage


class ProviderError(Exception):
    def __init__(self, message: str, *, code: str = "provider_error", retryable: bool = False) -> None:
        super().__init__(message)
        self.code = code
        self.retryable = retryable


class LLMProvider(ABC):
    name: str

    @abstractmethod
    async def complete_chat(self, payload: ChatCompletionRequest) -> ProviderResult:
        """Generate a chat completion for the normalized gateway request."""
