# Future Roadmap

## Project 1: Secure AI Gateway

- PostgreSQL persistence
- prompt policy checks
- retry and fallback behavior
- Kubernetes deployment
- richer dashboards

## Project 2: Enterprise RAG Runtime

The RAG runtime plugs into the same gateway:

```text
Client
  -> AI Gateway
  -> RAG Runtime
  -> Document Store + Vector DB
  -> LLM Provider
```

Use synthetic internal knowledge bases, mock healthcare policies, or generated technical documents. Do not use real patient data or confidential production data.

## Project 3: Agent Runtime Service

Add durable workflows, tool execution, state, human approvals, and audit trails.
