# SYN-INT-005 — Revised Phase 1–2 Execution Plan: Durable Native Runtime

> **Status:** PLAN — Awaiting execution approval
> **Date:** 2026-07-28
> **Based on:** Source-code inspection of 268 Synthera modules, all state enums, SQLiteGraphRepository (967 lines), workflow.py (1,349 lines), orchestration engine, and 5 Phase 5 subsystems
> **Constraint:** Do not implement code. Produce plan artifacts only.

---

## PART 1 — CORRECTED DIAGNOSIS

The previous diagnosis "the gap is unwired architecture, not missing architecture" was **too broad**. Each subsystem has a different root cause.

### Classification Table

| Subsystem | Classification | Source Evidence | What Prevents Production Certification |
|---|---|---|---|
| **workflow.py** (LangGraph) | EXISTS_BUT_UNWIRED | `src/synthera/workflow.py` (1,349 lines): 28-node LangGraph workflow with `StageRouter`, `GateEvaluator`, `PolicyEngine`, `HumanReviewRouter`, `LifecycleStage` state machine, `FORWARD_FLOW`, `TERMINAL_STATES`, `ALLOWED_TRANSITIONS`. LangGraph `MemorySaver` checkpointing. | SYN-INT-004 bypassed it entirely. LangGraph `MemorySaver` is in-memory — lost on process exit. No durable checkpoint persistence. But the workflow IS the canonical runtime entry point. |
| **OrchestrationEngine** | EXISTS_BUT_NON_DURABLE | `orchestration/orchestration_engine.py:42-360`: `StateTracker`, `CheckpointManager`, `RetryManager`, `FailureIsolator`, `WaveScheduler`, `WaveExecutor`, `ArtifactRouter`. All instantiated, all functional. | Every component is in-memory: `self._checkpoints: dict = {}`, `self._missions: dict = {}`, `self._audit_log: list[dict] = []`. No file I/O. Lost on process exit. |
| **StateTracker** | EXISTS_BUT_NON_DURABLE | `orchestration/execution_support.py:26-198`: `_missions: dict`, `_package_states: dict` | In-memory only. No reconstruction from disk. |
| **MissionExecutionState** | EXISTS_BUT_INCOMPLETE | `orchestration/orchestration_types.py:39-47`: 7 states (PLANNED, EXECUTING, WAVE_IN_PROGRESS, WAVE_COMPLETE, COMMITTEE_PENDING, COMPLETED, FAILED, PAUSED). NO transition table defined in orchestration_types. | Missing: RECEIVED, VALIDATED, AUTHORIZED, QUEUED, LEASED, CHECKPOINTED, PAUSED, RESUMING, AWAITING_VALIDATION, FAILED_RETRYABLE, FAILED_FINAL, CANCELLED. No `ALLOWED_TRANSITIONS` specific to mission lifecycle. |
| **CheckpointManager** | EXISTS_BUT_NON_DURABLE | `execution_support.py:198-280`: `_checkpoints: dict = {}` — in-memory. `create_checkpoint()` computes SHA-256 hash but doesn't write to disk. | No file persistence. Cannot survive process restart. |
| **RetryManager** | EXISTS_BUT_UNWIRED | `execution_support.py`: exponential backoff, max retry configuration. | Never called by SYN-INT-004 or workflow.py. |
| **FailureIsolator** | EXISTS_BUT_UNWIRED | `execution_support.py`: classifies failures, isolates packages. | Never called. |
| **WaveScheduler** | EXISTS_BUT_UNWIRED | `orchestration/scheduler.py`: dependency-based wave scheduling. | Never exercised in production path. |
| **WaveExecutor** | EXISTS_BUT_UNWIRED | `orchestration/executor.py`: parallel execution with timeout and progress tracking. Uses `concurrent.futures`. | Never exercised. No worker pool, no process isolation. |
| **ArtifactRouter** | EXISTS_BUT_UNWIRED | `orchestration/artifact_router.py` | Never called by workflow.py. |
| **MiningJobManager** | EXISTS_BUT_DUPLICATED | `mining/mining_job.py` (876 lines): 5-phase pipeline, `MiningJob`, `MiningJobStatus` (13 states), `MiningResult`. Has its OWN lifecycle separate from `MissionExecutionState` and `LifecycleStage`. | Duplicates mission lifecycle. Not wired to workflow.py. |
| **SQLiteGraphRepository** | EXISTS_AND_PRODUCTION_READY | `mining/sqlite_graph_repository.py` (967 lines): 3 tables (graph_nodes, graph_edges, graph_audit), tenant+job indexes, optimistic locking, WAL mode, atomic transactions, duplicate protection, audit chain with `previous_hash`, schema versioning. **The only subsystem with proven durable persistence.** | Limited to graph nodes/edges/audit. Cannot store evidence, votes, missions, jobs, checkpoints, or reports. Scope is deliberately narrow. |
| **PersistentRelationshipGraph** | EXISTS_BUT_UNWIRED | `mining/persistent_graph.py` (340 lines): Write-through to SQLiteGraphRepository. Load-on-start. Optimistic locking. | SYN-INT-004 used `FindingsGraph` (in-memory) instead. Not called by workflow.py. |
| **EvidenceRegistry** | EXISTS_BUT_NON_DURABLE | `registries/evidence_registry.py` (446 lines): `_entries: dict = {}` — in-memory. `ingest_evidence()` writes to RAM only. | No persistence. Lost on process exit. |
| **CommitteeService** | EXISTS_BUT_NON_DURABLE | `committee/committee_service.py`: `_audit_log: list[dict] = []` — in-memory. Votes cast in RAM only. | No persistence. Cannot reconstruct votes after restart. |
| **TransparencyService** | EXISTS_BUT_NON_DURABLE | `transparency/transparency_service.py`: DTL package computed in-memory. | No persistence. Gate result lost on exit. |
| **ChainAuthorizationGate** | EXISTS_BUT_UNWIRED | `findings/chain_authorization_gate.py` (769 lines): 15 gates (GATE_01 through GATE_15). `pre_execution_check()`. `PreExecutionStatus` with 4 values. | SYN-INT-004 bypassed it. Workflow.py doesn't call it. |
| **DuplicateDetector** | EXISTS_BUT_NON_DURABLE | `findings/duplicate_detector.py` (489 lines): SHA-256 fingerprints, 6 similarity classes. | In-memory fingerprint registry. Lost on restart. No cross-session dedup. |
| **EventStore** | EXISTS_BUT_NON_DURABLE | `findings/event_store.py` (376 lines): 17 event types, ancestor/descendant lineage. | In-memory dataclass store. No file persistence. |
| **FindingChainCoordinator** | EXISTS_BUT_UNWIRED | `findings/finding_chain_coordinator.py`: register_finding → generate_hypotheses → request_authorization → execute → update_graph. | Bypassed by SYN-INT-004. Not called by workflow.py. |
| **ROICalculator** | EXISTS_AND_PRODUCTION_READY | `commercial/roi_calculator.py`: calculate_roi() with NPV/IRR computation. | Stateless computation. No persistence needed. |
| **PlanningService** | EXISTS_BUT_NON_DURABLE | `planning/planning_service.py`: `plan_mission()` returns manifest. | In-memory. Manifest lost on exit. |
| **ConstitutionalService** | EXISTS_AND_PRODUCTION_READY | `constitution/constitution_modules.py`: `encode_mission_dna()`, `audit_organization()`. | Stateless — encodes DNA into mission string. No persistence needed. |
| **ReportService** | EXISTS_BUT_NON_DURABLE | `reports/report_service.py`: `generate_report()` returns dict with `report_id`. | Report content in-memory. No file output unless explicitly called. |

### Summary

| Category | Count | Subsystems |
|---|---|---|
| EXISTS_AND_PRODUCTION_READY | 3 | SQLiteGraphRepository, ROICalculator, ConstitutionalService |
| EXISTS_BUT_UNWIRED | 9 | workflow.py, RetryManager, FailureIsolator, WaveScheduler, WaveExecutor, ArtifactRouter, PersistentRelationshipGraph, ChainAuthorizationGate, FindingChainCoordinator |
| EXISTS_BUT_NON_DURABLE | 9 | OrchestrationEngine, StateTracker, CheckpointManager, EvidenceRegistry, CommitteeService, TransparencyService, DuplicateDetector, EventStore, PlanningService, ReportService |
| EXISTS_BUT_INCOMPLETE | 1 | MissionExecutionState (missing 9 required states) |
| EXISTS_BUT_DUPLICATED | 1 | MiningJobManager (own lifecycle separate from canonical) |
| MISSING | 5 | MissionStore, JobStore, CheckpointStore, EvidenceLedger, AuditJournal (durable versions) |
| RETIRE | 0 | — |

---

## PART 2 — RUNTIME ENTRY POINTS

### Actual production runtime: `workflow.py`

**File:** `src/synthera/workflow.py` (1,349 lines)

**Entry point:** `build_workflow()` → returns compiled LangGraph `StateGraph`

The workflow has 28 nodes implementing the full `LifecycleStage` pipeline:
```
INTAKE → NORMALIZATION → DISCOVERY (TDC/TxGNN/DeepChem/literature/ethnomedicine/rwe/serendipity/omics/mechanism/translational) → EVIDENCE_REVIEW → MECHANISM_VALIDATION → EXPERIMENTAL_READINESS → TRANSLATIONAL_REVIEW → RANKING → SCIENTIFIC_REVIEW → GO → COMPLETE
```

Each transition passes through `GateEvaluator` which checks `GATE_BINDING` (entry/exit gates per stage). The workflow uses LangGraph `MemorySaver` for checkpointing (in-memory).

### What SYN-INT-004 did vs. what the real runtime does

| Phase | SYN-INT-004 | Real Runtime (workflow.py) |
|---|---|---|
| Intake | Hardcoded string assignment | `intake_node()` → validates input, normalizes entities |
| Validation | Direct `ConstitutionalService()` call | `GateEvaluator` with `QG-01` gate |
| Planning | Direct `PlanningService()` call | `normalization_node()` → `StageRouter` |
| Discovery | Hardcoded evidence records | 10 parallel data plane connectors with `DomainQualityCheck` |
| Committee | Direct `CommitteeService()` with hardcoded votes | `GateEvaluator` → `HumanReviewRouter` |
| DTL | Direct `TransparencyService()` call | `GateEvaluator` with `QG-07` gate |

**SYN-INT-004 was a bypass. workflow.py is the canonical runtime.**

### Runtime breaks (call graph gaps)

The workflow.py has these gaps in the current code:

| Missing Connection | Why |
|---|---|
| workflow.py → `FindingChainCoordinator` | Workflow doesn't call the coordinator after evidence production |
| workflow.py → `ChainAuthorizationGate` | 15 authorization gates are never invoked by any node |
| workflow.py → `EvidenceRegistry` | Evidence is produced in data plane nodes but not registered |
| workflow.py → `SQLiteGraphRepository` | Graph persistence engine exists but workflow uses in-memory `FindingsGraph` |
| workflow.py → `OrchestrationEngine` | Workflow has its own node sequencing; `OrchestrationEngine` is a parallel unused system |
| workflow.py → `CheckpointManager` | LangGraph `MemorySaver` checkpoints the graph state, but `CheckpointManager` in `OrchestrationEngine` is unused |
| `GateEvaluator` → durable persistence | Gate results computed in-memory, never persisted |

---

## PART 3 — COMPETING LIFECYCLE MODELS

### Inventory of ALL state enums found

| # | Enum | File | Values | Owner |
|---|---|---|---|---|
| 1 | `LifecycleStage` | `state/schema.py:47` | INTAKE, NORMALIZATION, DISCOVERY, EVIDENCE_REVIEW, MECHANISM_VALIDATION, EXPERIMENTAL_READINESS, TRANSLATIONAL_REVIEW, RANKING, SCIENTIFIC_REVIEW, GO, REVISE, HOLD, KILL, COMPLETE, POST_MARKET_MONITORING (15 states) | `workflow.py` + `control_plane/services.py` |
| 2 | `MissionExecutionState` | `orchestration/orchestration_types.py:39` | PLANNED, EXECUTING, WAVE_IN_PROGRESS, WAVE_COMPLETE, COMMITTEE_PENDING, COMPLETED, FAILED, PAUSED (7 states) | `OrchestrationEngine` |
| 3 | `MiningJobStatus` | `mining/mining_types.py:762` | PENDING, SOURCES_REGISTERED, INGESTING, PREPARING, EXTRACTING, RESOLVING, PATTERN_MINING, ENRICHING, VERIFYING, COMPLETED, FAILED, PAUSED, REQUIRES_REVIEW (13 states) | `MiningJobManager` |
| 4 | `PackageState` | `orchestration/orchestration_types.py:28` | PENDING, QUEUED, RUNNING, COMPLETED, FAILED, RETRYING, SKIPPED, BLOCKED (8 states) | `OrchestrationEngine` (per-package) |
| 5 | `HypothesisStatus` | `findings/finding_types.py` | PROPOSED through TERMINATED (23 states) | `FindingsGraph` |
| 6 | `PreExecutionStatus` | `findings/finding_types.py` | READY_TO_EXECUTE, READY_TO_EXECUTE_CONDITIONALLY, REQUIRES_CORRECTION_BEFORE_EXECUTION, BLOCKED (4 states) | `ChainAuthorizationGate` |
| 7 | `ClaimStatus` | `phase5/claim_types.py` | PROPOSED, EVIDENCE_ATTACHED, CONTESTED, UNRESOLVED, SUPPORTED, REFUTED, SUPERSEDED, WITHDRAWN, INVALID (9 states) | Phase 5 claim registry |
| 8 | `OperationalState` | `phase5/resilience_types.py` | INITIALIZED, RUNNING, DEGRADED, PAUSED, RETRY_PENDING, RECOVERING, COMPLETED, FAILED (8 states) | Phase 5 resilience controller |
| 9 | `ReviewState` | `review_queue/types.py` | NEW, ASSIGNED, IN_REVIEW, WAITING_FOR_INPUT, ESCALATED, COMPLETED, REJECTED (7 states) | `ReviewQueueService` |
| 10 | `CommitteeDecision` | `committee/committee_types.py` | APPROVE, APPROVE_WITH_RESERVATIONS, REQUIRE_MORE_EVIDENCE, REJECT, ESCALATE (5 values) | `CommitteeService` |

### Transition tables found

| # | Transition Table | File | Scope |
|---|---|---|---|
| 1 | `ALLOWED_TRANSITIONS` | `state/state_machine.py:5` | `LifecycleStage` transitions |
| 2 | `FORWARD_FLOW` | `state/state_machine.py` | Forward-only flow path |
| 3 | `TERMINAL_STATES` | `state/state_machine.py` | Terminal states set |
| 4 | `KILL_CONDITIONS` | `state/state_machine.py` | Conditions for KILL transition |
| 5 | `GATE_BINDING` | `control_plane/services.py` | Entry/exit gates per `LifecycleStage` |
| 6 | `ALLOWED_TRANSITIONS` | `phase5/claim_rules.py:45` | `ClaimStatus` transitions |
| 7 | `ALLOWED_TRANSITIONS` | `phase5/resilience_controller.py:14` | `OperationalState` transitions |
| 8 | `ALLOWED_TRANSITIONS` | `review_queue/types.py:28` | `ReviewState` transitions |

### Authoritative Lifecycle Design

**Canonical owner:** `workflow.py` via `LifecycleStage` (already defined in `state/schema.py`). The `MissionExecutionState` and `MiningJobStatus` are DUPLICATE lifecycle models that must be RETIRED.

**Extended `LifecycleStage` for durable execution:**

```
RECEIVED → VALIDATED → AUTHORIZED → PLANNED → QUEUED → LEASED →
EXECUTING → CHECKPOINTED → (loop back to EXECUTING) →
AWAITING_VALIDATION → COMPLETED

Alternate paths:
  Any → PAUSED → RESUMING → (previous state)
  EXECUTING → FAILED_RETRYABLE → QUEUED (retry)
  FAILED_RETRYABLE → FAILED_FINAL (retry exhaustion)
  Any pre-COMPLETED → CANCELLED (explicit cancel)
  Any → FAILED_FINAL (irrecoverable error)
```

**Transition table for `LifecycleStage` v2:**

```
RECEIVED           → VALIDATED, FAILED_FINAL, CANCELLED
VALIDATED          → AUTHORIZED, FAILED_FINAL, CANCELLED
AUTHORIZED         → PLANNED, FAILED_FINAL, CANCELLED
PLANNED            → QUEUED, FAILED_FINAL, CANCELLED
QUEUED             → LEASED, CANCELLED, TIMED_OUT
LEASED             → EXECUTING, CANCELLED, TIMED_OUT
EXECUTING          → CHECKPOINTED, PAUSED, FAILED_RETRYABLE, FAILED_FINAL, CANCELLED
CHECKPOINTED       → EXECUTING, AWAITING_VALIDATION, FAILED_RETRYABLE, CANCELLED
PAUSED             → RESUMING, CANCELLED
RESUMING           → EXECUTING (previous state), CANCELLED
AWAITING_VALIDATION → COMPLETED, FAILED_RETRYABLE
FAILED_RETRYABLE   → QUEUED, FAILED_FINAL
COMPLETED          → (terminal)
FAILED_FINAL       → (terminal)
CANCELLED          → (terminal)
TIMED_OUT          → QUEUED, FAILED_FINAL
```

**Actor per transition:**

| Transition | Actor |
|---|---|
| RECEIVED → VALIDATED | `GateEvaluator` (QG-01) |
| VALIDATED → AUTHORIZED | `PolicyEngine` |
| AUTHORIZED → PLANNED | `PlanningService` |
| PLANNED → QUEUED | `StageRouter` |
| QUEUED → LEASED | `JobQueue` (ExecutionBackend) |
| LEASED → EXECUTING | Worker |
| EXECUTING → CHECKPOINTED | `CheckpointManager` |
| CHECKPOINTED → AWAITING_VALIDATION | `GateEvaluator` (QG-07) |
| AWAITING_VALIDATION → COMPLETED | `ResultValidator` |
| Any → PAUSED | Human via `HumanReviewRouter` |
| Any → CANCELLED | Human or `PolicyEngine` |
| EXECUTING → FAILED_RETRYABLE | `RetryManager` |
| FAILED_RETRYABLE → QUEUED | `RetryManager` (backoff schedule) |
| FAILED_RETRYABLE → FAILED_FINAL | `RetryManager` (exhaustion) |

---

## PART 4 — DURABLE RUNTIME BOUNDARY

### SQLiteGraphRepository CAN be the foundation

The repository already has:
- Atomic transactions with rollback
- Tenant isolation via compound indexes
- Job isolation
- Optimistic locking (version column)
- Audit chain with `previous_hash`
- Schema versioning
- WAL recovery
- Thread safety

**What it CANNOT do:** Store evidence records, committee votes, mission state, job leases, checkpoints, or reports. It is scoped to graph nodes/edges only.

### Design: Expand SQLiteGraphRepository into RuntimeStore

Rather than creating 6 separate persistence engines, extend the existing durable pattern:

```
RuntimeStore (expands SQLiteGraphRepository schema)
├── missions          — Mission identity, state, version, request hash
├── jobs              — Job identity, state, lease, dependencies
├── checkpoints       — Mission ID, job ID, sequence, serialized state, hash
├── graph_nodes       — EXISTING
├── graph_edges       — EXISTING
├── graph_audit       — EXISTING
├── evidence          — Evidence identity, source, content hash, provenance
├── committee_votes   — Mission ID, role, vote, rationale, confidence
├── dtl_decisions     — Mission ID, gate result, provenance sources
├── reports           — Report identity, type, content, hash
├── audit_journal     — Append-only events with hash chain
└── schema_version    — EXISTING (extend)
```

**New tables:**

```sql
CREATE TABLE missions (
    mission_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    request_hash TEXT NOT NULL,
    state TEXT NOT NULL,
    state_version INTEGER NOT NULL DEFAULT 1,
    authorization TEXT NOT NULL DEFAULT '',
    retry_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT '',
    completed_at TEXT NOT NULL DEFAULT '',
    result_ref TEXT NOT NULL DEFAULT ''
);

CREATE TABLE jobs (
    job_id TEXT PRIMARY KEY,
    mission_id TEXT NOT NULL,
    job_type TEXT NOT NULL,
    state TEXT NOT NULL,
    lease_owner TEXT NOT NULL DEFAULT '',
    lease_expires_at TEXT NOT NULL DEFAULT '',
    attempts INTEGER NOT NULL DEFAULT 0,
    max_attempts INTEGER NOT NULL DEFAULT 3,
    checkpoint_ref TEXT NOT NULL DEFAULT '',
    result_ref TEXT NOT NULL DEFAULT '',
    error_json TEXT NOT NULL DEFAULT '{}',
    idempotency_key TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT ''
);

CREATE TABLE checkpoints (
    checkpoint_id TEXT PRIMARY KEY,
    mission_id TEXT NOT NULL,
    job_id TEXT NOT NULL,
    sequence INTEGER NOT NULL,
    state_blob TEXT NOT NULL,
    state_hash TEXT NOT NULL,
    parent_checkpoint_id TEXT NOT NULL DEFAULT '',
    runtime_version TEXT NOT NULL DEFAULT '',
    schema_version INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE evidence_records (
    evidence_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    mission_id TEXT NOT NULL,
    source_uri TEXT NOT NULL DEFAULT '',
    content_hash TEXT NOT NULL,
    normalized_content TEXT NOT NULL DEFAULT '',
    provenance_json TEXT NOT NULL DEFAULT '{}',
    verification_status TEXT NOT NULL DEFAULT 'UNVERIFIED',
    acquired_at TEXT NOT NULL,
    lineage_ref TEXT NOT NULL DEFAULT ''
);

CREATE TABLE committee_votes (
    vote_id TEXT PRIMARY KEY,
    mission_id TEXT NOT NULL,
    role TEXT NOT NULL,
    vote TEXT NOT NULL,
    rationale TEXT NOT NULL DEFAULT '',
    confidence TEXT NOT NULL DEFAULT '',
    cast_at TEXT NOT NULL
);

CREATE TABLE audit_journal (
    event_id TEXT PRIMARY KEY,
    previous_hash TEXT NOT NULL,
    event_hash TEXT NOT NULL,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    tenant_id TEXT NOT NULL,
    mission_id TEXT NOT NULL,
    job_id TEXT NOT NULL DEFAULT '',
    payload_json TEXT NOT NULL DEFAULT '{}',
    outcome TEXT NOT NULL DEFAULT '',
    timestamp TEXT NOT NULL
);
```

**Indexes:** tenant_id on all tenant-scoped tables. mission_id on mission-scoped tables. Compound indexes for (tenant_id, mission_id) where both apply.

**WAL mode:** Already configured in `SQLiteGraphRepository.__init__`. Extended to all new tables.

**Why PostgreSQL is NOT required for Phase 1-2:** SQLite with WAL supports concurrent readers + single writer. Worker pool is single-process in Phase 2 (InProcessBackend). PostgreSQL becomes necessary in Phase 8 (multi-process delivery API). SQLite is the correct Phase 1-2 persistence engine.

---

## PART 5 — SQLiteGraphRepository CAPABILITY AND LIMITATION REPORT

### Capabilities (verified from source)

| Capability | Evidence |
|---|---|
| Atomic transactions | `conn.execute("BEGIN IMMEDIATE")` + `conn.commit()` / `conn.rollback()` |
| Tenant isolation | `WHERE tenant_id = ?` on every query; `TenantIsolationError` on cross-tenant writes |
| Job isolation | `WHERE job_id = ?` on every query |
| Optimistic locking | `version` column incremented on update; `WHERE version = ?` in UPDATE; raises `OptimisticLockError` |
| Audit chain | `graph_audit` table with `previous_hash` linking events |
| Duplicate prevention | PRIMARY KEY on node_id/edge_id; raises `DuplicateNodeError`/`DuplicateEdgeError` |
| WAL recovery | `PRAGMA journal_mode=WAL` — survives process crash |
| Schema versioning | `graph_schema_version` table with migration tracking |
| Graph reconstruction | `load_all_nodes()`, `load_all_edges()`, `load_audit_events()` rebuild in-memory state |
| Concurrent readers | WAL mode enables concurrent reads during writes |
| Thread safety | `threading.Lock` + SQLite serialized threading mode |

### Limitations

| Limitation | Impact | Mitigation |
|---|---|---|
| Single writer (SQLite limitation) | Only one writer at a time. Multi-worker writes queue. | Acceptable for Phase 1-2 InProcessBackend. Phase 8 requires PostgreSQL for multi-process API. |
| No row-level security (SQLite limitation) | Tenant isolation enforced in application code, not at database level | Application-level enforcement with `WHERE tenant_id = ?` on every query. Sufficient for single-tenant-per-database deployment. |
| WAL ≠ checkpoint recovery | WAL recovers committed transactions after crash. Does NOT un-commit a partially-written mission. Application-level checkpoint recovery is separate. | Checkpoint table stores serialized state_blob. Recovery reads latest checkpoint and resumes. |
| No built-in replication | Single SQLite file. No distributed reads. | Acceptable for Phase 1-2. Phase 8 migrates to PostgreSQL for API deployment. |
| Schema migrations are manual | `ALTER TABLE` must be written explicitly | Alembic integration planned for Phase 8. Manual migrations acceptable for Phase 1-2. |

---

## PART 6 — CANONICAL CONTRACT RECONCILIATION

### Contract Map (existing models → canonical)

| Canonical Contract | Existing Models | Conflict | Action |
|---|---|---|---|
| **MissionRequest** | `state/schema.py::WorkflowState` (Pydantic) | Naming: `WorkflowState` vs `MissionRequest` | ADAPT: rename `WorkflowState` → `MissionRequest` in Phase 2 |
| **MissionRecord** | `orchestration/orchestration_types.py::MissionExecutionRecord` (dataclass) | In-memory dataclass; no persistence fields | ADAPT: add `tenant_id`, `request_hash`, `state_version`, `retry_count` |
| **MissionStateTransition** | `state/state_machine.py::ALLOWED_TRANSITIONS` (dict) | Different state enum (`LifecycleStage` vs proposed) | ADAPT: extend `LifecycleStage` with new states per Part 3 |
| **JobContract** | `mining/mining_types.py::MiningJob` (dataclass) | `MiningJob` is mining-specific, not general | REIMPLEMENT: new `JobContract` with general fields |
| **JobRecord** | `mining/mining_types.py::MiningJob` (same dataclass) | Same | REIMPLEMENT |
| **WorkerLease** | `orchestration/orchestration_types.py` — not separately modeled | Missing contract | CREATE new contract |
| **CheckpointRecord** | `orchestration/orchestration_types.py::ExecutionCheckpoint` (dataclass) | In-memory only; no persistence fields | ADAPT: add `checkpoint_id`, `mission_id`, `job_id`, `parent_checkpoint_id`, `runtime_version` |
| **EvidenceRecord** | `registries/registry_types.py::RegistryEntry` (dataclass) | Different field names | ADAPT: rename `RegistryEntry` → `EvidenceRecord`, unify fields |
| **FindingRecord** | `findings/finding_types.py::FindingNode` (dataclass, 38 fields) | Already canonical — richest model | ADOPT as-is; retire duplicate models from vision-alfa/Atlas |
| **HypothesisRecord** | `findings/finding_types.py::ChainHypothesis` (dataclass, 34 fields) | Already canonical | ADOPT as-is |
| **AuthorizationDecision** | `findings/chain_authorization_gate.py` — returns `PreExecutionStatus` | Decision vs status confusion | CREATE new `AuthorizationDecision` with gate results per gate |
| **CommitteeVote** | `committee/committee_types.py` — vote returned as committee recommendation | Votes not persisted individually | CREATE new `CommitteeVote` contract for per-vote persistence |
| **TransparencyDecision** | `transparency/transparency_types.py` — `TransparencyPackage` | Already good | ADOPT with persistence fields |
| **AuditEvent** | `orchestration/orchestration_types.py::OrchestrationEvent`, `phase5/resilience_types.py::StateEvent` | TWO competing audit event models | UNIFY into one `AuditEvent` with hash chain |
| **ArtifactRecord** | `orchestration/orchestration_types.py::ArtifactRef` | Needs report/content fields | ADAPT |
| **ValidationResult** | `execution_support.py` — `ResultValidator` returns decision | Good | ADOPT |
| **CommercialAssessment** | `commercial/roi_calculator.py` — returns dict | No typed model | CREATE new Pydantic model |
| **ExecutionResult** | `orchestration/orchestration_types.py::PackageExecutionRecord` | Package-scoped, not mission-scoped | ADAPT |
| **TenantContext** | `enterprise/tenant.py::TenantService` | Dataclass, no context propagation | ADAPT |
| **StoredNode** | `mining/graph_repository.py::StoredNode` (dataclass) | Already persisted in SQLite | ADOPT — compatible with `FindingNode` |
| **StoredEdge** | `mining/graph_repository.py::StoredEdge` (dataclass) | Already persisted in SQLite | ADOPT — compatible with `FindingEdge` |

### Retirement Plan

| Model to Retire | Phase | Replacement |
|---|---|---|
| `MissionExecutionState` (7 states) | Phase 2 | Extended `LifecycleStage` (17 states) |
| `MiningJobStatus` (13 states) | Phase 2 | `JobState` within `LifecycleStage` |
| `MiningJob` dataclass | Phase 2 | `JobContract` + `JobRecord` |
| `OrchestrationEvent` | Phase 2 | Unified `AuditEvent` |
| `StateEvent` | Phase 2 | Unified `AuditEvent` |
| `RegistryEntry` | Phase 3 | `EvidenceRecord` |
| `PackageState` | Phase 2 | Absorbed into `JobState` |

---

## PART 7 — EXECUTION BACKEND SELECTION

### Comparison

| Approach | Durability | Checkpoints | Retries | Pause/Resume | Recovery | Idempotency | Complexity | Tenant Isolation | Deployment | Native? |
|---|---|---|---|---|---|---|---|---|---|---|
| **In-Process (current)** | ❌ None | ❌ MemorySaver | ❌ None | ❌ None | ❌ None | ❌ None | LOW | ❌ None | Zero | ✅ Yes |
| **SQLite-backed Worker Queue** | ✅ WAL | ✅ SQLite | ✅ Backoff | ✅ State column | ✅ WAL | ✅ UNIQUE | LOW | ✅ WHERE clause | SQLite file | ✅ Yes |
| **Celery + Redis** | ✅ Redis | ❌ External | ✅ Built-in | ❌ Limited | ✅ Worker restart | ⚠️ task_id | HIGH | ❌ None | Redis + Celery workers | ❌ External deps |
| **Celery + DB Broker** | ✅ DB | ❌ External | ✅ Built-in | ❌ Limited | ✅ Worker restart | ⚠️ task_id | HIGH | ❌ None | DB + Celery workers | ❌ External deps |
| **Atlas Mycelium (reimplemented)** | ✅ JSON files | ✅ fcntl-locked | ✅ Two-phase | ✅ Yes | ✅ Abandoned recovery | ✅ idempotency_key | MEDIUM | ✅ tenant_id | File-based | ✅ Yes (native reimpl) |
| **SQLite + Lease-based Workers** | ✅ WAL | ✅ SQLite | ✅ DB-backed | ✅ State column | ✅ Lease expiry | ✅ UNIQUE | MEDIUM | ✅ WHERE clause | SQLite file | ✅ Yes |

### Recommendation: SQLite + Lease-based Workers (Hybrid)

Combine the existing `SQLiteGraphRepository` pattern with a lightweight lease-based worker model reimplemented from Atlas mycelium's proven design:

1. **Job queue in SQLite:** `jobs` table with `state` column, `lease_owner`, `lease_expires_at`
2. **Lease-based assignment:** Worker polls `WHERE state = 'QUEUED' AND lease_expires_at < now`. Acquires lease with optimistic locking.
3. **Abandoned recovery:** `SELECT WHERE state = 'EXECUTING' AND lease_expires_at < now` → `FAILED_RETRYABLE` → `QUEUED`
4. **Checkpoints in SQLite:** `checkpoints` table with `state_blob`, `state_hash`
5. **Idempotency:** `UNIQUE(idempotency_key)` on jobs table
6. **Single process in Phase 2:** InProcessBackend = main thread polling + `concurrent.futures` worker pool
7. **Multi-process in Phase 8:** DurableBackend = separate worker processes polling same SQLite file (WAL enables concurrent readers)

**Why not Celery/Redis:** Celery introduces Redis as an external dependency, lacks built-in tenant isolation, and its task model doesn't map cleanly to Synthera's mission→job→checkpoint hierarchy. The SQLite lease-based model is simpler, native (no external infrastructure), and sufficient for Phase 1-2 scale.

**Why not Atlas mycelium file-based:** The Atlas mycelium uses per-job JSON files with fcntl locking. SQLite provides better queryability (find all jobs for a mission, list checkpoints by mission) and atomic transactions across related entities (job + checkpoint + audit in one transaction).

---

## PART 8 — IDEMPOTENCY AND REPLAY PROTECTION

### Idempotency Key Format

```
{tenant_id}:{mission_id}:{operation_type}:{content_hash[:12]}
```

Example: `synthera-pharma:SYN-INT-004:evidence:3f8a9b2c1d4e`

### Scope per operation

| Operation | Idempotency Key | Storage | Uniqueness Constraint | Conflict Response | Retry Behavior |
|---|---|---|---|---|---|
| Mission creation | `{tenant_id}:{mission_id}:create` | `missions.idempotency_key` UNIQUE | Database constraint | Return existing mission (HTTP 200, not 201) | Idempotent — same mission returned |
| Job submission | `{tenant_id}:{mission_id}:job:{job_type}` | `jobs.idempotency_key` UNIQUE | Database constraint | Return existing job | Idempotent |
| Evidence ingestion | `{tenant_id}:{mission_id}:evidence:{content_hash}` | `evidence_records.content_hash` UNIQUE | Database constraint | Skip with log | Idempotent — no duplicate |
| Finding creation | `{tenant_id}:{mission_id}:finding:{finding_id}` | `graph_nodes.node_id` PRIMARY KEY | PK constraint | Raise `DuplicateNodeError` | Fail with typed error |
| Edge creation | `{tenant_id}:{edge_id}` | `graph_edges.edge_id` PRIMARY KEY | PK constraint | Raise `DuplicateEdgeError` | Fail with typed error |
| Committee vote | `{tenant_id}:{mission_id}:vote:{role}` | `committee_votes` UNIQUE(mission_id, role) | DB constraint | Return existing vote | Idempotent |
| Checkpoint creation | `{tenant_id}:{mission_id}:checkpoint:{sequence}` | `checkpoints` UNIQUE(mission_id, sequence) | DB constraint | Return existing checkpoint | Idempotent |
| Report generation | `{tenant_id}:{mission_id}:report:{report_type}` | `reports` UNIQUE(mission_id, report_type) | DB constraint | Return existing report | Idempotent |
| Completion event | `{tenant_id}:{mission_id}:complete` | `missions.state = 'COMPLETED'` check | State check | Reject if already COMPLETED | Fail with typed error |

---

## PART 9 — FAILURE AND RECOVERY MODEL

| Failure Scenario | State Before | Recovery Owner | Recovery Source | Resumed Operation | Duplication Prevention | Final State | Audit Event |
|---|---|---|---|---|---|---|---|
| Process killed during planning | `AUTHORIZED` | `StageRouter` on restart | `missions` table (state=AUTHORIZED) | Re-run `PlanningService` | Idempotency key on mission | `PLANNED` | `MISSION_PLANNING_RETRIED` |
| Worker killed during evidence acquisition | `EXECUTING` (lease expired) | `RecoveryScanner` | `jobs` table (state=EXECUTING, lease expired) | Mark `FAILED_RETRYABLE` → `QUEUED` → new worker | Idempotency key on job | `QUEUED` | `WORKER_LEASE_EXPIRED` |
| Database unavailable during checkpoint | `EXECUTING` | `RetryManager` | In-memory state | Retry checkpoint write with backoff | `checkpoints` UNIQUE(mission_id, sequence) | `CHECKPOINTED` | `CHECKPOINT_RETRIED` |
| Duplicate mission submission | `RECEIVED` | `GateEvaluator` | `missions` UNIQUE(tenant_id, mission_id) | Return existing mission | PK constraint | Existing state | `MISSION_DUPLICATE_REJECTED` |
| Checkpoint corruption | `CHECKPOINTED` | `RecoveryScanner` | `checkpoints.state_hash` verification | Load previous checkpoint, replay from there | Hash verification | Previous `CHECKPOINTED` | `CHECKPOINT_CORRUPTION_DETECTED` |
| Stale worker lease | `EXECUTING` (lease expired) | `RecoveryScanner` | `jobs.lease_expires_at < now` | Mark job `FAILED_RETRYABLE`, increment attempts | Idempotency key | `QUEUED` (retry) or `FAILED_FINAL` (exhaustion) | `WORKER_LEASE_EXPIRED` |
| Partially written report | `AWAITING_VALIDATION` | `ResultValidator` | `reports` table (incomplete row) | Re-generate report | Idempotency key | `COMPLETED` | `REPORT_REGENERATED` |
| Failure after graph update but before audit | `EXECUTING` | `RecoveryScanner` | `graph_audit` table (missing event) | Replay audit log from graph state | Audit table `previous_hash` chain | Consistent state | `AUDIT_GAP_REPAIRED` |
| Schema version mismatch | `RECEIVED` | `GateEvaluator` | `schema_version` table | Reject with typed error | N/A | `FAILED_FINAL` | `SCHEMA_VERSION_MISMATCH` |
| Invalid state transition | Any → invalid target | `StateMachine.validate_transition()` | `ALLOWED_TRANSITIONS` dict | Raise `InvalidTransitionError` | N/A | Current state unchanged | `INVALID_TRANSITION_ATTEMPTED` |
| Retry exhaustion | `FAILED_RETRYABLE` (attempts ≥ max) | `RetryManager` | `jobs.attempts >= max_attempts` | Transition to `FAILED_FINAL` | Attempt counter | `FAILED_FINAL` | `RETRY_EXHAUSTED` |

---

## PART 10 — REVISED PHASE 1 AND PHASE 2 EXECUTION PLAN

### Phase 1 — Canonical Contract Reconciliation

**Objective:** Create ONE canonical contract per runtime concept. Resolve all duplicates. Define persistence schemas.

**Task 1.1 — Model Conflict Inventory**

Files to CREATE: `src/synthera/shared/models/__init__.py` (empty, exports only)

Files to READ (no modification):
- `state/schema.py` — `WorkflowState`, `LifecycleStage`
- `orchestration/orchestration_types.py` — `MissionExecutionRecord`, `ExecutionCheckpoint`, `PackageState`, `MissionExecutionState`
- `mining/mining_types.py` — `MiningJob`, `MiningJobStatus`
- `findings/finding_types.py` — `FindingNode`, `FindingEdge`, `ChainHypothesis`
- `registries/registry_types.py` — `RegistryEntry`
- `committee/committee_types.py` — `CommitteeRole`, `VoteOption`, `ConfidenceLevel`
- `transparency/transparency_types.py` — `TransparencyPackage`
- `phase5/claim_types.py` — `ClaimStatus`
- `phase5/resilience_types.py` — `StateEvent`, `OperationalState`
- `review_queue/types.py` — `ReviewState`

**Task 1.2 — Create Canonical Contracts**

Files to CREATE (10 new files):
```
src/synthera/shared/models/
├── __init__.py              — exports all contracts
├── common_enums.py          — ConfidenceLevel, RiskLevel (unified)
├── mission.py               — MissionRequest, MissionRecord, MissionStateTransition
├── job.py                   — JobContract, JobRecord, WorkerLease
├── checkpoint.py            — CheckpointRecord
├── evidence.py              — EvidenceRecord, EvidenceSource
├── finding.py               — FindingRecord, RelationshipRecord, HypothesisRecord
├── authorization.py         — AuthorizationDecision, PreExecutionStatus
├── committee_vote.py        — CommitteeVote
├── transparency.py          — TransparencyDecision
├── audit_event.py           — AuditEvent (unified)
├── artifact.py              — ArtifactRecord
├── validation.py            — ValidationResult
├── commercial.py            — CommercialAssessment
├── execution.py             — ExecutionResult, FailureRecord
└── tenant.py                — TenantContext
```

Each contract is a new native Pydantic model. Zero imports from legacy workspaces. Each carries `schema_version: str = "1.0"`.

**Task 1.3 — Extend LifecycleStage**

File to MODIFY: `src/synthera/state/schema.py`

Add to `LifecycleStage` enum:
```python
RECEIVED = "RECEIVED"
VALIDATED = "VALIDATED"
AUTHORIZED = "AUTHORIZED"
QUEUED = "QUEUED"
LEASED = "LEASED"
CHECKPOINTED = "CHECKPOINTED"
PAUSED = "PAUSED"
RESUMING = "RESUMING"
AWAITING_VALIDATION = "AWAITING_VALIDATION"
FAILED_RETRYABLE = "FAILED_RETRYABLE"
FAILED_FINAL = "FAILED_FINAL"
CANCELLED = "CANCELLED"
TIMED_OUT = "TIMED_OUT"
```

Update `ALLOWED_TRANSITIONS` in `state/state_machine.py` with the full transition table from Part 3.

**Task 1.4 — Persistence Schema**

File to CREATE: `src/synthera/execution/schema.sql`

SQL DDL for: `missions`, `jobs`, `checkpoints`, `evidence_records`, `committee_votes`, `audit_journal`, `reports` tables. Extends existing `graph_nodes`, `graph_edges`, `graph_audit` from `SQLiteGraphRepository`.

**Task 1.5 — SQLiteGraphRepository Extension**

File to MODIFY: `src/synthera/enterprise/mining/sqlite_graph_repository.py`

Add: `SCHEMA_SQL_V2` with new table DDL. Add `initialize_v2()` for migration from V1. Add new methods: `insert_mission()`, `update_mission_state()`, `insert_job()`, `acquire_job_lease()`, `release_job_lease()`, `insert_checkpoint()`, `get_latest_checkpoint()`, `insert_evidence()`, `insert_vote()`, `append_audit_event()`.

**Task 1.6 — Retirement Deprecation Warnings**

Files to MODIFY (add deprecation warning):
- `orchestration/orchestration_types.py` — `MissionExecutionState` → emit `DeprecationWarning`, point to `synthera.state.schema.LifecycleStage`
- `mining/mining_types.py` — `MiningJobStatus` → emit `DeprecationWarning`, point to `JobState`

**Acceptance tests (Phase 1):**

| Test | What |
|---|---|
| `test_all_contracts_importable` | `from synthera.shared.models import *` succeeds |
| `test_no_legacy_imports` | Zero `from atlas`, `from hscraper`, `from vision_alfa` in any new file |
| `test_contract_roundtrip` | Every contract: `.model_dump()` → `.model_validate()` → identical |
| `test_schema_version` | Every contract has `schema_version = "1.0"` |
| `test_lifecycle_stage_values` | All 17 states present in `LifecycleStage` |
| `test_allowed_transitions` | Every transition in Part 3 validated |
| `test_invalid_transition_rejected` | `validate_transition(COMPLETED, EXECUTING)` returns False |
| `test_existing_imports_unbroken` | `from synthera.state.schema import LifecycleStage` still works |
| `test_deprecation_warnings` | `MissionExecutionState` emits `DeprecationWarning` |
| `test_sql_schema_valid` | `schema.sql` parses and creates tables in `:memory:` SQLite |
| `test_full_regression` | All 2,747 existing tests still pass |

---

### Phase 2 — Durable Native Runtime

**Objective:** Wire the canonical runtime. Make mission state durable. Implement ExecutionBackend.

**Task 2.1 — RuntimeStore (extends SQLiteGraphRepository)**

File to CREATE: `src/synthera/execution/runtime_store.py`

Wraps `SQLiteGraphRepository` with mission/job/checkpoint/evidence/audit operations. Thread-safe. WAL mode. Atomic transactions.

**Task 2.2 — ExecutionBackend ABC**

File to CREATE: `src/synthera/execution/backend.py`

```python
class ExecutionBackend(ABC):
    @abstractmethod
    def submit_mission(self, request: MissionRequest) -> MissionRecord: ...
    @abstractmethod
    def submit_job(self, contract: JobContract) -> JobRecord: ...
    @abstractmethod
    def acquire_lease(self, job_id: str, worker_id: str) -> bool: ...
    @abstractmethod
    def create_checkpoint(self, record: CheckpointRecord) -> CheckpointRecord: ...
    @abstractmethod
    def get_latest_checkpoint(self, mission_id: str) -> CheckpointRecord | None: ...
    @abstractmethod
    def transition_state(self, mission_id: str, target: LifecycleStage) -> MissionRecord: ...
    @abstractmethod
    def recover_abandoned_jobs(self) -> list[JobRecord]: ...
```

**Task 2.3 — InProcessBackend**

File to CREATE: `src/synthera/execution/in_process.py`

Implements `ExecutionBackend` using `RuntimeStore` (SQLite). Single-process. Polls for abandoned jobs. No worker pool (deferred to Phase 8 multi-process).

**Task 2.4 — Wire workflow.py to ExecutionBackend**

File to MODIFY: `src/synthera/workflow.py`

Replace `MemorySaver` with `SqliteSaver` (LangGraph's SQLite checkpoint adapter, or custom `RuntimeStore` checkpoint layer). Add `StageRouter` calls to `ExecutionBackend.transition_state()` before every node transition. Add `ExecutionBackend.create_checkpoint()` after every node execution.

**Task 2.5 — Wire ChainAuthorizationGate**

File to MODIFY: `src/synthera/workflow.py`

Add `ChainAuthorizationGate.pre_execution_check()` call before hypothesis generation in findings nodes.

**Task 2.6 — Wire FindingChainCoordinator**

File to MODIFY: `src/synthera/workflow.py`

Replace direct `FindingsGraph` calls with `FindingChainCoordinator.register_finding() → generate_hypotheses() → request_authorization()` flow.

**Task 2.7 — Wire EvidenceRegistry to RuntimeStore**

File to MODIFY: `src/synthera/enterprise/registries/evidence_registry.py`

Replace `self._entries: dict = {}` with `RuntimeStore` evidence table operations. `ingest_evidence()` writes to SQLite.

**Task 2.8 — Wire CommitteeService to RuntimeStore**

File to MODIFY: `src/synthera/enterprise/committee/committee_service.py`

Replace `self._audit_log: list[dict] = []` with `RuntimeStore` committee_votes and audit_journal tables. `cast_vote()` persists to SQLite.

**Task 2.9 — Wire DuplicateDetector to RuntimeStore**

File to MODIFY: `src/synthera/enterprise/findings/duplicate_detector.py`

Replace in-memory fingerprint dict with `RuntimeStore` lookup. Add UNIQUE constraint on `content_hash` in evidence_records table.

**Task 2.10 — Idempotency Enforcement**

File to MODIFY: `src/synthera/workflow.py` + all wired services

Every submission endpoint checks `idempotency_key` UNIQUE constraint. Returns existing record on duplicate.

**Acceptance tests (Phase 2):**

| Test | What |
|---|---|
| `test_mission_lifecycle_full` | RECEIVED → COMPLETED through all 17 states |
| `test_mission_persists_across_restart` | Submit mission → kill process → restart → recover state |
| `test_checkpoint_recovery` | EXECUTING → CHECKPOINTED → kill → restart → resume from checkpoint |
| `test_idempotent_mission_submission` | Submit same request twice → one mission, same state |
| `test_idempotent_evidence_ingestion` | Ingest same evidence twice → one record |
| `test_worker_lease_expiry` | Worker acquires lease → killed → abandoned recovery → new worker |
| `test_invalid_transition_rejected` | Attempt COMPLETED → EXECUTING → `InvalidTransitionError` |
| `test_tenant_isolation` | Tenant A reads Tenant B mission → empty or error |
| `test_audit_chain_integrity` | Tamper with audit event → chain validation fails |
| `test_full_regression` | All existing tests still pass |
| `CG-DURABLE-SUBMISSION` | Kill process after submit → restart → mission exists |
| `CG-DURABLE-CHECKPOINT` | EXECUTING → checkpoint → kill → restart → resume |
| `CG-IDEMPOTENT-REPLAY` | Triple submit → one mission, one job |
| `CG-WORKER-LEASE` | Kill worker → abandoned detection → reassignment |
| `CG-TENANT-ISOLATION` | Cross-tenant read → rejected |
| `CG-AUDIT-TAMPER-DETECTION` | Modify audit row → hash chain breaks |
| `CG-TRANSITION-ENFORCEMENT` | Invalid transition → typed error |

---

## CERTIFICATION GATES (Ordered)

| Gate | Phase | Definition |
|---|---|---|
| **CG-CONTRACT-UNITY** | Phase 1 | One canonical contract per concept. Zero duplicate models remaining. |
| **CG-NATIVE-INDEPENDENCE** | Phase 0 (already) | Zero legacy workspace imports. |
| **CG-LIFECYCLE-AUTHORITY** | Phase 2 | `LifecycleStage` + `ALLOWED_TRANSITIONS` in `state/state_machine.py` is the sole mission lifecycle owner. |
| **CG-DURABLE-SUBMISSION** | Phase 2 | Submitted mission survives process termination. |
| **CG-DURABLE-CHECKPOINT** | Phase 2 | Execution resumes from persisted checkpoint after restart. |
| **CG-IDEMPOTENT-REPLAY** | Phase 2 | Duplicate submission does not duplicate work. |
| **CG-WORKER-LEASE** | Phase 2 | Dead worker's lease expires, work reclaimed. |
| **CG-EVIDENCE-PROVENANCE** | Phase 3 | Every evidence record has real source, content hash, lineage. |
| **CG-AUDIT-TAMPER-DETECTION** | Phase 2 | Modified audit event detected by hash chain. |
| **CG-TRANSITION-ENFORCEMENT** | Phase 2 | Invalid phase ordering fails through state machine. |
| **CG-TENANT-ISOLATION** | Phase 2 | Cross-tenant access prevented at persistence layer. |
| **CG-PROCESS-TERMINATION-RECOVERY** | Phase 2 | Kill runtime at multiple stages; recover without manual intervention. |
| **CG-FULL-NATIVE-MISSION** | Phase 6 | Real external-data mission through full pipeline. |

---

## FINAL VERDICT

**PHASE_1_READY_WITH_MODIFICATIONS**

Phase 1 (canonical contracts) is ready to proceed with the modifications specified in Part 10: 16 new contract files, extended `LifecycleStage`, updated `ALLOWED_TRANSITIONS`, SQL DDL schema, and `SQLiteGraphRepository` extension methods. No existing production code is removed — only deprecated with warnings.

Phase 2 (durable runtime) is designed from source-code evidence. The existing `workflow.py` is the canonical runtime entry point. SQLite with WAL is the correct persistence engine for Phase 1-2 scale. The lease-based worker model reimplements Atlas mycelium's proven design natively.

**The corrected diagnosis:** 3 subsystems are production-ready. 9 subsystems exist but are unwired. 9 subsystems exist but are in-memory. 1 lifecycle model is incomplete. 1 lifecycle model is duplicated. 5 stores are missing (and will be created in Phase 2 by extending SQLiteGraphRepository). The "gap" is a mix of unwired wiring, non-durable in-memory state, and genuinely missing durable stores — all addressed by this plan.
