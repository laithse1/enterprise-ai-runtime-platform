import asyncio
import time
import uuid

import structlog
from fastapi import HTTPException, status
from opentelemetry import trace

from app.core.config import Settings, get_settings
from app.core.metrics import PROVIDER_ERRORS_TOTAL, REQUEST_LATENCY_MS, REQUESTS_TOTAL, TOKENS_TOTAL
from app.models.agent_models import DeveloperAgentRequest, DeveloperAgentResponse
from app.models.request_models import ChatCompletionRequest
from app.models.rag_models import GatewayRagQueryRequest, GatewayRagQueryResponse, RagCitation
from app.models.response_models import ChatCompletionResponse, Usage
from app.persistence.db import AsyncSessionLocal
from app.persistence.repositories import RequestLogRecord, RequestLogRepository
from app.providers.base import LLMProvider, ProviderError, ProviderResult
from app.providers.router import ProviderRouter
from app.services.developer_agents import get_agent_spec
from app.services.policy_service import PolicyService
from app.services.rag_client import RagRuntimeClient, RagRuntimeError

logger = structlog.get_logger(__name__)
tracer = trace.get_tracer(__name__)


class GatewayService:
    def __init__(self, settings: Settings, policy_service: PolicyService | None = None) -> None:
        self.settings = settings
        self.router = ProviderRouter(settings)
        self.policy_service = policy_service or PolicyService(settings)

    async def complete_chat(self, payload: ChatCompletionRequest) -> ChatCompletionResponse:
        started = time.perf_counter()
        request_id = str(uuid.uuid4())
        policy = self.policy_service.evaluate(payload)
        if not policy.allowed:
            latency_ms = int((time.perf_counter() - started) * 1000)
            await self._record_request(
                RequestLogRecord(
                    request_id=request_id,
                    payload=payload,
                    provider="none",
                    status="policy_blocked",
                    usage=Usage(input_tokens=0, output_tokens=0, total_tokens=0),
                    latency_ms=latency_ms,
                    policy_allowed=False,
                    blocked_reason=policy.blocked_reason,
                    error_code=policy.blocked_reason,
                )
            )
            status_code = status.HTTP_400_BAD_REQUEST if policy.blocked_reason == "empty_content" else status.HTTP_403_FORBIDDEN
            raise HTTPException(
                status_code=status_code,
                detail={"code": "policy_violation", "message": policy.blocked_reason or "Prompt policy violation.", "request_id": request_id},
            )

        provider = self.router.route(payload.model)

        try:
            result = await self._call_provider_with_retries(provider, payload)
        except ProviderError as exc:
            if self.settings.enable_provider_fallback and provider.name != self.router.fallback().name:
                logger.warning("provider_fallback_used", request_id=request_id, provider=provider.name, error_code=exc.code)
                result = await self._call_provider_with_retries(self.router.fallback(), payload)
            else:
                latency_ms = int((time.perf_counter() - started) * 1000)
                PROVIDER_ERRORS_TOTAL.labels(provider=provider.name, code=exc.code).inc()
                await self._record_request(
                    RequestLogRecord(
                        request_id=request_id,
                        payload=payload,
                        provider=provider.name,
                        status="error",
                        usage=Usage(input_tokens=0, output_tokens=0, total_tokens=0),
                        latency_ms=latency_ms,
                        policy_allowed=True,
                        error_code=exc.code,
                    )
                )
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail={"code": exc.code, "message": str(exc), "request_id": request_id},
                ) from exc

        latency_ms = int((time.perf_counter() - started) * 1000)
        REQUEST_LATENCY_MS.labels(provider=result.provider).observe(latency_ms)
        REQUESTS_TOTAL.labels(tenant_id=payload.tenant_id, provider=result.provider, model=payload.model).inc()
        TOKENS_TOTAL.labels(tenant_id=payload.tenant_id, provider=result.provider, kind="input").inc(result.usage.input_tokens)
        TOKENS_TOTAL.labels(tenant_id=payload.tenant_id, provider=result.provider, kind="output").inc(result.usage.output_tokens)
        await self._record_request(
            RequestLogRecord(
                request_id=request_id,
                payload=payload,
                provider=result.provider,
                status="success",
                usage=result.usage,
                latency_ms=latency_ms,
                policy_allowed=True,
            )
        )

        return ChatCompletionResponse(
            request_id=request_id,
            tenant_id=payload.tenant_id,
            model=payload.model,
            provider=result.provider,
            output_text=result.output_text,
            usage=result.usage,
            latency_ms=latency_ms,
        )

    async def complete_rag_query(
        self,
        payload: GatewayRagQueryRequest,
        rag_client: RagRuntimeClient | None = None,
    ) -> GatewayRagQueryResponse:
        started = time.perf_counter()
        request_id = str(uuid.uuid4())
        client = rag_client or RagRuntimeClient(self.settings)

        try:
            with tracer.start_as_current_span("rag.retrieve") as span:
                span.set_attribute("tenant_id", payload.tenant_id)
                span.set_attribute("rag.top_k", payload.top_k or 0)
                citations = await client.retrieve(payload)
        except RagRuntimeError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={"code": "rag_runtime_unavailable", "message": str(exc), "request_id": request_id},
            ) from exc

        chat_payload = self._build_rag_chat_payload(payload, citations)
        chat_response = await self.complete_chat(chat_payload)
        latency_ms = int((time.perf_counter() - started) * 1000)
        return GatewayRagQueryResponse(
            request_id=request_id,
            tenant_id=payload.tenant_id,
            model=payload.model,
            provider=chat_response.provider,
            query=payload.query,
            answer=chat_response.output_text,
            citations=citations,
            usage=chat_response.usage,
            latency_ms=latency_ms,
        )

    async def run_developer_agent(self, payload: DeveloperAgentRequest) -> DeveloperAgentResponse:
        started = time.perf_counter()
        spec = get_agent_spec(payload.agent)
        chat_payload = self._build_developer_agent_chat_payload(payload)
        chat_response = await self.complete_chat(chat_payload)
        latency_ms = int((time.perf_counter() - started) * 1000)
        sections = {
            "agent": spec.title,
            "mission": spec.mission,
            "expected_output": ", ".join(spec.output_contract),
            "model_response": chat_response.output_text,
        }
        return DeveloperAgentResponse(
            request_id=chat_response.request_id,
            tenant_id=payload.tenant_id,
            model=payload.model,
            provider=chat_response.provider,
            agent=payload.agent,
            title=spec.title,
            output_text=chat_response.output_text,
            sections=sections,
            recommended_tests=list(spec.recommended_tests),
            risk_controls=list(spec.risk_controls),
            usage=chat_response.usage,
            latency_ms=latency_ms,
        )

    def _build_rag_chat_payload(self, payload: GatewayRagQueryRequest, citations: list[RagCitation]) -> ChatCompletionRequest:
        context = _format_citation_context(citations)
        if payload.require_citations and not citations:
            user_content = (
                "The retrieval step found no tenant-scoped citations. "
                "Tell the user you do not have enough cited context to answer safely.\n\n"
                f"User question: {payload.query}"
            )
        else:
            user_content = (
                "Answer the user question using only the cited tenant-scoped context below. "
                "If the context is insufficient, say so. Include citation labels like [1], [2].\n\n"
                f"User question: {payload.query}\n\n"
                f"Cited context:\n{context}"
            )
        return ChatCompletionRequest(
            tenant_id=payload.tenant_id,
            user_id=payload.user_id,
            model=payload.model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a cautious enterprise RAG assistant. "
                        "Use retrieved citations only. Do not provide medical diagnosis. "
                        "For healthcare content, frame responses as education or draft assistance."
                    ),
                },
                {"role": "user", "content": user_content},
            ],
            temperature=payload.temperature,
            max_tokens=payload.max_tokens,
            metadata={**payload.metadata, "workflow": "gateway_rag_query"},
        )

    def _build_developer_agent_chat_payload(self, payload: DeveloperAgentRequest) -> ChatCompletionRequest:
        spec = get_agent_spec(payload.agent)
        constraints = "\n".join(f"- {item}" for item in payload.constraints if item.strip()) or "- No extra constraints supplied."
        context = payload.context.strip() or "No additional context supplied."
        system_prompt = (
            f"You are the {spec.title} agent in an enterprise AI runtime platform. "
            f"Mission: {spec.mission}\n\n"
            "Operating principles:\n"
            + "\n".join(f"- {item}" for item in spec.operating_principles)
            + "\n\n"
            "Produce concise, senior-level output. Be concrete, name assumptions, and avoid generic advice. "
            "Use this exact section structure:\n"
            + "\n".join(f"## {section}" for section in spec.output_contract)
        )
        user_prompt = (
            f"Task:\n{payload.task}\n\n"
            f"Context:\n{context}\n\n"
            f"Constraints:\n{constraints}\n\n"
            "Quality bar: include production readiness concerns, verification steps, and the most important risks."
        )
        return ChatCompletionRequest(
            tenant_id=payload.tenant_id,
            user_id=payload.user_id,
            model=payload.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=payload.temperature,
            max_tokens=payload.max_tokens,
            metadata={**payload.metadata, "workflow": "developer_agent", "agent": payload.agent},
        )

    async def _call_provider_with_retries(self, provider: LLMProvider, payload: ChatCompletionRequest) -> ProviderResult:
        max_attempts = self.settings.provider_max_retries + 1
        last_error: ProviderError | None = None
        for attempt in range(1, max_attempts + 1):
            try:
                with tracer.start_as_current_span("provider.call") as span:
                    span.set_attribute("llm.provider", provider.name)
                    span.set_attribute("llm.model", payload.model)
                    span.set_attribute("provider_attempt", attempt)
                    return await provider.complete_chat(payload)
            except ProviderError as exc:
                last_error = exc
                PROVIDER_ERRORS_TOTAL.labels(provider=provider.name, code=exc.code).inc()
                logger.warning(
                    "provider_attempt_failed",
                    provider=provider.name,
                    model=payload.model,
                    retry_count=attempt - 1,
                    error_code=exc.code,
                    retryable=exc.retryable,
                )
                if not exc.retryable or attempt >= max_attempts:
                    break
                await asyncio.sleep(self.settings.provider_retry_backoff_seconds * (2 ** (attempt - 1)))

        if last_error is None:
            raise ProviderError("Provider call failed without an error.", retryable=False)
        raise last_error

    async def _record_request(self, record: RequestLogRecord) -> None:
        if not self.settings.request_logging_enabled:
            return
        try:
            with tracer.start_as_current_span("postgres.request_log_write"):
                async with AsyncSessionLocal() as session:
                    await RequestLogRepository(session).record_request(record)
        except Exception as exc:
            logger.error("request_log_write_failed", request_id=record.request_id, error=str(exc))


def get_gateway_service() -> GatewayService:
    settings: Settings = get_settings()
    return GatewayService(settings)


def _format_citation_context(citations: list[RagCitation]) -> str:
    if not citations:
        return "No citations retrieved."
    lines = []
    for index, citation in enumerate(citations, start=1):
        lines.append(
            f"[{index}] title={citation.title}; source_id={citation.source_id}; "
            f"chunk={citation.chunk_index}; score={citation.score}; text={citation.text}"
        )
    return "\n".join(lines)
