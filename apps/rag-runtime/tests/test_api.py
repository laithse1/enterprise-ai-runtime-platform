from fastapi.testclient import TestClient

from app.main import create_app
from app.retrieval.repository import repository


def make_client() -> TestClient:
    repository.clear()
    return TestClient(create_app())


def test_health() -> None:
    client = make_client()

    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/ready").json() == {"status": "ready"}


def test_ingest_and_query_api() -> None:
    client = make_client()
    ingest_response = client.post(
        "/v1/rag/documents",
        json={
            "tenant_id": "tenant-a",
            "source_id": "policy-1",
            "title": "Access Policy",
            "content": "Admins must review access to production systems every quarter.",
            "metadata": {"domain": "security"},
        },
    )

    query_response = client.post(
        "/v1/rag/query",
        json={"tenant_id": "tenant-a", "query": "Who reviews production access?", "top_k": 2},
    )

    assert ingest_response.status_code == 201
    assert ingest_response.json()["chunk_count"] == 1
    assert query_response.status_code == 200
    assert query_response.json()["citations"][0]["source_id"] == "policy-1"


def test_validation_errors_are_structured() -> None:
    client = make_client()

    response = client.post("/v1/rag/query", json={"tenant_id": "", "query": ""})

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "validation_error"
