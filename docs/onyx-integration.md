# Onyx Integration

Onyx is a mature open-source AI application layer for enterprise search, chat, agents, actions, web search, deep research, code execution, and connector-backed knowledge.

This project should integrate with Onyx as an optional external capability, not absorb the full Onyx codebase. The AI Gateway remains the runtime control plane. Onyx can provide enterprise search and connector-backed answers when a deployment needs more than the lightweight local RAG runtime.

## Recommended Integration Shape

```text
Web Console / Client
  -> AI Gateway
       -> tenant auth
       -> rate limits
       -> governance and observability
       -> /v1/onyx/chat
            -> Onyx API
                 -> connectors
                 -> enterprise search
                 -> Onyx agents / deep research
```

## When To Use Onyx

Use the built-in `rag-runtime` when you need:

- lightweight local demos
- deterministic tests
- simple tenant-scoped document ingestion
- a portfolio-friendly retrieval service

Use Onyx when you need:

- 50+ production connectors
- enterprise search UX
- ongoing connector sync jobs
- permission-aware indexing
- deep research and richer agent actions
- a mature app layer around internal knowledge

## Configuration

Set these values for the AI Gateway:

```powershell
$env:ONYX_BASE_URL='https://your-self-hosted-onyx.example.com'
$env:ONYX_API_KEY='onyx_api_key_or_pat'
$env:ONYX_TIMEOUT_SECONDS='60'
```

For Docker Compose:

```text
ONYX_BASE_URL=https://your-self-hosted-onyx.example.com
ONYX_API_KEY=onyx_api_key_or_pat
ONYX_TIMEOUT_SECONDS=60
```

The gateway sends:

```text
Authorization: Bearer <ONYX_API_KEY>
```

to:

```text
POST <ONYX_BASE_URL>/api/chat/send-chat-message
```

## Tenant Configuration

Global environment variables are enough for a local demo. For a production-style multi-tenant setup, use the admin control plane to configure tenant-specific Onyx routing:

```text
GET /admin/tenants/{tenant_id}/onyx-config
PUT /admin/tenants/{tenant_id}/onyx-config
X-Admin-API-Key: local-admin-key
```

Example:

```powershell
Invoke-RestMethod `
  -Method Put `
  -Uri http://127.0.0.1:8000/admin/tenants/tenant-a/onyx-config `
  -Headers @{ "X-Admin-API-Key" = "local-admin-key" } `
  -ContentType "application/json" `
  -Body '{"base_url":"https://your-self-hosted-onyx.example.com","api_key_secret_ref":"env:ONYX_TENANT_A_API_KEY","document_sets":["platform","security"],"source_types":["github","confluence"],"deep_research_enabled":false,"is_enabled":true}'
```

Tenant config behavior:

- if enabled, tenant `base_url` and resolved `api_key_secret_ref` override global `ONYX_BASE_URL` and `ONYX_API_KEY`
- `document_sets` are applied as default Onyx `search_filters.document_set` values when the caller does not provide document-set filters
- `source_types` are applied as default Onyx `search_filters.source_type` values when the caller does not provide source-type filters
- `deep_research_enabled` turns on deep research by default for that tenant, while still allowing callers to set `deep_research` explicitly
- the API stores and returns only a secret reference such as `env:ONYX_TENANT_A_API_KEY`, never the Onyx credential itself

The included resolver supports `env:VARIABLE_NAME` for local development. For a hardened deployment, replace or extend `SecretResolver` with Vault, AWS Secrets Manager, GCP Secret Manager, Azure Key Vault, or another managed secret backend.

## Gateway Endpoint

```text
POST /v1/onyx/chat
X-API-Key: tenant-a-key
```

Example:

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/v1/onyx/chat `
  -Headers @{ "X-API-Key" = "tenant-a-key" } `
  -ContentType "application/json" `
  -Body '{"tenant_id":"tenant-a","user_id":"demo-user","message":"What does our architecture say about tenant isolation?","search_filters":{"source_type":["github"]},"deep_research":false,"metadata":{"workflow":"onyx_bridge_demo"}}'
```

Response shape:

```json
{
  "request_id": "uuid",
  "tenant_id": "tenant-a",
  "provider": "onyx",
  "answer": "Answer from Onyx",
  "citations": [
    {
      "title": "Architecture Guide",
      "source_type": "github",
      "link": "https://example.test/architecture",
      "document_id": "doc-1",
      "metadata": {}
    }
  ],
  "message_id": 42,
  "chat_session_id": "chat-1",
  "latency_ms": 1200
}
```

## Reverse Integration: Onyx Calls This Platform

Onyx also supports OpenAPI Actions. A production deployment can expose a carefully scoped OpenAPI spec for this gateway so Onyx agents can call:

- `/v1/chat/completions`
- `/v1/rag/query`
- `/v1/agents/run`

Only expose endpoints that are safe for the agent's use case, and keep API keys scoped to the intended tenant.

This repository includes a starter OpenAPI Action spec:

```text
docs/onyx-actions/ai-gateway-actions.openapi.json
```

Paste that spec into Onyx's OpenAPI Actions configuration, update the server URL for your deployment, and configure `X-API-Key` with a tenant-scoped runtime key.

## Security Notes

- Keep Onyx API keys out of source control.
- Prefer one Onyx API key or PAT per environment or tenant mapping strategy.
- Use Basic or Limited Onyx API keys for app integration where possible.
- Keep this gateway in front of app traffic so tenant checks, rate limits, and observability stay consistent.
- Decide explicitly whether Onyx document permissions or this platform's tenant model is the source of truth for each deployment.
- Treat tenant document-set mappings as authorization-sensitive configuration, not as cosmetic filters.

## Implemented In This Repo

- Web Console `Enterprise Search` tab for Onyx-backed queries.
- Admin control-plane endpoints and UI for per-tenant Onyx configuration.
- Tenant document-set and source-type defaults for Onyx search filters.
- Starter OpenAPI Action spec at `docs/onyx-actions/ai-gateway-actions.openapi.json`.
- Onyx-inspired connector lifecycle design for the local RAG runtime in `docs/connector-lifecycle.md`.
