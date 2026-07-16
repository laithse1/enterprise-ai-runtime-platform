from typing import Any

from pydantic import BaseModel, Field


class DocumentIngestRequest(BaseModel):
    tenant_id: str = Field(min_length=1)
    source_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    content: str = Field(min_length=1)
    metadata: dict[str, Any] = Field(default_factory=dict)


class DocumentChunkResponse(BaseModel):
    chunk_id: str
    document_id: str
    tenant_id: str
    source_id: str
    title: str
    chunk_index: int
    text: str
    metadata: dict[str, Any]


class DocumentIngestResponse(BaseModel):
    document_id: str
    tenant_id: str
    source_id: str
    title: str
    chunk_count: int


class RagQueryRequest(BaseModel):
    tenant_id: str = Field(min_length=1)
    query: str = Field(min_length=1)
    top_k: int | None = Field(default=None, ge=1, le=20)
    require_citations: bool = True
    metadata_filter: dict[str, Any] = Field(default_factory=dict)


class Citation(BaseModel):
    document_id: str
    chunk_id: str
    source_id: str
    title: str
    chunk_index: int
    score: float
    text: str
    metadata: dict[str, Any]


class RagQueryResponse(BaseModel):
    tenant_id: str
    query: str
    answer: str
    citations: list[Citation]
