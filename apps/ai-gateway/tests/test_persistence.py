import pytest

from app.models.request_models import ChatCompletionRequest
from app.models.response_models import Usage
from app.persistence.models import AIRequest, Tenant
from app.persistence.repositories import RequestLogRecord, RequestLogRepository, compute_prompt_hash


class FakeSession:
    def __init__(self) -> None:
        self.added = []
        self.committed = False

    def add(self, row: object) -> None:
        self.added.append(row)

    async def commit(self) -> None:
        self.committed = True


def payload() -> ChatCompletionRequest:
    return ChatCompletionRequest(
        tenant_id="tenant-a",
        user_id="user-1",
        model="mock-chat",
        messages=[{"role": "user", "content": "Hello private prompt"}],
    )


def test_prompt_hash_is_sha256_without_raw_prompt() -> None:
    prompt_hash = compute_prompt_hash(payload())

    assert len(prompt_hash) == 64
    assert "Hello private prompt" not in prompt_hash


@pytest.mark.asyncio
async def test_request_log_repository_maps_record_to_ai_request() -> None:
    session = FakeSession()
    repository = RequestLogRepository(session)

    await repository.record_request(
        RequestLogRecord(
            request_id="req-1",
            payload=payload(),
            provider="mock",
            status="success",
            usage=Usage(input_tokens=3, output_tokens=4, total_tokens=7),
            latency_ms=12,
            policy_allowed=True,
        )
    )

    assert session.committed is True
    assert len(session.added) == 1
    row = session.added[0]
    assert isinstance(row, AIRequest)
    assert row.prompt_hash == compute_prompt_hash(payload())
    assert row.total_tokens == 7


def test_persistence_models_define_expected_tables() -> None:
    assert Tenant.__tablename__ == "tenants"
    assert AIRequest.__tablename__ == "ai_requests"
