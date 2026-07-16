# Local LLMs And Agents

The platform can run local LLMs through Ollama while keeping enterprise controls in the AI Gateway.

## Local Runtime

Install Ollama and pull a model:

```powershell
ollama pull medgemma:4b
ollama list
```

The AI Gateway calls Ollama through:

```text
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL_PREFIXES=medgemma,llama,mistral,qwen,gemma,phi,deepseek,codellama
```

In Docker Compose, the gateway uses `http://host.docker.internal:11434` so a container can reach Ollama running on the Windows host.

## Gateway Route

Use the normal chat-completions endpoint and set `model` to an Ollama model name:

```json
{
  "tenant_id": "tenant-a",
  "user_id": "medical-education-demo",
  "model": "medgemma:4b",
  "messages": [
    {
      "role": "user",
      "content": "Explain this radiology impression in patient-friendly language: Mild cardiomegaly. Small right pleural effusion."
    }
  ],
  "temperature": 0.2,
  "max_tokens": 300,
  "metadata": {
    "workflow": "local-medical-education"
  }
}
```

The request still passes through tenant isolation, policy checks, rate limiting, structured logging, metrics, and tracing.

## Gateway RAG Route

After ingesting synthetic or de-identified documents into the RAG Runtime, call:

```text
POST /v1/rag/query
```

Example body:

```json
{
  "tenant_id": "tenant-a",
  "user_id": "medical-education-demo",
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

The gateway retrieves tenant-scoped citations first, then asks the local model to answer using only that context.

Local medical models can be slower than hosted APIs, especially on CPU. For MedGemma RAG workflows, use:

```text
PROVIDER_TIMEOUT_SECONDS=180
PROVIDER_MAX_RETRIES=0
```

During interactive development, a longer timeout and fewer retries makes failures easier to understand.

## Open WebUI

Open WebUI is useful for local manual chat and multimodal experiments. Start it with:

```powershell
docker compose --profile local-ui up open-webui
```

Then open:

```text
http://localhost:3001
```

Set the Ollama URL to:

```text
http://host.docker.internal:11434
```

For MedGemma, keep tool/function calling disabled in Open WebUI. Use it as a chat and image-upload model, not a native tool-calling model.

## Healthcare Safety

Use synthetic or de-identified data only. Local execution helps with privacy, but it does not make a workflow clinically validated or compliant by itself.

Recommended guardrails:

- Label workflows as medical education, research, or draft assistance.
- Require citations for RAG answers.
- Do not ingest PHI into demos.
- Log prompt hashes and operational metadata rather than raw prompts.
- Keep human review in the loop for anything clinical.

## Agent Path

The next service should be `apps/agent-runtime`, with tools such as:

- query RAG runtime
- summarize report for a patient
- draft a SOAP note from synthetic notes
- compare local model output to retrieved citations

For MedGemma specifically, prefer orchestration outside the model rather than native tool calling. The agent runtime should call tools itself, assemble context, then ask the local model for a final response.
