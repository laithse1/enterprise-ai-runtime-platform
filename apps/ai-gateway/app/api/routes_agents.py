from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.core.rate_limit import RateLimitDecision, RateLimiter, get_rate_limiter
from app.core.security import AuthenticatedTenant, require_tenant
from app.models.agent_models import DeveloperAgentRequest, DeveloperAgentResponse
from app.models.response_models import ErrorResponse
from app.services.gateway_service import GatewayService, get_gateway_service

router = APIRouter(prefix="/v1/agents", tags=["agents"])


@router.post(
    "/run",
    response_model=DeveloperAgentResponse,
    responses={
        400: {"model": ErrorResponse},
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
async def run_developer_agent(
    payload: DeveloperAgentRequest,
    response: Response,
    tenant: AuthenticatedTenant = Depends(require_tenant),
    limiter: RateLimiter = Depends(get_rate_limiter),
    gateway: GatewayService = Depends(get_gateway_service),
) -> DeveloperAgentResponse:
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

    return await gateway.run_developer_agent(payload)


def _apply_rate_limit_headers(response: Response, decision: RateLimitDecision) -> None:
    response.headers["X-RateLimit-Limit"] = str(decision.limit)
    response.headers["X-RateLimit-Remaining"] = str(decision.remaining)
    response.headers["X-RateLimit-Reset"] = str(decision.reset_seconds)
