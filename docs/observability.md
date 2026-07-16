# Observability

The gateway exposes Prometheus metrics at `/metrics`.

Initial metrics:

- `ai_gateway_requests_total`
- `ai_gateway_request_latency_ms`
- `ai_gateway_provider_errors_total`
- `ai_gateway_tokens_total`
- `ai_gateway_rate_limited_total`

OpenTelemetry FastAPI instrumentation is configured in the app, with OTLP export enabled when `OTEL_EXPORTER_OTLP_ENDPOINT` is set.

Tracing covers:

- incoming FastAPI requests
- provider calls
- Redis rate-limit checks
- PostgreSQL request-log writes

The starter Grafana dashboard is available at `infra/observability/grafana-dashboard-ai-gateway.json` with panels for request volume, latency, provider errors, token usage, and rate-limited requests.
