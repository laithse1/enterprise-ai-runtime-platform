from typing import Any

from pydantic import BaseModel, Field

from app.models.response_models import Usage


class GatewayRagQueryRequest(BaseModel):
    tenant_id: str = Field(min_length=1)
    user_id: str = Field(min_length=1)
    model: str = Field(default="medgemma:4b", min_length=1)
    query: str = Field(min_length=1)
    top_k: int | None = Field(default=None, ge=1, le=20)
    require_citations: bool = True
    metadata_filter: dict[str, Any] = Field(default_factory=dict)
    temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    max_tokens: int = Field(default=500, ge=1, le=8192)
    metadata: dict[str, Any] = Field(default_factory=dict)


class RagCitation(BaseModel):
    document_id: str
    chunk_id: str
    source_id: str
    title: str
    chunk_index: int
    score: float
    text: str
    metadata: dict[str, Any]


class GatewayRagQueryResponse(BaseModel):
    request_id: str
    tenant_id: str
    model: str
    provider: str
    query: str
    answer: str
    citations: list[RagCitation]
    usage: Usage
    latency_ms: int = Field(ge=0)
