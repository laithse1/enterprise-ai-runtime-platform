import os

import httpx
import pytest


@pytest.mark.integration
@pytest.mark.skipif(os.getenv("RUN_INTEGRATION_TESTS") != "true", reason="set RUN_INTEGRATION_TESTS=true")
def test_gateway_contract_against_running_service() -> None:
    base_url = os.getenv("AI_GATEWAY_BASE_URL", "http://127.0.0.1:8000")
    response = httpx.post(
        f"{base_url}/v1/chat/completions",
        headers={"X-API-Key": "tenant-a-key"},
        json={
            "tenant_id": "tenant-a",
            "user_id": "integration-user",
            "model": "mock-chat",
            "messages": [{"role": "user", "content": "integration hello"}],
            "temperature": 0.2,
            "max_tokens": 100,
            "metadata": {"test": "integration"},
        },
        timeout=10,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["provider"] == "mock"
    assert body["usage"]["total_tokens"] > 0
