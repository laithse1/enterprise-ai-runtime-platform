from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.security import require_admin
from app.models.admin_models import (
    APIKeyCreateRequest,
    APIKeyCreateResponse,
    APIKeyResponse,
    ModelConfigResponse,
    ModelConfigUpsertRequest,
    OnyxTenantConfigResponse,
    OnyxTenantConfigUpsertRequest,
    TenantResponse,
    TenantUpsertRequest,
)
from app.persistence.db import get_session
from app.persistence.models import OnyxTenantConfig
from app.persistence.repositories import APIKeyRepository, ModelConfigRepository, OnyxTenantConfigRepository, TenantRepository

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


@router.get("/tenants", response_model=list[TenantResponse])
async def list_tenants(session: AsyncSession = Depends(get_session)) -> list[TenantResponse]:
    tenants = await TenantRepository(session).list_tenants()
    return [TenantResponse.model_validate(tenant, from_attributes=True) for tenant in tenants]


@router.put("/tenants/{tenant_id}", response_model=TenantResponse)
async def upsert_tenant(
    tenant_id: str,
    payload: TenantUpsertRequest,
    session: AsyncSession = Depends(get_session),
) -> TenantResponse:
    if payload.id != tenant_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "tenant_id_mismatch", "message": "Path tenant_id must match payload id."},
        )
    tenant = await TenantRepository(session).upsert_tenant(payload.id, payload.name, payload.is_active)
    return TenantResponse.model_validate(tenant, from_attributes=True)


@router.post("/tenants/{tenant_id}/api-keys", response_model=APIKeyCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_api_key(
    tenant_id: str,
    payload: APIKeyCreateRequest,
    session: AsyncSession = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> APIKeyCreateResponse:
    tenant = await TenantRepository(session).get_tenant(tenant_id)
    if tenant is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "tenant_not_found", "message": "Tenant does not exist."},
        )
    key, plaintext = await APIKeyRepository(session, settings).create_key(tenant_id, payload.name, payload.expires_at)
    return APIKeyCreateResponse(
        id=key.id,
        tenant_id=key.tenant_id,
        name=key.name,
        key_prefix=key.key_prefix,
        api_key=plaintext,
        expires_at=key.expires_at,
    )


@router.get("/tenants/{tenant_id}/api-keys", response_model=list[APIKeyResponse])
async def list_api_keys(
    tenant_id: str,
    session: AsyncSession = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> list[APIKeyResponse]:
    keys = await APIKeyRepository(session, settings).list_keys(tenant_id)
    return [APIKeyResponse.model_validate(key, from_attributes=True) for key in keys]


@router.get("/tenants/{tenant_id}/onyx-config", response_model=OnyxTenantConfigResponse)
async def get_onyx_tenant_config(
    tenant_id: str,
    session: AsyncSession = Depends(get_session),
) -> OnyxTenantConfigResponse:
    tenant = await TenantRepository(session).get_tenant(tenant_id)
    if tenant is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "tenant_not_found", "message": "Tenant does not exist."},
        )
    config = await OnyxTenantConfigRepository(session).get_config(tenant_id)
    if config is None:
        now = datetime.now(timezone.utc)
        return OnyxTenantConfigResponse(
            tenant_id=tenant_id,
            base_url=None,
            api_key_secret_ref=None,
            has_secret_ref=False,
            document_sets=[],
            source_types=[],
            deep_research_enabled=False,
            is_enabled=False,
            created_at=now,
            updated_at=now,
        )
    return _onyx_config_response(config)


@router.put("/tenants/{tenant_id}/onyx-config", response_model=OnyxTenantConfigResponse)
async def upsert_onyx_tenant_config(
    tenant_id: str,
    payload: OnyxTenantConfigUpsertRequest,
    session: AsyncSession = Depends(get_session),
) -> OnyxTenantConfigResponse:
    tenant = await TenantRepository(session).get_tenant(tenant_id)
    if tenant is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "tenant_not_found", "message": "Tenant does not exist."},
        )
    config = await OnyxTenantConfigRepository(session).upsert_config(
        tenant_id=tenant_id,
        base_url=payload.base_url,
        api_key_secret_ref=payload.api_key_secret_ref,
        document_sets=payload.document_sets,
        source_types=payload.source_types,
        deep_research_enabled=payload.deep_research_enabled,
        is_enabled=payload.is_enabled,
    )
    return _onyx_config_response(config)


@router.post("/api-keys/{key_id}/revoke", response_model=APIKeyResponse)
async def revoke_api_key(
    key_id: str,
    session: AsyncSession = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> APIKeyResponse:
    key = await APIKeyRepository(session, settings).revoke_key(key_id)
    if key is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "api_key_not_found", "message": "API key does not exist."},
        )
    return APIKeyResponse.model_validate(key, from_attributes=True)


@router.get("/model-configs", response_model=list[ModelConfigResponse])
async def list_model_configs(session: AsyncSession = Depends(get_session)) -> list[ModelConfigResponse]:
    configs = await ModelConfigRepository(session).list_model_configs()
    return [ModelConfigResponse.model_validate(config, from_attributes=True) for config in configs]


@router.put("/model-configs/{model}", response_model=ModelConfigResponse)
async def upsert_model_config(
    model: str,
    payload: ModelConfigUpsertRequest,
    session: AsyncSession = Depends(get_session),
) -> ModelConfigResponse:
    if payload.model != model:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "model_mismatch", "message": "Path model must match payload model."},
        )
    config = await ModelConfigRepository(session).upsert_model_config(
        model=payload.model,
        provider=payload.provider,
        is_enabled=payload.is_enabled,
        max_tokens_limit=payload.max_tokens_limit,
    )
    return ModelConfigResponse.model_validate(config, from_attributes=True)


def _onyx_config_response(config: OnyxTenantConfig) -> OnyxTenantConfigResponse:
    return OnyxTenantConfigResponse(
        tenant_id=config.tenant_id,
        base_url=config.base_url,
        api_key_secret_ref=config.api_key_secret_ref,
        has_secret_ref=bool(config.api_key_secret_ref),
        document_sets=OnyxTenantConfigRepository.document_sets(config),
        source_types=OnyxTenantConfigRepository.source_types(config),
        deep_research_enabled=config.deep_research_enabled,
        is_enabled=config.is_enabled,
        created_at=config.created_at,
        updated_at=config.updated_at,
    )
