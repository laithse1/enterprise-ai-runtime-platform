from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "local"
    openai_api_key: str | None = None
    database_url: str = "postgresql+asyncpg://ai_gateway:ai_gateway@localhost:5432/ai_gateway"
    redis_url: str = "redis://localhost:6379/0"
    api_key_secret: str = "local-development-secret"
    admin_api_key: str = "local-admin-key"
    allowed_api_keys: str = "tenant-a-key:tenant-a,tenant-b-key:tenant-b"
    database_api_keys_enabled: bool = False
    otel_exporter_otlp_endpoint: str | None = None
    default_rate_limit_per_minute: int = Field(default=60, ge=1)
    rate_limit_fail_open: bool = False
    default_provider: str = "mock"
    openai_model_prefixes: str = "gpt-"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model_prefixes: str = "medgemma,llama,mistral,qwen,gemma,phi,deepseek,codellama"
    rag_runtime_base_url: str = "http://localhost:8010"
    onyx_base_url: str | None = None
    onyx_api_key: str | None = None
    onyx_timeout_seconds: float = Field(default=60.0, gt=0)
    provider_timeout_seconds: float = Field(default=30.0, gt=0)
    enable_provider_fallback: bool = False
    provider_max_retries: int = Field(default=2, ge=0)
    provider_retry_backoff_seconds: float = Field(default=0.2, ge=0)
    request_logging_enabled: bool = False
    readiness_check_dependencies: bool = False
    max_prompt_characters: int = Field(default=12000, ge=1)
    blocked_prompt_keywords: str = ""
    api_key_hash_iterations: int = Field(default=120000, ge=10000)
    cors_allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8080,http://127.0.0.1:8080"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def api_key_tenant_map(self) -> dict[str, str]:
        pairs: dict[str, str] = {}
        for item in self.allowed_api_keys.split(","):
            if not item.strip():
                continue
            key, _, tenant_id = item.partition(":")
            if key and tenant_id:
                pairs[key.strip()] = tenant_id.strip()
        return pairs

    @property
    def openai_prefixes(self) -> tuple[str, ...]:
        return tuple(prefix.strip() for prefix in self.openai_model_prefixes.split(",") if prefix.strip())

    @property
    def ollama_prefixes(self) -> tuple[str, ...]:
        return tuple(prefix.strip() for prefix in self.ollama_model_prefixes.split(",") if prefix.strip())

    @property
    def blocked_keywords(self) -> tuple[str, ...]:
        return tuple(keyword.strip().lower() for keyword in self.blocked_prompt_keywords.split(",") if keyword.strip())

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_allowed_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
