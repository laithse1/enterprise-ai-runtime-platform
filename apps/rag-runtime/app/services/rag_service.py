from fastapi import HTTPException, status

from app.core.config import Settings, get_settings
from app.models.schemas import Citation, DocumentIngestRequest, DocumentIngestResponse, RagQueryRequest, RagQueryResponse
from app.retrieval.chunking import chunk_text
from app.retrieval.embeddings import DeterministicEmbeddingService, cosine_similarity
from app.retrieval.repository import InMemoryDocumentRepository, repository


class RagService:
    def __init__(self, settings: Settings, document_repository: InMemoryDocumentRepository) -> None:
        self.settings = settings
        self.repository = document_repository
        self.embedding_service = DeterministicEmbeddingService(settings.embedding_dimensions)

    def ingest_document(self, payload: DocumentIngestRequest) -> DocumentIngestResponse:
        if len(payload.content) > self.settings.max_document_characters:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"code": "document_too_large", "message": "Document exceeds max_document_characters."},
            )
        chunks = chunk_text(
            payload.content,
            chunk_size=self.settings.chunk_size_characters,
            overlap=self.settings.chunk_overlap_characters,
        )
        stored_document = self.repository.upsert_document(
            tenant_id=payload.tenant_id,
            source_id=payload.source_id,
            title=payload.title,
            metadata=payload.metadata,
            chunks=[(chunk, self.embedding_service.embed(chunk)) for chunk in chunks],
        )
        return DocumentIngestResponse(
            document_id=stored_document.document_id,
            tenant_id=stored_document.tenant_id,
            source_id=stored_document.source_id,
            title=stored_document.title,
            chunk_count=len(stored_document.chunks),
        )

    def query(self, payload: RagQueryRequest) -> RagQueryResponse:
        top_k = payload.top_k or self.settings.default_top_k
        query_embedding = self.embedding_service.embed(payload.query)
        scored = [
            (cosine_similarity(query_embedding, chunk.embedding), chunk)
            for chunk in self.repository.list_chunks(payload.tenant_id, payload.metadata_filter)
        ]
        scored.sort(key=lambda item: item[0], reverse=True)
        citations = [
            Citation(
                document_id=chunk.document_id,
                chunk_id=chunk.chunk_id,
                source_id=chunk.source_id,
                title=chunk.title,
                chunk_index=chunk.chunk_index,
                score=round(score, 4),
                text=chunk.text,
                metadata=chunk.metadata,
            )
            for score, chunk in scored[:top_k]
            if score > 0
        ]
        if payload.require_citations and not citations:
            answer = "I do not have enough tenant-scoped context to answer with citations."
        else:
            answer = _compose_answer(payload.query, citations)
        return RagQueryResponse(tenant_id=payload.tenant_id, query=payload.query, answer=answer, citations=citations)


def _compose_answer(query: str, citations: list[Citation]) -> str:
    if not citations:
        return "No relevant context was found for this query."
    titles = ", ".join(f"{citation.title}#{citation.chunk_index}" for citation in citations)
    return f"Based on the retrieved tenant-scoped context, the answer to '{query}' is supported by: {titles}."


def get_rag_service() -> RagService:
    return RagService(get_settings(), repository)
