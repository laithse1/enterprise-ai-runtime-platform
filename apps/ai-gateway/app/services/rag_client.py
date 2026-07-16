import httpx

from app.core.config import Settings
from app.models.rag_models import GatewayRagQueryRequest, RagCitation


class RagRuntimeError(Exception):
    def __init__(self, message: str, *, retryable: bool = False) -> None:
        super().__init__(message)
        self.retryable = retryable


class RagRuntimeClient:
    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None) -> None:
        self.settings = settings
        self.base_url = settings.rag_runtime_base_url.rstrip("/")
        self.client = client

    async def retrieve(self, payload: GatewayRagQueryRequest) -> list[RagCitation]:
        request_body = {
            "tenant_id": payload.tenant_id,
            "query": payload.query,
            "top_k": payload.top_k,
            "require_citations": payload.require_citations,
            "metadata_filter": payload.metadata_filter,
        }
        try:
            if self.client is not None:
                response = await self.client.post(f"{self.base_url}/v1/rag/query", json=request_body)
                response.raise_for_status()
            else:
                async with httpx.AsyncClient(timeout=self.settings.provider_timeout_seconds) as client:
                    response = await client.post(f"{self.base_url}/v1/rag/query", json=request_body)
                    response.raise_for_status()
        except httpx.TimeoutException as exc:
            raise RagRuntimeError("RAG Runtime request timed out.", retryable=True) from exc
        except httpx.ConnectError as exc:
            raise RagRuntimeError("RAG Runtime is unavailable.", retryable=True) from exc
        except httpx.HTTPStatusError as exc:
            raise RagRuntimeError(
                f"RAG Runtime returned HTTP {exc.response.status_code}.",
                retryable=exc.response.status_code >= 500,
            ) from exc
        except httpx.HTTPError as exc:
            raise RagRuntimeError("RAG Runtime request failed.", retryable=True) from exc

        body = response.json()
        return [RagCitation.model_validate(citation) for citation in body.get("citations", [])]
