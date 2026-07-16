from app.core.config import Settings
from app.providers.base import LLMProvider
from app.providers.mock_provider import MockProvider
from app.providers.ollama_provider import OllamaProvider
from app.providers.openai_provider import OpenAIProvider


class ProviderRouter:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.mock_provider = MockProvider()
        self.ollama_provider = OllamaProvider(settings)
        self.openai_provider = OpenAIProvider(settings) if settings.openai_api_key else None

    def route(self, model: str) -> LLMProvider:
        if model.startswith("mock"):
            return self.mock_provider
        if model.startswith(self.settings.ollama_prefixes):
            return self.ollama_provider
        if model.startswith(self.settings.openai_prefixes) and self.openai_provider is not None:
            return self.openai_provider
        if self.settings.default_provider == "ollama":
            return self.ollama_provider
        if self.settings.default_provider == "openai" and self.openai_provider is not None:
            return self.openai_provider
        return self.mock_provider

    def fallback(self) -> LLMProvider:
        return self.mock_provider
