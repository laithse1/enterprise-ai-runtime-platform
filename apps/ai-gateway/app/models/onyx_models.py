from typing import Any

from pydantic import BaseModel, Field


class OnyxChatRequest(BaseModel):
    tenant_id: str = Field(min_length=1)
    user_id: str = Field(min_length=1)
    message: str = Field(min_length=1, max_length=12000)
    search_filters: dict[str, Any] = Field(default_factory=dict)
    deep_research: bool = False
    metadata: dict[str, Any] = Field(default_factory=dict)


class OnyxCitation(BaseModel):
    title: str
    source_type: str | None = None
    link: str | None = None
    document_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class OnyxChatResponse(BaseModel):
    request_id: str
    tenant_id: str
    provider: str = "onyx"
    answer: str
    citations: list[OnyxCitation] = Field(default_factory=list)
    message_id: int | None = None
    chat_session_id: str | None = None
    latency_ms: int = Field(ge=0)
