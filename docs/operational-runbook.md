# Operational Runbook

## Local Health Checks

- `GET /health` confirms the service process is alive.
- `GET /ready` confirms the service is ready to receive traffic. Set `READINESS_CHECK_DEPENDENCIES=true` to check Redis and, when request logging is enabled, PostgreSQL.
- `GET /metrics` exposes Prometheus metrics.

## Rate Limiting

Tenant-level rate limiting uses Redis `INCR` with expiration. By default, Redis failures fail closed and return `503`.

Set `RATE_LIMIT_FAIL_OPEN=true` only for demos or non-critical environments where availability is more important than enforcing quotas.

## Slow Requests

When requests are slow:

1. Check `ai_gateway_request_latency_ms` in Prometheus.
2. Compare latency by provider label.
3. Check OpenTelemetry traces for provider-call duration.
4. Inspect provider errors and timeout settings.
5. Confirm Redis and PostgreSQL dependencies are reachable.

## Provider Outages

Retryable provider errors include timeouts, connection failures, and provider 5xx responses.

Configuration:

- `PROVIDER_MAX_RETRIES=2`
- `PROVIDER_RETRY_BACKOFF_SECONDS=0.2`
- `ENABLE_PROVIDER_FALLBACK=false`
- `PROVIDER_TIMEOUT_SECONDS=30` for normal gateway calls, often `180` for local Ollama medical RAG workflows

Fallback only applies to provider failures when explicitly enabled. Auth, policy, tenant mismatch, and validation failures never fall back.

## Database Logging

Enable request logging with:

```text
REQUEST_LOGGING_ENABLED=true
```

Then run:

```powershell
cd apps/ai-gateway
alembic upgrade head
```

The gateway logs prompt hashes, usage, latency, status, policy result, and provider metadata. It does not store raw prompt text.

## Integration Tests

With the Docker Compose stack running:

```powershell
docker compose up --build
cd apps/ai-gateway
$env:RUN_INTEGRATION_TESTS='true'
python -m pytest tests -m integration
```
