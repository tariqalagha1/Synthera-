# Synthera-2 Unified Integration — Revised Master Plan

> **Status:** REVISION — Awaiting Execution Approval
> **Replaces:** `.hermes/plans/2026-07-27_000000-workspace-integration.md` (original file-move plan — NOT APPROVED)
> **Date:** 2026-07-27
> **Profile:** Tariq — Military-style mission governance
>
> **Mission ID:** SYN-INT-001
> **Type:** Multi-workspace principled integration into modular monolith
> **Constraint:** Do not modify production code during this revision. Produce plan artifacts only.
>
> **Amendment:** NATIVE-CAP-001 — Native Capability Integration Rule (2026-07-27)
> **Status:** CONSTITUTIONAL — Non-negotiable. Applies to all phases, all capabilities, all ADOPT/ADAPT decisions.

---

## SECTION 0 — Native Capability Integration Rule (CONSTITUTIONAL)

### 0.1 — The Rule

**Every imported capability must become a native Synthera capability.**

Compatibility layers, proxy wrappers, bridge registries, legacy facades, cross-workspace imports, and permanent adapter chains are not acceptable as the final architecture.

**The target is one Synthera product, one runtime, one namespace (`synthera.*`), one contract system, and one authoritative implementation per capability.** The target architecture is not a federation of integrated workspaces.

### 0.2 — Requirements

For every capability selected from Atlas, H-Scraper, vision-alfa, Discovery-Engine, vision-M, or any other workspace:

1. **Move or reimplement** the capability under the canonical `synthera.*` namespace.
2. **Replace** external workspace data models, enums, events, exceptions, registries, and state transitions with canonical Synthera contracts.
3. **Remove** runtime dependencies on the original workspace namespace.
4. **Preserve behavior** through contract tests, replay tests, regression tests, and benchmark comparison.
5. **Treat any adapter as a temporary migration mechanism only.**

### 0.3 — Temporary Adapter Requirements

Every temporary adapter MUST have:

| Field | Description |
|---|---|
| **Named owner** | Person or role responsible for the adapter |
| **Documented purpose** | Why the adapter exists, what gap it bridges |
| **Removal condition** | Specific test or gate that proves the adapter is no longer needed |
| **Removal phase** | The integration phase in which the adapter will be removed |
| **Removal tests** | Tests that pass when the adapter is removed, proving native parity |

No phase may be certified complete while an imported capability still depends at runtime on its original workspace implementation, unless the phase explicitly identifies it as temporary and includes its scheduled native replacement.

### 0.4 — Forbidden Production Imports

Final production execution must not import from:

- `atlas.*`
- `hscraper.*` (or `h_scraper.*`)
- `vision_alfa.*`
- `discovery_engine.*`
- `vision_m.*`
- or any equivalent legacy workspace namespace.

These imports are permitted ONLY during transitional phases and ONLY behind feature flags. Every such import must be tracked in the temporary adapter registry (Section G.8).

### 0.5 — Duplicate Deletion Rule

Duplicate and replaced implementations must be deleted or archived outside the production runtime after native parity is proven. Archival means: moved to `legacy/` directory (not on PYTHONPATH), or deleted from the repository with the last commit reference preserved in git history.

### 0.6 — ADOPT/ADAPT Decision Fields

For every ADOPT or ADAPT decision, the following fields are now mandatory:

| Field | Description |
|---|---|
| **Source capability** | Original workspace and module path |
| **Canonical Synthera destination** | Target `synthera.*` namespace |
| **Native implementation method** | MOVE (copy + import rewrite), REIMPLEMENT (rewrite to native contracts), or MERGE (combine with existing Synthera module) |
| **Temporary adapter required** | YES / NO |
| **Original namespace dependency** | What the source module currently imports from a legacy namespace |
| **Native parity evidence** | Test or benchmark that proves the native implementation matches the original |
| **Adapter removal phase** | If temporary adapter: the phase when it will be removed |
| **Duplicate deletion phase** | If replacing a duplicate: the phase when the superseded implementation will be deleted |
| **Final authoritative owner** | The Synthera package that owns this capability in the target architecture |

### 0.7 — Phase 1 Application

The ten Phase 1 canonical contracts must establish **native Synthera contracts**, not wrappers around legacy workspace contracts. Specifically:

- `synthera.shared.models.common_enums.ConfidenceLevel` is a **new native enum** that subsumes H-Scraper's and Synthera's separate enums. It does not import from either.
- `synthera.shared.models.job.JobContract` is a **new native model** defined in terms of Synthera's domain, not a re-export of Atlas `mycelium.execution.job_contract.JobContract`.
- No Phase 1 file may contain `from atlas`, `from hscraper`, `from vision_alfa`, `from discovery_engine`, or `from vision_m`.

---

## Executive Summary

### The Problem

Five independent workspaces (Synthera-2, H-Scraper, vision-alfa, Atlas, Discovery-Engine) share governance patterns, duplicate data models, and logically form a pipeline — but have zero code-level integration. Each has its own finding chain, its own job lifecycle, its own evidence store, and its own orchestration engine.

### The Decision

Integrate selected capabilities into Synthera-2 as a **modular monolith**: one repository, one runtime, one database boundary, one mission lifecycle, one product API. All capabilities share the same deployment, but retain strict internal package ownership. No bridges. No independent shadow stores. No duplicate engines.

### What We're Integrating

| Workspace | Disposition | What Comes In |
|---|---|---|
| H-Scraper | ADAPT | Acquisition drivers, extraction engines, knowledge graph, entity resolution, evidence capture, platform services (events, state, coordination, telemetry). NOT FastAPI backend, auth, billing, tenant admin. |
| vision-alfa | ADAPT | Scan engines, credential guard, session isolation, command classifier, report generator, audit writer. NOT mission controller, production orchestrator, attack modules, 21-agent security hierarchy. |
| Atlas | ADAPT | AISP FastAPI application (unified delivery API), mycelium execution (durable job fabric), mycelium discovery (governed parallel discovery lifecycle). NOT Skill Detonate internals, duplicate chain modules. |
| Discovery-Engine | RETIRE | Archive. It is a GitHub mirror of Synthera-2 with no unique capabilities. |
| vision-M | RETIRE | Archive. Superseded by vision-alfa. No unique capabilities not covered. |

### What We're NOT Doing

- Moving 500 files indiscriminately
- Importing duplicate orchestrators, job systems, or finding chains
- Creating a second FastAPI backend
- Coupling scientific workflows directly to Celery
- Archiving repositories before their capabilities are proven inside Synthera
- **Creating permanent compatibility layers, proxy wrappers, bridge registries, legacy facades, or adapter chains** (per NATIVE-CAP-001)
- **Allowing any `atlas.*`, `hscraper.*`, `vision_alfa.*`, `discovery_engine.*`, or `vision_m.*` import in final production** (per NATIVE-CAP-001 §0.4)
- **Certifying any phase complete while a capability depends at runtime on its original workspace implementation** (per NATIVE-CAP-001 §0.3)

---

## SECTION A — Capability Disposition Matrix

Every subsystem across all workspaces classified as: **ADOPT** (use as-is), **ADAPT** (modify then use), **REPLACE** (select one of several), **RETIRE** (do not migrate), **QUARANTINE** (hold for later evaluation).

### A.1 — Synthera-2 (Baseline — All ADOPT)

All existing Synthera-2 modules remain. The platform is the integration target.

| Subsystem | Disposition | Evidence |
|---|---|---|
| `data_plane/` — 10 scientific domain connectors | ADOPT | Core capability. Receives normalized evidence from acquisition layer. |
| `enterprise/committee/` | ADOPT | 7-role committee deliberation. Unique to Synthera. |
| `enterprise/constitution/` | ADOPT | HOEP-001 organizational governance. No equivalent elsewhere. |
| `enterprise/findings/` — ScientificRouter, engine adapters, budget, duplicate detection | ADOPT | Canonical finding-chaining implementation. Supersedes vision-alfa chain/ and Atlas mycelium/security/. |
| `enterprise/phase5/` — calibration, claims, verification, resilience, human review | ADOPT | Production-readiness pipeline (5A-5J). Phase 5H conditional therapeutic architecture is unique. |
| `enterprise/transparency/` — DTL | ADOPT | Decision Transparency Layer. No equivalent elsewhere. |
| `enterprise/memory/` | ADOPT | Institutional memory with cross-mission learning (FRPO). |
| `enterprise/mining/` — entity resolution, extraction, knowledge graph | ADAPT | Already has extraction + knowledge graph. Merge H-Scraper's richer implementations INTO existing Synthera modules. |
| `enterprise/integration/` — sync, normalization, health, provenance | ADAPT | Will become the bridge between acquisition layer and data plane. Currently unused. |
| `workflow.py` — LangGraph workflow | ADAPT | Becomes the universal runtime orchestrator. Gains new nodes for acquisition, guard, delivery. But must NOT be certified as the complete durable execution layer (per user directive). |
| `control_plane/`, `state/`, `audit/`, `artifacts/` | ADOPT | Supporting infrastructure. |

### A.2 — H-Scraper (48 subpackages)

| Subsystem | Disposition | Rationale |
|---|---|---|
| **Acquisition Layer (L4)** | | |
| `acquisition/drivers/` — 9 interchangeable drivers (Browser, API, GraphQL, RSS, Sitemap, Static, Search, Archive, XHR) + DRIVER_REGISTRY | ADOPT | Core acquisition capability. Protocol-agnostic URL routing. Proven 195 tests. |
| `acquisition/strategy/` — 11-strategy adaptive engine with health decay, fallback chains, promotion/demotion | ADOPT | Runtime strategy adaptation. Decouples acquisition from fixed configuration. |
| `acquisition/orchestrator/` — 8-phase mission orchestrator | QUARANTINE | Has its own mission lifecycle. Synthera's LangGraph workflow + mycelium ExecutionBackend supersede this. Revisit only if real acquisition-only missions are needed. |
| `acquisition/evidence/` — SHA-256 evidence chaining with Merkle-like structure | ADAPT | Merge with Synthera's evidence models. H-Scraper's binary-content handling (screenshots, responses) is valuable. |
| `acquisition/monitoring/` — live health checks, telemetry | ADOPT | Driver health, latency tracking, failure rates. |
| `acquisition/recovery/` — autonomous recovery with exponential backoff | ADOPT | Retry logic, circuit breaking. |
| `acquisition/connectors/` — source connectors (SEC EDGAR, rate-limited API wrappers) | ADAPT | Adapt connectors to produce Synthera-normalized evidence. SEC EDGAR connector feeds literature data plane. |
| **Intelligence Layer (L6)** | | |
| `intelligence/extraction/` — spaCy NER (10 entity types) + dependency-parsing relationship extraction | ADOPT | Entity extraction + relationship extraction. Feeds data plane entity normalization. |
| `intelligence/knowledge_graph/` — typed knowledge graph (nodes, edges, evidence, UUID-keyed, fuzzy search) | ADAPT | Merge INTO existing Synthera `enterprise/mining/` knowledge graph. H-Scraper's is more complete (edge dedup, graph merge, evidence trails). |
| `intelligence/world_model/target/` — target modeling with scoring | QUARANTINE | H-Scraper's "target" is a web scraping target (URL, auth, protection). Different semantics from Synthera's "therapeutic target." Keep separated. |
| `intelligence/world_model/protection/` — WAF, CDN, Captcha detection | RETIRE | Web security assessment — not relevant to therapeutic discovery. Lives in H-Scraper's domain. |
| `intelligence/world_model/topology/` — site structure analysis | RETIRE | Web topology — not relevant. |
| `intelligence/world_model/capability_affinity/` — capability scoring | RETIRE | Maps scraping capabilities to targets — H-Scraper domain. |
| `intelligence/world_model/opportunities/` — opportunity scoring | RETIRE | Web scraping opportunities — H-Scraper domain. |
| `intelligence/decision/evaluation/` — 5 MCDM methods (weighted sum, TOPSIS, Pareto, Borda, ensemble) | ADOPT | Multi-criteria decision engine. Useful as an alternative scoring framework for candidate prioritization. Does not replace Synthera committee — it feeds committee. |
| `intelligence/decision/comparison/` — strategy comparison engine | RETIRE | Compares acquisition strategies — H-Scraper domain. |
| `intelligence/decision/explainability/` — decision explanation | ADAPT | Merge into Synthera's DTL. Synthera already has transparency layer. |
| `intelligence/decision/simulation/` — Monte Carlo simulation with distribution sampling | ADOPT | Distribution sampling engine. Useful for confidence calibration in Phase 5C. |
| `intelligence/decision/learning/` — learning from past decisions | ADAPT | Merge with Synthera's FRPO cross-mission learning. |
| `intelligence/mission/` — mission analysis, lifecycle | QUARANTINE | H-Scraper's mission model. Synthera's committee has its own mission framework. Revisit if mission types diverge. |
| `intelligence/planning/` — parallel execution planner | QUARANTINE | H-Scraper's planner. Synthera uses workforce/orchestrator. |
| `intelligence/repository/` — entity resolution (6 strategies, Fortune 100 gazetteer) | ADOPT | Entity resolution with gazetteer. Feeds data plane normalization + mining/entity_resolution. |
| `intelligence/strategic/` — strategic intelligence | RETIRE | H-Scraper domain. |
| `intelligence/temporal/` — temporal intelligence analysis | ADOPT | Time-series pattern detection. Complements Synthera's post_market data plane. |
| `intelligence/gap_analysis/` — capability gap analysis | RETIRE | H-Scraper capability gaps — not therapeutic. |
| `intelligence/quality/` — quality dashboard | ADAPT | Quality assessment framework. Merge into Phase 5 quality gates. |
| `intelligence/reliability/` — reliability certification | ADAPT | Merge into Phase 5F reproducibility. |
| `intelligence/governance/` — governance analysis | RETIRE | Redundant with Synthera constitution + Phase 5 governance. |
| `intelligence/evidence/` — evidence validation | ADAPT | Merge with Phase 5A evidence connectors. |
| **Platform Layer (L7)** | | |
| `platform/events/` — enterprise event bus (pub/sub, priority queues, dead-letter, correlation tracing, replay) | ADOPT | Decoupled communication backbone. No equivalent in Synthera. |
| `platform/state/` — versioned state manager (SHA-256 checksums, JSON-patch diffs, auditable rollback) | ADAPT | Merge with Synthera's existing state management. |
| `platform/memory/` — append-only platform memory with relationship graph | RETIRE | Synthera's enterprise/memory/ is richer (cross-mission, FRPO). |
| `platform/messaging/` — command/query/notification message bus | ADOPT | Typed messaging fabric. |
| `platform/coordination/` — distributed locks, execution barriers (ALL/ANY/QUORUM), deadlock detection | ADOPT | Durable coordination. Complements mycelium ExecutionBackend. |
| `platform/telemetry/` — OpenTelemetry integration (Welford's algorithm) | ADOPT | Runtime observability. |
| **Governance (L8)** | | |
| `governance/runtime_boundary/` — RBEP-0001 Runtime Boundary Enforcement (2-gate decision tree, 9 capability categories) | ADAPT | Boundary enforcement. Merge with Synthera constitution's governance patterns. |
| `governance/dependency_governance/` — dependency governance (L0-L5 risk levels) | ADAPT | Dependency risk classification. Useful for acquisition source trust scoring. |
| `governance/governance_validation/` | RETIRE | Redundant with Synthera governance. |
| **Enterprise** | | |
| `enterprise/business_intelligence/` — business value calculator (ROI) | ADAPT | Merge into Synthera's commercial/ modules. |
| `enterprise/evidence_intelligence/` — unified evidence parser (PDF, image, OCR, text) | ADOPT | Evidence parsing pipeline. Unique capability — Synthera has no equivalent. |
| `enterprise/visual_analytics/` — matplotlib-based analytics | RETIRE | Synthera's design_scale.py produces HTML visualizations. |
| `enterprise/presentations/` — PowerPoint generator | RETIRE | Synthera doesn't produce PPTX yet. QUARANTINE for future. |
| **Shared Infrastructure** | | |
| `shared/models/pipeline_models.py` — 8 frozen pipeline data objects (SIR, PRDR, SEP, ERP, CPN, RED, DQR, KPO) | ADAPT | Rename with Synthera semantics. These are scraping-pipeline models — map to evidence pipeline models. |
| `shared/security/` — auth, RBAC, crypto, audit, PII, secret rotation | ADAPT | Merge with Synthera's audit_controls, auth. |
| `shared/db/` — database utilities | ADAPT | Merge with Synthera's delivery API database layer. |
| `shared/cache/`, `shared/queue/`, `shared/config/`, `shared/logging/`, `shared/metrics/`, `shared/tracing/` | ADOPT | Standard infrastructure. |
| **Engines (8 stubs)** | | |
| `engines/` — all 8 packages are empty stubs | RETIRE | Logic is implemented in acquisition/ and intelligence/. Stubs provide no value. |
| **Providers** | | |
| `providers/` — multi-backend browser provider (HTTP→curl_cffi→Playwright fallback) | ADOPT | Anti-block provider with 3-stage fallback. Essential for acquisition resilience. |

### A.3 — vision-alfa (80+ modules)

| Subsystem | Disposition | Rationale |
|---|---|---|
| **Chain (18 modules)** | REPLACE | Near-identical duplicate of Atlas mycelium/security/ + Synthera findings/. Synthera's `enterprise/findings/` is the canonical implementation with ScientificRouter, 27 routing rules, 3-engine dispatch, termination evaluator, event store. vision-alfa's chain adds cross_gear_perspectives and cross_sharing which Synthera lacks — ADAPT those specific modules. |
| **Govern (14 modules)** | REPLACE | Near-identical duplicate of Atlas mycelium. Synthera's governance lives in constitution/ + phase5/ + findings/chain_authorization_gate.py. vision-alfa's specific value: `compliance_mapper.py` (GDPR/HIPAA/SOC2/PCI-DSS/ISO27001 mapping) — ADAPT this module. `remediation_engine.py` — ADAPT for automated finding remediation. |
| **Guard (30+ modules)** | PARTIAL ADOPT | Most are attack-security specific (cors_scanner, captcha_analyzer, rootkit_detector, file_integrity_monitor, 21-agent security command hierarchy, adaptive attack framework, JADEPUFFER scenarios). ADOPT only: `credential_guard.py`, `command_classifier.py`, `session_isolation.py`, `tirith_wrapper.py`. RETIRE all attack-specific modules (they're H-Scraper security domain, not Synthera therapeutic). |
| `guard/runtime/mission_controller.py` | RETIRE | Superseded by Synthera's LangGraph workflow + mycelium ExecutionBackend. vision-alfa's mission controller duplicates both. |
| `guard/production_orchestrator.py` | RETIRE | Deprecated per vision-alfa's own docs. |
| **Scan (4 modules)** | ADOPT | `engines/extractor.py` (ContentExtractor with BeautifulSoup+lxml), `engines/extraction_patterns.py`, `engines/extraction_confidence.py`. `scraping_bridge.py` must be adapted to call Synthera's acquisition drivers instead of external H-Scraper. `site_change_detector.py` — incremental scraping. |
| **Mine (4 modules)** | ADAPT | `mining_bridge.py` — adapt to call Synthera's intelligence modules. `enterprise/business_intelligence/` — merge into Synthera's mining/ or commercial/. `intelligence/temporal/` — merge into Synthera's temporal intelligence (from H-Scraper). |
| **Core (12 modules)** | PARTIAL ADOPT | `database.py` (SQLite with WAL) — ADOPT as lightweight persistence option. `execution/job_contract.py`, `job_lifecycle.py`, `worker_contract.py`, `job_store.py`, `job_queue.py`, `real_workers.py`, `result_validator.py` — REPLACE with Atlas mycelium execution (canonical). `config.py`, `logging.py`, `openai_support.py` — RETIRE (Synthera has own). |
| **Deliver (3 modules)** | ADAPT | `report_generator.py` — standalone HTML/Markdown report generation. `alerts.py` — multi-channel alerts (Slack, Email, SMS). `audit_writer.py` — JSONL audit persistence. Merge into Synthera's delivery layer alongside AISP. |

### A.4 — Atlas (50+ modules)

| Subsystem | Disposition | Rationale |
|---|---|---|
| **AISP FastAPI** | ADOPT | Canonical delivery API. Replace H-Scraper's standalone FastAPI backend. Multi-tenant with organizations, users, teams, workspaces, API keys, webhooks, dashboards. |
| `aisp/aisp/models/` — SQLAlchemy (Organization, User, Team, Workspace, Tenant, AISystem, AssessmentProject, AssessmentRun, EvidenceRecord, CertificationReport, MonitoringCheck, APIKey, Webhook) | ADAPT | The tenant/assessment entities need Synthera semantics: AISystem → DiscoveryProject, AssessmentRun → DiscoveryMission, EvidenceRecord → Synthera Evidence, CertificationReport → Committee Report. |
| `aisp/aisp/routers/` — 12 routers (auth, tenants, assets, assessments, evidence, certification, dashboards, monitoring, operations, api_keys, webhooks, jobs, frontend) | ADAPT | Adapt all assessment-specific routers to discovery semantics. Frontend router serves React SPA — keep. |
| **Mycelium Execution** | ADOPT — CANONICAL | The ONE durable execution fabric. 17-state job lifecycle with validated transitions. File-persisted queue. Worker assignment with leases. Checkpointing. Retry with exponential backoff. Independent result validation. Advancement lifecycle (AdvancementContract, DownstreamConsumer). THIS is the ExecutionBackend contract implementation. |
| **Mycelium Security** | REPLACE | Near-identical duplicate of vision-alfa chain/ + Synthera findings/. Synthera's `enterprise/findings/` is canonical. Atlas-specific value: `AdvancementContract`, `AdvancementStore`, `AdvancementConsumer`, `FindingStore`, `DownstreamConsumer`, `ConsequenceGate` — ADOPT these finding-lifecycle extensions. |
| **Mycelium Discovery** | ADOPT | Governed parallel discovery lifecycle (7-phase). Unique capability — no equivalent in Synthera. Register → Broadcast → Parallel Gear Analysis → Manager Review → Cross-Gear Sharing → Gate → Synthesis → Decision. Adapt gears from scraping/mining/security/evidence to Synthera's data plane domains. |
| **Mycelium Orchestration** | REPLACE | `FindingChainCoordinator` — duplicate of Synthera's `finding_chain_coordinator.py`. Synthera's is canonical. |
| **Services** | ADAPT | `assessment_dispatcher.py` — adapt to dispatch Synthera discovery missions. `vision_m_integration.py`, `vision_m_mapper.py`, `vision_m_notification.py` — RETIRE (vision-M is being retired). |
| **SDK** (`aisp_client.py`) | ADOPT | Python REST client. Update to Synthera endpoints. Can be distributed separately. |
| **Skill Detonate** | QUARANTINE | "Frozen" per Atlas README. Extract reusable contracts (certification gates, evidence packaging, release governance) but do NOT import the engine. |
| **docs/governance/** | ADAPT | CQE, ECP, GA, release governance policies. Merge into Synthera's governance documentation. |

### A.5 — Discovery-Engine

| Subsystem | Disposition | Rationale |
|---|---|---|
| Entire workspace | RETIRE | GitHub mirror of Synthera-2 (`tariqalagha1/synthera-discovery-engine`). Identical `src/synthera/` structure. No unique capabilities. Archive after unified repo is pushed. |

### A.6 — vision-M

| Subsystem | Disposition | Rationale |
|---|---|---|
| Entire workspace | RETIRE | Superseded by vision-alfa. Two-layer architecture (Atlas orchestration + H-Scraper bridges). vision-alfa is self-contained with no external deps. All unique capabilities already catalogued under vision-alfa. |
| `bridge/` (mining, scraping, security) | RETIRE | Bridges import H-Scraper externally — exactly the pattern NATIVE-CAP-001 §0.4 forbids. |
| `layer1_orchestration/`, `layer2_execution/` | RETIRE | Mirrored copies of Atlas mycelium subsystems. Already superseded. |

### A.7 — Native Integration Field Table (NATIVE-CAP-001 §0.6)

Every ADOPT and ADAPT decision is detailed below with the nine mandatory fields. REPLACE, RETIRE, and QUARANTINE dispositions are not listed (they produce no native Synthera capability).

#### A.7.1 — Synthera-2 ADAPT Modules

| Capability | Source | Destination | Method | Temp Adapter | Original Dep | Parity Evidence | Adapter Removal | Duplicate Deletion | Owner |
|---|---|---|---|---|---|---|---|---|---|
| Mining entity resolution | `Synthera-2/src/synthera/enterprise/mining/entity_resolution.py` | `synthera.mining.entity_resolution` | MERGE with H-Scraper `intelligence/repository/` | NO | Synthera-only (internal) | H-Scraper repository tests ported to Synthera naming | N/A | Phase 5 (old Synthera impl deleted after H-Scraper merge proven) | `synthera.intelligence` |
| Mining extraction | `Synthera-2/src/synthera/enterprise/mining/extraction.py` | `synthera.intelligence.extraction` | MERGE with H-Scraper `intelligence/extraction/` | NO | Synthera-only (internal) | H-Scraper NER tests ported | N/A | Phase 5 | `synthera.intelligence` |
| Mining knowledge graph | `Synthera-2/src/synthera/enterprise/mining/` (graph_repository, persistent_graph, relationship_graph) | `synthera.intelligence.knowledge_graph` | MERGE with H-Scraper `intelligence/knowledge_graph/` | NO | Synthera-only (internal) | H-Scraper KG tests ported | N/A | Phase 5 | `synthera.intelligence` |
| Integration layer | `Synthera-2/src/synthera/enterprise/integration/` | `synthera.integration` | MERGE (becomes acquisition→data plane bridge) | YES — temporary adapter wrapping legacy data plane connectors | Synthera-only (internal) | End-to-end pipeline test with real acquisition | Phase 6 (replaced by native acquisition→data plane wiring) | N/A (internal refactor) | `synthera.integration` |
| Workflow (LangGraph) | `Synthera-2/src/synthera/workflow.py` | `synthera.workflow` | ADAPT (gain acquisition + guard nodes) | NO | Synthera-only (internal) | Golden mission replay with all nodes active | N/A | N/A | `synthera.workflow` |

#### A.7.2 — H-Scraper ADOPT Modules

| Capability | Source | Destination | Method | Temp Adapter | Original Dep | Parity Evidence | Adapter Removal | Duplicate Deletion | Owner |
|---|---|---|---|---|---|---|---|---|---|
| Acquisition drivers (9 types) | `hscraper/acquisition/drivers/` | `synthera.acquisition.drivers` | MOVE (copy + rewrite imports: `hscraper.*` → `synthera.*`) | NO | `hscraper.shared.models.pipeline_models` (ConfidenceLevel, RiskLevel, Evidence, AuditEntry) | All 195 driver tests pass under new namespace | N/A | N/A | `synthera.acquisition` |
| Adaptive strategy engine | `hscraper/acquisition/strategy/` | `synthera.acquisition.strategy` | MOVE | NO | `hscraper.shared.models.pipeline_models`, `hscraper.acquisition.drivers` | 11-strategy engine tests pass | N/A | N/A | `synthera.acquisition` |
| Acquisition monitoring | `hscraper/acquisition/monitoring/` | `synthera.acquisition.monitoring` | MOVE | NO | `hscraper.shared.models.pipeline_models` | Health check + telemetry tests pass | N/A | N/A | `synthera.acquisition` |
| Acquisition recovery | `hscraper/acquisition/recovery/` | `synthera.acquisition.recovery` | MOVE | NO | `hscraper.shared.models.pipeline_models`, `hscraper.acquisition.drivers` | Retry + circuit breaker tests pass | N/A | N/A | `synthera.acquisition` |
| NER extraction (spaCy) | `hscraper/intelligence/extraction/` | `synthera.intelligence.extraction` | MOVE | NO | `hscraper.shared.models.pipeline_models` | 10 entity type extraction tests pass | N/A | Phase 5 (old Synthera mining/extraction deleted) | `synthera.intelligence` |
| Entity resolution (6 strategies) | `hscraper/intelligence/repository/` | `synthera.intelligence.repository` | MOVE | NO | `hscraper.shared.models.pipeline_models` | Fortune 100 gazetteer match tests pass | N/A | Phase 5 (old Synthera mining/entity_resolution deleted) | `synthera.intelligence` |
| Temporal intelligence | `hscraper/intelligence/temporal/` | `synthera.intelligence.temporal` | MOVE | NO | `hscraper.shared.models.pipeline_models` | Time-series pattern detection tests pass | N/A | N/A | `synthera.intelligence` |
| MCDM evaluation (5 methods) | `hscraper/intelligence/decision/evaluation/` | `synthera.intelligence.evaluation` | MOVE | NO | `hscraper.shared.models.pipeline_models` | Weighted sum, TOPSIS, Pareto, Borda, ensemble tests pass | N/A | N/A | `synthera.intelligence` |
| Monte Carlo simulation | `hscraper/intelligence/decision/simulation/` | `synthera.intelligence.simulation` | MOVE | NO | `hscraper.shared.models.pipeline_models` | Distribution sampling tests pass | N/A | N/A | `synthera.intelligence` |
| Event bus | `hscraper/platform/events/` | `synthera.platform.events` | MOVE | NO | None (stdlib + custom types) | Pub/sub, priority queues, dead-letter, correlation tracing, replay tests pass | N/A | N/A | `synthera.platform` |
| Message bus | `hscraper/platform/messaging/` | `synthera.platform.messaging` | MOVE | NO | `hscraper.platform.events` | Command/query/notification routing tests pass | N/A | N/A | `synthera.platform` |
| Coordination engine | `hscraper/platform/coordination/` | `synthera.platform.coordination` | MOVE | NO | None (stdlib-only) | Distributed locks, barriers (ALL/ANY/QUORUM), deadlock detection tests pass | N/A | N/A | `synthera.platform` |
| Telemetry (OpenTelemetry) | `hscraper/platform/telemetry/` | `synthera.platform.telemetry` | MOVE | NO | None (opentelemetry SDK) | Welford's algorithm + OTLP export tests pass | N/A | N/A | `synthera.platform` |
| Evidence intelligence (PDF/OCR) | `hscraper/enterprise/evidence_intelligence/` | `synthera.acquisition.evidence_intelligence` | MOVE | NO | `hscraper.shared.models.pipeline_models` | PDF, image, OCR, text parsing tests pass | N/A | N/A | `synthera.acquisition` |
| Shared infrastructure (cache, queue, config, logging, metrics, tracing) | `hscraper/shared/{cache,queue,config,logging,metrics,tracing}/` | `synthera.shared.{cache,queue,config,logging,metrics,tracing}` | MOVE | NO | None (stdlib + standard libraries) | Each module's own tests pass | N/A | N/A | `synthera.shared` |
| Anti-block provider (3-stage fallback) | `hscraper/providers/` | `synthera.acquisition.providers` | MOVE | NO | `hscraper.acquisition.drivers` | HTTP→curl_cffi→Playwright fallback tests pass | N/A | N/A | `synthera.acquisition` |

#### A.7.3 — H-Scraper ADAPT Modules

| Capability | Source | Destination | Method | Temp Adapter | Original Dep | Parity Evidence | Adapter Removal | Duplicate Deletion | Owner |
|---|---|---|---|---|---|---|---|---|---|
| Evidence capture (binary + Merkle chain) | `hscraper/acquisition/evidence/` | `synthera.acquisition.evidence` | MERGE with Synthera DTL | YES — adapter from H-Scraper EvidenceRecord → Synthera EvidenceItem v2 | `hscraper.shared.models.pipeline_models.Evidence` | Binary content round-trip + SHA-256 chain validation tests | Phase 3 (DTL v2 subsumes both) | N/A (merged, not deleted) | `synthera.enterprise.transparency` |
| Source connectors (SEC EDGAR, rate-limited APIs) | `hscraper/acquisition/connectors/` | `synthera.acquisition.connectors` | MOVE + ADAPT output format | YES — adapter to normalize connector output to Synthera SourceRecord | `hscraper.shared.models.pipeline_models` | SEC EDGAR connector → Synthera SourceRecord test | Phase 4 (connectors refactored to emit SourceRecord natively) | N/A | `synthera.acquisition` |
| Knowledge graph | `hscraper/intelligence/knowledge_graph/` | `synthera.intelligence.knowledge_graph` | MERGE with Synthera mining/KG | YES — adapter from H-Scraper EntityNode → Synthera Entity (canonical contract) | `hscraper.shared.models.pipeline_models` | Entity CRUD + merge + dedup + fuzzy search tests pass with canonical contracts | Phase 5 (native Entity/Relationship contracts replace H-Scraper models) | Phase 5 (old Synthera mining/KG deleted) | `synthera.intelligence` |
| Decision explainability | `hscraper/intelligence/decision/explainability/` | `synthera.enterprise.transparency` (merged into DTL) | MERGE | YES — adapter from H-Scraper explanation → DTL synthesis format | `hscraper.shared.models.pipeline_models` | Explanation tests pass with DTL integration | Phase 7 (DTL natively generates explanations) | Phase 7 (H-Scraper explainability module deleted) | `synthera.enterprise.transparency` |
| Decision learning | `hscraper/intelligence/decision/learning/` | `synthera.enterprise.memory` (merged into FRPO) | MERGE | YES — adapter from H-Scraper learning → FRPO lesson format | `hscraper.shared.models.pipeline_models` | Cross-mission learning tests pass via FRPO | Phase 7 (FRPO natively learns from decisions) | Phase 7 | `synthera.enterprise.memory` |
| Quality assessment | `hscraper/intelligence/quality/` | `synthera.enterprise.phase5` (merged into quality gates) | MERGE | YES — adapter to Phase 5 gate format | `hscraper.shared.models.pipeline_models` | Quality dashboard tests pass with Phase 5 gates | Phase 7 (Phase 5F natively includes quality metrics) | Phase 7 | `synthera.enterprise.phase5` |
| Reliability certification | `hscraper/intelligence/reliability/` | `synthera.enterprise.phase5` (merged into 5F reproducibility) | MERGE | YES — adapter to Phase 5F format | `hscraper.shared.models.pipeline_models` | Reliability cert tests pass with Phase 5F | Phase 7 | Phase 7 | `synthera.enterprise.phase5` |
| Evidence validation | `hscraper/intelligence/evidence/` | `synthera.enterprise.phase5` (merged into 5A evidence connectors) | MERGE | YES — adapter to Phase 5A format | `hscraper.shared.models.pipeline_models` | Evidence validation tests with Phase 5A connectors | Phase 7 | Phase 7 | `synthera.enterprise.phase5` |
| State manager (versioned) | `hscraper/platform/state/` | `synthera.platform.state` | MERGE with Synthera state/ | YES — adapter between H-Scraper state schema and Synthera state schema | `hscraper.shared.models.pipeline_models` | SHA-256 checksum + JSON-patch diff + rollback tests | Phase 6 (Synthera state unified) | N/A (merged) | `synthera.platform` |
| Runtime boundary enforcement (RBEP-0001) | `hscraper/governance/runtime_boundary/` | `synthera.governance.runtime_boundary` | MOVE + ADAPT to Synthera constitution | YES — adapter from H-Scraper capability categories to Synthera constitution layers | `hscraper.shared.models.pipeline_models` | 2-gate decision tree tests with Synthera org layers | Phase 7 (Synthera constitution natively enforces boundaries) | N/A | `synthera.governance` |
| Dependency governance (L0-L5) | `hscraper/governance/dependency_governance/` | `synthera.governance.dependency_governance` | MOVE + ADAPT to acquisition sources | YES — adapter from H-Scraper dependency → Synthera source trust score | `hscraper.shared.models.pipeline_models` | L0-L5 risk classification tests for acquisition sources | Phase 7 | N/A | `synthera.governance` |
| Pipeline models (8 frozen: SIR, PRDR, etc.) | `hscraper/shared/models/pipeline_models.py` | `synthera.shared.models.pipeline` | REIMPLEMENT with Synthera semantics | YES — adapter from scraping pipeline models → Synthera evidence pipeline models | `hscraper.shared.models.protection_enums` | Pipeline model serialization round-trip tests with new names | Phase 5 (native evidence pipeline models replace scraping models) | Phase 5 (H-Scraper pipeline_models.py deleted) | `synthera.shared.models` |
| Security (auth, RBAC, crypto, audit, PII, secret rotation) | `hscraper/shared/security/` | `synthera.shared.security` | MERGE with Synthera audit_controls, auth | YES — adapter for auth scheme differences | `hscraper.shared.models.pipeline_models` | Auth + RBAC + crypto + audit + PII + secret rotation tests | Phase 8 (unified auth via delivery API) | N/A (merged) | `synthera.shared` |
| Database utilities | `hscraper/shared/db/` | `synthera.shared.db` | MERGE with delivery API database layer | YES — adapter for async vs sync SQLAlchemy | `hscraper.shared.models.pipeline_models` | DB util tests pass with Synthera delivery API | Phase 8 | N/A | `synthera.shared` |
| Business value calculator (ROI) | `hscraper/enterprise/business_intelligence/` | `synthera.commercial.roi` | MOVE + ADAPT to Synthera commercial domain | YES — adapter from H-Scraper business models → Synthera commercial contracts | `hscraper.shared.models.pipeline_models` | ROI calculation tests with Synthera CandidateAsset contracts | Phase 9 | N/A | `synthera.commercial` |

#### A.7.4 — vision-alfa ADOPT Modules

| Capability | Source | Destination | Method | Temp Adapter | Original Dep | Parity Evidence | Adapter Removal | Duplicate Deletion | Owner |
|---|---|---|---|---|---|---|---|---|---|
| Scan engines (ContentExtractor, extraction patterns, confidence) | `vision-alfa/scan/engines/extractor.py` + `extraction_patterns.py` + `extraction_confidence.py` | `synthera.scan.engines` | MOVE (copy + rewrite: `scan.*` → `synthera.scan.*`, `core.*` → `synthera.core.*`) | NO | `scan.scraping_types`, `core.logging` | Content extraction + confidence scoring tests pass | N/A | N/A | `synthera.scan` |
| Scan site change detector | `vision-alfa/scan/site_change_detector.py` | `synthera.scan.site_change_detector` | MOVE | NO | None (stdlib-only) | Change detection tests pass | N/A | N/A | `synthera.scan` |
| Credential guard | `vision-alfa/guard/credential_guard.py` | `synthera.guard.credential_guard` | MOVE | NO | None (stdlib-only) | Secret redaction tests pass | N/A | N/A | `synthera.guard` |
| Credential isolation | `vision-alfa/guard/credential_isolation.py` | `synthera.guard.credential_isolation` | MOVE | NO | `vision-alfa guard` internals | Session-level isolation tests pass | N/A | N/A | `synthera.guard` |
| Command classifier | `vision-alfa/core/command_classifier.py` | `synthera.guard.command_classifier` | MOVE | NO | None (stdlib-only) | Three-tier classification tests (hardline_blocked, requires_approval, safe) pass | N/A | N/A | `synthera.guard` |
| Session isolation | `vision-alfa/core/session_isolation.py` | `synthera.guard.session_isolation` | MOVE | NO | None (stdlib-only) | Session-level tenant isolation tests pass | N/A | N/A | `synthera.guard` |
| Tirith wrapper | `vision-alfa/core/tirith_wrapper.py` | `synthera.guard.tirith` | MOVE | NO | None (external tirith binary) | Dangerous command detection + SSRF protection + fail-closed tests | N/A | N/A | `synthera.guard` |
| Database (SQLite WAL) | `vision-alfa/core/database.py` | `synthera.core.database` | MOVE + ADAPT (add PostgreSQL support) | YES — temporary SQLite-only adapter until PostgreSQL migration | `core.session_isolation` | SQLite WAL mode + foreign key + session isolation tests | Phase 8 (delivery API provides PostgreSQL; SQLite retained for dev) | N/A | `synthera.core` |

#### A.7.5 — vision-alfa ADAPT Modules

| Capability | Source | Destination | Method | Temp Adapter | Original Dep | Parity Evidence | Adapter Removal | Duplicate Deletion | Owner |
|---|---|---|---|---|---|---|---|---|---|
| Mining bridge | `vision-alfa/mine/mining_bridge.py` | `synthera.intelligence.mining_bridge` | REIMPLEMENT (calls Synthera intelligence, not external H-Scraper) | YES — adapter from H-Scraper mining → Synthera intelligence calls | `mine.enterprise.business_intelligence.service`, `mine.intelligence.temporal.service` | Mining pipeline tests with Synthera-native intelligence backends | Phase 5 (bridge removed; workflow calls intelligence directly) | N/A | `synthera.intelligence` |
| Business intelligence engine | `vision-alfa/mine/enterprise/business_intelligence/` | `synthera.intelligence.business_intelligence` | MERGE with H-Scraper enterprise/business_intelligence | YES — adapter from vision-alfa BI models → Synthera commercial contracts | `mine.enterprise.business_intelligence.interfaces` | BI pattern discovery + trend analysis tests | Phase 9 (commercial module natively owns BI) | N/A | `synthera.commercial` |
| Temporal intelligence (vision-alfa fork) | `vision-alfa/mine/intelligence/temporal/` | `synthera.intelligence.temporal` (merge into H-Scraper canonical) | MERGE into canonical temporal intelligence | YES — adapter from vision-alfa temporal → Synthera temporal | `mine.intelligence.temporal.interfaces` | Temporal tests pass against canonical temporal intelligence | Phase 5 (vision-alfa temporal deleted; H-Scraper temporal is canonical) | Phase 5 (vision-alfa temporal deleted) | `synthera.intelligence` |
| Compliance mapper (GDPR/HIPAA/SOC2/PCI-DSS/ISO27001) | `vision-alfa/govern/compliance_mapper.py` | `synthera.governance.compliance` | MOVE + ADAPT to Synthera finding types | YES — adapter from vision-alfa FindingNode → Synthera FindingNode | `chain.finding_node` | Compliance mapping tests with Synthera canonical FindingNode | Phase 7 (compliance mapper uses native FindingNode) | N/A | `synthera.governance` |
| Remediation engine | `vision-alfa/govern/remediation_engine.py` | `synthera.governance.remediation` | MOVE + ADAPT to Synthera finding types | YES — adapter from vision-alfa FindingNode → Synthera FindingNode | `chain.finding_node` | Remediation suggestion + execution + audit tests | Phase 7 (remediation engine uses native FindingNode) | N/A | `synthera.governance` |
| Report generator (HTML/Markdown) | `vision-alfa/deliver/report_generator.py` | `synthera.delivery.reporting` | MOVE + ADAPT output to Synthera deliverable format | YES — adapter from vision-alfa report schema → Synthera Deliverable | `guard.credential_guard` | HTML/Markdown report generation + SHA-256 integrity + secret redaction tests | Phase 8 (report generator uses native Deliverable contracts) | N/A | `synthera.delivery` |
| Alerts (Slack, Email, SMS) | `vision-alfa/deliver/alerts.py` | `synthera.delivery.notifications` | MOVE + ADAPT to Synthera notification contracts | YES — adapter from vision-alfa alert format → Synthera Notification | `guard.credential_guard` | Slack + Email + SMS dispatch tests | Phase 8 (notifications use native contracts) | N/A | `synthera.delivery` |
| Audit writer (JSONL) | `vision-alfa/deliver/audit_writer.py` | `synthera.delivery.audit` | MOVE + ADAPT to use Synthera AuditEvent contract | YES — adapter from vision-alfa audit format → Synthera AuditEvent | None (stdlib json) | JSONL append + read-back tests with AuditEvent contracts | Phase 8 (audit writer uses native AuditEvent) | N/A | `synthera.delivery` |
| Scraping bridge | `vision-alfa/scan/scraping_bridge.py` | `synthera.scan.scraping_bridge` | REIMPLEMENT (calls Synthera acquisition.drivers, not external H-Scraper) | YES — adapter from H-Scraper scraping → Synthera acquisition drivers | `scan.engines.extractor`, `playwright` (external) | Bridge tests with native Synthera BrowserDriver | Phase 4 (bridge removed; workflow calls acquisition directly) | N/A | `synthera.scan` |
| Chain cross-gear perspectives | `vision-alfa/chain/cross_gear_perspectives.py` | `synthera.enterprise.findings.cross_gear` | MERGE into Synthera findings/ | YES — adapter from vision-alfa gear concept → Synthera data plane domain concept | `chain.finding_node` | Cross-gear perspective tests with Synthera canonical FindingNode | Phase 7 (native FunctionPerspective replaces gear concept) | Phase 7 (vision-alfa chain files deleted) | `synthera.enterprise.findings` |
| Chain cross-sharing | `vision-alfa/chain/cross_sharing.py` | `synthera.enterprise.findings.cross_sharing` | MERGE into Synthera findings/ | YES | `chain.finding_node`, `chain.discovery_types` | Cross-sharing tests with native contracts | Phase 7 | Phase 7 | `synthera.enterprise.findings` |
| Chain perspective gate | `vision-alfa/chain/perspective_gate.py` | `synthera.enterprise.findings.perspective_gate` | MERGE into Synthera findings/ | YES | `chain.discovery_types` | Perspective completion gate tests | Phase 7 | Phase 7 | `synthera.enterprise.findings` |

#### A.7.6 — Atlas ADOPT Modules

| Capability | Source | Destination | Method | Temp Adapter | Original Dep | Parity Evidence | Adapter Removal | Duplicate Deletion | Owner |
|---|---|---|---|---|---|---|---|---|---|
| Mycelium execution — JobContract, JobRecord, JobState (17-state), ALLOWED_TRANSITIONS | `Atlas/mycelium/execution/job_contract.py` | `synthera.execution.job_contract` | REIMPLEMENT as native Synthera contract | NO — Phase 1 creates `synthera.shared.models.job.JobContract` as a new native model, not a re-export | `mycelium.execution.*` (internal Atlas) | All 17-state transitions validated; idempotency key enforced; checkpoint/resume functional | N/A | Phase 2 (old Atlas mycelium files deleted after native parity proven) | `synthera.execution` |
| Mycelium execution — JobLifecycleManager | `Atlas/mycelium/execution/job_lifecycle.py` | `synthera.execution.lifecycle` | REIMPLEMENT using native JobContract | NO | `mycelium.execution.job_contract` | Same ALLOWED_TRANSITIONS enforced; LifecycleError on invalid transitions | N/A | Phase 2 | `synthera.execution` |
| Mycelium execution — JobStore (fcntl-locked JSON) | `Atlas/mycelium/execution/job_store.py` | `synthera.execution.store` | REIMPLEMENT using native JobContract | NO | `mycelium.execution.job_contract` | Atomic write + fsync + fcntl lock + idempotency key lookup tests | N/A | Phase 2 | `synthera.execution` |
| Mycelium execution — JobQueue (leases, abandoned recovery) | `Atlas/mycelium/execution/job_queue.py` | `synthera.execution.queue` | REIMPLEMENT using native JobContract | NO | `mycelium.execution.{job_contract,job_lifecycle,job_store}` | Enqueue, assign, lease renewal, abandoned detection, retry schedule, tenant concurrency tests | N/A | Phase 2 | `synthera.execution` |
| Mycelium execution — WorkerContract + CheckpointManager | `Atlas/mycelium/execution/worker_contract.py` | `synthera.execution.worker` | REIMPLEMENT using native JobContract | NO | `mycelium.execution.{job_contract,job_lifecycle,job_store,job_queue}` | Checkpoint save + resume + can_recover tests | N/A | Phase 2 | `synthera.execution` |
| Mycelium execution — JobEventEmitter (JSONL event journal) | `Atlas/mycelium/execution/job_events.py` | `synthera.execution.events` | REIMPLEMENT using native JobContract + native EventBus | NO | `mycelium.execution.job_contract` | 17 event types + JSONL persistence + fcntl lock + replay tests | N/A | Phase 2 | `synthera.execution` |
| Mycelium execution — ResultValidator | `Atlas/mycelium/execution/result_validator.py` | `synthera.execution.validation` | REIMPLEMENT using native JobContract | NO | `mycelium.execution.job_contract` | Independent validation + duplicate rejection + approval tests | N/A | Phase 2 | `synthera.execution` |
| Mycelium execution — RealWorkers (ScrapingWorker, MiningWorker, SecurityWorker) | `Atlas/mycelium/execution/real_workers.py` | `synthera.execution.workers` | REIMPLEMENT to call native Synthera backends (acquisition drivers, intelligence engines) | YES — temporary adapter from Atlas worker contract → Synthera acquisition/intelligence backends | `mycelium.execution.{worker_contract,job_contract,job_lifecycle,job_store,job_queue}` | Multi-subtask pipeline execution tests with native Synthera backends | Phase 5 (workers call native Synthera modules directly) | N/A | `synthera.execution` |
| Mycelium discovery — ParallelDiscoveryCoordinator (7-phase) | `Atlas/mycelium/discovery/discovery_coordinator.py` | `synthera.discovery.coordinator` | REIMPLEMENT to orchestrate Synthera data plane domains instead of scraping/mining/security gears | YES — temporary adapter from Atlas gear concept → Synthera data plane domain concept | `mycelium.discovery.*` (discovery_types, discovery_register, etc.) | 7-phase lifecycle tests with Synthera data plane domains | Phase 7 (coordinator natively orchestrates data plane domains without gear concept) | N/A | `synthera.discovery` |
| Mycelium discovery — DiscoveryRegister, DiscoveryBroadcast, DiscoveryEventBus, GearEngineRegistry, PerspectiveGate, DecisionFreeze, EvidenceSynthesis, ManagementDecision, ManagerReview, CrossSharing | `Atlas/mycelium/discovery/` (10 supporting files) | `synthera.discovery.*` | REIMPLEMENT with Synthera-native domain concepts | YES — adapter from Atlas discovery types → Synthera discovery types | `mycelium.discovery.*` | Each component tested with native Synthera contracts | Phase 7 | N/A | `synthera.discovery` |
| Atlas AISP SDK | `Atlas/sdk/aisp_client.py` | `synthera.delivery.sdk.client` | REIMPLEMENT to call Synthera delivery API endpoints | NO | None (requests library only) | All AISP endpoint wrappers pass against Synthera delivery API | N/A | N/A | `synthera.delivery` |

#### A.7.7 — Atlas ADAPT Modules

| Capability | Source | Destination | Method | Temp Adapter | Original Dep | Parity Evidence | Adapter Removal | Duplicate Deletion | Owner |
|---|---|---|---|---|---|---|---|---|---|
| AISP SQLAlchemy models (Organization, User, Team, Workspace, Tenant, AISystem → DiscoveryProject, AssessmentRun → DiscoveryMission, EvidenceRecord, CertificationReport → CommitteeReport, MonitoringCheck, APIKey, Webhook) | `Atlas/aisp/aisp/models/` | `synthera.delivery.api.models` | REIMPLEMENT with Synthera domain semantics | YES — adapter from Atlas assessment concepts → Synthera discovery concepts | `aisp.aisp.models.base` (SQLAlchemy Base) | ORM model CRUD + relationship tests with Synthera-named entities | Phase 8 (native Synthera ORM models, no Atlas naming) | N/A | `synthera.delivery` |
| AISP routers (12 routers: auth, tenants, assets → projects, assessments → missions, evidence, certification → reports, dashboards, monitoring, operations, api_keys, webhooks, jobs, frontend) | `Atlas/aisp/aisp/routers/` | `synthera.delivery.api.routers` | REIMPLEMENT with Synthera domain endpoints | YES — adapter from Atlas assessment endpoints → Synthera discovery endpoints | `aisp.aisp.models.*`, `aisp.aisp.config`, `aisp.aisp.database` | All 12 routers pass integration tests with Synthera-named endpoints | Phase 8 (native Synthera endpoints, no assessment naming) | N/A | `synthera.delivery` |
| AISP core (main.py, config.py, database.py) | `Atlas/aisp/aisp/{main,config,database}.py` | `synthera.delivery.api.{app,config,database}` | REIMPLEMENT with Synthera config | YES — adapter from AISP config → Synthera config | `aisp.aisp.models.*`, `aisp.aisp.routers.*` | FastAPI app starts, health check passes, DB migration runs | Phase 8 | N/A | `synthera.delivery` |
| Assessment dispatcher | `Atlas/services/assessment/assessment_dispatcher.py` | `synthera.delivery.dispatcher` | REIMPLEMENT to dispatch Synthera discovery missions | YES — adapter from Atlas assessment dispatch → Synthera mission dispatch | `mycelium.*` (execution) | Mission dispatch → ExecutionBackend submission → status polling tests | Phase 8 | N/A | `synthera.delivery` |
| Mycelium finding lifecycle extensions (AdvancementContract, AdvancementStore, AdvancementConsumer, FindingStore, DownstreamConsumer, ConsequenceGate) | `Atlas/mycelium/execution/` (downstream files) | `synthera.execution.advancement` | REIMPLEMENT with native Synthera FindingNode | YES — adapter from Atlas FindingNode → Synthera canonical FindingNode | `mycelium.security.finding_node`, `mycelium.execution.job_contract` | Finding lifecycle tests with native Synthera FindingNode | Phase 7 (advancement uses native FindingNode) | Phase 7 (Atlas mycelium security deleted) | `synthera.execution` |

---

## SECTION B — Duplication and Conflict Matrix

### B.1 — Finding Chains (3 implementations → 1 canonical)

| Implementation | Location | Files | Verdict |
|---|---|---|---|
| Synthera findings/ | `/data/workspace/Synthera-2/src/synthera/enterprise/findings/` | finding_types.py, findings_graph.py, finding_chain_planner.py, chain_authorization_gate.py, scientific_router.py, engine_adapters.py, chain_budget.py, duplicate_detector.py, chain_controller.py, termination_evaluator.py, event_store.py, observability.py, result_normalizer.py, finding_chain_coordinator.py, finding_reentry.py, chain_asset_gate.py, chain_claim_classifier.py (17 files) | **CANONICAL** — Most complete. 3-engine dispatch (Evidence, Mechanism, Asset), 27 routing rules, 18 termination states, ScientificRouter, budget tracking, duplicate detection, event store, chain controller with depth/budget/duplicate guards. |
| vision-alfa chain/ | `/data/workspace/vision-alfa/chain/` | finding_node.py, findings_graph.py, finding_chain_planner.py, discovery_coordinator.py, discovery_types.py, discovery_register.py, discovery_broadcast.py, engine_adapters.py, event_bus.py, cross_gear_perspectives.py, cross_sharing.py, decision_control.py, evidence_synthesis.py, gear_engines.py, management_decision.py, manager_review.py, perspective_gate.py, result_converter.py (18 files) | **REPLACE** — Lacks ScientificRouter, termination evaluator, budget tracking, duplicate detection. Has cross_gear_perspectives and cross_sharing that Synthera lacks (ADAPT those). |
| Atlas mycelium/security/ | `/data/workspace/Atlas/mycelium/security/` | finding_node.py, findings_graph.py, finding_chain_planner.py, chain_authorization_gate.py, chain_execution_guard.py, chain_impact.py, chain_prioritizer.py, cross_gear_perspectives.py, targeted_recon.py, controlled_lab_executor.py, authorization_decision.py, dispatch_contract.py, routing_matrix.py, engine_adapters.py (14 files) | **REPLACE** — Near-identical to vision-alfa chain/. Atlas-specific: finding lifecycle extensions (AdvancementContract, AdvancementConsumer, FindingStore, DownstreamConsumer) — ADOPT those. |

**Resolution:** Synthera `enterprise/findings/` is the single canonical finding chain. ADAPT from vision-alfa: cross_gear_perspectives, cross_sharing, perspective_gate. ADAPT from Atlas: AdvancementContract, FindingStore, AdvancementConsumer, DownstreamConsumer, ConsequenceGate.

### B.2 — Durable Job Execution (3 implementations → 1 canonical)

| Implementation | Location | State Count | Verdict |
|---|---|---|---|
| Atlas mycelium/execution/ | `/data/workspace/Atlas/mycelium/execution/` | 17-state: CREATED→AUTHORIZED→QUEUED→ASSIGNED→RUNNING→CHECKPOINTED→COMPLETED + PAUSED, RETRY_PENDING, FAILED_RETRYABLE, FAILED_TERMINAL, CANCELLED, TIMED_OUT, AUTHORIZATION_REVOKED, STOPPED_BY_POLICY, RESULT_REJECTED | **CANONICAL** — Most complete. File-persisted queue with fcntl locking. Worker leases with renewal. Abandoned job recovery. Checkpoint/resume. Independent result validation. Advancement lifecycle. Tenant-aware concurrency limits. |
| vision-alfa core/execution/ | `/data/workspace/vision-alfa/core/execution/` | 17-state (identical enum, same states) | **REPLACE** — Near-identical copy of Atlas mycelium. Lacks AdvancementContract, tenant concurrency, worker lease renewal. |
| H-Scraper acquisition/orchestrator/ | `/data/workspace/H-scraper-/hscraper/acquisition/orchestrator/` | 8-phase mission state | **RETIRE** — Mission-level, not job-level. H-Scraper's orchestrator is for acquisition missions specifically. Synthera's mycelium ExecutionBackend supersedes. |

**Resolution:** Atlas mycelium/execution/ is the single canonical durable execution fabric. It becomes `synthera.execution/`. Wrapped behind an `ExecutionBackend` ABC with two implementations: `InProcessBackend` (dev) and `DurableBackend` (prod, using Celery/Redis for worker dispatch). Scientific workflows (LangGraph) call ExecutionBackend — they are NOT coupled to Celery directly.

### B.3 — Discovery/Orchestration (3 implementations → 1 canonical)

| Implementation | Location | Verdict |
|---|---|---|
| Synthera workflow.py (LangGraph) | `/data/workspace/Synthera-2/src/synthera/workflow.py` | **CANONICAL** — Universal runtime. Orchestrates data plane → committee → DTL → delivery. Gains acquisition and guard nodes. |
| Atlas mycelium/discovery/ | `/data/workspace/Atlas/mycelium/discovery/` | **ADAPT** — 7-phase governed parallel discovery lifecycle. Plugs INTO LangGraph as a reusable sub-workflow. |
| vision-alfa guard/runtime/mission_controller.py | `/data/workspace/vision-alfa/guard/runtime/` | **RETIRE** — Superseded. |

### B.4 — Evidence/Provenance (3 implementations → 1 canonical)

| Implementation | Location | Verdict |
|---|---|---|
| Synthera DTL (transparency/) | `/data/workspace/Synthera-2/src/synthera/enterprise/transparency/` | **CANONICAL** — ProvenanceChain, CounterfactualAnalysis, AblationAnalysis, ContributionAccounting, SynthesisAnalysis. 5 mandatory outputs (QG-DTL-01). |
| H-Scraper evidence/ | `/data/workspace/H-scraper-/hscraper/acquisition/evidence/` | **ADAPT** — Binary content handling (screenshots, response bodies) + Merkle-like chaining. Synthera DTL lacks binary evidence capture. |
| vision-alfa evidence_graph.py | `/data/workspace/vision-alfa/guard/evidence_graph.py` | **RETIRE** — Attack-mission specific evidence graph. |

### B.5 — Knowledge Graph (3 implementations → 1 canonical)

| Implementation | Location | Verdict |
|---|---|---|
| H-Scraper intelligence/knowledge_graph/ | `/data/workspace/H-scraper-/hscraper/intelligence/knowledge_graph/` | **CANONICAL** — Most complete. Pydantic models for nodes/edges/evidence. UUID-keyed dict storage. Fuzzy name search. Graph merge with deepcopy. Edge deduplication. Evidence trails. |
| Synthera enterprise/mining/ | `/data/workspace/Synthera-2/src/synthera/enterprise/mining/` | **REPLACE** — Existing graph_repository, persistent_graph, relationship_graph, inmemory_graph_repository, sqlite_graph_repository. Merge H-Scraper's richer implementation into these. |
| vision-alfa mine/intelligence/knowledge_graph/ | `/data/workspace/vision-alfa/mine/intelligence/knowledge_graph/` | **RETIRE** — Lighter version. |

### B.6 — APIs (3 implementations → 1 canonical)

| Implementation | Location | Verdict |
|---|---|---|
| Atlas AISP | `/data/workspace/Atlas/aisp/aisp/` | **CANONICAL** — Multi-tenant FastAPI. 12 routers. SQLAlchemy models. JWT auth. Pydantic-settings. |
| H-Scraper backend | `/data/workspace/H-scraper-/backend/app/` | **RETIRE** — Separate FastAPI product with its own auth, billing, tenants. Synthera must have ONE API. |
| vision-alfa deliver/ | `/data/workspace/vision-alfa/deliver/` | **ADAPT** — Not an API. Report generator, alert dispatcher, audit writer. Merge into AISP's delivery capabilities. |

### B.7 — Entity/Relationship Models (multiple → 1 canonical)

| Concept | Locations | Canonical |
|---|---|---|
| FindingNode / FindingEdge | Synthera findings/finding_types.py, vision-alfa chain/finding_node.py, Atlas mycelium/security/finding_node.py | Synthera — most complete (includes ScientificStatus, AssetStatus, CommercialStatus, EvidenceQuality, FunctionPerspective) |
| ChainHypothesis | Same 3 locations | Synthera — includes budget, evidence_ids, expected_observation, falsification_test |
| ConfidenceLevel | H-Scraper pipeline_models.py (HIGH/MEDIUM/LOW/UNKNOWN), Synthera committee_types.py (HIGH/MODERATE/LOW/VERY_LOW) | Synthera — includes VERY_LOW for scientific rigor |
| RiskLevel | H-Scraper pipeline_models.py, vision-alfa scoring_model.py | H-Scraper — includes CRITICAL tier |
| JobContract / JobRecord | Atlas mycelium execution/, vision-alfa core/execution/ | Atlas — includes AdvancementContract extensions |
| Evidence | H-Scraper pipeline_models.py, Synthera evidence registries, Atlas AISP models/evidence.py | Synthera DTL — includes provenance chain, counterfactual, ablation, contribution, synthesis |
| Tenant / Organization | Atlas AISP models/ (Organization, Tenant, User, Team, Workspace) | Atlas AISP — only complete multi-tenant implementation |

---

## SECTION C — Canonical Domain Contracts

### C.1 — Contract Map

| Domain Entity | Canonical Location | Owning Module | Schema Version | Tenant-Scoped | Idempotency Key |
|---|---|---|---|---|---|
| **Tenant** | `synthera.delivery.models.tenant.Tenant` | `synthera.delivery` | v1.0 | Root (not scoped) | `tenant_slug` |
| **User** | `synthera.delivery.models.auth.User` | `synthera.delivery` | v1.0 | Belongs to Organization | `email` or `external_id` |
| **Project** | `synthera.delivery.models.projects.Project` | `synthera.delivery` | v1.0 | tenant_id | `project_slug` |
| **Mission** | `synthera.enterprise.constitution.constitution_types.MissionRecord` | `synthera.enterprise` | v2.0 | tenant_id + project_id | `mission_id` (REAL-STUDY-NNN, TDTE-XXXX) |
| **Job** | `synthera.execution.job_contract.JobContract` | `synthera.execution` | v1.0 | tenant_id + mission_id | `job_id` (UUIDv4) |
| **AgentIdentity** | `synthera.enterprise.agent_identity.AgentIdentity` | `synthera.enterprise` | v1.0 | tenant_id | `agent_id` |
| **EvidenceItem** | `synthera.enterprise.transparency.models.EvidenceRecord` | `synthera.enterprise` | v2.0 | tenant_id + mission_id | `evidence_id` + `content_hash` (SHA-256) |
| **SourceRecord** | `synthera.acquisition.evidence.SourceRecord` | `synthera.acquisition` | v1.0 | tenant_id | `source_url` + `acquired_at` |
| **Entity** | `synthera.intelligence.knowledge_graph.models.EntityNode` | `synthera.intelligence` | v1.0 | tenant_id | `entity_id` (UUIDv4) + `name` (fuzzy dedup) |
| **Relationship** | `synthera.intelligence.knowledge_graph.models.RelationshipEdge` | `synthera.intelligence` | v1.0 | tenant_id | `edge_id` + `(source_id, target_id, rel_type)` |
| **Finding** | `synthera.enterprise.findings.finding_types.FindingNode` | `synthera.enterprise` | v3.0 | tenant_id + mission_id | `finding_id` |
| **Hypothesis** | `synthera.enterprise.findings.finding_types.ChainHypothesis` | `synthera.enterprise` | v2.0 | tenant_id + mission_id | `hypothesis_id` + `expected_observation` |
| **CandidateAsset** | `synthera.enterprise.findings.finding_types.FindingNode` (AssetStatus) | `synthera.enterprise` | v2.0 | tenant_id + mission_id | `finding_id` with node_type=ASSET |
| **ValidationDecision** | `synthera.execution.job_contract.ValidationDecision` | `synthera.execution` | v1.0 | tenant_id + job_id | `validation_id` |
| **ApprovalGate** | `synthera.governance.authorization.AuthorizationDecision` | `synthera.governance` | v1.0 | tenant_id + hypothesis_id | `decision_id` |
| **Deliverable** | `synthera.delivery.models.Deliverable` | `synthera.delivery` | v1.0 | tenant_id + mission_id | `deliverable_id` |
| **UsageEvent** | `synthera.delivery.models.billing.UsageEvent` | `synthera.delivery` | v1.0 | tenant_id | `event_id` + `(tenant_id, metric_name, timestamp)` |
| **AuditEvent** | `synthera.delivery.models.audit.AuditEvent` | `synthera.delivery` | v1.0 | tenant_id | `event_id` + immutable append |

### C.2 — Ownership Rules

1. **Tenant boundary**: Every entity except Tenant itself carries `tenant_id`. Cross-tenant data access is PROHIBITED at the persistence layer.
2. **Mission scope**: All Findings, Hypotheses, EvidenceItems, Jobs, and Deliverables are scoped to a single Mission. Cross-mission learning goes through FRPO (enterprise/memory/).
3. **Provenance**: Every EvidenceItem carries a `provenance_chain` (list of transformation steps with timestamps and agent IDs). Every FindingNode carries `evidence_ids` (references to EvidenceItems).
4. **Idempotency**: Job creation is idempotent by `job_id`. Evidence ingestion is idempotent by `content_hash`. Mission creation is NOT idempotent — duplicate mission IDs are rejected.
5. **Lifecycle**: Jobs follow 17-state lifecycle (Section D). Missions follow LangGraph workflow state. Findings follow discovery chaining lifecycle.
6. **Schema version**: Every persisted entity carries `schema_version`. Migration paths defined for each version increment.

---

## SECTION D — One Mission and Job Lifecycle

### D.1 — Mission Lifecycle (LangGraph Workflow)

```
MISSION_CREATED
    │
    ▼
ACQUISITION           ←── H-Scraper drivers, scan engines, evidence capture
    │                     Durable job: JOB-A-{uuid}
    ▼
INGESTION             ←── Entity resolution, normalization, knowledge graph
    │                     Durable job: JOB-I-{uuid}
    ▼
DATA_PLANE            ←── 10 scientific domain connectors (parallel)
    │                     10 durable jobs: JOB-DP-{uuid} × 10
    ▼
COMMITTEE_DELIBERATION ←── 7-role committee, DTL transparency
    │                     Durable job: JOB-C-{uuid}
    ▼
GOVERNANCE_GATE       ←── Constitution audit, FRPO check, bias audit, HOEP-001
    │                     Durable job: JOB-G-{uuid}
    ▼
DELIVERY              ←── Report generation, API serving, alert dispatch
    │                     Durable job: JOB-D-{uuid}
    ▼
MISSION_COMPLETED
```

**Valid transitions:**
- Any node → `MISSION_PAUSED` (human intervention)
- `MISSION_PAUSED` → previous node (resume)
- Any node → `MISSION_FAILED` (irrecoverable error)
- `MISSION_FAILED` → `MISSION_CREATED` (retry from scratch — new mission_id)

**Invalid transitions:**
- `MISSION_COMPLETED` → any (terminal)
- Direct skip of ACQUISITION → DATA_PLANE (requires evidence)
- Direct skip of COMMITTEE → DELIVERY (requires governance gate)

### D.2 — Job Lifecycle (Mycelium ExecutionBackend — 17 states)

```
CREATED ──► AUTHORIZED ──► QUEUED ──► ASSIGNED ──► RUNNING ──► CHECKPOINTED ──► COMPLETED
   │            │            │           │             │              │
   │            ▼            │           │             │              │
   │     AUTHORIZATION_      │           │             │              │
   │        REVOKED          │           │             │              │
   │                         │           │             │              │
   ├──► CANCELLED            │           │             │              │
   │                         │           │             │              │
   ├──► FAILED_TERMINAL      │           │             │              │
   │                         │           │             │              │
   └──► STOPPED_BY_POLICY    │           │             │              │
                             │           │             │              │
                             ▼           │             │              │
                          (terminal)     │             │              │
                                         │             │              │
                              ┌──────────┘             │              │
                              ▼                        │              │
                          TIMED_OUT                    │              │
                              │                        │              │
                              └──► RETRY_PENDING ──────┘              │
                                   (back to QUEUED)                   │
                                                                      │
                              ┌───────────────────────────────────────┘
                              ▼
                          RESULT_REJECTED ──► RETRY_PENDING (back to QUEUED)
                              │
                              └──► FAILED_TERMINAL
```

**ALLOWED_TRANSITIONS (exhaustive):**
```
CREATED              → AUTHORIZED, CANCELLED, FAILED_TERMINAL, STOPPED_BY_POLICY
AUTHORIZED           → QUEUED, AUTHORIZATION_REVOKED, CANCELLED, TIMED_OUT
QUEUED               → ASSIGNED, CANCELLED, TIMED_OUT
ASSIGNED             → RUNNING, CANCELLED, TIMED_OUT
RUNNING              → CHECKPOINTED, PAUSED, FAILED_RETRYABLE, FAILED_TERMINAL, CANCELLED, TIMED_OUT
CHECKPOINTED         → RUNNING, COMPLETED, FAILED_RETRYABLE, CANCELLED
PAUSED               → RUNNING, CANCELLED
FAILED_RETRYABLE     → RETRY_PENDING, FAILED_TERMINAL
RETRY_PENDING        → QUEUED
CANCELLED            → (terminal)
COMPLETED            → RESULT_REJECTED (terminal otherwise)
TIMED_OUT            → RETRY_PENDING, FAILED_TERMINAL
AUTHORIZATION_REVOKED → (terminal)
STOPPED_BY_POLICY    → (terminal)
FAILED_TERMINAL      → (terminal)
RESULT_REJECTED      → RETRY_PENDING, FAILED_TERMINAL
```

**Key guarantees:**
- Direct state writes are PROHIBITED. Only `JobLifecycleManager.transition()` may mutate state.
- Every transition is validated against ALLOWED_TRANSITIONS. Invalid transitions raise `LifecycleError`.
- All mutations are durably persisted before returning.
- Checkpoint support: worker calls `checkpoint(data)` at any point during RUNNING. On resume, worker receives last checkpoint.
- Lease renewal: ASSIGNED jobs must renew lease every 30s. Abandoned jobs (3 missed renewals) return to QUEUED.
- Retry: FAILED_RETRYABLE → RETRY_PENDING → QUEUED. Max retries configurable per job. Exponential backoff on retry schedule.
- Tenant concurrency: max concurrent RUNNING jobs per tenant enforced at QUEUED→ASSIGNED transition.

---

## SECTION E — Definition of Direct Integration ("No Bridges")

### E.1 — The Seven Pillars

"No bridges" means these seven capabilities are SINGULAR across the entire runtime:

| # | Pillar | Implementation | Enforcement |
|---|---|---|---|
| 1 | **One Mission ID** | `mission_id` (REAL-STUDY-NNN, TDTE-XXXX) from Synthera constitution | All acquisition, scanning, mining, committee, and delivery work is scoped to this ID. No independent mission stores. |
| 2 | **One Durable Job ID** | `job_id` (UUIDv4) from mycelium ExecutionBackend | Every unit of work — acquisition, extraction, data plane, committee, delivery — is a Job under the Mission. No independent job systems. |
| 3 | **One Ingestion Service** | `synthera.acquisition.ingestion.IngestionService` | Single entry point for all external data. Normalizes to canonical entity model before entering the system. No shadow ingestion paths. |
| 4 | **One Tenant Boundary** | `tenant_id` on every entity | Multi-tenant isolation at persistence layer. No cross-tenant data access. |
| 5 | **One Evidence Ledger** | `synthera.enterprise.transparency.EvidenceLedger` | Immutable append-only evidence store with cryptographic integrity (SHA-256 chaining). All subsystems write evidence here. No shadow evidence stores. |
| 6 | **One Entity Model** | `synthera.intelligence.knowledge_graph.models.EntityNode` + `RelationshipEdge` | Canonical entity-relationship representation. All subsystems normalize to this model. |
| 7 | **One Event Journal** | `synthera.platform.events.EventBus` | All significant events (state transitions, findings, decisions, errors) emitted to the event bus. Append-only. Enables replay and audit. |

### E.2 — What "Direct Integration" Looks Like

```python
# This is direct integration:
from synthera.acquisition.drivers import BrowserDriver
from synthera.enterprise.committee import CommitteeService
from synthera.execution.job_contract import JobContract

# This is NOT — it's a bridge:
import sys; sys.path.insert(0, '/data/workspace/H-scraper-')
from hscraper.acquisition.drivers import BrowserDriver
```

### E.3 — What "Downstream Stages Advance Only After Durable Completion"

```python
# CORRECT — durable completion precedes advancement
job = await execution_backend.submit(JobContract(
    job_id=job_id,
    mission_id=mission_id,
    tenant_id=tenant_id,
    job_type="acquisition.scrape",
    ...
))
result = await execution_backend.wait_for_completion(job_id)
assert result.state == JobState.COMPLETED

# NOW advance to data plane
data_plane_result = await data_plane.ingest(
    mission_id=mission_id,
    evidence=result.output,  # durably persisted evidence
)
```

No LangGraph node may advance past another without checking the ExecutionBackend for the upstream job's COMPLETED state. Synchronous in-memory responses from a module are NOT proof of execution.

---

## SECTION F — SaaS Control Plane

### F.1 — Required Capabilities

| Capability | Source | Implementation |
|---|---|---|
| **Tenant Provisioning** | Atlas AISP | Organizations, tenant slugs, workspace creation. Admin API + self-service signup. |
| **Users & RBAC** | Atlas AISP | JWT auth, role-based access (admin, manager, scientist, viewer). Team membership. |
| **Projects** | NEW | Project = a disease area or therapeutic program. Scoped to tenant. Contains missions. |
| **Mission Ownership** | Synthera constitution | mission_id ∈ project ∈ tenant. Full ownership chain. |
| **Subscription Plans** | NEW | Free (limited missions), Pro (unlimited missions, API access), Enterprise (custom SLA, dedicated tenant). |
| **Quotas** | NEW | Per-plan: max concurrent jobs, max missions/month, max evidence items/mission, max data sources. Enforced at ExecutionBackend and IngestionService. |
| **API Keys** | Atlas AISP | Scoped to tenant + user. Rate limited. Revocable. |
| **Usage Metering** | NEW | Per-tenant: jobs executed, evidence items ingested, API calls, compute time. Aggregated hourly. |
| **Cost Attribution** | NEW | Maps usage to cost: acquisition jobs = scraping cost, data plane = inference cost, committee = LLM token cost. |
| **Billing Events** | NEW | Stripe integration. Invoice generation. Payment webhook handling. |
| **Secure Secrets** | H-Scraper shared/security/ | API key vault. Provider credential rotation. Encrypted at rest. |
| **Tenant Isolation** | vision-alfa session_isolation + Atlas AISP | Database row-level security. File storage namespace by tenant_id. Job queue tenant-aware concurrency. |
| **Audit Logs** | vision-alfa audit_writer + Atlas AISP | Immutable JSONL audit log. Every state transition, API call, and decision logged. |
| **Notifications** | vision-alfa alerts | Email (SMTP), Slack webhook, in-app notification. Mission completion, job failure, gate decisions. |
| **Review Queues** | Synthera Phase 5H human_review | Manager review queue for governance gate approvals. |
| **Exports** | Synthera DTL + vision-alfa report_generator | JSON, HTML, PDF reports. Evidence export. API-accessible. |
| **Administration** | Atlas AISP | Admin dashboard. Tenant management. System health. Quota overrides. |
| **Operational Telemetry** | H-Scraper platform/telemetry | OpenTelemetry traces, Prometheus metrics, structured logging. |

### F.2 — SaaS Architecture (New Modules)

```
src/synthera/
├── delivery/                     # Atlas AISP (canonical API)
│   ├── api/
│   │   ├── main.py               # FastAPI app
│   │   ├── config.py             # Pydantic-settings
│   │   ├── database.py           # SQLAlchemy + Alembic
│   │   ├── models/
│   │   │   ├── tenant.py         # Organization, Tenant
│   │   │   ├── auth.py           # User, Team, APIKey
│   │   │   ├── projects.py       # Project
│   │   │   ├── missions.py       # Mission (read-only view of enterprise state)
│   │   │   ├── billing.py        # Subscription, UsageEvent, Invoice
│   │   │   ├── audit.py          # AuditEvent
│   │   │   └── evidence.py       # EvidenceItem (read-only view)
│   │   ├── routers/
│   │   │   ├── auth.py           # Login, register, token refresh
│   │   │   ├── tenants.py        # Tenant CRUD
│   │   │   ├── projects.py       # Project CRUD
│   │   │   ├── missions.py       # Mission list, status, reports
│   │   │   ├── evidence.py       # Evidence browse, provenance chain
│   │   │   ├── reports.py        # Deliverable download
│   │   │   ├── billing.py        # Usage, invoices, plans
│   │   │   ├── api_keys.py       # Key management
│   │   │   ├── webhooks.py       # Webhook configuration
│   │   │   ├── admin.py          # Admin operations
│   │   │   └── frontend.py       # React SPA serving
│   │   └── middleware/
│   │       ├── tenant_context.py # Extract tenant_id from JWT, set thread-local
│   │       ├── rate_limit.py     # Per-tenant, per-user rate limiting
│   │       └── audit.py          # Log every API call to audit log
│   ├── sdk/
│   │   └── client.py             # Python SDK (adapted from AISP client)
│   └── notifications/
│       ├── email.py              # SMTP delivery
│       ├── slack.py              # Slack webhook
│       └── in_app.py            # Stored in DB, served via API
│
├── billing/                      # NEW
│   ├── plans.py                  # Subscription plan definitions
│   ├── quotas.py                 # Quota enforcement
│   ├── metering.py               # Usage aggregation
│   ├── invoicing.py              # Stripe integration
│   └── cost_attribution.py       # Usage → cost mapping
```

---

## SECTION G — Migration Safety Strategy

### G.1 — Staged Branches

```
main (current Synthera-2)
  │
  ├── integration/phase-0-discovery     ← Read-only audit (this revision mission)
  ├── integration/phase-1-contracts     ← Canonical contracts + shared types
  ├── integration/phase-2-execution     ← ExecutionBackend (mycelium import)
  ├── integration/phase-3-evidence      ← Evidence ledger unification
  ├── integration/phase-4-acquisition    ← H-Scraper acquisition drivers
  ├── integration/phase-5-scan-intel    ← vision-alfa scan + H-Scraper intelligence
  ├── integration/phase-6-tdte          ← TDTE scientific workflow wiring
  ├── integration/phase-7-governance    ← Governance, guard, certification
  ├── integration/phase-8-api           ← Unified API + SaaS delivery
  ├── integration/phase-9-commercial    ← Billing, subscriptions, packaging
  ├── integration/phase-10-validation   ← Adversarial E2E validation
  └── integration/phase-11-archive      ← Archive retired workspaces
```

### G.2 — Baseline Test Evidence

Before ANY migration, capture baseline:

```bash
# Synthera-2 tests
cd /data/workspace/Synthera-2 && python -m pytest tests/ -v --tb=short --json-report --json-report-file=.hermes/baseline_synthera_tests.json

# H-Scraper tests
cd /data/workspace/H-scraper- && python -m pytest hscraper/ -v --tb=short --ignore=hscraper/acquisition/drivers/tests --ignore=hscraper/acquisition/connectors/tests 2>&1 | tail -5

# vision-alfa tests
cd /data/workspace/vision-alfa && python -m pytest tests/ -v --tb=short 2>&1 | tail -5

# Atlas tests (mycelium only)
cd /data/workspace/Atlas && python -m pytest mycelium/ -v --tb=short 2>&1 | tail -5
```

Baseline results saved to `.hermes/baselines/`. Every subsequent phase must NOT regress below baseline.

### G.3 — Feature Flags

All integrated modules gated behind feature flags:

```python
# synthera/config.py
class IntegrationFlags(BaseSettings):
    ENABLE_ACQUISITION: bool = False
    ENABLE_SCAN: bool = False
    ENABLE_GUARD: bool = False
    ENABLE_GOVERNANCE: bool = False
    ENABLE_DELIVERY_API: bool = False
    ENABLE_BILLING: bool = False
```

Flags enabled one per phase. Existing Synthera functionality runs with all flags OFF.

### G.4 — Rollback Points

Each phase produces a rollback commit. If the phase fails validation, revert to the rollback commit. If a phase succeeds but a later phase reveals a problem, the problematic module is isolated behind its feature flag while the rest proceed.

### G.5 — Golden Mission Replays

Three "golden missions" that must produce identical output before and after each phase:

- **REAL-STUDY-001** (Aspirin → Colorectal Cancer) — Drug repurposing
- **TDTE-PROD-001** (ASCVD) — Production execution
- **TDTE-EXEC-003** (Psoriasis) — Multi-phase disease discovery

After every phase, replay all three golden missions. Output must be byte-identical JSON reports (except timestamps and UUIDs).

### G.6 — Compatibility Gates

| Gate | When | What |
|---|---|---|
| CG-01 | After every phase | Golden mission replays produce identical output |
| CG-02 | After every phase | No existing test regression |
| CG-03 | After Phase 2 | All canonical contracts importable without circular deps |
| CG-04 | After Phase 4 | Acquisition module can scrape a real URL and produce an EvidenceItem |
| CG-05 | After Phase 6 | Full TDTE pipeline with real acquisition (not mock data) |
| CG-06 | After Phase 8 | API serves a mission report at `GET /missions/{id}/report` |
| CG-07 | After Phase 10 | Adversarial validation: kill a worker mid-job, verify recovery |
| **CG-NATIVE** | **After EVERY phase** | **Zero forbidden imports in Synthera production runtime.** Verified by `rg "(from|import) (atlas|hscraper|vision_alfa|discovery_engine|vision_m|mycelium)" src/synthera/` — all hits must be behind a feature flag AND registered in the temporary adapter registry (Section G.8) with a scheduled removal phase. |

### G.7 — Repositories Not Archived Until Proven

| Workspace | Archival Gate |
|---|---|
| H-Scraper | Phase 4 compatibility gate passed + Phase 6 golden mission with H-Scraper-sourced evidence + **zero `hscraper.*` imports in Synthera production runtime** (NATIVE-CAP-001 §0.4) |
| vision-alfa | Phase 5 compatibility gate passed + scan engines producing EvidenceItems + **zero `vision_alfa.*` imports** |
| Atlas | Phase 8 compatibility gate passed + API serving mission reports + **zero `atlas.*` or `mycelium.*` imports** |
| Discovery-Engine | Phase 11 — after unified repo pushed to GitHub |
| vision-M | Phase 11 — after all unique capabilities confirmed present in Synthera |

### G.8 — Temporary Adapter Registry (NATIVE-CAP-001 §0.3)

Every temporary adapter identified in Section A.7 is tracked here with removal conditions:

| Adapter ID | Owner | Purpose | Removal Condition | Removal Phase | Removal Tests |
|---|---|---|---|---|---|
| ADP-001 | `synthera.enterprise.transparency` | H-Scraper EvidenceRecord → Synthera EvidenceItem v2 | DTL v2 ingestion passes same SHA-256 chain validation | Phase 3 | `test_evidence_chain_native` — evidence items ingested via DTL v2 pass same integrity check |
| ADP-002 | `synthera.acquisition` | Source connector output → Synthera SourceRecord | SEC EDGAR connector test produces SourceRecord natively | Phase 4 | `test_edgar_connector_native_record` — connector emits SourceRecord without adapter |
| ADP-003 | `synthera.intelligence` | H-Scraper EntityNode → Synthera Entity (canonical) | Knowledge graph CRUD tests pass with canonical Entity contracts | Phase 5 | `test_kg_native_entities` — all KG operations use native Entity/Relationship |
| ADP-004 | `synthera.enterprise.transparency` | H-Scraper explanation → DTL synthesis | DTL generates synthesis without explanation adapter | Phase 7 | `test_dtl_native_explanation` |
| ADP-005 | `synthera.enterprise.memory` | H-Scraper learning → FRPO lesson | FRPO cross-mission learning passes without adapter | Phase 7 | `test_frpo_native_learning` |
| ADP-006 | `synthera.enterprise.phase5` | H-Scraper quality → Phase 5 gate | Phase 5F passes quality dashboard with native metrics | Phase 7 | `test_phase5f_native_quality` |
| ADP-007 | `synthera.enterprise.phase5` | H-Scraper reliability → Phase 5F | Phase 5F passes reliability cert with native metrics | Phase 7 | `test_phase5f_native_reliability` |
| ADP-008 | `synthera.enterprise.phase5` | H-Scraper evidence validation → Phase 5A | Phase 5A connectors validate evidence natively | Phase 7 | `test_phase5a_native_validation` |
| ADP-009 | `synthera.platform` | H-Scraper state schema → Synthera state schema | State manager round-trip tests pass with unified schema | Phase 6 | `test_state_unified_schema` |
| ADP-010 | `synthera.governance` | H-Scraper capability categories → Synthera constitution layers | 2-gate decision tree passes with Synthera org layers | Phase 7 | `test_rbep_native_layers` |
| ADP-011 | `synthera.governance` | H-Scraper dependency → Synthera source trust score | L0-L5 classification tests pass for acquisition sources | Phase 7 | `test_dependency_native_trust` |
| ADP-012 | `synthera.shared.models` | Scraping pipeline models → Synthera evidence pipeline models | Evidence pipeline round-trip tests with native names | Phase 5 | `test_pipeline_native_models` |
| ADP-013 | `synthera.shared` | H-Scraper auth/RBAC/crypto → Synthera unified security | Auth + RBAC tests pass with delivery API | Phase 8 | `test_auth_unified` |
| ADP-014 | `synthera.shared` | Async vs sync SQLAlchemy adapter | DB util tests pass with delivery API backend | Phase 8 | `test_db_utils_unified` |
| ADP-015 | `synthera.commercial` | H-Scraper business models → Synthera commercial contracts | ROI tests pass with CandidateAsset contracts | Phase 9 | `test_roi_native_contracts` |
| ADP-016 | `synthera.intelligence` | vision-alfa mining bridge → Synthera intelligence calls | Mining pipeline tests with native intelligence backends | Phase 5 | `test_mining_native_backends` |
| ADP-017 | `synthera.commercial` | vision-alfa BI models → Synthera commercial contracts | BI pattern tests pass with commercial contracts | Phase 9 | `test_bi_native_contracts` |
| ADP-018 | `synthera.intelligence` | vision-alfa temporal → Synthera temporal (merge) | Temporal tests pass against canonical temporal intelligence | Phase 5 | `test_temporal_canonical` |
| ADP-019 | `synthera.governance` | vision-alfa FindingNode → Synthera FindingNode (compliance mapper) | Compliance mapping tests pass with native FindingNode | Phase 7 | `test_compliance_native_finding` |
| ADP-020 | `synthera.governance` | vision-alfa FindingNode → Synthera FindingNode (remediation) | Remediation tests pass with native FindingNode | Phase 7 | `test_remediation_native_finding` |
| ADP-021 | `synthera.delivery` | vision-alfa report schema → Synthera Deliverable | Report generation tests pass with native Deliverable | Phase 8 | `test_report_native_deliverable` |
| ADP-022 | `synthera.delivery` | vision-alfa alert format → Synthera Notification | Alert dispatch tests pass with native Notification | Phase 8 | `test_alerts_native_notification` |
| ADP-023 | `synthera.delivery` | vision-alfa audit format → Synthera AuditEvent | JSONL audit tests pass with AuditEvent contracts | Phase 8 | `test_audit_native_event` |
| ADP-024 | `synthera.scan` | H-Scraper scraping → Synthera acquisition drivers | Bridge tests pass with native BrowserDriver | Phase 4 | `test_scraping_native_drivers` |
| ADP-025 | `synthera.enterprise.findings` | vision-alfa gear concept → Synthera data plane domain | Cross-gear tests pass with native FunctionPerspective | Phase 7 | `test_cross_gear_native` |
| ADP-026 | `synthera.enterprise.findings` | vision-alfa discovery types → Synthera findings | Cross-sharing tests pass with native contracts | Phase 7 | `test_cross_sharing_native` |
| ADP-027 | `synthera.enterprise.findings` | vision-alfa discovery types → Synthera findings | Perspective gate tests pass with native contracts | Phase 7 | `test_perspective_gate_native` |
| ADP-028 | `synthera.execution` | Atlas worker contract → Synthera acquisition/intelligence backends | Multi-subtask pipeline passes with native Synthera backends | Phase 5 | `test_workers_native_backends` |
| ADP-029 | `synthera.discovery` | Atlas gear concept → Synthera data plane domain | 7-phase lifecycle passes with Synthera data plane domains | Phase 7 | `test_discovery_native_domains` |
| ADP-030 | `synthera.discovery` | Atlas discovery types → Synthera discovery types | Each component tested with native Synthera contracts | Phase 7 | `test_discovery_components_native` |
| ADP-031 | `synthera.delivery` | Atlas assessment concepts → Synthera discovery concepts | ORM CRUD tests pass with Synthera-named entities | Phase 8 | `test_orm_native_entities` |
| ADP-032 | `synthera.delivery` | Atlas assessment endpoints → Synthera discovery endpoints | All 12 routers pass with Synthera-named endpoints | Phase 8 | `test_routers_native_endpoints` |
| ADP-033 | `synthera.delivery` | AISP config → Synthera config | FastAPI app starts with Synthera config | Phase 8 | `test_app_native_config` |
| ADP-034 | `synthera.delivery` | Atlas assessment dispatch → Synthera mission dispatch | Mission dispatch → ExecutionBackend → status polling | Phase 8 | `test_dispatcher_native_missions` |
| ADP-035 | `synthera.execution` | Atlas FindingNode → Synthera canonical FindingNode (advancement) | Finding lifecycle tests with native FindingNode | Phase 7 | `test_advancement_native_finding` |
| ADP-036 | `synthera.integration` | Legacy data plane connectors → native acquisition→data plane wiring | E2E pipeline test with real acquisition | Phase 6 | `test_e2e_native_pipeline` |

---

## SECTION H — Phase Acceptance Matrix

Each phase defines exactly what must pass before advancing.

### Phase 0: Repository and Runtime Discovery (CURRENT — THIS REVISION)

| Gate | Requirement | Status |
|---|---|---|
| A. Capability inventory | Every subsystem classified ADOPT/ADAPT/REPLACE/RETIRE/QUARANTINE with evidence | ✅ This document |
| B. Duplication matrix | Every duplicate identified, canonical selected | ✅ Section B |
| C. Canonical contracts | 18 domain contracts defined with ownership, persistence, tenant scope, provenance, idempotency, lifecycle, schema-version | ✅ Section C |
| D. Mission/job lifecycle | 17-state job diagram + mission flow diagram | ✅ Section D |
| E. Direct integration definition | 7 pillars enumerated | ✅ Section E |
| F. SaaS control plane | Full capability map + module layout | ✅ Section F |
| G. Migration strategy | Staged branches, baselines, feature flags, rollback, golden replays, compatibility gates, archival gates | ✅ Section G |
| H. Phase acceptance matrix | This section | ✅ Here |
| Exec summary | What-Why-How-Impact-Decision-Next | Below |
| Risk register | See Section I | Below |
| First executable mission | See Section J | Below |

**PASS/FAIL gate:** All artifacts A-H complete. No production code modified. Plan approved for Phase 1 execution.
### Phase 1: Product Constitution and Canonical Contracts

| Field | Value |
|---|---|
| Files affected | New files only in `src/synthera/shared/models/` |
| Contracts introduced | 10 canonical contracts from Section C (required now) + `common_enums.py` |
| **Native contract compliance** | **All 10 contracts are native Synthera definitions, not wrappers** (NATIVE-CAP-001 §0.7). No file imports from `atlas`, `hscraper`, `vision_alfa`, `discovery_engine`, or `vision_m`. `ConfidenceLevel` is a new unified enum. `JobContract` is a new native Pydantic model. |
| Tests required | Contract validation tests (construction, serialization, idempotency, schema-version), legacy enum aliasing tests, golden mission deserialization tests, forbidden import tests |
| Runtime demonstration | `python -c "from synthera.shared.models import Tenant, Mission, Job; print('OK')"` — **must not trigger any legacy workspace import** |
| Persisted evidence | Contract JSON schemas saved to `.hermes/contracts/v1/` |
| Failure/recovery | N/A (no runtime yet) |
| Performance impact | Zero (imports only, no execution) |
| Security impact | Zero (no secrets, no network) |
| Rollback | `git reset --hard HEAD~1` |
| **NATIVE-CAP gate** | **No `from atlas`, `from hscraper`, `from vision_alfa`, `from vision_m` in any Phase 1 file.** Verified by `rg "(from|import) (atlas|hscraper|vision_alfa|discovery_engine|vision_m)" src/synthera/shared/models/` — must return zero results. |

### Phase 2: Durable Execution Foundation

| Files affected | `src/synthera/execution/` (import from Atlas mycelium/execution/) |
|---|---|
| Contracts introduced | ExecutionBackend ABC, InProcessBackend, DurableBackend |
| Tests required | 17-state transition validation (every allowed + every invalid), checkpoint/resume, lease renewal, abandoned recovery, tenant concurrency, idempotent submission, retry schedule, AdvancementContract lifecycle |
| Runtime demonstration | Submit job → RUNNING → CHECKPOINTED → COMPLETED. Kill worker mid-job → verify recovery. |
| Persisted evidence | Job state files in `ATLAS_JOB_STORE_PATH`. EventBus trace. |
| Failure/recovery | Kill worker during RUNNING. Verify abandoned detection + reassignment. Kill during CHECKPOINTED. Verify resume from checkpoint. |
| Performance impact | File I/O per job transition. Negligible for <100 concurrent jobs. |
| Security impact | Tenant isolation in job queue (no cross-tenant job access). |
| Rollback | Delete `src/synthera/execution/`. Synthera's LangGraph workflow continues to function without durable execution. |

### Phase 3: Canonical Evidence and Provenance Foundation

| Files affected | `src/synthera/enterprise/transparency/` (extends DTL) + `src/synthera/acquisition/evidence/` (import from H-Scraper) |
|---|---|
| Contracts introduced | EvidenceLedger, EvidenceItem v2 (with binary support), ProvenanceChain v2 |
| Tests required | Cryptographic integrity (SHA-256 chaining), binary content storage, idempotent ingestion, provenance chain validation, counterfactual analysis, contribution accounting |
| Runtime demonstration | Ingest 3 evidence items → verify chain integrity → tamper with item 2 → chain validation fails |
| Persisted evidence | Evidence ledger with hash chain |
| Failure/recovery | Corrupted evidence file → detection + rejection |
| Performance impact | SHA-256 per evidence item. ~0.1ms per item. |
| Security impact | Immutable evidence ledger. Tamper detection. |
| Rollback | Revert transparency/ changes. DTL v1 continues to function. |

### Phase 4: H-Scraper Acquisition Integration

| Files affected | `src/synthera/acquisition/` (drivers, strategy, monitoring, recovery, evidence, anti-block provider) |
|---|---|
| Tests required | Driver instantiation (all 9 types), URL routing, adaptive strategy engine, health decay, fallback chain, anti-block 3-stage fallback, evidence capture with binary, retry with exponential backoff |
| Runtime demonstration | Scrape a real URL via BrowserDriver → produce EvidenceItem → persist to EvidenceLedger |
| Persisted evidence | EvidenceItems from real scraping in evidence ledger |
| Complication gate | CG-04: Real URL → EvidenceItem in ledger |
| Rollback | Feature flag `ENABLE_ACQUISITION=false`. All acquisition imports are lazy. |

### Phase 5: vision-alfa Scan/Intelligence Integration

| Files affected | `src/synthera/scan/` + `src/synthera/intelligence/` (NER, knowledge graph, entity resolution, temporal, decision evaluation) |
|---|---|
| Tests required | Content extraction (BeautifulSoup+lxml), extraction confidence, NER (10 entity types), relationship extraction, knowledge graph CRUD + merge + dedup, entity resolution (6 strategies), temporal intelligence, MCDM evaluation (5 methods) |
| Runtime demonstration | Scan a real page → extract content → NER entities → resolve against gazetteer → insert into knowledge graph |
| Complication gate | CG-05: Full TDTE pipeline with real acquisition (not mock data). Golden missions produce identical committee output. |
| Rollback | Feature flag `ENABLE_SCAN=false`. |

### Phase 6: TDTE Scientific Workflow Integration

| Files affected | `src/synthera/workflow.py` — add acquisition and intelligence nodes to LangGraph. `src/synthera/enterprise/integration/` — wire acquisition → data plane |
|---|---|
| Tests required | Full pipeline integration test: acquisition → ingestion → data plane → committee → DTL → report. Golden mission replays. |
| Runtime demonstration | Run REAL-STUDY-001 with real acquisition (scrape PubMed for aspirin+CRC evidence) and verify identical committee output. |
| Complication gate | CG-01 (golden mission byte-identical output) + CG-02 (no test regression) |
| Rollback | Remove new workflow nodes. LangGraph workflow returns to Phase 0 state. |

### Phase 7: Governance, Guard, and Certification Integration

| Files affected | `src/synthera/governance/` + `src/synthera/guard/` (credential_guard, command_classifier, session_isolation) + Phase 5H conditional therapeutic architecture |
|---|---|
| Tests required | Governance gate validation, guard module tests (credential redaction, command classification, session isolation), Phase 5 certification tests |
| Runtime demonstration | Mission with governance gate: credential leak in output → detected and redacted. Session isolation: two concurrent missions → no cross-contamination. |
| Rollback | Feature flags `ENABLE_GOVERNANCE=false`, `ENABLE_GUARD=false`. |

### Phase 8: Unified API and SaaS Delivery

| Files affected | `src/synthera/delivery/api/` (Atlas AISP adapted) + `src/synthera/delivery/notifications/` + `src/synthera/delivery/sdk/` |
|---|---|
| Tests required | API integration tests (all 12 routers), auth flow (register → login → JWT → API call), tenant isolation, rate limiting, report generation, alert dispatch |
| Runtime demonstration | `uvicorn synthera.delivery.api.main:app` → `curl http://localhost:8000/missions/REAL-STUDY-001/report` → JSON report with provenance chain |
| Complication gate | CG-06: API serves golden mission report |
| Rollback | Feature flag `ENABLE_DELIVERY_API=false`. Synthera continues via CLI/Python API. |

### Phase 9: Commercial, Subscription, Usage, and Asset Packaging

| Files affected | `src/synthera/billing/` + `src/synthera/delivery/api/models/billing.py` + `src/synthera/delivery/api/routers/billing.py` |
|---|---|
| Tests required | Subscription plan definitions, quota enforcement, usage metering (aggregation), invoicing (mocked Stripe), cost attribution |
| Runtime demonstration | Create tenant on Free plan → run 5 missions (quota: 3) → 4th mission rejected by quota system |
| Rollback | Feature flag `ENABLE_BILLING=false`. All missions run without quota checks. |

### Phase 10: Adversarial End-to-End Validation

| Tests required | Kill worker mid-job (verify recovery), kill database mid-write (verify integrity), kill API mid-request (verify no partial state), credential injection attempt (verify guard), cross-tenant access attempt (verify isolation), evidence tampering (verify detection), golden mission replay from corrupted state (verify recovery) |
|---|---|
| Complication gate | CG-07: Worker death mid-job → recovery within 60s → mission completes with identical output |
| Rollback | Not applicable — validation phase. Any failure blocks main merge. |

### Phase 11: Controlled Retirement and Archive

| Actions | Add archival notice to each retired workspace root. Final commit. Push unified Synthera-2 to GitHub as `tariqalagha1/synthera-discovery-engine`. |
|---|---|
| Complication gate | All archival gates from Section G.7 passed. |

---

## SECTION I — Risk Register

| ID | Risk | Probability | Impact | Mitigation |
|---|---|---|---|---|
| R1 | Import circular dependency during contract unification | Medium | High (blocks all phases) | Phase 1 defines contracts in `shared/models/` which has zero internal imports. All other modules import FROM shared — shared imports nothing. |
| R2 | vision-alfa guard modules depend on attack-mission types | Medium | Medium | Only ADOPT standalone guard modules (credential_guard, command_classifier). All attack-specific modules QUARANTINED. |
| R3 | H-Scraper's async (aiohttp, asyncpg) conflicts with Synthera's sync LangGraph | High | Medium | H-Scraper async modules wrapped in `asyncio.run()` calls within LangGraph nodes. Long-running acquisition jobs dispatched to ExecutionBackend (separate worker process). |
| R4 | Atlas AISP SQLAlchemy models conflict with Synthera's Pydantic models | Low | High | Separate namespaces: `synthera.delivery.api.models` (SQLAlchemy, for API persistence) vs `synthera.enterprise.*` (Pydantic, for domain logic). Mapper layer between them. |
| R5 | Golden mission replays produce different output due to real acquisition variability | Medium | Critical | Golden missions use deterministic mock acquisition in test mode. Real acquisition tested separately with tolerance thresholds. |
| R6 | Celery/Redis dependency太重 for development | High | Low | InProcessBackend for dev (no external deps). Celery/Redis only in production DurableBackend. |
| R7 | Playwright browser binary not installed on deployment | Medium | Medium | Document in setup. Health check at startup verifies browser availability. Graceful degradation (API-only drivers work without browser). |
| R8 | 400+ test suite takes too long in CI | Medium | Low | Parallelize by module. InProcessBackend for execution tests (no Redis dependency). |
| R9 | Tenant isolation fails at persistence layer | Low | Critical | Row-level security enforced at SQLAlchemy level (query filter for tenant_id). Integration test verifies cross-tenant access rejection. |
| R10 | vision-alfa/Atlas finding chain duplication causes developer confusion | High | Medium | Synthera `enterprise/findings/` is the ONLY import. vision-alfa and Atlas finding modules are NEVER imported — they exist only in their archived repos. |

---

## SECTION J — Recommended First Executable Mission

**After Phase 6 approval**, execute:

**Mission:** TDTE-EXEC-005 — Real Acquisition → Therapeutic Discovery

**Target:** Aspirin → Colorectal Cancer (identical to REAL-STUDY-001, but with real web scraping replacing mock evidence)

**Flow:**
1. `BrowserDriver` scrapes PubMed for "aspirin colorectal cancer" → structured extraction
2. `NER + entity resolution` extracts drug, disease, mechanism entities → knowledge graph
3. `Data plane` ingests structured evidence → normalizes to DrugBank/DOID
4. `Committee` deliberates with 7 roles → produces recommendation
5. `DTL` generates transparency package
6. Output compared byte-for-byte with REAL-STUDY-001 golden baseline (mock evidence version)

**Success criteria:** Committee output IDENTICAL to REAL-STUDY-001, proving the integration preserves scientific reasoning while sourcing from real acquisition.

---

## Unresolved Decisions

1. **Stripe vs alternative billing provider** — Decision deferred to Phase 9. Plan assumes Stripe but the billing module is provider-abstracted.
2. **React SPA frontend** — Atlas AISP includes a frontend router serving a React SPA. Does Synthera need a web UI, or API-only? Decision deferred to Phase 8.
3. **Open-source vs proprietary license** — Current Synthera README says "proprietary." H-Scraper is MIT. Atlas is proprietary. Integration may require license reconciliation. Decision deferred to Phase 11.
4. **Database choice** — Atlas AISP uses SQLAlchemy+asyncpg (PostgreSQL). vision-alfa uses SQLite. Mycelium uses file-based JSON. Plan standardizes on PostgreSQL for production with SQLite for dev. Decision: approved in principle, but migration path for existing SQLite data needed.

---

## Final Readiness Verdict

**STATUS: READY FOR EXECUTION APPROVAL**

**Amendment:** NATIVE-CAP-001 (Native Capability Integration Rule) is now constitutional doctrine (Section 0). All ADOPT/ADAPT decisions carry the nine mandatory fields (Section A.7). All 36 temporary adapters are registered with removal conditions and tests (Section G.8). Every phase gate now includes a forbidden-import check (CG-NATIVE). Phase 1 contracts are confirmed as native Synthera definitions, not wrappers.

All 10 requested artifacts (A-H + Risk Register + First Mission) are complete in this document. No production code has been modified. The plan defines:

- ✅ What comes in and what stays out (Section A: 200+ subsystem classifications)
- ✅ What duplicates exist and which wins (Section B: 7 conflict matrices)
- ✅ What the canonical contracts are (Section C: 18 contracts with ownership rules)
- ✅ How mission and job lifecycles work (Section D: 17-state job machine + mission flow)
- ✅ What "no bridges" actually means (Section E: 7 pillars + code examples)
- ✅ How the SaaS product works (Section F: 20 capabilities + module layout)
- ✅ How migration stays safe (Section G: staged branches, baselines, feature flags, rollback, golden replays, archival gates)
- ✅ What each phase must prove (Section H: 11 phase acceptance matrices)
- ✅ What could go wrong (Section I: 10 risks with mitigations)
- ✅ Where to start (Section J: first mission after Phase 6)

**Awaiting explicit execution approval. Do not begin Phase 0 migration until approved.**
