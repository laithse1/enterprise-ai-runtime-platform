# Enterprise AI Runtime Platform

<p align="center">
  <strong>Production-style AI gateway, local LLM runtime, RAG service, developer-agent workbench, and polished operator console.</strong>
</p>

<p align="center">
  <img alt="Python 3.12" src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-Gateway-009688?style=for-the-badge&logo=fastapi&logoColor=white">
  <img alt="React" src="https://img.shields.io/badge/React-Web%20Console-61DAFB?style=for-the-badge&logo=react&logoColor=0b1f24">
  <img alt="Docker" src="https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white">
  <img alt="Ollama" src="https://img.shields.io/badge/Ollama-Local%20LLMs-111111?style=for-the-badge">
  <img alt="OpenTelemetry" src="https://img.shields.io/badge/OpenTelemetry-Traces-F5A800?style=for-the-badge&logo=opentelemetry&logoColor=111111">
</p>

<p align="center">
  <img alt="CI" src="https://img.shields.io/badge/CI-configured-blue?style=flat-square">
  <img alt="Tests" src="https://img.shields.io/badge/tests-49%20passing%20%2B%201%20skipped-brightgreen?style=flat-square">
  <img alt="Gateway" src="https://img.shields.io/badge/gateway-auth%20%7C%20routing%20%7C%20governance-0f766e?style=flat-square">
  <img alt="RAG" src="https://img.shields.io/badge/RAG-tenant%20scoped%20citations-0f766e?style=flat-square">
  <img alt="License" src="https://img.shields.io/badge/license-portfolio-lightgrey?style=flat-square">
</p>

## Why This Exists

Most AI demos stop at a chat box. This project focuses on the platform layer that real AI products need:

- secure tenant-aware gateway access
- model/provider routing across mock, OpenAI, and local Ollama models
- grounded retrieval with citations
- runtime policy checks and rate limiting
- request metadata, usage, latency, metrics, and traces
- developer-facing agent workflows for design, coding, review, debugging, and incident response
- Docker Compose and Kubernetes-ready deployment scaffolding

It is designed as a portfolio-grade AI platform project: practical enough to run locally, structured enough to discuss in systems design interviews, and polished enough to show as a product.

## Product Screens

<table>
  <tr>
    <td width="50%">
      <img src="docs/UI%20screens/1.jpg" alt="Runtime dashboard">
      <br>
      <strong>Runtime Dashboard</strong>
      <br>
      Gateway/RAG health, model selection, latency, token counters, and the recommended local MedGemma RAG flow.
    </td>
    <td width="50%">
      <img src="docs/UI%20screens/2.jpg" alt="Chat and grounded RAG">
      <br>
      <strong>Chat & Grounded RAG</strong>
      <br>
      Direct model calls and citation-aware RAG answers through the same gateway controls.
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="docs/UI%20screens/5.jpg" alt="Knowledge base ingestion">
      <br>
      <strong>Knowledge Base</strong>
      <br>
      Tenant-scoped document ingestion with source IDs, metadata domains, and synthetic/de-identified context.
    </td>
    <td width="50%">
      <img src="docs/UI%20screens/3.jpg" alt="Developer agents">
      <br>
      <strong>Developer Agents</strong>
      <br>
      Systems architect, principal engineer, code reviewer, debugger, and incident commander modes.
    </td>
  </tr>
</table>

<p align="center">
  <img src="docs/UI%20screens/4.jpg" alt="Developer agent output" width="92%">
  <br>
  <strong>Structured agent output</strong>: architecture, data flow, tradeoffs, failure modes, rollout plan, recommended tests, and risk controls.
</p>

## What Is Included

| Area | What it demonstrates |
| --- | --- |
| `apps/ai-gateway` | FastAPI gateway, tenant auth, provider routing, prompt policy, retries, fallback, metrics, tracing, request logging hooks |
| `apps/rag-runtime` | Tenant-scoped ingestion, deterministic local embeddings, metadata filtering, cited retrieval |
| `apps/web-console` | React/Vite product console for dashboard, chat, RAG, ingestion, developer agents, and admin |
| `infra/observability` | Prometheus, Grafana, and OpenTelemetry Collector config |
| `infra/kubernetes` | Local Kubernetes manifests, migration job, network policies, disruption budget |
| `scripts` | One-command Docker stack launcher and smoke test |
| `docs` | Architecture, API contract, security model, deployment, RAG, local LLMs, runbook |

## Architecture

```text
Browser Console
  -> AI Gateway
       -> Auth / tenant isolation
       -> Prompt policy
       -> Rate limits
       -> Provider router
       -> Usage, metrics, traces
       -> OpenAI or Ollama
  -> RAG Runtime
       -> Tenant-scoped documents
       -> Local deterministic embeddings
       -> Retrieval + citations
  -> Postgres / Redis / Prometheus / Grafana / OpenTelemetry
```

The gateway is the control point. Chat, RAG, and developer-agent calls all pass through the same runtime controls instead of calling models directly.

## Core Capabilities

- **Secure gateway**: API-key auth, tenant matching, optional database-backed key validation, salted key hashing.
- **Provider abstraction**: mock provider for tests, OpenAI-compatible hosted models, and Ollama local models.
- **Local LLM support**: run models such as `medgemma:4b`, Llama, Qwen, Mistral, Gemma, Phi, DeepSeek, and CodeLlama through Ollama.
- **Grounded RAG**: ingest tenant documents, retrieve citations, and force citation-aware answers.
- **Onyx bridge**: optionally call a self-hosted Onyx instance for connector-backed enterprise search with per-tenant document-set defaults.
- **Developer agents**: specialized senior-engineer modes for architecture, coding plans, code review, debugging, and incidents.
- **Governance hooks**: prompt policy checks, raw prompt minimization, request hashing, tenant-aware usage and latency metadata.
- **Operations-ready**: Docker Compose, smoke tests, health checks, Prometheus metrics, OpenTelemetry traces, Kubernetes manifests.

## Quick Start

Start Docker Desktop first, then run the whole stack:

```powershell
.\scripts\dev-stack.ps1 -Build
```

Open the product console:

```text
http://localhost:5173
```

Use the default demo credentials:

```text
API key: tenant-a-key
Tenant: tenant-a
Model: mock-chat
Admin key: local-admin-key
```

Run a stack smoke test:

```powershell
.\scripts\smoke-stack.ps1
```

Expected result:

```text
AI Gateway ready
RAG Runtime ready
Gateway chat provider: mock
Web Console status: 200
Docker stack smoke test passed.
```

Useful stack commands:

```powershell
.\scripts\dev-stack.ps1 -Status
.\scripts\dev-stack.ps1 -Logs
.\scripts\dev-stack.ps1 -Down
.\scripts\dev-stack.ps1 -Build -WithOpenWebUI
```

## Local LLM Flow With Ollama

Install Ollama, then pull MedGemma:

```powershell
ollama pull medgemma:4b
Invoke-RestMethod http://localhost:11434
```

Expected response:

```text
Ollama is running
```

In the console, switch the model from `mock-chat` to `medgemma:4b`.

The Docker stack defaults `PROVIDER_TIMEOUT_SECONDS` to `180` seconds because local CPU inference can take longer than hosted models.

> Use synthetic or de-identified healthcare data only. This project is for platform engineering and educational workflows, not medical diagnosis.

## Demo Workflows

### 1. Direct Chat

Use `Chat & RAG` with:

```text
Prompt: Explain mild cardiomegaly in plain language for a patient.
Model: medgemma:4b
```

The request goes:

```text
Web Console -> AI Gateway -> Ollama -> MedGemma -> Gateway response metadata
```

### 2. Grounded RAG

Ingest context in `Knowledge Base`:

```text
Title: VPN Policy
Source id: it-policy-1
Domain: it
Content: Employees must use VPN when accessing internal systems from unmanaged networks...
```

Ask in `Chat & RAG`:

```text
Question: When is VPN required?
Metadata domain: it
```

The flow:

```text
Web Console -> AI Gateway /v1/rag/query -> RAG Runtime -> citations -> model answer
```

### 3. Developer Agents

Use the `Developer Agents` tab or call:

```text
POST /v1/agents/run
```

Available modes:

| Agent | Use it for |
| --- | --- |
| `systems_architect` | Architecture, data flow, tradeoffs, failure modes, rollout plan |
| `principal_engineer` | Implementation plans, module changes, interfaces, verification |
| `code_reviewer` | Findings, severity, suggested fixes, test gaps, open questions |
| `debugger` | Observed facts, likely causes, diagnostics, fix plan, prevention |
| `incident_commander` | Impact, mitigation, owners, timeline, recovery criteria |

Example request:

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/v1/agents/run `
  -Headers @{ "X-API-Key" = "tenant-a-key" } `
  -ContentType "application/json" `
  -Body '{"tenant_id":"tenant-a","user_id":"developer","model":"mock-chat","agent":"systems_architect","task":"Design a tenant-scoped code intelligence service for this platform.","context":"FastAPI gateway, RAG runtime, React console, Docker Compose, Ollama support.","constraints":["Keep tenant data isolated","Add observability","Prefer incremental rollout"],"temperature":0.15,"max_tokens":1200,"metadata":{"workflow":"developer_agent_demo"}}'
```

## Services

| Service | URL |
| --- | --- |
| Web Console | `http://localhost:5173` |
| AI Gateway | `http://localhost:8000` |
| RAG Runtime | `http://localhost:8010` |
| Prometheus | `http://localhost:9090` |
| Grafana | `http://localhost:3000` |
| PostgreSQL | `localhost:5432` |
| Redis | `localhost:6379` |
| Optional Open WebUI | `http://localhost:3001` |

## API Highlights

```text
GET  /health
POST /v1/chat/completions
POST /v1/rag/query
POST /v1/agents/run
POST /v1/onyx/chat
GET  /admin/tenants
PUT  /admin/tenants/{tenant_id}
GET  /admin/tenants/{tenant_id}/onyx-config
PUT  /admin/tenants/{tenant_id}/onyx-config
POST /admin/api-keys
GET  /metrics
```

Admin APIs use `X-Admin-API-Key: local-admin-key`. Runtime APIs use `X-API-Key: tenant-a-key`.

## Manual Development

Gateway:

```powershell
cd apps/ai-gateway
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
pytest
uvicorn app.main:app --reload --port 8000
```

RAG Runtime:

```powershell
cd apps/rag-runtime
python -m pip install -e ".[dev]"
pytest
uvicorn app.main:app --reload --port 8010
```

Web Console:

```powershell
cd apps/web-console
npm install
npm run dev
```

If port `8000` is already in use on Windows:

```powershell
netstat -ano | findstr :8000
Get-Process -Id <PID>
Stop-Process -Id <PID> -Force
```

Or run the gateway on another port:

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

Then point the console at it:

```powershell
cd apps/web-console
$env:VITE_GATEWAY_URL='http://localhost:8001'
npm run dev
```

## Verification

```powershell
python -m pytest apps\ai-gateway\tests -q
python -m pytest apps\rag-runtime\tests -q
cd apps\web-console
npm run build
```

Current local verification:

```text
AI Gateway: 41 passed, 1 skipped
RAG Runtime: 8 passed
Web Console: production build passed
Docker stack smoke test: passed
```

## Documentation

| Document | Purpose |
| --- | --- |
| [Architecture](docs/architecture.md) | System boundaries and component design |
| [API Contract](docs/api-contract.md) | Gateway and control-plane API details |
| [Security Model](docs/security-model.md) | Tenant isolation, API keys, prompt/data handling |
| [RAG Runtime](docs/rag-runtime.md) | Ingestion, retrieval, citations, and extension path |
| [Local LLMs and Agents](docs/local-llms-and-agents.md) | Ollama, MedGemma, local model workflows |
| [Onyx Integration](docs/onyx-integration.md) | Optional Onyx bridge for enterprise search and connector-backed answers |
| [Connector Lifecycle](docs/connector-lifecycle.md) | Onyx-inspired load, poll, slim-check, and event connector design for local RAG |
| [Observability](docs/observability.md) | Prometheus, Grafana, OpenTelemetry |
| [Deployment](docs/deployment.md) | Docker and Kubernetes deployment notes |
| [Operational Runbook](docs/operational-runbook.md) | Local troubleshooting and operations |
| [Future Roadmap](docs/future-roadmap.md) | Planned platform improvements |

## Roadmap

- pgvector-backed persistent retrieval
- OpenAI/Ollama embeddings provider adapters
- persistent developer-agent run history
- repository ingestion for code-aware agents
- multimodal medical-image teaching workflow for de-identified PNG/JPEG images
- richer admin console for tenant/model policy management

## Portfolio Notes

This repository is intentionally built like a platform product rather than a one-off chatbot. The most important design choice is the gateway: every model call, RAG answer, and developer-agent run goes through the same enterprise control plane so auth, governance, observability, and provider routing remain consistent.
