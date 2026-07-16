from fastapi.testclient import TestClient

from app.core.rate_limit import RateLimitDecision, RateLimiter
from app.main import create_app


class AllowAllRateLimiter(RateLimiter):
    async def check(self, tenant_id: str) -> RateLimitDecision:
        return RateLimitDecision(allowed=True, limit=60, remaining=59, reset_seconds=60)


def make_client() -> TestClient:
    app = create_app()
    from app.core.rate_limit import get_rate_limiter

    app.dependency_overrides[get_rate_limiter] = lambda: AllowAllRateLimiter(settings=None, redis_client=None)
    return TestClient(app)


def valid_payload() -> dict:
    return {
        "tenant_id": "tenant-a",
        "user_id": "developer",
        "model": "mock-chat",
        "agent": "systems_architect",
        "task": "Design a tenant-scoped code intelligence service for an AI platform.",
        "context": "The platform already has an AI gateway, RAG runtime, and web console.",
        "constraints": ["Keep data tenant-isolated", "Prefer incremental rollout"],
        "temperature": 0.1,
        "max_tokens": 800,
        "metadata": {},
    }


def test_developer_agent_runs_through_gateway() -> None:
    client = make_client()
    response = client.post("/v1/agents/run", json=valid_payload(), headers={"X-API-Key": "tenant-a-key"})

    assert response.status_code == 200
    body = response.json()
    assert body["tenant_id"] == "tenant-a"
    assert body["provider"] == "mock"
    assert body["agent"] == "systems_architect"
    assert body["title"] == "Systems Architect"
    assert body["sections"]["expected_output"]
    assert body["recommended_tests"]
    assert body["risk_controls"]
    assert body["usage"]["total_tokens"] > 0


def test_developer_agent_rejects_tenant_mismatch() -> None:
    client = make_client()
    payload = valid_payload()
    payload["tenant_id"] = "tenant-b"
    response = client.post("/v1/agents/run", json=payload, headers={"X-API-Key": "tenant-a-key"})

    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "tenant_mismatch"


def test_developer_agent_validates_agent_name() -> None:
    client = make_client()
    payload = valid_payload()
    payload["agent"] = "generic_helper"
    response = client.post("/v1/agents/run", json=payload, headers={"X-API-Key": "tenant-a-key"})

    assert response.status_code == 422
