from dataclasses import dataclass

from app.core.config import Settings, get_settings
from app.models.request_models import ChatCompletionRequest


@dataclass(frozen=True)
class PolicyDecision:
    allowed: bool
    blocked_reason: str | None = None


class PolicyService:
    """First-pass prompt governance checks for the gateway."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def evaluate(self, payload: ChatCompletionRequest) -> PolicyDecision:
        combined = "\n".join(message.content for message in payload.messages)
        if not combined.strip():
            return PolicyDecision(allowed=False, blocked_reason="empty_content")
        if len(combined) > self.settings.max_prompt_characters:
            return PolicyDecision(allowed=False, blocked_reason="max_prompt_length_exceeded")
        lowered = combined.lower()
        for keyword in self.settings.blocked_keywords:
            if keyword in lowered:
                return PolicyDecision(allowed=False, blocked_reason=f"blocked_keyword:{keyword}")
        return PolicyDecision(allowed=True)


def get_policy_service() -> PolicyService:
    return PolicyService(get_settings())
