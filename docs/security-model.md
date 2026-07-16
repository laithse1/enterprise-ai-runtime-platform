# Security Model

The first gateway milestone implements API-key authentication and tenant isolation.

- API keys are configured through environment variables, not hardcoded.
- Admin APIs are protected separately with `X-Admin-API-Key`.
- Each API key maps to exactly one tenant.
- The authenticated tenant must match the request body's `tenant_id`.
- Raw prompts are not logged by default.
- Persistence stores prompt hashes and operational metadata only when request logging is enabled.
- Prompt hashes are computed with SHA-256 over normalized message content.
- Rate limits are tenant scoped.
- Policy checks run before provider calls, so blocked prompts are never sent to the LLM provider.
- Database-backed API keys store salted PBKDF2 hashes only. Plaintext API keys are returned only once when created.

This demonstrates the control-plane pattern enterprises need before adopting LLMs broadly: one governed runtime surface instead of many unmanaged direct provider calls.

## Secrets

The repository includes placeholders only. Real secrets should come from a secret manager, Kubernetes Secret, or CI/CD-managed runtime configuration.

For local demos, `ALLOWED_API_KEYS` can map plaintext keys to tenants. For a more production-like mode, set `DATABASE_API_KEYS_ENABLED=true` and create tenant keys through the admin API.

## Privacy

Request logging intentionally excludes raw prompt text. The operational record is enough to debug usage, latency, status, provider, model, and policy behavior without retaining sensitive user content.
