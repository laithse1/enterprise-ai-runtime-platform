# API Contract

## Authentication

Every gateway request requires:

```text
X-API-Key: <tenant-api-key>
```

For local development, API keys are configured with:

```text
ALLOWED_API_KEYS=tenant-a-key:tenant-a,tenant-b-key:tenant-b
```

The tenant mapped from the API key must match `tenant_id` in the request body. Missing or invalid keys return `401`. Tenant mismatches return `403`.

## Chat Completions

`POST /v1/chat/completions`

```json
{
  "tenant_id": "tenant-a",
  "user_id": "demo-user",
  "model": "mock-chat",
  "messages": [
    {"role": "user", "content": "Hello"}
  ],
  "temperature": 0.2,
  "max_tokens": 500,
  "metadata": {}
}
```

Successful response:

```json
{
  "request_id": "uuid",
  "tenant_id": "tenant-a",
  "model": "mock-chat",
  "provider": "mock",
  "output_text": "Mock response...",
  "usage": {
    "input_tokens": 1,
    "output_tokens": 5,
    "total_tokens": 6
  },
  "latency_ms": 12
}
```

Common errors:

```json
{
  "detail": {
    "code": "tenant_mismatch",
    "message": "API key tenant does not match request tenant_id."
  }
}
```

Policy failures return `400` for malformed prompt content and `403` for blocked governance outcomes. Provider failures return `502` with a request id in the error detail when available.

Rate-limit responses return `429` and include:

```text
X-RateLimit-Limit
X-RateLimit-Remaining
X-RateLimit-Reset
```

## Admin API

Admin endpoints require:

```text
X-Admin-API-Key: <admin-api-key>
```

Initial control-plane endpoints:

- `GET /admin/tenants`
- `PUT /admin/tenants/{tenant_id}`
- `POST /admin/tenants/{tenant_id}/api-keys`
- `GET /admin/tenants/{tenant_id}/api-keys`
- `GET /admin/tenants/{tenant_id}/onyx-config`
- `PUT /admin/tenants/{tenant_id}/onyx-config`
- `POST /admin/api-keys/{key_id}/revoke`
- `GET /admin/model-configs`
- `PUT /admin/model-configs/{model}`

API keys created by the admin API are returned once at creation time. The database stores only a salted PBKDF2 hash and a non-secret key prefix.

Tenant Onyx config stores optional enterprise-search routing defaults:

```json
{
  "base_url": "https://your-self-hosted-onyx.example.com",
  "api_key_secret_ref": "env:ONYX_TENANT_A_API_KEY",
  "document_sets": ["platform", "security"],
  "source_types": ["github", "confluence"],
  "deep_research_enabled": false,
  "is_enabled": true
}
```

The database stores the secret reference, not the Onyx credential. The local resolver supports `env:VARIABLE_NAME`; production deployments can replace the resolver with Vault, AWS Secrets Manager, GCP Secret Manager, Azure Key Vault, or another managed secret backend. Document-set and source-type values are applied as defaults for `/v1/onyx/chat` when the request does not include those filters.

## Local Ollama Models

The chat-completions endpoint can route local Ollama models through the same gateway contract:

```json
{
  "tenant_id": "tenant-a",
  "user_id": "demo-user",
  "model": "medgemma:4b",
  "messages": [
    {"role": "user", "content": "Explain mild cardiomegaly in plain language."}
  ],
  "temperature": 0.2,
  "max_tokens": 300,
  "metadata": {"workflow": "local-medical-education"}
}
```

Configure Ollama with:

```text
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL_PREFIXES=medgemma,llama,mistral,qwen,gemma,phi,deepseek,codellama
```

## Gateway RAG Query

`POST /v1/rag/query`

Requires `X-API-Key`.

```json
{
  "tenant_id": "tenant-a",
  "user_id": "demo-user",
  "model": "medgemma:4b",
  "query": "When should employees use VPN?",
  "top_k": 3,
  "require_citations": true,
  "metadata_filter": {
    "domain": "it"
  },
  "temperature": 0.2,
  "max_tokens": 300,
  "metadata": {
    "workflow": "local-rag-medgemma"
  }
}
```

Response:

```json
{
  "request_id": "uuid",
  "tenant_id": "tenant-a",
  "model": "medgemma:4b",
  "provider": "ollama",
  "query": "When should employees use VPN?",
  "answer": "Use VPN when accessing internal systems from unmanaged networks. [1]",
  "citations": [
    {
      "document_id": "doc-id",
      "chunk_id": "chunk-id",
      "source_id": "it-policy-1",
      "title": "VPN Policy",
      "chunk_index": 0,
      "score": 0.91,
      "text": "Employees must use VPN when accessing internal systems from unmanaged networks.",
      "metadata": {
        "domain": "it"
      }
    }
  ],
  "usage": {
    "input_tokens": 0,
    "output_tokens": 0,
    "total_tokens": 0
  },
  "latency_ms": 0
}
```
