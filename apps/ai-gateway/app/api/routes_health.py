from fastapi import APIRouter, HTTPException, status
from redis.asyncio import Redis
from sqlalchemy import text

from app.core.config import get_settings
from app.persistence.db import AsyncSessionLocal

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
async def ready() -> dict[str, str]:
    settings = get_settings()
    if not settings.readiness_check_dependencies:
        return {"status": "ready"}

    failures: list[str] = []
    if settings.redis_url:
        redis = Redis.from_url(settings.redis_url, encoding="utf-8", decode_responses=True)
        try:
            await redis.ping()
        except Exception:
            failures.append("redis")
        finally:
            await redis.aclose()

    if settings.request_logging_enabled:
        try:
            async with AsyncSessionLocal() as session:
                await session.execute(text("SELECT 1"))
        except Exception:
            failures.append("postgres")

    if failures:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "dependency_unavailable", "message": f"Readiness checks failed: {', '.join(failures)}."},
        )
    return {"status": "ready"}
