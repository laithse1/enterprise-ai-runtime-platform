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
        "user_id": "demo-user",
        "model": "mock-chat",
        "messages": [{"role": "user", "content": "Hello"}],
        "temperature": 0.2,
        "max_tokens": 100,
        "metadata": {},
    }


def test_chat_completion_with_mock_provider() -> None:
    client = make_client()
    response = client.post("/v1/chat/completions", json=valid_payload(), headers={"X-API-Key": "tenant-a-key"})

    assert response.status_code == 200
    body = response.json()
    assert body["tenant_id"] == "tenant-a"
    assert body["provider"] == "mock"
    assert body["usage"]["total_tokens"] > 0


def test_missing_api_key_returns_401() -> None:
    client = make_client()
    response = client.post("/v1/chat/completions", json=valid_payload())

    assert response.status_code == 401
    assert response.json()["detail"]["code"] == "missing_api_key"


def test_invalid_api_key_returns_401() -> None:
    client = make_client()
    response = client.post("/v1/chat/completions", json=valid_payload(), headers={"X-API-Key": "wrong"})

    assert response.status_code == 401
    assert response.json()["detail"]["code"] == "invalid_api_key"


def test_tenant_mismatch_returns_403() -> None:
    client = make_client()
    payload = valid_payload()
    payload["tenant_id"] = "tenant-b"
    response = client.post("/v1/chat/completions", json=payload, headers={"X-API-Key": "tenant-a-key"})

    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "tenant_mismatch"


def test_request_validation_rejects_empty_messages() -> None:
    client = make_client()
    payload = valid_payload()
    payload["messages"] = []
    response = client.post("/v1/chat/completions", json=payload, headers={"X-API-Key": "tenant-a-key"})

    assert response.status_code == 422
