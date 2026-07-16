from dataclasses import dataclass, field
from threading import Lock
from uuid import uuid4


@dataclass(frozen=True)
class StoredChunk:
    chunk_id: str
    document_id: str
    tenant_id: str
    source_id: str
    title: str
    chunk_index: int
    text: str
    embedding: list[float]
    metadata: dict


@dataclass(frozen=True)
class StoredDocument:
    document_id: str
    tenant_id: str
    source_id: str
    title: str
    metadata: dict
    chunks: list[StoredChunk] = field(default_factory=list)


class InMemoryDocumentRepository:
    def __init__(self) -> None:
        self._documents: dict[str, StoredDocument] = {}
        self._chunks: list[StoredChunk] = []
        self._lock = Lock()

    def upsert_document(
        self,
        tenant_id: str,
        source_id: str,
        title: str,
        metadata: dict,
        chunks: list[tuple[str, list[float]]],
    ) -> StoredDocument:
        with self._lock:
            document_id = self._find_document_id(tenant_id, source_id) or str(uuid4())
            self._chunks = [chunk for chunk in self._chunks if chunk.document_id != document_id]
            stored_chunks = [
                StoredChunk(
                    chunk_id=str(uuid4()),
                    document_id=document_id,
                    tenant_id=tenant_id,
                    source_id=source_id,
                    title=title,
                    chunk_index=index,
                    text=text,
                    embedding=embedding,
                    metadata=metadata,
                )
                for index, (text, embedding) in enumerate(chunks)
            ]
            document = StoredDocument(
                document_id=document_id,
                tenant_id=tenant_id,
                source_id=source_id,
                title=title,
                metadata=metadata,
                chunks=stored_chunks,
            )
            self._documents[document_id] = document
            self._chunks.extend(stored_chunks)
            return document

    def list_chunks(self, tenant_id: str, metadata_filter: dict | None = None) -> list[StoredChunk]:
        metadata_filter = metadata_filter or {}
        with self._lock:
            return [
                chunk
                for chunk in self._chunks
                if chunk.tenant_id == tenant_id and all(chunk.metadata.get(key) == value for key, value in metadata_filter.items())
            ]

    def clear(self) -> None:
        with self._lock:
            self._documents.clear()
            self._chunks.clear()

    def _find_document_id(self, tenant_id: str, source_id: str) -> str | None:
        for document in self._documents.values():
            if document.tenant_id == tenant_id and document.source_id == source_id:
                return document.document_id
        return None


repository = InMemoryDocumentRepository()
