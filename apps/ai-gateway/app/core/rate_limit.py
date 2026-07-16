import time
from dataclasses import dataclass

from fastapi import HTTPException, status
from redis.asyncio import Redis
from opentelemetry import trace

from app.core.config import Settings, get_settings
from app.core.metrics import RATE_LIMITED_TOTAL

tracer = trace.get_tracer(__name__)


@dataclass(frozen=True)
class RateLimitDecision:
    allowed: bool
    limit: int
    remaining: int
    reset_seconds: int


class RateLimiter:
    def __init__(self, settings: Settings, redis_client: Redis | None = None) -> None:
        self.settings = settings
        self.redis = redis_client

    async def check(self, tenant_id: str) -> RateLimitDecision:
        limit = self.settings.default_rate_limit_per_minute
        window = int(time.time() // 60)
        reset_seconds = 60 - int(time.time() % 60)
        key = f"rate-limit:{tenant_id}:{window}"

        if self.redis is None:
            return RateLimitDecision(allowed=True, limit=limit, remaining=limit - 1, reset_seconds=reset_seconds)

        try:
            with tracer.start_as_current_span("redis.rate_limit_check") as span:
                span.set_attribute("tenant_id", tenant_id)
                count = await self.redis.incr(key)
                if count == 1:
                    await self.redis.expire(key, reset_seconds)
        except Exception as exc:
            if self.settings.rate_limit_fail_open:
                return RateLimitDecision(allowed=True, limit=limit, remaining=limit - 1, reset_seconds=reset_seconds)
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={"code": "rate_limiter_unavailable", "message": "Rate limiter is unavailable."},
            ) from exc

        remaining = max(limit - count, 0)
        allowed = count <= limit
        if not allowed:
            RATE_LIMITED_TOTAL.labels(tenant_id=tenant_id).inc()
        return RateLimitDecision(allowed=allowed, limit=limit, remaining=remaining, reset_seconds=reset_seconds)


def get_rate_limiter() -> RateLimiter:
    settings: Settings = get_settings()
    redis_client: Redis | None = None
    if settings.redis_url:
        redis_client = Redis.from_url(settings.redis_url, encoding="utf-8", decode_responses=True)
    return RateLimiter(settings=settings, redis_client=redis_client)
