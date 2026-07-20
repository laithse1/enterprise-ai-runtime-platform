from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.rate_limit import RateLimitDecision, RateLimiter, get_rate_limiter
from app.core.security import AuthenticatedTenant, require_tenant
from app.models.onyx_models import OnyxChatRequest, OnyxChatResponse
from app.models.response_models import ErrorResponse
from app.persistence.db import get_session
from app.persistence.repositories import OnyxTenantConfigRepository
from app.services.secret_resolver import SecretResolutionError, SecretResolver, get_secret_resolver
from app.services.onyx_client import OnyxClient, OnyxClientError, get_onyx_client

router = APIRouter(prefix="/v1/onyx", tags=["onyx"])


@router.post(
    "/chat",
    response_model=OnyxChatResponse,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
async def onyx_chat(
    payload: OnyxChatRequest,
    response: Response,
    tenant: AuthenticatedTenant = Depends(require_tenant),
    limiter: RateLimiter = Depends(get_rate_limiter),
    onyx: OnyxClient = Depends(get_onyx_client),
    secret_resolver: SecretResolver = Depends(get_secret_resolver),
    session: AsyncSession = Depends(get_session),
) -> OnyxChatResponse:
    if tenant.tenant_id != payload.tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "tenant_mismatch", "message": "API key tenant does not match request tenant_id."},
        )

    decision = await limiter.check(payload.tenant_id)
    _apply_rate_limit_headers(response, decision)
    if not decision.allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={"code": "rate_limited", "message": "Tenant rate limit exceeded."},
        )

    config = await OnyxTenantConfigRepository(session).get_config(payload.tenant_id)
    tenant_onyx_kwargs = {}
    if config and config.is_enabled:
        try:
            tenant_onyx_kwargs = {
                "base_url": config.base_url,
                "api_key": secret_resolver.resolve(config.api_key_secret_ref),
                "default_document_sets": OnyxTenantConfigRepository.document_sets(config),
                "default_source_types": OnyxTenantConfigRepository.source_types(config),
                "default_deep_research": config.deep_research_enabled,
            }
        except SecretResolutionError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={"code": exc.code, "message": str(exc)},
            ) from exc

    try:
        return await onyx.send_chat_message(payload, **tenant_onyx_kwargs)
    except OnyxClientError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": exc.code, "message": str(exc)},
        ) from exc


def _apply_rate_limit_headers(response: Response, decision: RateLimitDecision) -> None:
    response.headers["X-RateLimit-Limit"] = str(decision.limit)
    response.headers["X-RateLimit-Remaining"] = str(decision.remaining)
    response.headers["X-RateLimit-Reset"] = str(decision.reset_seconds)
