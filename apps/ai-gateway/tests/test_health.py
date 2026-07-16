from fastapi.testclient import TestClient

from app.main import create_app


def test_health_and_ready_default_to_success() -> None:
    client = TestClient(create_app())

    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/ready").json() == {"status": "ready"}
