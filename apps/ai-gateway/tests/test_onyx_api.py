from fastapi.testclient import TestClient

from app.core.rate_limit import RateLimitDecision, RateLimiter
from app.api import routes_onyx
from app.main import create_app
from app.models.onyx_models import OnyxChatRequest, OnyxChatResponse, OnyxCitation
from app.persistence.db import get_session
from app.services.secret_resolver import get_secret_resolver
from app.services.onyx_client import get_onyx_client


class AllowAllRateLimiter(RateLimiter):
    async def check(self, tenant_id: str) -> RateLimitDecision:
        return RateLimitDecision(allowed=True, limit=60, remaining=59, reset_seconds=60)


class FakeOnyxClient:
    last_kwargs: dict | None = None

    async def send_chat_message(self, payload: OnyxChatRequest, **kwargs) -> OnyxChatResponse:
        FakeOnyxClient.last_kwargs = kwargs
        return OnyxChatResponse(
            request_id="onyx-test-request",
            tenant_id=payload.tenant_id,
            answer=f"Onyx answer for: {payload.message}",
            citations=[
                OnyxCitation(
                    title="Architecture Guide",
                    source_type="github",
                    link="https://example.test/architecture",
                    document_id="doc-1",
                    metadata={"repo": "platform"},
                )
            ],
            message_id=42,
            chat_session_id="chat-1",
            latency_ms=12,
        )


class FakeOnyxTenantConfigRepository:
    def __init__(self, session) -> None:
        self.session = session

    async def get_config(self, tenant_id: str):
        return None

    @staticmethod
    def document_sets(config) -> list[str]:
        return []

    @staticmethod
    def source_types(config) -> list[str]:
        return []


class FakeEnabledOnyxTenantConfigRepository(FakeOnyxTenantConfigRepository):
    async def get_config(self, tenant_id: str):
        return type(
            "TenantOnyxConfig",
            (),
            {
                "is_enabled": True,
                "base_url": "http://onyx.local",
                "api_key_secret_ref": "env:ONYX_TENANT_A_API_KEY",
                "deep_research_enabled": True,
            },
        )()

    @staticmethod
    def document_sets(config) -> list[str]:
        return ["platform"]

    @staticmethod
    def source_types(config) -> list[str]:
        return ["github"]


def make_client() -> TestClient:
    app = create_app()
    from app.core.rate_limit import get_rate_limiter

    async def fake_session():
        yield object()

    app.dependency_overrides[get_rate_limiter] = lambda: AllowAllRateLimiter(settings=None, redis_client=None)
    app.dependency_overrides[get_onyx_client] = lambda: FakeOnyxClient()
    app.dependency_overrides[get_secret_resolver] = lambda: type(
        "FakeSecretResolver",
        (),
        {"resolve": lambda self, secret_ref: "onyx-secret" if secret_ref else None},
    )()
    app.dependency_overrides[get_session] = fake_session
    return TestClient(app)


def valid_payload() -> dict:
    return {
        "tenant_id": "tenant-a",
        "user_id": "demo-user",
        "message": "How should we structure enterprise search?",
        "search_filters": {"source_type": ["github"]},
        "deep_research": False,
        "metadata": {"workflow": "onyx_bridge_test"},
    }


def test_onyx_chat_bridge_returns_normalized_response(monkeypatch) -> None:
    FakeOnyxClient.last_kwargs = None
    monkeypatch.setattr(routes_onyx, "OnyxTenantConfigRepository", FakeOnyxTenantConfigRepository)
    client = make_client()
    response = client.post("/v1/onyx/chat", json=valid_payload(), headers={"X-API-Key": "tenant-a-key"})

    assert response.status_code == 200
    body = response.json()
    assert body["tenant_id"] == "tenant-a"
    assert body["provider"] == "onyx"
    assert body["answer"].startswith("Onyx answer")
    assert body["citations"][0]["title"] == "Architecture Guide"
    assert body["message_id"] == 42


def test_onyx_chat_applies_enabled_tenant_config(monkeypatch) -> None:
    FakeOnyxClient.last_kwargs = None
    monkeypatch.setattr(routes_onyx, "OnyxTenantConfigRepository", FakeEnabledOnyxTenantConfigRepository)
    client = make_client()

    response = client.post("/v1/onyx/chat", json=valid_payload(), headers={"X-API-Key": "tenant-a-key"})

    assert response.status_code == 200
    assert FakeOnyxClient.last_kwargs == {
        "base_url": "http://onyx.local",
        "api_key": "onyx-secret",
        "default_document_sets": ["platform"],
        "default_source_types": ["github"],
        "default_deep_research": True,
    }


def test_onyx_chat_rejects_tenant_mismatch(monkeypatch) -> None:
    monkeypatch.setattr(routes_onyx, "OnyxTenantConfigRepository", FakeOnyxTenantConfigRepository)
    client = make_client()
    payload = valid_payload()
    payload["tenant_id"] = "tenant-b"
    response = client.post("/v1/onyx/chat", json=payload, headers={"X-API-Key": "tenant-a-key"})

    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "tenant_mismatch"


def test_onyx_chat_requires_runtime_api_key(monkeypatch) -> None:
    monkeypatch.setattr(routes_onyx, "OnyxTenantConfigRepository", FakeOnyxTenantConfigRepository)
    client = make_client()
    response = client.post("/v1/onyx/chat", json=valid_payload())

    assert response.status_code == 401
    assert response.json()["detail"]["code"] == "missing_api_key"
