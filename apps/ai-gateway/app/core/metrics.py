from prometheus_client import Counter, Histogram

REQUESTS_TOTAL = Counter("ai_gateway_requests_total", "Total AI gateway requests", ["tenant_id", "provider", "model"])
REQUEST_LATENCY_MS = Histogram("ai_gateway_request_latency_ms", "Gateway request latency in milliseconds", ["provider"])
PROVIDER_ERRORS_TOTAL = Counter("ai_gateway_provider_errors_total", "Total provider errors", ["provider", "code"])
TOKENS_TOTAL = Counter("ai_gateway_tokens_total", "Total tokens processed", ["tenant_id", "provider", "kind"])
RATE_LIMITED_TOTAL = Counter("ai_gateway_rate_limited_total", "Total rate-limited requests", ["tenant_id"])
