# Enterprise RAG Runtime

The RAG Runtime is Project 2 of the Enterprise AI Runtime Platform. It adds tenant-scoped document ingestion and cited retrieval behind the same platform story as the AI Gateway.

## API

`POST /v1/rag/documents`

Ingests a tenant-scoped document, chunks it, embeds each chunk, and stores retrievable chunks.

`POST /v1/rag/query`

Retrieves top matching chunks for a tenant query and returns a citation-first answer shape.

The AI Gateway also exposes `POST /v1/rag/query`. That endpoint:

1. authenticates the tenant
2. applies tenant rate limits
3. calls the RAG Runtime for citations
4. builds a grounded prompt
5. calls the selected model provider, including local Ollama models such as `medgemma:4b`
6. returns answer, usage, latency, and citations

## Design

The first implementation uses deterministic local embeddings and an in-memory repository. That keeps tests fast and removes external API requirements.

The service boundaries are intentionally shaped for production swaps:

- `DeterministicEmbeddingService` can be replaced with an OpenAI embeddings adapter.
- `InMemoryDocumentRepository` can be replaced with PostgreSQL plus pgvector.
- The API contract already carries tenant id, metadata filters, citations, and source ids.

## Governance

- Retrieval is tenant scoped.
- Query responses expose citations.
- Metadata filters support domain-specific retrieval.
- Synthetic documents should be used for demos. Do not ingest real patient data, secrets, or confidential company documents.

## Next Hardening Steps

1. Add pgvector-backed `documents` and `document_chunks` tables.
2. Add ingestion idempotency and document deletion.
3. Add OpenAI embeddings provider abstraction.
4. Add tracing for chunking, embedding, retrieval, and answer generation.
5. Add multimodal de-identified image ingestion examples.
