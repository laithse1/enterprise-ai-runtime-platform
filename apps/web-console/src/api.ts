export type Usage = {
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
};

export type Citation = {
  document_id: string;
  chunk_id: string;
  source_id: string;
  title: string;
  chunk_index: number;
  score: number;
  text: string;
  metadata: Record<string, unknown>;
};

export type ChatResponse = {
  request_id: string;
  tenant_id: string;
  model: string;
  provider: string;
  output_text: string;
  usage: Usage;
  latency_ms: number;
};

export type RagResponse = {
  request_id: string;
  tenant_id: string;
  model: string;
  provider: string;
  query: string;
  answer: string;
  citations: Citation[];
  usage: Usage;
  latency_ms: number;
};

export type IngestResponse = {
  document_id: string;
  tenant_id: string;
  source_id: string;
  title: string;
  chunk_count: number;
};

export type DeveloperAgentKind =
  | "systems_architect"
  | "principal_engineer"
  | "code_reviewer"
  | "debugger"
  | "incident_commander";

export type DeveloperAgentResponse = {
  request_id: string;
  tenant_id: string;
  model: string;
  provider: string;
  agent: DeveloperAgentKind;
  title: string;
  output_text: string;
  sections: Record<string, string>;
  recommended_tests: string[];
  risk_controls: string[];
  usage: Usage;
  latency_ms: number;
};

export type OnyxCitation = {
  title: string;
  source_type: string | null;
  link: string | null;
  document_id: string | null;
  metadata: Record<string, unknown>;
};

export type OnyxChatResponse = {
  request_id: string;
  tenant_id: string;
  provider: string;
  answer: string;
  citations: OnyxCitation[];
  message_id: number | null;
  chat_session_id: string | null;
  latency_ms: number;
};

export type Tenant = {
  id: string;
  name: string;
  is_active: boolean;
  created_at: string;
};

export type OnyxTenantConfig = {
  tenant_id: string;
  base_url: string | null;
  api_key_secret_ref: string | null;
  has_secret_ref: boolean;
  document_sets: string[];
  source_types: string[];
  deep_research_enabled: boolean;
  is_enabled: boolean;
  created_at: string;
  updated_at: string;
};

const gatewayUrl = import.meta.env.VITE_GATEWAY_URL ?? "http://localhost:8000";
const ragRuntimeUrl = import.meta.env.VITE_RAG_RUNTIME_URL ?? "http://localhost:8010";

async function parseResponse<T>(response: Response): Promise<T> {
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = body?.detail;
    const message = detail?.message ?? response.statusText;
    const code = detail?.code ? ` (${detail.code})` : "";
    throw new Error(`${message}${code}`);
  }
  return body as T;
}

export async function healthCheck(url: string): Promise<boolean> {
  try {
    const response = await fetch(`${url}/health`);
    return response.ok;
  } catch {
    return false;
  }
}

export async function sendChat(params: {
  apiKey: string;
  tenantId: string;
  userId: string;
  model: string;
  content: string;
  temperature: number;
  maxTokens: number;
}): Promise<ChatResponse> {
  const response = await fetch(`${gatewayUrl}/v1/chat/completions`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-API-Key": params.apiKey
    },
    body: JSON.stringify({
      tenant_id: params.tenantId,
      user_id: params.userId,
      model: params.model,
      messages: [{ role: "user", content: params.content }],
      temperature: params.temperature,
      max_tokens: params.maxTokens,
      metadata: { surface: "web-console" }
    })
  });
  return parseResponse<ChatResponse>(response);
}

export async function ingestDocument(params: {
  tenantId: string;
  sourceId: string;
  title: string;
  content: string;
  metadata: Record<string, unknown>;
}): Promise<IngestResponse> {
  const response = await fetch(`${ragRuntimeUrl}/v1/rag/documents`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      tenant_id: params.tenantId,
      source_id: params.sourceId,
      title: params.title,
      content: params.content,
      metadata: params.metadata
    })
  });
  return parseResponse<IngestResponse>(response);
}

export async function sendRagQuery(params: {
  apiKey: string;
  tenantId: string;
  userId: string;
  model: string;
  query: string;
  topK: number;
  domain: string;
  temperature: number;
  maxTokens: number;
}): Promise<RagResponse> {
  const response = await fetch(`${gatewayUrl}/v1/rag/query`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-API-Key": params.apiKey
    },
    body: JSON.stringify({
      tenant_id: params.tenantId,
      user_id: params.userId,
      model: params.model,
      query: params.query,
      top_k: params.topK,
      require_citations: true,
      metadata_filter: params.domain ? { domain: params.domain } : {},
      temperature: params.temperature,
      max_tokens: params.maxTokens,
      metadata: { surface: "web-console", workflow: "rag-chat" }
    })
  });
  return parseResponse<RagResponse>(response);
}

export async function runDeveloperAgent(params: {
  apiKey: string;
  tenantId: string;
  userId: string;
  model: string;
  agent: DeveloperAgentKind;
  task: string;
  context: string;
  constraints: string[];
  temperature: number;
  maxTokens: number;
}): Promise<DeveloperAgentResponse> {
  const response = await fetch(`${gatewayUrl}/v1/agents/run`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-API-Key": params.apiKey
    },
    body: JSON.stringify({
      tenant_id: params.tenantId,
      user_id: params.userId,
      model: params.model,
      agent: params.agent,
      task: params.task,
      context: params.context,
      constraints: params.constraints,
      temperature: params.temperature,
      max_tokens: params.maxTokens,
      metadata: { surface: "web-console", workflow: "developer_agent" }
    })
  });
  return parseResponse<DeveloperAgentResponse>(response);
}

export async function sendOnyxChat(params: {
  apiKey: string;
  tenantId: string;
  userId: string;
  message: string;
  sourceTypes: string[];
  documentSets: string[];
  deepResearch: boolean;
}): Promise<OnyxChatResponse> {
  const searchFilters: Record<string, unknown> = {};
  if (params.sourceTypes.length > 0) {
    searchFilters.source_type = params.sourceTypes;
  }
  if (params.documentSets.length > 0) {
    searchFilters.document_set = params.documentSets;
  }

  const response = await fetch(`${gatewayUrl}/v1/onyx/chat`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-API-Key": params.apiKey
    },
    body: JSON.stringify({
      tenant_id: params.tenantId,
      user_id: params.userId,
      message: params.message,
      search_filters: searchFilters,
      deep_research: params.deepResearch,
      metadata: { surface: "web-console", workflow: "onyx_enterprise_search" }
    })
  });
  return parseResponse<OnyxChatResponse>(response);
}

export async function listTenants(adminApiKey: string): Promise<Tenant[]> {
  const response = await fetch(`${gatewayUrl}/admin/tenants`, {
    headers: { "X-Admin-API-Key": adminApiKey }
  });
  return parseResponse<Tenant[]>(response);
}

export async function getOnyxTenantConfig(params: {
  adminApiKey: string;
  tenantId: string;
}): Promise<OnyxTenantConfig> {
  const response = await fetch(`${gatewayUrl}/admin/tenants/${encodeURIComponent(params.tenantId)}/onyx-config`, {
    headers: { "X-Admin-API-Key": params.adminApiKey }
  });
  return parseResponse<OnyxTenantConfig>(response);
}

export async function saveOnyxTenantConfig(params: {
  adminApiKey: string;
  tenantId: string;
  baseUrl: string;
  apiKeySecretRef: string;
  documentSets: string[];
  sourceTypes: string[];
  deepResearchEnabled: boolean;
  isEnabled: boolean;
}): Promise<OnyxTenantConfig> {
  const response = await fetch(`${gatewayUrl}/admin/tenants/${encodeURIComponent(params.tenantId)}/onyx-config`, {
    method: "PUT",
    headers: {
      "Content-Type": "application/json",
      "X-Admin-API-Key": params.adminApiKey
    },
    body: JSON.stringify({
      base_url: params.baseUrl || null,
      api_key_secret_ref: params.apiKeySecretRef || null,
      document_sets: params.documentSets,
      source_types: params.sourceTypes,
      deep_research_enabled: params.deepResearchEnabled,
      is_enabled: params.isEnabled
    })
  });
  return parseResponse<OnyxTenantConfig>(response);
}

export const endpoints = {
  gatewayUrl,
  ragRuntimeUrl
};
