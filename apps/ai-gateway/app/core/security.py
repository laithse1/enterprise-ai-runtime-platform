from dataclasses import dataclass

import hmac

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.persistence.db import get_session
from app.persistence.repositories import APIKeyRepository


@dataclass(frozen=True)
class AuthenticatedTenant:
    api_key: str
    tenant_id: str


async def require_tenant(
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    session: AsyncSession = Depends(get_session),
) -> AuthenticatedTenant:
    settings: Settings = get_settings()
    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "missing_api_key", "message": "X-API-Key header is required."},
        )

    if settings.database_api_keys_enabled:
        key_record = await APIKeyRepository(session, settings).authenticate_key(x_api_key)
        if key_record is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={"code": "invalid_api_key", "message": "API key is invalid."},
            )
        return AuthenticatedTenant(api_key=x_api_key, tenant_id=key_record.tenant_id)

    tenant_id = settings.api_key_tenant_map.get(x_api_key)
    if tenant_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "invalid_api_key", "message": "API key is invalid."},
        )

    return AuthenticatedTenant(api_key=x_api_key, tenant_id=tenant_id)


async def require_admin(
    x_admin_api_key: str | None = Header(default=None, alias="X-Admin-API-Key"),
) -> None:
    settings: Settings = get_settings()
    if not x_admin_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "missing_admin_api_key", "message": "X-Admin-API-Key header is required."},
        )
    if not hmac.compare_digest(x_admin_api_key, settings.admin_api_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "invalid_admin_api_key", "message": "Admin API key is invalid."},
        )
