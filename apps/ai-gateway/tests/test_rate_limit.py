import pytest
from fastapi import HTTPException

from app.core.config import Settings
from app.core.rate_limit import RateLimiter


class FakeRedis:
    def __init__(self) -> None:
        self.count = 0

    async def incr(self, key: str) -> int:
        self.count += 1
        return self.count

    async def expire(self, key: str, seconds: int) -> None:
        return None


class BrokenRedis:
    async def incr(self, key: str) -> int:
        raise RuntimeError("redis unavailable")


@pytest.mark.asyncio
async def test_rate_limiter_blocks_after_limit() -> None:
    settings = Settings(default_rate_limit_per_minute=1)
    limiter = RateLimiter(settings=settings, redis_client=FakeRedis())

    first = await limiter.check("tenant-a")
    second = await limiter.check("tenant-a")

    assert first.allowed is True
    assert second.allowed is False


@pytest.mark.asyncio
async def test_rate_limiter_fails_closed_by_default() -> None:
    limiter = RateLimiter(settings=Settings(rate_limit_fail_open=False), redis_client=BrokenRedis())

    with pytest.raises(HTTPException) as exc:
        await limiter.check("tenant-a")

    assert exc.value.status_code == 503
