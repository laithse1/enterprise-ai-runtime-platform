from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "local"
    chunk_size_characters: int = Field(default=800, ge=100)
    chunk_overlap_characters: int = Field(default=120, ge=0)
    embedding_dimensions: int = Field(default=64, ge=8)
    default_top_k: int = Field(default=4, ge=1, le=20)
    max_document_characters: int = Field(default=50000, ge=1000)
    cors_allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8080,http://127.0.0.1:8080"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_allowed_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
