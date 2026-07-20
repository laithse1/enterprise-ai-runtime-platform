# Research: Onyx Integration

## Summary

Onyx is a mature open-source AI application layer with enterprise search, chat, agents, actions, web search, deep research, code execution, and 50+ connectors. The best integration path for this project is not to merge Onyx wholesale into the repository. Instead, keep this project as the AI runtime control plane and integrate Onyx as an optional external knowledge/search and application-layer backend. That preserves our portfolio focus on gateway governance, provider routing, local LLMs, and runtime controls while borrowing Onyx's strongest production idea: connector-backed, permission-aware enterprise knowledge.

## Approaches Found

### External Onyx Knowledge Backend
**Source:** https://docs.onyx.app/developers/overview  
**Description:** Run Onyx separately and call its REST APIs from our gateway when a tenant wants enterprise search, chat, or agent answers backed by Onyx connectors.  
**Pros:** Low coupling, preserves our architecture, lets Onyx own connectors/search complexity, easy to disable per environment.  
**Cons:** Requires another deployed stack and API key management.  
**Complexity:** Medium

### Full Onyx Stack Embedding
**Source:** https://docs.onyx.app/security/architecture/system_description  
**Description:** Add Onyx containers directly to our Docker Compose/Kubernetes stack: API server, frontend, workers, Postgres, Redis, Vespa, MinIO, and Nginx.  
**Pros:** Complete Onyx capability set locally.  
**Cons:** Very high operational complexity, duplicate frontend/gateway concerns, larger resource footprint, less portfolio clarity.  
**Complexity:** High

### Connector Pattern Adoption
**Source:** https://github.com/onyx-dot-app/onyx/blob/main/backend/onyx/connectors/README.md  
**Description:** Borrow Onyx's connector lifecycle concepts: load, poll, slim/prune, and event-based syncing. Apply those concepts to our RAG runtime over time.  
**Pros:** Strong design learning, keeps implementation small, improves our roadmap.  
**Cons:** Does not immediately provide 50+ connectors.  
**Complexity:** Medium

### OpenAPI Action Bridge
**Source:** https://docs.onyx.app/admins/actions/openapi  
**Description:** Expose our gateway APIs as OpenAPI Actions inside Onyx, so Onyx agents can call our runtime control plane.  
**Pros:** Lets Onyx use our gateway, local models, and developer-agent endpoints as governed tools.  
**Cons:** Requires Onyx admin setup and careful endpoint exposure.  
**Complexity:** Low/Medium

## Key Papers

No specific papers are required for the first integration. The relevant design area is enterprise RAG/search architecture: hybrid retrieval, ACL-aware indexing, connector synchronization, and agentic search.

## Existing Implementations

- **Onyx** (https://github.com/onyx-dot-app/onyx): Python/FastAPI + Next.js enterprise AI platform with connectors, search, chat, agents, actions, and deployment modes.
- **Onyx API** (https://docs.onyx.app/developers/overview): REST API with Bearer-token authentication for chat, search, agents, actions, and admin workflows.
- **Onyx connector framework** (https://github.com/onyx-dot-app/onyx/blob/main/backend/onyx/connectors/README.md): Load, poll, slim, checkpointed, and future event connector patterns.

## Complexity vs Quality Tradeoffs

The highest-quality enterprise-search capability comes from running Onyx as a separate service because it already handles connectors, sync jobs, search UX, and advanced features. The highest-quality portfolio architecture comes from keeping this project's gateway as the control plane and using Onyx as an optional backend. Fully embedding Onyx would make the demo look larger, but it would obscure the original platform story and introduce a large maintenance surface.

## Recommendations

1. Add an optional `OnyxClient` to the AI Gateway.
2. Add settings for `ONYX_BASE_URL`, `ONYX_API_KEY`, and timeout.
3. Add a gateway endpoint that can forward a tenant-scoped question to Onyx's chat API.
4. Document two integration modes:
   - **Our platform calls Onyx** for connector-backed enterprise search.
   - **Onyx calls our platform** through OpenAPI Actions for governed model/runtime operations.
5. Keep full Onyx deployment outside the default Compose stack; optionally add docs for running it beside this stack later.

## Estimated Implementation Effort

- **Minimal approach:** Optional Onyx client + gateway endpoint + docs. Gives integration story and real API bridge.
- **Full approach:** Compose/Kubernetes Onyx deployment, user mapping, connector sync management, ACL propagation, UI integration, and admin workflows.

## Open Questions

- [ ] Which Onyx endpoint should be the primary production target for our bridge: chat, search, or ingestion?
- [ ] Should tenant identity map to Onyx API keys, Onyx users/PATs, or Onyx document sets?
- [ ] Do we want Onyx to call our gateway via OpenAPI Actions, or only have our gateway call Onyx?
- [ ] Should our RAG runtime eventually adopt Onyx-style connector lifecycle concepts?

## References

- Onyx GitHub README: https://github.com/onyx-dot-app/onyx
- Onyx developer API overview: https://docs.onyx.app/developers/overview
- Onyx system description: https://docs.onyx.app/security/architecture/system_description
- Onyx connectors overview: https://docs.onyx.app/admins/connectors/overview
- Onyx connector implementation README: https://github.com/onyx-dot-app/onyx/blob/main/backend/onyx/connectors/README.md
- Onyx chat API guide: https://docs.onyx.app/developers/guides/chat_new_guide
- Onyx OpenAPI actions: https://docs.onyx.app/admins/actions/openapi
