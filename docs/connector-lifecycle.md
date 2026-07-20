# Connector Lifecycle Design

This project keeps a lightweight local RAG runtime, but it can adopt the strongest design idea from Onyx connectors: every data source should have an explicit lifecycle.

## Lifecycle Types

| Lifecycle | Purpose | Example |
| --- | --- | --- |
| Load | Bulk import a source at a point in time | Upload a folder export, repository snapshot, or policy corpus |
| Poll | Incrementally fetch changes since the last checkpoint | Sync changed files every 15 minutes |
| Slim Check | Fetch only IDs and version metadata | Detect deleted or moved documents without re-embedding everything |
| Event | Process source events as they happen | Webhook from GitHub, Drive, Slack, or ticketing system |

## Proposed Interface

```python
class Connector:
    source_type: str

    async def load(self, tenant_id: str) -> list[Document]:
        ...

    async def poll(self, tenant_id: str, checkpoint: str | None) -> ConnectorDelta:
        ...

    async def slim_check(self, tenant_id: str) -> list[DocumentIdentity]:
        ...
```

## Runtime Responsibilities

- Store connector checkpoints per tenant.
- Normalize documents into `title`, `source_id`, `content`, and `metadata`.
- Preserve source metadata for filtering.
- Track deletes separately from new/changed content.
- Reuse the existing chunking and retrieval pipeline.

## Why Not Build All Connectors Here?

Onyx already provides a mature connector ecosystem. The local RAG runtime should stay small and testable. For production connector breadth, integrate with Onyx. For portfolio clarity and unit-testable architecture, adopt the lifecycle concepts in our own RAG runtime over time.

## Suggested First Connector

A local filesystem/Git repository connector is the best first implementation:

- easy to test
- useful for developer agents
- no third-party credentials
- maps naturally to source IDs and metadata

Metadata example:

```json
{
  "source_type": "git",
  "repo": "enterprise-ai-runtime-platform",
  "path": "apps/ai-gateway/app/services/gateway_service.py",
  "branch": "main"
}
```
