import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.rate_limit import RateLimitDecision, RateLimiter, get_rate_limiter
from app.main import create_app
from app.models.rag_models import GatewayRagQueryRequest, RagCitation
from app.models.request_models import ChatCompletionRequest
from app.models.response_models import Usage
from app.providers.base import LLMProvider, ProviderResult
from app.services.gateway_service import GatewayService
from app.services.rag_client import RagRuntimeClient


class AllowAllRateLimiter(RateLimiter):
    async def check(self, tenant_id: str) -> RateLimitDecision:
        return RateLimitDecision(allowed=True, limit=60, remaining=59, reset_seconds=60)


class EchoProvider(LLMProvider):
    name = "echo"

    async def complete_chat(self, payload: ChatCompletionRequest) -> ProviderResult:
        return ProviderResult(
            provider=self.name,
            output_text=f"Grounded answer for: {payload.messages[-1].content[:80]}",
            usage=Usage(input_tokens=10, output_tokens=12, total_tokens=22),
        )


class EchoRouter:
    def route(self, model: str) -> LLMProvider:
        return EchoProvider()

    def fallback(self) -> LLMProvider:
        return EchoProvider()


class FakeRagClient(RagRuntimeClient):
    async def retrieve(self, payload: GatewayRagQueryRequest) -> list[RagCitation]:
        return [
            RagCitation(
                document_id="doc-1",
                chunk_id="chunk-1",
                source_id="policy-1",
                title="VPN Policy",
                chunk_index=0,
                score=0.91,
                text="Employees must use VPN on unmanaged networks.",
                metadata={"domain": "it"},
            )
        ]


class FakeGatewayService(GatewayService):
    def __init__(self) -> None:
        super().__init__(Settings(provider_retry_backoff_seconds=0))
        self.router = EchoRouter()

    async def complete_rag_query(self, payload: GatewayRagQueryRequest, rag_client: RagRuntimeClient | None = None):
        return await super().complete_rag_query(payload, rag_client=FakeRagClient(Settings()))


def make_client() -> TestClient:
    app = create_app()
    from app.services.gateway_service import get_gateway_service

    app.dependency_overrides[get_rate_limiter] = lambda: AllowAllRateLimiter(settings=None, redis_client=None)
    app.dependency_overrides[get_gateway_service] = lambda: FakeGatewayService()
    return TestClient(app)


def valid_payload() -> dict:
    return {
        "tenant_id": "tenant-a",
        "user_id": "demo-user",
        "model": "medgemma:4b",
        "query": "When should employees use VPN?",
        "top_k": 3,
        "require_citations": True,
        "metadata_filter": {"domain": "it"},
        "temperature": 0.2,
        "max_tokens": 200,
        "metadata": {"workflow": "test"},
    }


def test_gateway_rag_query_returns_answer_and_citations() -> None:
    client = make_client()

    response = client.post("/v1/rag/query", json=valid_payload(), headers={"X-API-Key": "tenant-a-key"})

    assert response.status_code == 200
    body = response.json()
    assert body["provider"] == "echo"
    assert body["citations"][0]["source_id"] == "policy-1"
    assert body["usage"]["total_tokens"] == 22


def test_gateway_rag_query_enforces_tenant_match() -> None:
    client = make_client()
    payload = valid_payload()
    payload["tenant_id"] = "tenant-b"

    response = client.post("/v1/rag/query", json=payload, headers={"X-API-Key": "tenant-a-key"})

    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "tenant_mismatch"
