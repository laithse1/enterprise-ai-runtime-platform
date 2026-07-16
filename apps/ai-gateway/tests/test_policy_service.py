from app.core.config import Settings
from app.models.request_models import ChatCompletionRequest
from app.services.policy_service import PolicyService


def make_payload(content: str) -> ChatCompletionRequest:
    return ChatCompletionRequest(
        tenant_id="tenant-a",
        user_id="user-1",
        model="mock-chat",
        messages=[{"role": "user", "content": content}],
    )


def test_policy_blocks_configured_keywords() -> None:
    service = PolicyService(Settings(blocked_prompt_keywords="secret-project"))

    decision = service.evaluate(make_payload("Tell me about secret-project"))

    assert decision.allowed is False
    assert decision.blocked_reason == "blocked_keyword:secret-project"


def test_policy_blocks_over_max_prompt_length() -> None:
    service = PolicyService(Settings(max_prompt_characters=5))

    decision = service.evaluate(make_payload("too long"))

    assert decision.allowed is False
    assert decision.blocked_reason == "max_prompt_length_exceeded"
