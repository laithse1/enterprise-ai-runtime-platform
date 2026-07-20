from datetime import datetime

from pydantic import BaseModel, Field


class TenantUpsertRequest(BaseModel):
    id: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=255)
    is_active: bool = True


class TenantResponse(BaseModel):
    id: str
    name: str
    is_active: bool
    created_at: datetime


class APIKeyCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    expires_at: datetime | None = None


class APIKeyCreateResponse(BaseModel):
    id: str
    tenant_id: str
    name: str
    key_prefix: str
    api_key: str
    expires_at: datetime | None


class APIKeyResponse(BaseModel):
    id: str
    tenant_id: str
    name: str
    key_prefix: str
    is_active: bool
    created_at: datetime
    expires_at: datetime | None
    revoked_at: datetime | None


class ModelConfigUpsertRequest(BaseModel):
    model: str = Field(min_length=1, max_length=128)
    provider: str = Field(min_length=1, max_length=64)
    is_enabled: bool = True
    max_tokens_limit: int = Field(default=8192, ge=1, le=200000)


class ModelConfigResponse(BaseModel):
    id: str
    model: str
    provider: str
    is_enabled: bool
    max_tokens_limit: int
    created_at: datetime
    updated_at: datetime


class OnyxTenantConfigUpsertRequest(BaseModel):
    base_url: str | None = Field(default=None, max_length=512)
    api_key_secret_ref: str | None = Field(default=None, max_length=512)
    document_sets: list[str] = Field(default_factory=list, max_length=50)
    source_types: list[str] = Field(default_factory=list, max_length=50)
    deep_research_enabled: bool = False
    is_enabled: bool = True


class OnyxTenantConfigResponse(BaseModel):
    tenant_id: str
    base_url: str | None
    api_key_secret_ref: str | None
    has_secret_ref: bool
    document_sets: list[str]
    source_types: list[str]
    deep_research_enabled: bool
    is_enabled: bool
    created_at: datetime
    updated_at: datetime
