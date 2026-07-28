# Synthera-2 Unified Workspace Integration Plan

> **For Hermes:** This is a structural migration plan — pull 4 external workspaces INTO Synthera-2 as first-class namespace modules. No bridges. No external imports. One runtime.

**Goal:** Merge H-Scraper, vision-alfa, Atlas, and Discovery-Engine into Synthera-2 as a single unified project where all data acquisition, scanning, intelligence extraction, and delivery flow directly through Synthera's runtime — data plane → committee → DTL → report.

**Architecture:** Four external workspaces become first-class packages under `src/synthera/`, with unified imports (`synthera.acquisition.*`, `synthera.platform.*`, `synthera.governance.*`, `synthera.delivery.*`). All existing Synthera modules preserved. Shared governance patterns consolidated. Each import path rewritten to target the new unified namespace. Zero external workspace dependencies remain.

**Tech Stack:** Python 3.13, Pydantic v2, LangGraph, SQLAlchemy+asyncpg, httpx+Playwright, FastAPI+uvicorn (delivery layer), pytest.

---

## PHASE 0 — Architecture & Dependency Audit

Before any file moves, we must understand every cross-reference, every import, every shared type between workspaces.

### Task 0.1: Cross-workspace import audit

**Objective:** Catalog every `import hscraper`, `from hscraper`, `import guard`, `from guard`, `from chain`, `from vision_alfa`, etc. — every reference that will need rewriting.

**Methodology:**
```bash
# H-Scraper internal imports
rg "^from hscraper\.|^import hscraper" /data/workspace/H-scraper-/hscraper/ -l | sort > /tmp/hs-imports.txt
# vision-alfa internal + external imports
rg "^from (guard|scan|mine|chain|deliver|govern|core)\." /data/workspace/vision-alfa/ -l | sort > /tmp/va-imports.txt
# Atlas imports
rg "^from (mycelium|aisp|services|skill_detonate)\." /data/workspace/Atlas/ -l | sort > /tmp/at-imports.txt
# Synthera imports referencing externals
rg "(hscraper|vision.alfa|vision.M|H.scraper|mycelium|aisp)" /data/workspace/Synthera-2/src/synthera/ -l | sort > /tmp/syn-external-imports.txt
```

### Task 0.2: Shared type catalog

**Objective:** Identify types that appear in multiple workspaces (duplicate enums, identical Pydantic models, shared ABCs). These must be merged, not duplicated.

**Key shared types known:**
- `ConfidenceLevel` (H-Scraper `shared/models/pipeline_models.py` vs Synthera `committee/committee_types.py`)
- `RiskLevel` (H-Scraper vs vision-alfa)
- `FindingNode`, `FindingsGraph` (vision-alfa `chain/` vs Atlas `mycelium/security/` vs Synthera `enterprise/findings/`)
- `ChainAuthorizationGate` (vision-alfa `govern/` vs Atlas `mycelium/security/`)
- `Evidence`, `AuditEntry` (H-Scraper `shared/models/` vs Synthera `enterprise/`)
- `JobContract`, `JobLifecycle` (vision-alfa `core/execution/` vs Atlas `mycelium/execution/`)

### Task 0.3: Dependency overlap analysis

**Objective:** Compare `pyproject.toml` dependencies across workspaces. Identify conflicts and the minimal unified dependency set.

| Workspace | Key Deps | Conflicts? |
|---|---|---|
| Synthera-2 | langgraph, pydantic, langchain-core | baseline |
| H-Scraper | httpx, aiohttp, playwright?, sqlalchemy+asyncpg, redis, celery, fastapi, openai, langchain, langgraph, numpy | langgraph version? |
| vision-alfa | beautifulsoup4, lxml, playwright, pydantic | ✅ compatible |
| Atlas | FastAPI, SQLAlchemy, asyncpg, pydantic | FastAPI version? |

**Resolution:** Synthera-2's `pyproject.toml` becomes the single source of truth. All deps from merged workspaces are added. Version conflicts flagged and resolved.

---

## PHASE 1 — Namespace Design (Target Architecture)

This is the most critical phase. The target namespace MUST be designed before any file moves.

### Target `src/synthera/` layout:

```
src/synthera/
├── __init__.py                          # Unified public API
│
├── data_plane/                          # EXISTING — 10 scientific domain connectors
│   ├── literature.py
│   ├── ethnomedicine.py
│   ├── rwe.py
│   ├── mechanism.py
│   ├── serendipity.py
│   ├── omics.py
│   ├── translational.py
│   ├── portfolio.py
│   ├── post_market.py
│   └── nodes.py
│
├── enterprise/                          # EXISTING — 25+ modules (committee, constitution, etc.)
│   ├── committee/
│   ├── constitution/
│   ├── executive/
│   ├── federation/
│   ├── findings/                        # Discovery chaining (ScientificRouter, engines)
│   ├── memory/
│   ├── mining/                          # Entity resolution, extraction, knowledge graphs
│   ├── orchestration/
│   ├── phase5/                          # Production pipeline (5A-5J)
│   ├── planning/
│   ├── supervision/
│   ├── transparency/
│   ├── workforce/
│   └── ...
│
├── acquisition/                         # NEW — from H-Scraper acquisition/
│   ├── drivers/                         # BrowserDriver, APIDriver, GraphQLDriver, etc.
│   ├── connectors/                      # Source connectors (rate-limited API wrappers)
│   ├── evidence/                        # Binary evidence capture, Merkle chaining
│   ├── orchestrator/                    # Acquisition pipeline orchestrator
│   ├── strategy/                        # Adaptive strategy engine (health decay, fallback)
│   ├── monitoring/                      # Health checks, telemetry
│   └── recovery/                        # Failure recovery, retry logic
│
├── intelligence/                        # NEW — from H-Scraper intelligence/
│   ├── world_model/                     # Target modeling, protection, topology
│   │   ├── target/
│   │   ├── protection/
│   │   ├── topology/
│   │   ├── capabilities/
│   │   └── opportunities/
│   ├── decision/                        # Evaluation, comparison, explainability
│   │   ├── evaluation/
│   │   ├── comparison/
│   │   ├── explainability/
│   │   └── simulation/
│   ├── extraction/                      # NER, relationship extraction
│   ├── knowledge_graph/                 # Knowledge graph engine (nodes, edges, evidence)
│   ├── temporal/                        # Temporal intelligence analysis
│   ├── mission/                         # Mission planning, lifecycle
│   ├── planning/                        # Strategic planning
│   ├── repository/                      # Entity resolution, deduplication
│   ├── quality/                         # Quality assessment
│   └── gap_analysis/                    # Capability gap analysis
│
├── platform/                            # NEW — from H-Scraper platform/
│   ├── memory/                          # PlatformMemory (state persistence)
│   ├── events/                          # EventBus, pub/sub
│   ├── messaging/                       # MessageBus
│   ├── state/                           # Versioned state manager
│   ├── coordination/                    # Distributed locks, barriers
│   └── telemetry/                       # OpenTelemetry integration
│
├── governance/                          # NEW — consolidates H-Scraper governance + vision-alfa govern + Atlas mycelium
│   ├── runtime_boundary/                # From H-Scraper governance/
│   ├── dependency_governance/           # From H-Scraper governance/
│   ├── authorization/                   # From vision-alfa govern/authorization_decision.py
│   ├── chain_gate/                      # From vision-alfa/Atlas chain_authorization_gate.py
│   ├── chain_guard/                     # From vision-alfa/Atlas chain_execution_guard.py
│   ├── routing/                         # From vision-alfa govern/routing_matrix.py
│   ├── compliance/                      # From vision-alfa govern/compliance_mapper.py
│   ├── remediation/                     # From vision-alfa govern/remediation_engine.py
│   └── dispatch/                        # From Atlas mycelium dispatch_contract.py
│
├── scan/                                # NEW — from vision-alfa scan/
│   ├── engines/                         # Extractor, extraction_patterns, confidence
│   ├── scraping_bridge.py               # H-Scraper Playwright bridge
│   └── selector_regeneration.py
│
├── guard/                               # NEW — from vision-alfa guard/
│   ├── prompt_guard.py                  # Prompt injection defense
│   ├── credential_guard.py              # Credential leak prevention
│   ├── command_classifier.py            # Command injection defense
│   ├── security_enforcer.py
│   └── ...
│
├── chain/                               # NEW — from vision-alfa chain/ (merged with findings/)
│   ├── finding_node.py
│   ├── findings_graph.py
│   ├── discovery_coordinator.py
│   ├── cross_gear_perspectives.py
│   └── ...
│
├── delivery/                            # NEW — from vision-alfa deliver/ + Atlas AISP
│   ├── report_generator.py              # From vision-alfa deliver/
│   ├── audit_writer.py                  # From vision-alfa deliver/
│   ├── alerts.py                        # From vision-alfa deliver/
│   └── api/                             # From Atlas AISP
│       ├── main.py                      # FastAPI app
│       ├── routers/                     # Auth, tenants, assessments, evidence, dashboards
│       ├── models/                      # SQLAlchemy models
│       └── config.py
│
├── shared/                              # NEW — from H-Scraper shared/ (consolidated)
│   ├── models/                          # Pipeline models (SIR, PRDR, SEP, etc.)
│   ├── security/                        # AIGA approval config, audit mapper
│   ├── db/                              # Database utilities
│   ├── cache/                           # Caching layer
│   ├── queue/                           # Celery task queue
│   ├── metrics/                         # Prometheus metrics
│   ├── logging/                         # Structured logging
│   ├── tracing/                         # OpenTelemetry tracing
│   ├── config/                          # Pydantic-settings config
│   └── utils/                           # Shared utilities
│
├── engines/                             # NEW — from H-Scraper engines/
│   ├── capability_protocol/
│   ├── data_quality/
│   ├── execution_engine/
│   ├── knowledge_intelligence/
│   ├── public_resource_discovery/
│   ├── resilient_acquisition/
│   ├── scraping_strategy/
│   └── site_intelligence/
│
├── control_plane/                       # EXISTING — Synthera control plane
├── state/                               # EXISTING — Synthera state management
├── workflow.py                          # EXISTING — LangGraph workflow
├── audit/                               # EXISTING
├── artifacts/                           # EXISTING
└── benchmarks/                          # EXISTING
```

### Import rewrite rules (every file touched):

| Old Import | New Import |
|---|---|
| `from hscraper.acquisition.drivers import ...` | `from synthera.acquisition.drivers import ...` |
| `from hscraper.intelligence.world_model.target import ...` | `from synthera.intelligence.world_model.target import ...` |
| `from hscraper.platform.memory import ...` | `from synthera.platform.memory import ...` |
| `from hscraper.shared.models.pipeline_models import ...` | `from synthera.shared.models.pipeline_models import ...` |
| `from guard.prompt_guard import ...` | `from synthera.guard.prompt_guard import ...` |
| `from scan.engines.extractor import ...` | `from synthera.scan.engines.extractor import ...` |
| `from chain.finding_node import ...` | `from synthera.chain.finding_node import ...` |
| `from govern.chain_authorization_gate import ...` | `from synthera.governance.chain_gate import ...` |
| `from mycelium.security.finding_node import ...` | `from synthera.chain.finding_node import ...` |
| `from aisp.aisp.models.tenant import ...` | `from synthera.delivery.api.models.tenant import ...` |
| `from hscraper.governance.runtime_boundary import ...` | `from synthera.governance.runtime_boundary import ...` |

---

## PHASE 2 — Shared Type Unification (CRITICAL — do BEFORE file moves)

Pull duplicate types into canonical locations. All merged modules must import from the canonical location, not define their own.

### Task 2.1: Unify ConfidenceLevel

**Files involved:**
- `/data/workspace/H-scraper-/hscraper/shared/models/pipeline_models.py` (ConfidenceLevel: HIGH/MEDIUM/LOW/UNKNOWN)
- `/data/workspace/Synthera-2/src/synthera/enterprise/committee/committee_types.py` (ConfidenceLevel: HIGH/MODERATE/LOW/VERY_LOW — DIFFERENT VALUES)

**Conflict:** H-Scraper uses `HIGH/MEDIUM/LOW/UNKNOWN`. Synthera uses `HIGH/MODERATE/LOW/VERY_LOW`. Two different enums serving the same concept.

**Resolution:** Create `synthera.shared.models.common_enums.ConfidenceLevel` with ALL values. Map:
```python
class ConfidenceLevel(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"          # was MODERATE in Synthera
    LOW = "LOW"
    VERY_LOW = "VERY_LOW"
    UNKNOWN = "UNKNOWN"
```
Every file referencing the old enums gets rewritten to `from synthera.shared.models.common_enums import ConfidenceLevel`. Any code comparing against old values (e.g., `== "MODERATE"`) must be updated.

### Task 2.2: Unify RiskLevel

**Locations:** H-Scraper `pipeline_models.py`, vision-alfa scoring models, Synthera enterprise types.

**Canonical:** `synthera.shared.models.common_enums.RiskLevel`

### Task 2.3: Unify FindingNode / FindingsGraph

**Duplicated in:**
- `vision-alfa/chain/finding_node.py`
- `vision-alfa/chain/findings_graph.py`
- `Atlas/mycelium/security/finding_node.py`
- `Atlas/mycelium/security/findings_graph.py`
- `Synthera-2/src/synthera/enterprise/findings/` (already has its own FindingNode)

**Resolution:** Synthera's `enterprise/findings/` is the canonical location. vision-alfa and Atlas versions are merged INTO Synthera's version (add any missing fields to Synthera's Pydantic model). Old files deleted after migration.

### Task 2.4: Unify evidence types

**Locations:**
- H-Scraper `shared/models/pipeline_models.py` (Evidence, AuditEntry)
- Synthera `enterprise/` (evidence types in registries)
- vision-alfa `deliver/` (evidence output)

**Canonical:** `synthera.shared.models.evidence_models.py`

### Task 2.5: Unify job/lifecycle types

**Locations:**
- vision-alfa `core/execution/job_contract.py`, `job_lifecycle.py`
- Atlas `mycelium/execution/job_contract.py`
- H-Scraper `acquisition/orchestrator/`

**Canonical:** `synthera.platform.jobs` (new module)

---

## PHASE 3 — File Migration (Wave by Wave)

Each wave moves one workspace's modules, rewrites imports, and verifies.

### Wave 3A: H-Scraper → Synthera

**Modules to move (28 packages, ~280 .py files):**

| Source | Destination | Files |
|---|---|---|
| `hscraper/acquisition/` | `synthera/acquisition/` | ~35 .py files |
| `hscraper/intelligence/` | `synthera/intelligence/` | ~70 .py files |
| `hscraper/platform/` | `synthera/platform/` | ~30 .py files |
| `hscraper/governance/` | `synthera/governance/` (merge) | ~10 .py files |
| `hscraper/engines/` | `synthera/engines/` | ~30 .py files |
| `hscraper/shared/` | `synthera/shared/` | ~40 .py files |
| `hscraper/providers/` | `synthera/providers/` | ~10 .py files |
| `hscraper/quality/` | `synthera/quality/` | ~5 .py files |
| `hscraper/enterprise/` | `synthera/intelligence/` (merge) | ~20 .py files |

**Steps for each module:**

1. **Copy files:** `cp -r /data/workspace/H-scraper-/hscraper/<module> /data/workspace/Synthera-2/src/synthera/<target>/`
2. **Rewrite imports:** Every `.py` file in the copied module gets `hscraper.` → `synthera.` (bulk sed, then manual review for edge cases)
3. **Rewrite test imports:** Test files get same treatment
4. **Copy tests:** Tests move to `tests/unit/<target>/`
5. **Verify:** `python -m pytest tests/unit/<target>/ -v --tb=short` (expect import errors until deps resolved)

**Key risk: H-Scraper's `shared/models/pipeline_models.py`** is the most-referenced file. It imports from `hscraper.shared.models.protection_enums` — these must be co-migrated. 8 frozen pipeline models (SIR, PRDR, SEP, ERP, CPN, RED, DQR, KPO). These are candidates for `synthera.shared.models/`.

### Wave 3B: vision-alfa → Synthera

**Modules to move (167 .py files across 7 directories):**

| Source | Destination | Files |
|---|---|---|
| `vision-alfa/guard/` | `synthera/guard/` | ~40 .py files |
| `vision-alfa/scan/` | `synthera/scan/` | ~8 .py files |
| `vision-alfa/mine/` | `synthera/enterprise/mining/` (merge) | ~10 .py files |
| `vision-alfa/chain/` | `synthera/chain/` | ~18 .py files |
| `vision-alfa/govern/` | `synthera/governance/` (merge) | ~14 .py files |
| `vision-alfa/deliver/` | `synthera/delivery/` (merge) | ~3 .py files |
| `vision-alfa/core/` | `synthera/core/` (new — runtime infra) | ~10 .py files |

**Key merge decisions:**

- `vision-alfa/chain/` + `Atlas/mycelium/security/` → both have `finding_node.py`, `findings_graph.py`, `chain_authorization_gate.py` — they are NEAR IDENTICAL (vision-alfa was forked from Atlas mycelium). Keep the MORE RECENT version (vision-alfa) and discard Atlas duplicates.
- `vision-alfa/govern/` + `Atlas/mycelium/` govern files → same pattern. vision-alfa versions are more current.
- `vision-alfa/mine/` merges INTO `synthera/enterprise/mining/` (which already has entity_resolution, extraction, knowledge graph). vision-alfa's mine has `business_intelligence/` and `temporal/` subpackages that Synthera's mining/ doesn't have — these are NEW capabilities.

### Wave 3C: Atlas → Synthera

**What to take from Atlas:**

| Source | Destination | Files |
|---|---|---|
| `Atlas/aisp/aisp/models/` | `synthera/delivery/api/models/` | SQLAlchemy models (tenant, assets, auth, evidence, assessments, monitoring) |
| `Atlas/aisp/aisp/routers/` | `synthera/delivery/api/routers/` | FastAPI routers |
| `Atlas/aisp/aisp/config.py` | `synthera/delivery/api/config.py` | Config |
| `Atlas/aisp/aisp/database.py` | `synthera/delivery/api/database.py` | DB setup |
| `Atlas/aisp/aisp/main.py` | `synthera/delivery/api/main.py` | FastAPI app entry |
| `Atlas/mycelium/` (non-duplicate only) | Various under `synthera/` | Discovery, execution, orchestration |
| `Atlas/services/` | `synthera/delivery/services/` | Assessment dispatcher, vision-m mapper |
| `Atlas/sdk/` | `synthera/delivery/sdk/` | AISP Python SDK |
| `Atlas/ops/` | `ops/` (project root) | Operations scripts |
| `Atlas/docs/governance/` | `docs/governance/` | Governance policies |

**What NOT to take from Atlas:**
- `Atlas/skill-detonate/` — the certified assessment engine is FROZEN (per README: "Engine: Frozen (Skill Detonate)"). It's a separate product. Don't pull its internals.
- `Atlas/mycelium/security/finding_node.py` and any file that DUPLICATES vision-alfa's chain/ — vision-alfa is more current.
- Atlas's docker/nginx configs — those are Atlas-specific deployment infrastructure.
- `.github/workflows/` — Atlas has its own CI. Synthera gets its own.

### Wave 3D: Synthera internal reconciliation

**Discovery-Engine mirror:**
- `/data/workspace/Discovery-Engine/` is a GitHub sync of Synthera-2 (same `src/synthera/` structure).
- After migration, push the unified Synthera-2 to GitHub. Discovery-Engine becomes archived.

**Existing Synthera modules that need updating:**
- `synthera/enterprise/mining/` — already has extraction, knowledge_graph, entity_resolution. vision-alfa's mine modules merge here, adding business_intelligence and temporal intelligence.
- `synthera/enterprise/findings/` — already has discovery chaining. vision-alfa's chain modules add cross-gear perspectives, cross-sharing, discovery broadcast.
- `synthera/enterprise/integration/` — the sync/normalization/health modules become the bridge between acquisition and data plane.

---

## PHASE 4 — Dependency Unification

### Task 4.1: Single pyproject.toml

Create a unified `pyproject.toml` at `/data/workspace/Synthera-2/pyproject.toml` that includes ALL merged dependencies:

```toml
[project]
name = "synthera"
version = "2.0.0"
dependencies = [
    # Synthera core
    "langgraph>=0.2.0",
    "pydantic>=2.0",
    "langchain-core>=0.3.0",
    # H-Scraper deps (merged)
    "httpx>=0.27",
    "aiohttp>=3.9",
    "sqlalchemy[asyncio]>=2.0",
    "asyncpg>=0.29",
    "alembic>=1.13",
    "redis>=5.0",
    "celery>=5.3",
    "fastapi>=0.111",
    "uvicorn[standard]>=0.29",
    "pydantic-settings>=2.0",
    "python-jose[cryptography]>=3.3",
    "passlib[bcrypt]>=1.7",
    "python-multipart>=0.0.9",
    "openai>=1.8",
    "langchain>=0.1",
    "langchain-community>=0.0.20",
    "structlog>=24.0",
    "opentelemetry-api>=1.24",
    "opentelemetry-sdk>=1.24",
    "opentelemetry-exporter-otlp>=1.24",
    "prometheus-client>=0.20",
    "numpy>=1.26",
    "psutil>=5.9",
    "cryptography>=41.0",
    "pyyaml>=6.0",
    "python-dotenv>=1.0",
    # vision-alfa deps (merged)
    "beautifulsoup4>=4.12",
    "lxml>=5.0",
    "playwright>=1.40",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
    "pytest-asyncio>=0.24",
    "pytest-cov>=5.0",
    "ruff>=0.3",
    "mypy>=1.9",
    "httpx>=0.27",  # for TestClient
]

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
pythonpath = ["src"]
```

### Task 4.2: Resolve langgraph version conflict

Synthera-2 uses `langgraph>=0.2.0`. H-Scraper uses `langgraph>=0.0.20`. The `>=0.2.0` constraint is compatible (newer). No conflict.

### Task 4.3: Playwright browser install

Add to setup:
```bash
python -m playwright install chromium
```

---

## PHASE 5 — Data Flow Wiring

This is where "no bridges" becomes real. External modules don't run independently — they are called by Synthera's workflow.

### Task 5.1: Acquisition → Data Plane pipeline

**Design:** Synthera's `workflow.py` (LangGraph) gains new nodes that call acquisition modules BEFORE the existing data plane:

```python
# New workflow nodes (added BEFORE existing scientific domain nodes)
"acquisition.scrape_targets"   → calls synthera.acquisition.drivers
"acquisition.extract_evidence"  → calls synthera.acquisition.evidence
"acquisition.build_knowledge"   → calls synthera.intelligence.knowledge_graph

# Existing nodes (unchanged)
"data_plane.literature"         → already ingests structured evidence
"data_plane.mechanism"          → already ingests mechanism data
...
# New delivery nodes (added AFTER committee)
"delivery.generate_report"      → calls synthera.delivery.report_generator
"delivery.serve_api"            → calls synthera.delivery.api (FastAPI)
```

**Key principle:** Acquisition modules produce structured data in the EXACT format Synthera's data plane expects. The acquisition layer doesn't know about drugs or diseases — it just produces `EvidenceRecord` objects with standardized fields. The data plane maps those to drug/disease/target ontologies.

### Task 5.2: Scan → Mining → Evidence pipeline

vision-alfa's scan engines crawl websites → mining extracts patterns → Synthera's data plane ingests:

```
scan.engines.extractor → mining.extraction → data_plane.literature (enriched)
```

### Task 5.3: Guard integration into runtime

vision-alfa's guard modules wrap Synthera's agent interactions:
- `prompt_guard.py` inspects prompts before they reach the LLM
- `credential_guard.py` prevents secrets from leaking into model output
- This runs as a LangGraph middleware node, not a separate service

### Task 5.4: Delivery layer (FastAPI) serves Synthera outputs

Atlas AISP's FastAPI app becomes the delivery API for Synthera:
- `GET /assessments/` → serves Synthera's committee reports as structured assessments
- `GET /evidence/` → serves DTL transparency packages
- `POST /tenants/` → multi-tenant access to discovery pipeline
- The API does NOT run as a separate process — it's importable from Synthera's main

---

## PHASE 6 — Test Consolidation

### Task 6.1: Unified test structure

```
tests/
├── unit/
│   ├── acquisition/          # ~75 H-Scraper tests
│   │   ├── drivers/
│   │   ├── connectors/
│   │   ├── evidence/
│   │   ├── strategy/
│   │   └── orchestrator/
│   ├── intelligence/         # ~60 H-Scraper tests
│   │   ├── world_model/
│   │   ├── decision/
│   │   ├── knowledge_graph/
│   │   └── extraction/
│   ├── platform/             # ~30 H-Scraper tests
│   ├── governance/           # Merged H-Scraper + vision-alfa govern tests
│   ├── guard/                # ~10 vision-alfa guard tests
│   ├── scan/                 # vision-alfa scan tests
│   ├── chain/                # vision-alfa chain tests
│   ├── delivery/             # Atlas AISP tests
│   ├── enterprise/           # ~73 existing Synthera tests
│   │   ├── committee/
│   │   ├── findings/
│   │   └── ...
│   └── data_plane/           # Existing Synthera data plane tests
├── integration/
│   ├── test_full_pipeline.py  # End-to-end: acquisition → data plane → committee
│   └── test_api.py           # FastAPI integration tests
└── conftest.py               # Shared fixtures
```

### Task 6.2: Test import rewrites

Every test file's imports get rewritten per Phase 1 rules. Example:

```python
# OLD (H-Scraper test)
from hscraper.acquisition.drivers import BrowserDriver
from hscraper.shared.models.pipeline_models import ConfidenceLevel

# NEW (unified)
from synthera.acquisition.drivers import BrowserDriver
from synthera.shared.models.common_enums import ConfidenceLevel
```

### Task 6.3: Run all tests

Target: ALL tests pass under unified `pytest tests/ -v`. Expected count: ~400+ tests.

---

## PHASE 7 — Documentation & Cleanup

### Task 7.1: Single README

Rewrite `/data/workspace/Synthera-2/README.md` to reflect the unified platform:

```markdown
# Synthera Discovery OS v2.0

**Unified therapeutic discovery platform — acquisition, intelligence, governance, and delivery in one runtime.**

## Capabilities

| Layer | What it does |
|---|---|
| **Acquisition** | Multi-driver web scraping, evidence capture, adaptive strategy |
| **Intelligence** | Knowledge graphs, world modeling, decision engines, NER extraction |
| **Scan** | Website crawling, PII detection, technology fingerprinting |
| **Guard** | Prompt injection defense, credential isolation |
| **Data Plane** | 10 scientific domains: literature, mechanism, RWE, serendipity, omics... |
| **Enterprise** | Multi-agent committee, constitution, transparency (DTL), Phase 5 production |
| **Governance** | Quality gates, authorization chains, compliance mapping, routing |
| **Chain** | Finding chaining, cross-gear synthesis, discovery broadcasting |
| **Delivery** | FastAPI API, report generation, audit writing, SDK |
```

### Task 7.2: Archived workspace READMEs

Add to each old workspace root:
```markdown
# ARCHIVED — Merged into Synthera-2

This workspace has been fully integrated into [/data/workspace/Synthera-2](../Synthera-2)
as of 2026-07-27. All development continues there.

DO NOT modify files here. Use Synthera-2 for all changes.
```

### Task 7.3: Git consolidation

- Synthera-2 gets a single git repo with all merged code
- Old workspace repos get a final commit with the archival notice
- GitHub: `tariqalagha1/synthera-discovery-engine` gets pushed the unified v2.0

---

## PHASE 8 — Verification Gates

### Gate 8.1: Import integrity

```bash
cd /data/workspace/Synthera-2
python -c "from synthera.acquisition.drivers import BrowserDriver; print('OK')"
python -c "from synthera.guard.prompt_guard import PromptGuard; print('OK')"
python -c "from synthera.chain.finding_node import FindingNode; print('OK')"
python -c "from synthera.governance.chain_gate import ChainAuthorizationGate; print('OK')"
python -c "from synthera.delivery.api.main import app; print('OK')"
python -c "from synthera.enterprise.committee import CommitteeService; print('OK')"
python -c "from synthera.shared.models.common_enums import ConfidenceLevel; print('OK')"
# ... for ALL top-level public APIs
```

### Gate 8.2: Full test suite

```bash
cd /data/workspace/Synthera-2
pip install -e ".[dev]"
python -m pytest tests/ -v --tb=short 2>&1 | tail -30
```
Expected: All tests pass or have documented skip reasons.

### Gate 8.3: End-to-end pipeline

```bash
cd /data/workspace/Synthera-2
python -c "
from synthera.workflow import build_workflow
from langgraph.checkpoint.memory import MemorySaver
wf = build_workflow()
app = wf.compile(checkpointer=MemorySaver())
# Run a minimal discovery pipeline
result = app.invoke({...}, {'configurable': {'thread_id': 'e2e-test'}})
print('Pipeline complete:', len(result['scientific_state'].candidate_pool), 'candidates')
"
```

### Gate 8.4: No external workspace imports

```bash
# Must return ZERO results
rg "from hscraper\.|import hscraper" /data/workspace/Synthera-2/src/ && echo "FAIL: hscraper imports found" || echo "PASS: no hscraper imports"
rg "from guard\.|from scan\.|from chain\.|from mine\.|from govern\.|from deliver\." /data/workspace/Synthera-2/src/ && echo "FAIL: vision-alfa bare imports found" || echo "PASS: no bare vision-alfa imports"
rg "from mycelium\.|from aisp\.aisp|from skill_detonate\." /data/workspace/Synthera-2/src/ && echo "FAIL: Atlas imports found" || echo "PASS: no Atlas imports"
```

---

## Risks & Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Import rewrites miss nested references | Runtime ImportError | Gate 8.4 catches all; Phase 0 audit is exhaustive |
| Pydantic model version conflicts | ValidationError at runtime | Phase 2 unifies all shared types BEFORE any migration |
| H-Scraper's async deps (aiohttp, asyncpg) conflict with Synthera's sync design | Mixed async/sync in same module | H-Scraper modules keep async; Synthera workflow calls them via `asyncio.run()` in LangGraph nodes |
| Playwright not installed on system | BrowserDriver init fails | Phase 4.3 adds playwright install to setup |
| vision-alfa/Atlas finding node duplication causes ambiguity | Two different FindingNode classes | Phase 2.3 picks the canonical; the other is deleted |
| Test explosion — 400+ tests, some flaky | CI reliability | Phase 6 runs tests in waves; flaky tests marked `@pytest.mark.skip` with tracking issues |
| Synthera's existing tests break from import changes | Regression | Synthera's own modules are preserved; only imports they reference externally get rewritten |

---

## Execution Order (Summary)

1. **Phase 0**: Audit imports, shared types, dependencies (read-only, no file changes)
2. **Phase 2**: Unify shared types (ConfidenceLevel, RiskLevel, FindingNode, evidence types, job types) — create canonical modules in Synthera-2
3. **Phase 3A**: Migrate H-Scraper modules (largest wave, ~280 files)
4. **Phase 3B**: Migrate vision-alfa modules (~167 files)
5. **Phase 3C**: Migrate Atlas modules (~50 files from AISP + mycelium)
6. **Phase 4**: Single pyproject.toml, install deps, playwright setup
7. **Phase 3D**: Synthera internal reconciliation, archive Discovery-Engine
8. **Phase 6**: Test consolidation and rewrite
9. **Phase 5**: Data flow wiring (acquisition → data plane → committee → delivery)
10. **Phase 8**: Verification gates (imports, tests, e2e, no external refs)
11. **Phase 7**: Documentation and git consolidation

**Estimated effort**: 3-4 days of focused execution. Phases 3A-3C are mechanical (copy + sed), Phases 2 and 5 are architectural (require judgment).

---

## Open Questions for Tariq

1. **Atlas Skill Detonate**: The README says "Engine: Frozen." Do we pull its internals (plugins, modules, adapters) or leave it as a standalone certified component? My recommendation: leave it out — it's a separate certified product. Pull only AISP (API) and mycelium (orchestration).

2. **H-Scraper backend/ directory**: There's a parallel `backend/app/` structure (FastAPI, Celery workers, storage). Do we pull the backend code too, or just the `hscraper/` package? My recommendation: pull `hscraper/` (the Python package) and the `backend/app/hermes_runtime/`. Leave the separate FastAPI app — Synthera's delivery API (from Atlas AISP) replaces H-Scraper's backend.

3. **Celery/Redis dependency**: H-Scraper uses Celery+Redis for task queues. Do we need this in Synthera, or can we replace with LangGraph's built-in checkpointing + background tasks? My recommendation: keep the Celery dependency but make it optional — Synthera's LangGraph workflow is the primary execution engine. Celery is for long-running acquisition jobs only.

4. **Test count target**: The merged codebase will have ~400-500 tests. Some will inevitably break during migration. What's the acceptable pass rate for Phase 8? 95%+ with documented skip reasons for the rest?

5. **GitHub repo name**: After unification, do we keep `synthera-discovery-engine` or rename to just `synthera` to reflect the broader scope?
