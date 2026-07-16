# Architecture

The Enterprise AI Runtime Platform starts with an AI Gateway that centralizes access to LLM providers. Applications call the gateway instead of calling providers directly.

```text
Client App
  -> AI Gateway API
  -> Auth and tenant isolation
  -> Rate limiter
  -> Provider router
  -> LLM provider adapter
  -> OpenAI or mock provider
```

Side services support production concerns:

- PostgreSQL for tenants, model config, and request logs
- Redis for tenant-level rate limiting
- Prometheus for metrics
- Grafana for dashboards
- OpenTelemetry Collector for traces

The gateway keeps provider-specific logic behind adapter classes so API routes stay stable as provider behavior changes.

## Request Flow

1. The client sends `X-API-Key` and a normalized chat-completion request.
2. The auth dependency maps the API key to a tenant.
3. The request `tenant_id` must match the authenticated tenant.
4. Redis enforces a tenant-level per-minute quota.
5. The policy service evaluates the prompt for length and configured blocked keywords.
6. The provider router chooses a provider adapter based on model configuration.
7. The gateway retries retryable provider failures, then optionally falls back to the mock provider.
8. Usage, latency, policy outcome, and prompt hash can be written to PostgreSQL.
9. Prometheus metrics and OpenTelemetry traces expose operational behavior.

## Key Boundaries

- API routes only handle HTTP concerns.
- Provider adapters isolate provider-specific SDK behavior.
- Policy logic is centralized in `PolicyService`.
- Persistence goes through repository classes.
- Configuration comes from environment variables through Pydantic settings.

## Control Plane

The admin API manages:

- tenants
- tenant API keys
- model configuration records

Tenant runtime keys can be loaded from environment variables for local demos or from database-backed hashed keys for a more production-like deployment.

## RAG Runtime

Project 2 adds `apps/rag-runtime`:

```text
Client or Gateway
  -> RAG Runtime
  -> Document ingestion
  -> Chunking
  -> Embedding
  -> Tenant-scoped retrieval
  -> Citation-first response
```

The first version uses deterministic local embeddings and in-memory storage so it can run anywhere. The production path is PostgreSQL plus pgvector and a provider-backed embedding adapter.

## Local LLM Runtime

The AI Gateway includes an Ollama provider:

```text
Client
  -> AI Gateway
  -> OllamaProvider
  -> Ollama localhost API
  -> medgemma:4b / llama / qwen / mistral / other local model
```

This keeps local models behind the same platform controls as hosted providers: authentication, tenant isolation, policy checks, retry/fallback behavior, metrics, and request logging.

## Gateway-Orchestrated RAG

The gateway now owns an end-to-end RAG generation endpoint:

```text
Client
  -> AI Gateway /v1/rag/query
  -> auth, tenant check, rate limit
  -> RAG Runtime /v1/rag/query
  -> citations
  -> OllamaProvider medgemma:4b
  -> grounded answer + citations
```

This is the strongest portfolio path for local healthcare AI because retrieval, generation, and governance are all visible in one request flow.
