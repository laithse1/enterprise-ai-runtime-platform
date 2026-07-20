import time
import uuid
from typing import Any

import httpx

from app.core.config import Settings, get_settings
from app.models.onyx_models import OnyxChatRequest, OnyxChatResponse, OnyxCitation


class OnyxClientError(Exception):
    def __init__(self, message: str, code: str = "onyx_unavailable") -> None:
        super().__init__(message)
        self.code = code


class OnyxClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def send_chat_message(
        self,
        payload: OnyxChatRequest,
        base_url: str | None = None,
        api_key: str | None = None,
        default_document_sets: list[str] | None = None,
        default_source_types: list[str] | None = None,
        default_deep_research: bool = False,
    ) -> OnyxChatResponse:
        effective_base_url = base_url or self.settings.onyx_base_url
        effective_api_key = api_key or self.settings.onyx_api_key
        if not effective_base_url or not effective_api_key:
            raise OnyxClientError("Onyx is not configured. Set ONYX_BASE_URL and ONYX_API_KEY.", code="onyx_not_configured")

        started = time.perf_counter()
        request_id = str(uuid.uuid4())
        url = f"{effective_base_url.rstrip('/')}/api/chat/send-chat-message"
        search_filters = _merge_search_filters(payload.search_filters, default_document_sets, default_source_types)
        body: dict[str, Any] = {
            "message": payload.message,
            "search_filters": search_filters,
            "deep_research": payload.deep_research or default_deep_research,
        }

        try:
            async with httpx.AsyncClient(timeout=self.settings.onyx_timeout_seconds) as client:
                response = await client.post(
                    url,
                    headers={
                        "Authorization": f"Bearer {effective_api_key}",
                        "Content-Type": "application/json",
                    },
                    json=body,
                )
                response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise OnyxClientError(f"Onyx returned HTTP {exc.response.status_code}.", code="onyx_http_error") from exc
        except httpx.HTTPError as exc:
            raise OnyxClientError(f"Onyx request failed: {exc}.") from exc

        data = response.json()
        latency_ms = int((time.perf_counter() - started) * 1000)
        return OnyxChatResponse(
            request_id=request_id,
            tenant_id=payload.tenant_id,
            answer=data.get("answer") or data.get("answer_citationless") or "",
            citations=_extract_citations(data),
            message_id=data.get("message_id"),
            chat_session_id=str(data["chat_session_id"]) if data.get("chat_session_id") else None,
            latency_ms=latency_ms,
        )


def _extract_citations(data: dict[str, Any]) -> list[OnyxCitation]:
    citations: list[OnyxCitation] = []
    for document in data.get("top_documents") or []:
        citations.append(
            OnyxCitation(
                title=str(document.get("semantic_identifier") or document.get("document_id") or "Onyx document"),
                source_type=document.get("source_type"),
                link=document.get("link"),
                document_id=str(document.get("document_id")) if document.get("document_id") else None,
                metadata=document.get("metadata") or {},
            )
        )
    return citations


def _merge_search_filters(
    search_filters: dict[str, Any],
    default_document_sets: list[str] | None,
    default_source_types: list[str] | None,
) -> dict[str, Any]:
    merged = dict(search_filters)
    if default_document_sets and not merged.get("document_set"):
        merged["document_set"] = default_document_sets
    if default_source_types and not merged.get("source_type"):
        merged["source_type"] = default_source_types
    return merged


def get_onyx_client() -> OnyxClient:
    return OnyxClient(get_settings())
