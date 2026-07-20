import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.key_management import generate_api_key, hash_api_key, verify_api_key
from app.models.request_models import ChatCompletionRequest
from app.models.response_models import Usage
from app.persistence.models import AIRequest, APIKey, ModelConfig, OnyxTenantConfig, Tenant


@dataclass(frozen=True)
class RequestLogRecord:
    request_id: str
    payload: ChatCompletionRequest
    provider: str
    status: str
    usage: Usage
    latency_ms: int
    policy_allowed: bool
    blocked_reason: str | None = None
    error_code: str | None = None


def compute_prompt_hash(payload: ChatCompletionRequest) -> str:
    normalized = json.dumps([message.model_dump() for message in payload.messages], sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


class RequestLogRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def record_request(self, record: RequestLogRecord) -> None:
        row = AIRequest(
            request_id=record.request_id,
            tenant_id=record.payload.tenant_id,
            user_id=record.payload.user_id,
            model=record.payload.model,
            provider=record.provider,
            prompt_hash=compute_prompt_hash(record.payload),
            status=record.status,
            input_tokens=record.usage.input_tokens,
            output_tokens=record.usage.output_tokens,
            total_tokens=record.usage.total_tokens,
            latency_ms=record.latency_ms,
            error_code=record.error_code,
            policy_allowed=record.policy_allowed,
            blocked_reason=record.blocked_reason,
        )
        self.session.add(row)
        await self.session.commit()


class TenantRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_tenants(self) -> list[Tenant]:
        result = await self.session.execute(select(Tenant).order_by(Tenant.created_at.desc()))
        return list(result.scalars().all())

    async def get_tenant(self, tenant_id: str) -> Tenant | None:
        return await self.session.get(Tenant, tenant_id)

    async def upsert_tenant(self, tenant_id: str, name: str, is_active: bool = True) -> Tenant:
        tenant = await self.get_tenant(tenant_id)
        if tenant is None:
            tenant = Tenant(id=tenant_id, name=name, is_active=is_active)
            self.session.add(tenant)
        else:
            tenant.name = name
            tenant.is_active = is_active
        await self.session.commit()
        await self.session.refresh(tenant)
        return tenant


class APIKeyRepository:
    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self.session = session
        self.settings = settings

    async def create_key(self, tenant_id: str, name: str, expires_at: datetime | None = None) -> tuple[APIKey, str]:
        plaintext = generate_api_key("ak")
        row = APIKey(
            tenant_id=tenant_id,
            name=name,
            key_hash=hash_api_key(plaintext, self.settings),
            key_prefix=plaintext[:12],
            expires_at=expires_at,
            is_active=True,
        )
        self.session.add(row)
        await self.session.commit()
        await self.session.refresh(row)
        return row, plaintext

    async def authenticate_key(self, api_key: str) -> APIKey | None:
        result = await self.session.execute(select(APIKey).where(APIKey.is_active.is_(True), APIKey.revoked_at.is_(None)))
        for row in result.scalars().all():
            if row.expires_at is not None and _is_expired(row.expires_at):
                continue
            if verify_api_key(api_key, row.key_hash, self.settings):
                return row
        return None

    async def list_keys(self, tenant_id: str) -> list[APIKey]:
        result = await self.session.execute(
            select(APIKey).where(APIKey.tenant_id == tenant_id).order_by(APIKey.created_at.desc())
        )
        return list(result.scalars().all())

    async def revoke_key(self, key_id: str) -> APIKey | None:
        key = await self.session.get(APIKey, key_id)
        if key is None:
            return None
        key.is_active = False
        key.revoked_at = datetime.utcnow()
        await self.session.commit()
        await self.session.refresh(key)
        return key


class ModelConfigRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_model_configs(self) -> list[ModelConfig]:
        result = await self.session.execute(select(ModelConfig).order_by(ModelConfig.model.asc()))
        return list(result.scalars().all())

    async def upsert_model_config(
        self,
        model: str,
        provider: str,
        is_enabled: bool = True,
        max_tokens_limit: int = 8192,
    ) -> ModelConfig:
        result = await self.session.execute(select(ModelConfig).where(ModelConfig.model == model))
        config = result.scalar_one_or_none()
        if config is None:
            config = ModelConfig(
                model=model,
                provider=provider,
                is_enabled=is_enabled,
                max_tokens_limit=max_tokens_limit,
            )
            self.session.add(config)
        else:
            config.provider = provider
            config.is_enabled = is_enabled
            config.max_tokens_limit = max_tokens_limit
        await self.session.commit()
        await self.session.refresh(config)
        return config


class OnyxTenantConfigRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_config(self, tenant_id: str) -> OnyxTenantConfig | None:
        return await self.session.get(OnyxTenantConfig, tenant_id)

    async def upsert_config(
        self,
        tenant_id: str,
        base_url: str | None,
        api_key_secret_ref: str | None,
        document_sets: list[str],
        source_types: list[str],
        deep_research_enabled: bool,
        is_enabled: bool,
    ) -> OnyxTenantConfig:
        config = await self.get_config(tenant_id)
        if config is None:
            config = OnyxTenantConfig(tenant_id=tenant_id)
            self.session.add(config)

        config.base_url = _normalize_optional_string(base_url)
        config.api_key_secret_ref = _normalize_optional_string(api_key_secret_ref)
        config.document_sets_json = json.dumps(_normalize_string_list(document_sets))
        config.source_types_json = json.dumps(_normalize_string_list(source_types))
        config.deep_research_enabled = deep_research_enabled
        config.is_enabled = is_enabled

        await self.session.commit()
        await self.session.refresh(config)
        return config

    @staticmethod
    def document_sets(config: OnyxTenantConfig | None) -> list[str]:
        return _load_string_list(config.document_sets_json if config else "[]")

    @staticmethod
    def source_types(config: OnyxTenantConfig | None) -> list[str]:
        return _load_string_list(config.source_types_json if config else "[]")


def _is_expired(expires_at: datetime) -> bool:
    if expires_at.tzinfo is None:
        return expires_at <= datetime.utcnow()
    return expires_at <= datetime.now(timezone.utc)


def _normalize_optional_string(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _normalize_string_list(values: list[str]) -> list[str]:
    seen: set[str] = set()
    normalized: list[str] = []
    for value in values:
        item = value.strip()
        if item and item not in seen:
            normalized.append(item)
            seen.add(item)
    return normalized


def _load_string_list(raw: str) -> list[str]:
    try:
        values = json.loads(raw)
    except json.JSONDecodeError:
        return []
    if not isinstance(values, list):
        return []
    return [value for value in values if isinstance(value, str) and value.strip()]
