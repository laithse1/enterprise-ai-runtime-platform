from app.core.config import Settings
from app.models.schemas import DocumentIngestRequest, RagQueryRequest
from app.retrieval.repository import InMemoryDocumentRepository
from app.services.rag_service import RagService


def make_service() -> RagService:
    return RagService(
        Settings(chunk_size_characters=200, chunk_overlap_characters=20, embedding_dimensions=64),
        InMemoryDocumentRepository(),
    )


def test_ingest_and_query_returns_citations() -> None:
    service = make_service()
    ingest = DocumentIngestRequest(
        tenant_id="tenant-a",
        source_id="it-policy-1",
        title="VPN Policy",
        content="Employees must use VPN when accessing internal systems from unmanaged networks.",
        metadata={"domain": "it"},
    )

    response = service.ingest_document(ingest)
    query = service.query(RagQueryRequest(tenant_id="tenant-a", query="When should employees use VPN?"))

    assert response.chunk_count == 1
    assert query.citations
    assert query.citations[0].source_id == "it-policy-1"


def test_query_is_tenant_scoped() -> None:
    service = make_service()
    service.ingest_document(
        DocumentIngestRequest(
            tenant_id="tenant-a",
            source_id="hr-policy-1",
            title="HR Policy",
            content="Tenant A has a parental leave policy.",
        )
    )

    query = service.query(RagQueryRequest(tenant_id="tenant-b", query="What is the parental leave policy?"))

    assert query.citations == []
    assert "do not have enough" in query.answer


def test_metadata_filter_limits_results() -> None:
    service = make_service()
    service.ingest_document(
        DocumentIngestRequest(
            tenant_id="tenant-a",
            source_id="cloud-runbook",
            title="Cloud Runbook",
            content="Restart the worker deployment after queue saturation.",
            metadata={"domain": "cloud"},
        )
    )

    query = service.query(
        RagQueryRequest(
            tenant_id="tenant-a",
            query="How do I restart workers?",
            metadata_filter={"domain": "hr"},
        )
    )

    assert query.citations == []
