import {
  Activity,
  BadgeCheck,
  BookOpen,
  Bot,
  Brain,
  Database,
  ExternalLink,
  Gauge,
  KeyRound,
  Layers3,
  MessageSquareText,
  Play,
  RefreshCcw,
  Search,
  Send,
  ShieldCheck,
  Sparkles,
  Stethoscope,
  UploadCloud
} from "lucide-react";
import { FormEvent, useEffect, useMemo, useState } from "react";
import {
  ChatResponse,
  Citation,
  DeveloperAgentKind,
  DeveloperAgentResponse,
  IngestResponse,
  OnyxChatResponse,
  OnyxCitation,
  OnyxTenantConfig,
  RagResponse,
  Tenant,
  endpoints,
  getOnyxTenantConfig,
  healthCheck,
  ingestDocument,
  listTenants,
  runDeveloperAgent,
  saveOnyxTenantConfig,
  sendOnyxChat,
  sendChat,
  sendRagQuery
} from "./api";

type View = "dashboard" | "chat" | "knowledge" | "onyx" | "agents" | "admin";
type ServiceState = "checking" | "online" | "offline";

const developerAgents: {
  id: DeveloperAgentKind;
  title: string;
  description: string;
  task: string;
  constraints: string[];
  icon: typeof Gauge;
}[] = [
  {
    id: "systems_architect",
    title: "Systems Architect",
    description: "Design distributed systems, APIs, data flows, SLOs, rollout strategy, and failure modes.",
    task: "Design a tenant-scoped code intelligence service for this AI runtime platform. Include architecture, data flow, trust boundaries, and rollout plan.",
    constraints: ["Keep tenant data isolated", "Prefer incremental rollout", "Include observability and rollback strategy"],
    icon: Layers3
  },
  {
    id: "principal_engineer",
    title: "Principal Engineer",
    description: "Turn ambiguous product goals into implementation plans with module changes and verification.",
    task: "Plan the implementation for advanced developer agents in this platform. Name backend endpoints, UI states, tests, and production concerns.",
    constraints: ["Small, reviewable changes", "No bypassing gateway controls", "Add tests for every new contract"],
    icon: Bot
  },
  {
    id: "code_reviewer",
    title: "Code Reviewer",
    description: "Review code or design diffs for correctness, security, performance, and missing tests.",
    task: "Review this proposed change for production risks: add a developer agent endpoint that composes prompts and calls the gateway provider router.",
    constraints: ["Lead with findings", "Separate blocking issues from polish", "Call out missing tests"],
    icon: ShieldCheck
  },
  {
    id: "debugger",
    title: "Debugger",
    description: "Diagnose failures from logs and symptoms with ranked hypotheses and safe probes.",
    task: "Diagnose repeated OpenTelemetry export failures to otel-collector:4317 in a Docker Compose AI platform.",
    constraints: ["Separate facts from hypotheses", "Prefer reversible diagnostics", "End with prevention steps"],
    icon: Activity
  },
  {
    id: "incident_commander",
    title: "Incident Commander",
    description: "Coordinate production response with impact, mitigation, owners, timeline, and recovery criteria.",
    task: "Draft an incident command plan for a production AI gateway where local model calls are timing out for multiple tenants.",
    constraints: ["Stabilize user impact first", "Define owners", "Include customer communication points"],
    icon: Stethoscope
  }
];

export function App() {
  const [view, setView] = useState<View>("dashboard");
  const [tenantId, setTenantId] = useState("tenant-a");
  const [userId, setUserId] = useState("console-user");
  const [apiKey, setApiKey] = useState("tenant-a-key");
  const [adminKey, setAdminKey] = useState("local-admin-key");
  const [model, setModel] = useState("medgemma:4b");
  const [gatewayStatus, setGatewayStatus] = useState<ServiceState>("checking");
  const [ragStatus, setRagStatus] = useState<ServiceState>("checking");
  const [chatPrompt, setChatPrompt] = useState("Explain mild cardiomegaly in plain language for a patient.");
  const [ragQuery, setRagQuery] = useState("When is VPN required?");
  const [domain, setDomain] = useState("it");
  const [chatResult, setChatResult] = useState<ChatResponse | null>(null);
  const [ragResult, setRagResult] = useState<RagResponse | null>(null);
  const [onyxResult, setOnyxResult] = useState<OnyxChatResponse | null>(null);
  const [onyxMessage, setOnyxMessage] = useState("What does our engineering knowledge base say about tenant isolation?");
  const [onyxSourceTypes, setOnyxSourceTypes] = useState("github,confluence,slack");
  const [onyxDocumentSets, setOnyxDocumentSets] = useState("platform");
  const [onyxDeepResearch, setOnyxDeepResearch] = useState(false);
  const [ingestResult, setIngestResult] = useState<IngestResponse | null>(null);
  const [tenants, setTenants] = useState<Tenant[]>([]);
  const [agentResult, setAgentResult] = useState<DeveloperAgentResponse | null>(null);
  const [selectedAgent, setSelectedAgent] = useState<DeveloperAgentKind>("systems_architect");
  const [agentTask, setAgentTask] = useState(developerAgents[0].task);
  const [agentContext, setAgentContext] = useState(
    "Repository: enterprise AI runtime platform with FastAPI gateway, RAG runtime, React web console, Docker Compose, Ollama support, Prometheus/Grafana, and OpenTelemetry."
  );
  const [agentConstraints, setAgentConstraints] = useState(developerAgents[0].constraints.join("\n"));
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [docTitle, setDocTitle] = useState("VPN Policy");
  const [sourceId, setSourceId] = useState("it-policy-1");
  const [docDomain, setDocDomain] = useState("it");
  const [docContent, setDocContent] = useState(
    "Employees must use VPN when accessing internal systems from unmanaged networks. VPN access is required for remote access to protected company applications."
  );

  useEffect(() => {
    void refreshHealth();
  }, []);

  const metrics = useMemo(() => {
    const totalTokens = (chatResult?.usage.total_tokens ?? 0) + (ragResult?.usage.total_tokens ?? 0);
    const latency = ragResult?.latency_ms ?? chatResult?.latency_ms ?? 0;
    return [
      { label: "Gateway", value: gatewayStatus, icon: Gauge },
      { label: "RAG Runtime", value: ragStatus, icon: Database },
      { label: "Last Latency", value: latency ? `${latency} ms` : "No runs", icon: Activity },
      { label: "Tokens", value: totalTokens ? `${totalTokens}` : "0", icon: Layers3 }
    ];
  }, [chatResult, gatewayStatus, ragResult, ragStatus]);

  async function refreshHealth() {
    setGatewayStatus("checking");
    setRagStatus("checking");
    const [gateway, rag] = await Promise.all([healthCheck(endpoints.gatewayUrl), healthCheck(endpoints.ragRuntimeUrl)]);
    setGatewayStatus(gateway ? "online" : "offline");
    setRagStatus(rag ? "online" : "offline");
  }

  async function runChat(event?: FormEvent) {
    event?.preventDefault();
    setBusy("chat");
    setError(null);
    try {
      const result = await sendChat({
        apiKey,
        tenantId,
        userId,
        model,
        content: chatPrompt,
        temperature: 0.2,
        maxTokens: 300
      });
      setChatResult(result);
      setView("chat");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Chat request failed.");
    } finally {
      setBusy(null);
    }
  }

  async function runRag(event?: FormEvent) {
    event?.preventDefault();
    setBusy("rag");
    setError(null);
    try {
      const result = await sendRagQuery({
        apiKey,
        tenantId,
        userId,
        model,
        query: ragQuery,
        topK: 3,
        domain,
        temperature: 0.1,
        maxTokens: 300
      });
      setRagResult(result);
      setView("chat");
    } catch (err) {
      setError(err instanceof Error ? err.message : "RAG query failed.");
    } finally {
      setBusy(null);
    }
  }

  async function runOnyx(event: FormEvent) {
    event.preventDefault();
    setBusy("onyx");
    setError(null);
    try {
      const result = await sendOnyxChat({
        apiKey,
        tenantId,
        userId,
        message: onyxMessage,
        sourceTypes: parseCsv(onyxSourceTypes),
        documentSets: parseCsv(onyxDocumentSets),
        deepResearch: onyxDeepResearch
      });
      setOnyxResult(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Onyx enterprise search failed.");
    } finally {
      setBusy(null);
    }
  }

  async function runIngest(event: FormEvent) {
    event.preventDefault();
    setBusy("ingest");
    setError(null);
    try {
      const result = await ingestDocument({
        tenantId,
        title: docTitle,
        sourceId,
        content: docContent,
        metadata: { domain: docDomain }
      });
      setIngestResult(result);
      setDomain(docDomain);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Document ingestion failed.");
    } finally {
      setBusy(null);
    }
  }

  async function refreshTenants() {
    setBusy("tenants");
    setError(null);
    try {
      setTenants(await listTenants(adminKey));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Tenant lookup failed.");
    } finally {
      setBusy(null);
    }
  }

  async function runAgent(event: FormEvent) {
    event.preventDefault();
    setBusy("agent");
    setError(null);
    try {
      const result = await runDeveloperAgent({
        apiKey,
        tenantId,
        userId,
        model,
        agent: selectedAgent,
        task: agentTask,
        context: agentContext,
        constraints: agentConstraints.split("\n").map((item) => item.trim()).filter(Boolean),
        temperature: 0.15,
        maxTokens: 1200
      });
      setAgentResult(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Developer agent run failed.");
    } finally {
      setBusy(null);
    }
  }

  function selectAgent(agent: (typeof developerAgents)[number]) {
    setSelectedAgent(agent.id);
    setAgentTask(agent.task);
    setAgentConstraints(agent.constraints.join("\n"));
    setView("agents");
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">
            <Sparkles size={20} />
          </div>
          <div>
            <strong>AI Runtime</strong>
            <span>Medical workspace</span>
          </div>
        </div>
        <nav className="nav-list">
          <NavButton active={view === "dashboard"} icon={Gauge} label="Dashboard" onClick={() => setView("dashboard")} />
          <NavButton active={view === "chat"} icon={MessageSquareText} label="Chat & RAG" onClick={() => setView("chat")} />
          <NavButton active={view === "knowledge"} icon={BookOpen} label="Knowledge Base" onClick={() => setView("knowledge")} />
          <NavButton active={view === "onyx"} icon={Database} label="Enterprise Search" onClick={() => setView("onyx")} />
          <NavButton active={view === "agents"} icon={Bot} label="Developer Agents" onClick={() => setView("agents")} />
          <NavButton active={view === "admin"} icon={KeyRound} label="Admin" onClick={() => setView("admin")} />
        </nav>
        <div className="sidebar-footer">
          <StatusPill label="Gateway" state={gatewayStatus} />
          <StatusPill label="RAG" state={ragStatus} />
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <p className="eyebrow">Private AI workspace</p>
            <h1>{titleForView(view)}</h1>
          </div>
          <div className="topbar-actions">
            <ConfigField label="Tenant" value={tenantId} onChange={setTenantId} />
            <ConfigField label="Model" value={model} onChange={setModel} />
            <button className="icon-button" onClick={refreshHealth} title="Refresh service health">
              <RefreshCcw size={18} />
            </button>
          </div>
        </header>

        {error && <div className="alert">{error}</div>}

        {view === "dashboard" && (
          <Dashboard metrics={metrics} onOpenChat={() => setView("chat")} onOpenKnowledge={() => setView("knowledge")} />
        )}
        {view === "chat" && (
          <ChatWorkspace
            apiKey={apiKey}
            setApiKey={setApiKey}
            userId={userId}
            setUserId={setUserId}
            chatPrompt={chatPrompt}
            setChatPrompt={setChatPrompt}
            ragQuery={ragQuery}
            setRagQuery={setRagQuery}
            domain={domain}
            setDomain={setDomain}
            busy={busy}
            chatResult={chatResult}
            ragResult={ragResult}
            onChat={runChat}
            onRag={runRag}
          />
        )}
        {view === "knowledge" && (
          <KnowledgeBase
            title={docTitle}
            sourceId={sourceId}
            domain={docDomain}
            content={docContent}
            busy={busy}
            result={ingestResult}
            onTitle={setDocTitle}
            onSourceId={setSourceId}
            onDomain={setDocDomain}
            onContent={setDocContent}
            onSubmit={runIngest}
          />
        )}
        {view === "onyx" && (
          <OnyxWorkspace
            apiKey={apiKey}
            setApiKey={setApiKey}
            userId={userId}
            setUserId={setUserId}
            message={onyxMessage}
            setMessage={setOnyxMessage}
            sourceTypes={onyxSourceTypes}
            setSourceTypes={setOnyxSourceTypes}
            documentSets={onyxDocumentSets}
            setDocumentSets={setOnyxDocumentSets}
            deepResearch={onyxDeepResearch}
            setDeepResearch={setOnyxDeepResearch}
            busy={busy}
            result={onyxResult}
            onSubmit={runOnyx}
          />
        )}
        {view === "agents" && (
          <AgentWorkflows
            apiKey={apiKey}
            setApiKey={setApiKey}
            userId={userId}
            setUserId={setUserId}
            selectedAgent={selectedAgent}
            task={agentTask}
            context={agentContext}
            constraints={agentConstraints}
            busy={busy}
            result={agentResult}
            onAgent={selectAgent}
            onSelectedAgent={setSelectedAgent}
            onTask={setAgentTask}
            onContext={setAgentContext}
            onConstraints={setAgentConstraints}
            onRun={runAgent}
          />
        )}
        {view === "admin" && (
          <AdminPanel
            adminKey={adminKey}
            setAdminKey={setAdminKey}
            tenantId={tenantId}
            tenants={tenants}
            busy={busy}
            onRefresh={refreshTenants}
            onError={setError}
          />
        )}
      </main>
    </div>
  );
}

function Dashboard({
  metrics,
  onOpenChat,
  onOpenKnowledge
}: {
  metrics: { label: string; value: string; icon: typeof Gauge }[];
  onOpenChat: () => void;
  onOpenKnowledge: () => void;
}) {
  return (
    <section className="dashboard-grid">
      <div className="metric-row">
        {metrics.map((metric) => (
          <div className="metric-card" key={metric.label}>
            <metric.icon size={20} />
            <span>{metric.label}</span>
            <strong>{metric.value}</strong>
          </div>
        ))}
      </div>
      <div className="work-panel large">
        <p className="eyebrow">Recommended flow</p>
        <h2>Ground a local MedGemma answer in tenant documents</h2>
        <p>Ingest synthetic or de-identified context, retrieve citations, and generate a local answer through gateway controls.</p>
        <div className="flow-line">
          <span>Gateway</span>
          <span>RAG Runtime</span>
          <span>Ollama</span>
          <span>Citations</span>
        </div>
        <div className="button-row">
          <button className="primary" onClick={onOpenKnowledge}>
            <UploadCloud size={18} /> Ingest context
          </button>
          <button className="secondary" onClick={onOpenChat}>
            <MessageSquareText size={18} /> Run RAG chat
          </button>
        </div>
      </div>
      <div className="work-panel">
        <p className="eyebrow">Governance</p>
        <h3>What the user sees</h3>
        <ul className="check-list">
          <li>Model and provider transparency</li>
          <li>Tenant-scoped citations</li>
          <li>Token and latency feedback</li>
          <li>Local medical education positioning</li>
        </ul>
      </div>
    </section>
  );
}

function ChatWorkspace(props: {
  apiKey: string;
  setApiKey: (value: string) => void;
  userId: string;
  setUserId: (value: string) => void;
  chatPrompt: string;
  setChatPrompt: (value: string) => void;
  ragQuery: string;
  setRagQuery: (value: string) => void;
  domain: string;
  setDomain: (value: string) => void;
  busy: string | null;
  chatResult: ChatResponse | null;
  ragResult: RagResponse | null;
  onChat: (event?: FormEvent) => void;
  onRag: (event?: FormEvent) => void;
}) {
  return (
    <section className="two-column">
      <div className="work-panel">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Direct model chat</p>
            <h2>Ask a local or hosted model</h2>
          </div>
          <MessageSquareText size={22} />
        </div>
        <form onSubmit={props.onChat} className="form-stack">
          <label>
            API key
            <input value={props.apiKey} onChange={(event) => props.setApiKey(event.target.value)} />
          </label>
          <label>
            User id
            <input value={props.userId} onChange={(event) => props.setUserId(event.target.value)} />
          </label>
          <label>
            Prompt
            <textarea value={props.chatPrompt} onChange={(event) => props.setChatPrompt(event.target.value)} rows={7} />
          </label>
          <button className="primary" disabled={props.busy === "chat"}>
            <Send size={18} /> {props.busy === "chat" ? "Running..." : "Send chat"}
          </button>
        </form>
      </div>
      <div className="work-panel">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Grounded RAG</p>
            <h2>Answer with citations</h2>
          </div>
          <Search size={22} />
        </div>
        <form onSubmit={props.onRag} className="form-stack">
          <label>
            Metadata domain
            <input value={props.domain} onChange={(event) => props.setDomain(event.target.value)} />
          </label>
          <label>
            Question
            <textarea value={props.ragQuery} onChange={(event) => props.setRagQuery(event.target.value)} rows={8} />
          </label>
          <button className="primary" disabled={props.busy === "rag"}>
            <Brain size={18} /> {props.busy === "rag" ? "Retrieving..." : "Run grounded answer"}
          </button>
        </form>
      </div>
      <ResultPanel chatResult={props.chatResult} ragResult={props.ragResult} />
    </section>
  );
}

function KnowledgeBase(props: {
  title: string;
  sourceId: string;
  domain: string;
  content: string;
  busy: string | null;
  result: IngestResponse | null;
  onTitle: (value: string) => void;
  onSourceId: (value: string) => void;
  onDomain: (value: string) => void;
  onContent: (value: string) => void;
  onSubmit: (event: FormEvent) => void;
}) {
  return (
    <section className="two-column">
      <div className="work-panel large">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Knowledge base</p>
            <h2>Ingest synthetic or de-identified context</h2>
          </div>
          <UploadCloud size={22} />
        </div>
        <form onSubmit={props.onSubmit} className="form-stack">
          <div className="form-grid">
            <label>
              Title
              <input value={props.title} onChange={(event) => props.onTitle(event.target.value)} />
            </label>
            <label>
              Source id
              <input value={props.sourceId} onChange={(event) => props.onSourceId(event.target.value)} />
            </label>
            <label>
              Domain
              <input value={props.domain} onChange={(event) => props.onDomain(event.target.value)} />
            </label>
          </div>
          <label>
            Document content
            <textarea value={props.content} onChange={(event) => props.onContent(event.target.value)} rows={12} />
          </label>
          <button className="primary" disabled={props.busy === "ingest"}>
            <UploadCloud size={18} /> {props.busy === "ingest" ? "Indexing..." : "Ingest document"}
          </button>
        </form>
      </div>
      <div className="work-panel">
        <p className="eyebrow">Index status</p>
        {props.result ? (
          <div className="result-block">
            <BadgeCheck size={22} />
            <h3>{props.result.title}</h3>
            <p>{props.result.chunk_count} chunk indexed for tenant {props.result.tenant_id}.</p>
            <code>{props.result.document_id}</code>
          </div>
        ) : (
          <p className="muted">No document indexed in this browser session yet.</p>
        )}
      </div>
    </section>
  );
}

function OnyxWorkspace(props: {
  apiKey: string;
  setApiKey: (value: string) => void;
  userId: string;
  setUserId: (value: string) => void;
  message: string;
  setMessage: (value: string) => void;
  sourceTypes: string;
  setSourceTypes: (value: string) => void;
  documentSets: string;
  setDocumentSets: (value: string) => void;
  deepResearch: boolean;
  setDeepResearch: (value: boolean) => void;
  busy: string | null;
  result: OnyxChatResponse | null;
  onSubmit: (event: FormEvent) => void;
}) {
  return (
    <section className="two-column">
      <div className="work-panel large">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Onyx bridge</p>
            <h2>Enterprise search across connected apps</h2>
          </div>
          <Database size={22} />
        </div>
        <form onSubmit={props.onSubmit} className="form-stack">
          <div className="form-grid">
            <label>
              API key
              <input value={props.apiKey} onChange={(event) => props.setApiKey(event.target.value)} />
            </label>
            <label>
              User id
              <input value={props.userId} onChange={(event) => props.setUserId(event.target.value)} />
            </label>
            <label className="checkbox-field">
              <input
                type="checkbox"
                checked={props.deepResearch}
                onChange={(event) => props.setDeepResearch(event.target.checked)}
              />
              Deep research
            </label>
          </div>
          <label>
            Question
            <textarea value={props.message} onChange={(event) => props.setMessage(event.target.value)} rows={7} />
          </label>
          <div className="form-grid two">
            <label>
              Source types
              <input value={props.sourceTypes} onChange={(event) => props.setSourceTypes(event.target.value)} />
            </label>
            <label>
              Document sets
              <input value={props.documentSets} onChange={(event) => props.setDocumentSets(event.target.value)} />
            </label>
          </div>
          <button className="primary" disabled={props.busy === "onyx"}>
            <Search size={18} /> {props.busy === "onyx" ? "Searching Onyx..." : "Run enterprise search"}
          </button>
        </form>
      </div>
      <div className="work-panel">
        <p className="eyebrow">Why Onyx</p>
        <h3>What this adds to the platform</h3>
        <ul className="check-list">
          <li>Connector-backed search across tools like GitHub, Slack, Confluence, Drive, Jira, and more</li>
          <li>Optional deep research for multi-step internal knowledge work</li>
          <li>Gateway-controlled access, tenant checks, rate limits, and tracing before Onyx is called</li>
          <li>A clean upgrade path beyond the lightweight local RAG runtime</li>
        </ul>
      </div>
      <OnyxResultPanel result={props.result} />
    </section>
  );
}

function OnyxResultPanel({ result }: { result: OnyxChatResponse | null }) {
  return (
    <div className="work-panel result-panel">
      <p className="eyebrow">Enterprise answer</p>
      {result ? (
        <>
          <h2>{result.answer}</h2>
          <div className="run-meta">
            <span>{result.provider}</span>
            <span>{result.latency_ms} ms</span>
            {result.message_id && <span>message {result.message_id}</span>}
          </div>
          <OnyxCitationList citations={result.citations} />
        </>
      ) : (
        <p className="muted">Connect global Onyx env vars or configure a tenant secret reference, then ask a connector-backed enterprise search question.</p>
      )}
    </div>
  );
}

function OnyxCitationList({ citations }: { citations: OnyxCitation[] }) {
  if (citations.length === 0) {
    return <p className="muted">No Onyx citations returned.</p>;
  }
  return (
    <div className="citation-list">
      {citations.map((citation, index) => (
        <article className="citation" key={citation.document_id ?? `${citation.title}-${index}`}>
          <strong>[{index + 1}] {citation.title}</strong>
          <span>{citation.source_type ?? "source"} / {citation.document_id ?? "document"}</span>
          {citation.link ? (
            <a className="inline-link" href={citation.link} target="_blank" rel="noreferrer">
              <ExternalLink size={14} /> Open source
            </a>
          ) : (
            <p className="muted">No source link provided.</p>
          )}
        </article>
      ))}
    </div>
  );
}

function AgentWorkflows(props: {
  apiKey: string;
  setApiKey: (value: string) => void;
  userId: string;
  setUserId: (value: string) => void;
  selectedAgent: DeveloperAgentKind;
  task: string;
  context: string;
  constraints: string;
  busy: string | null;
  result: DeveloperAgentResponse | null;
  onAgent: (agent: (typeof developerAgents)[number]) => void;
  onSelectedAgent: (agent: DeveloperAgentKind) => void;
  onTask: (value: string) => void;
  onContext: (value: string) => void;
  onConstraints: (value: string) => void;
  onRun: (event: FormEvent) => void;
}) {
  const selected = developerAgents.find((agent) => agent.id === props.selectedAgent) ?? developerAgents[0];
  return (
    <section className="agent-workbench">
      <div className="agent-grid">
        {developerAgents.map((agent) => (
          <button
            className={agent.id === props.selectedAgent ? "agent-tile active" : "agent-tile"}
            key={agent.id}
            onClick={() => props.onAgent(agent)}
            type="button"
          >
            <agent.icon size={22} />
            <strong>{agent.title}</strong>
            <span>{agent.description}</span>
          </button>
        ))}
      </div>

      <div className="two-column">
        <div className="work-panel large">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Developer agent</p>
              <h2>{selected.title}</h2>
            </div>
            <Bot size={24} />
          </div>
          <form onSubmit={props.onRun} className="form-stack">
            <div className="form-grid">
              <label>
                API key
                <input value={props.apiKey} onChange={(event) => props.setApiKey(event.target.value)} />
              </label>
              <label>
                User id
                <input value={props.userId} onChange={(event) => props.setUserId(event.target.value)} />
              </label>
              <label>
                Agent mode
                <select value={props.selectedAgent} onChange={(event) => props.onSelectedAgent(event.target.value as DeveloperAgentKind)}>
                  {developerAgents.map((agent) => (
                    <option key={agent.id} value={agent.id}>
                      {agent.title}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <label>
              Task
              <textarea value={props.task} onChange={(event) => props.onTask(event.target.value)} rows={5} />
            </label>
            <label>
              System context
              <textarea value={props.context} onChange={(event) => props.onContext(event.target.value)} rows={5} />
            </label>
            <label>
              Constraints, one per line
              <textarea value={props.constraints} onChange={(event) => props.onConstraints(event.target.value)} rows={4} />
            </label>
            <button className="primary" disabled={props.busy === "agent"}>
              <Play size={18} /> {props.busy === "agent" ? "Running agent..." : "Run developer agent"}
            </button>
          </form>
        </div>

        <div className="work-panel">
          <p className="eyebrow">Quality contract</p>
          <h3>What this agent enforces</h3>
          <ul className="check-list">
            <li>Specialized senior-engineer role prompt</li>
            <li>Structured output contract</li>
            <li>Production readiness and risk checks</li>
            <li>Gateway auth, policy, rate limits, metrics, and tracing</li>
          </ul>
        </div>

        <AgentResultPanel result={props.result} />
      </div>
    </section>
  );
}

function AgentResultPanel({ result }: { result: DeveloperAgentResponse | null }) {
  return (
    <div className="work-panel result-panel">
      <p className="eyebrow">Agent output</p>
      {result ? (
        <>
          <h2>{result.title}</h2>
          <RunMeta provider={result.provider} model={result.model} usage={result.usage.total_tokens} latency={result.latency_ms} />
          <div className="agent-output">
            <pre>{result.output_text}</pre>
          </div>
          <div className="agent-quality-grid">
            <MiniList title="Recommended tests" items={result.recommended_tests} />
            <MiniList title="Risk controls" items={result.risk_controls} />
          </div>
        </>
      ) : (
        <p className="muted">Run an agent to generate systems design, implementation, review, debugging, or incident response guidance.</p>
      )}
    </div>
  );
}

function MiniList({ title, items }: { title: string; items: string[] }) {
  return (
    <div className="mini-list">
      <strong>{title}</strong>
      <ul>
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </div>
  );
}

function AdminPanel(props: {
  adminKey: string;
  setAdminKey: (value: string) => void;
  tenantId: string;
  tenants: Tenant[];
  busy: string | null;
  onRefresh: () => void;
  onError: (value: string | null) => void;
}) {
  const [onyxConfig, setOnyxConfig] = useState<OnyxTenantConfig | null>(null);
  const [onyxBaseUrl, setOnyxBaseUrl] = useState("");
  const [onyxApiKeySecretRef, setOnyxApiKeySecretRef] = useState("");
  const [onyxDocumentSets, setOnyxDocumentSets] = useState("");
  const [onyxSourceTypes, setOnyxSourceTypes] = useState("");
  const [onyxDeepResearch, setOnyxDeepResearch] = useState(false);
  const [onyxEnabled, setOnyxEnabled] = useState(false);
  const [localBusy, setLocalBusy] = useState<string | null>(null);

  async function loadOnyxConfig() {
    setLocalBusy("load-onyx");
    props.onError(null);
    try {
      const config = await getOnyxTenantConfig({ adminApiKey: props.adminKey, tenantId: props.tenantId });
      setOnyxConfig(config);
      setOnyxBaseUrl(config.base_url ?? "");
      setOnyxApiKeySecretRef(config.api_key_secret_ref ?? "");
      setOnyxDocumentSets(config.document_sets.join(", "));
      setOnyxSourceTypes(config.source_types.join(", "));
      setOnyxDeepResearch(config.deep_research_enabled);
      setOnyxEnabled(config.is_enabled);
    } catch (err) {
      props.onError(err instanceof Error ? err.message : "Onyx config lookup failed.");
    } finally {
      setLocalBusy(null);
    }
  }

  async function saveOnyxConfig(event: FormEvent) {
    event.preventDefault();
    setLocalBusy("save-onyx");
    props.onError(null);
    try {
      const config = await saveOnyxTenantConfig({
        adminApiKey: props.adminKey,
        tenantId: props.tenantId,
        baseUrl: onyxBaseUrl,
        apiKeySecretRef: onyxApiKeySecretRef,
        documentSets: parseCsv(onyxDocumentSets),
        sourceTypes: parseCsv(onyxSourceTypes),
        deepResearchEnabled: onyxDeepResearch,
        isEnabled: onyxEnabled
      });
      setOnyxConfig(config);
      setOnyxApiKeySecretRef(config.api_key_secret_ref ?? "");
    } catch (err) {
      props.onError(err instanceof Error ? err.message : "Onyx config save failed.");
    } finally {
      setLocalBusy(null);
    }
  }

  return (
    <section className="two-column">
      <div className="work-panel">
        <p className="eyebrow">Admin</p>
        <h2>Control plane access</h2>
        <div className="form-stack">
          <label>
            Admin API key
            <input value={props.adminKey} onChange={(event) => props.setAdminKey(event.target.value)} />
          </label>
          <button className="primary" onClick={props.onRefresh} disabled={props.busy === "tenants"}>
            <RefreshCcw size={18} /> {props.busy === "tenants" ? "Loading..." : "Load tenants"}
          </button>
        </div>
      </div>
      <div className="work-panel large">
        <p className="eyebrow">Tenants</p>
        <div className="table">
          <div className="table-row header">
            <span>Tenant</span>
            <span>Name</span>
            <span>Status</span>
          </div>
          {props.tenants.length === 0 ? (
            <p className="muted">No tenants loaded yet. This requires the gateway database and migrations.</p>
          ) : (
            props.tenants.map((tenant) => (
              <div className="table-row" key={tenant.id}>
                <span>{tenant.id}</span>
                <span>{tenant.name}</span>
                <span>{tenant.is_active ? "Active" : "Disabled"}</span>
              </div>
            ))
          )}
        </div>
      </div>
      <div className="work-panel large">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Tenant Onyx config</p>
            <h2>Enterprise search routing</h2>
          </div>
          <Database size={22} />
        </div>
        <form onSubmit={saveOnyxConfig} className="form-stack">
          <div className="form-grid">
            <label>
              Tenant
              <input value={props.tenantId} readOnly />
            </label>
            <label>
              Onyx base URL
              <input value={onyxBaseUrl} onChange={(event) => setOnyxBaseUrl(event.target.value)} placeholder="http://localhost:3000" />
            </label>
            <label>
              Onyx secret reference
              <input
                value={onyxApiKeySecretRef}
                onChange={(event) => setOnyxApiKeySecretRef(event.target.value)}
                placeholder="env:ONYX_TENANT_A_API_KEY"
              />
            </label>
          </div>
          <div className="form-grid two">
            <label>
              Default document sets
              <input value={onyxDocumentSets} onChange={(event) => setOnyxDocumentSets(event.target.value)} placeholder="platform, security" />
            </label>
            <label>
              Default source types
              <input value={onyxSourceTypes} onChange={(event) => setOnyxSourceTypes(event.target.value)} placeholder="github, confluence" />
            </label>
          </div>
          <div className="form-grid two">
            <label className="checkbox-field">
              <input type="checkbox" checked={onyxEnabled} onChange={(event) => setOnyxEnabled(event.target.checked)} />
              Enable tenant Onyx override
            </label>
            <label className="checkbox-field">
              <input type="checkbox" checked={onyxDeepResearch} onChange={(event) => setOnyxDeepResearch(event.target.checked)} />
              Enable deep research by default
            </label>
          </div>
          <div className="button-row">
            <button className="secondary" type="button" onClick={loadOnyxConfig} disabled={localBusy === "load-onyx"}>
              <RefreshCcw size={18} /> {localBusy === "load-onyx" ? "Loading..." : "Load Onyx config"}
            </button>
            <button className="primary" disabled={localBusy === "save-onyx"}>
              <KeyRound size={18} /> {localBusy === "save-onyx" ? "Saving..." : "Save Onyx config"}
            </button>
          </div>
          {onyxConfig && (
            <p className="muted">
              Current status: {onyxConfig.is_enabled ? "enabled" : "disabled"} / secret ref {onyxConfig.has_secret_ref ? "configured" : "missing"}
            </p>
          )}
        </form>
      </div>
    </section>
  );
}

function ResultPanel({ chatResult, ragResult }: { chatResult: ChatResponse | null; ragResult: RagResponse | null }) {
  return (
    <div className="work-panel result-panel">
      <p className="eyebrow">Latest output</p>
      {ragResult ? (
        <>
          <h2>{ragResult.answer}</h2>
          <RunMeta provider={ragResult.provider} model={ragResult.model} usage={ragResult.usage.total_tokens} latency={ragResult.latency_ms} />
          <CitationList citations={ragResult.citations} />
        </>
      ) : chatResult ? (
        <>
          <h2>{chatResult.output_text}</h2>
          <RunMeta provider={chatResult.provider} model={chatResult.model} usage={chatResult.usage.total_tokens} latency={chatResult.latency_ms} />
        </>
      ) : (
        <p className="muted">Run a chat or grounded RAG query to see model output, citations, usage, and latency.</p>
      )}
    </div>
  );
}

function CitationList({ citations }: { citations: Citation[] }) {
  if (citations.length === 0) {
    return <p className="muted">No citations returned.</p>;
  }
  return (
    <div className="citation-list">
      {citations.map((citation, index) => (
        <article className="citation" key={citation.chunk_id}>
          <strong>[{index + 1}] {citation.title}</strong>
          <span>{citation.source_id} / chunk {citation.chunk_index} / score {citation.score}</span>
          <p>{citation.text}</p>
        </article>
      ))}
    </div>
  );
}

function RunMeta({ provider, model, usage, latency }: { provider: string; model: string; usage: number; latency: number }) {
  return (
    <div className="run-meta">
      <span>{provider}</span>
      <span>{model}</span>
      <span>{usage} tokens</span>
      <span>{latency} ms</span>
    </div>
  );
}

function NavButton(props: { active: boolean; icon: typeof Gauge; label: string; onClick: () => void }) {
  return (
    <button className={props.active ? "nav-button active" : "nav-button"} onClick={props.onClick}>
      <props.icon size={18} />
      <span>{props.label}</span>
    </button>
  );
}

function StatusPill({ label, state }: { label: string; state: ServiceState }) {
  return (
    <div className={`status-pill ${state}`}>
      <span>{label}</span>
      <strong>{state}</strong>
    </div>
  );
}

function ConfigField({ label, value, onChange }: { label: string; value: string; onChange: (value: string) => void }) {
  return (
    <label className="config-field">
      <span>{label}</span>
      <input value={value} onChange={(event) => onChange(event.target.value)} />
    </label>
  );
}

function titleForView(view: View): string {
  switch (view) {
    case "chat":
      return "Chat & Grounded RAG";
    case "knowledge":
      return "Knowledge Base";
    case "onyx":
      return "Enterprise Search";
    case "agents":
      return "Developer Agents";
    case "admin":
      return "Admin & Governance";
    default:
      return "Runtime Dashboard";
  }
}

function parseCsv(value: string): string[] {
  return value
    .split(",")
    .map((item) => item.trim())
    .filter(Boolean);
}
