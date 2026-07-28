# SYN-WAVE2-NATIVE-ORCHESTRATION-AND-WORKER-EXECUTION-001

> **Status:** Phase 0 complete — Phase 1 discovery in progress
> **Baseline lock:** `2612775d0f3e1fb0a1194cef11062f10dd405a0e`
> **Certification verdict:** WAVE_1_CERTIFIED_WAVE_2_AUTHORIZED

---

## Phase 0: Baseline Reconciliation ✅

### 27 → 30 States
Three execution-path states were added beyond the original 27:
- `RECEIVED` — mission request received
- `QUEUED` — job queued for dispatch
- `TIMED_OUT` — execution timeout

### 7 → 8 Tables
The 8th table (`runtime_schema_version`) supports schema migration tracking.

### Idempotency Fix
Committed at `src/synthera/execution/in_process.py:200`: `idempotency_key=d.get("idempotency_key") or ""`

### Verified Invariants
All Wave 1 invariants preserved. Baseline lock at `.hermes/plans/SYN-WAVE2-BASELINE-LOCK.md`.

---

## Phase 1: Orchestration Discovery

### A. Orchestration Inventory

#### Certified Wave 1 Foundation (AUTHORITATIVE)

| Component | File | Purpose | Persistence |
|---|---|---|---|
| **RuntimeStore** | `src/synthera/execution/runtime_store.py` | Durable SQLite store (8 tables, 22 indexes) | SQLite WAL |
| **ExecutionBackend** | `src/synthera/execution/backend.py` | Abstract backend interface | N/A |
| **InProcessBackend** | `src/synthera/execution/in_process.py` | Thread-based local execution | Via RuntimeStore |
| **CheckpointAdapter** | `src/synthera/execution/checkpoint_adapter.py` | LangGraph checkpoint → RuntimeStore bridge | Via RuntimeStore |
| **Canonical contracts** | `src/synthera/shared/models/` | MissionRecord, JobRecord, CheckpointRecord, ArtifactRecord, AuditEvent | Via RuntimeStore |
| **LifecycleStage** | `src/synthera/state/schema.py` | 30-state lifecycle, 77 transitions | Via RuntimeStore |

#### Existing Enterprise Orchestration (to absorb)

| Component | File | Purpose | Status |
|---|---|---|---|
| **OrchestrationEngine** | `src/synthera/enterprise/orchestration/orchestration_engine.py` | Multi-agent execution nervous system | Active, in-memory |
| **WaveExecutor** | `src/synthera/enterprise/orchestration/executor.py` | ThreadPool-based parallel execution | Active, in-memory |
| **WaveScheduler** | `src/synthera/enterprise/orchestration/scheduler.py` | DAG-based wave scheduling | Active, in-memory |
| **SpecialistRegistry** | `src/synthera/enterprise/orchestration/specialist_registry.py` | Plugin-based specialist registration | Active, in-memory |
| **ArtifactBus/ArtifactRouter** | `src/synthera/enterprise/orchestration/artifact_router.py` | In-memory artifact sharing | Active, in-memory |
| **ExecutionSupport** | `src/synthera/enterprise/orchestration/execution_support.py` | StateTracker, RetryManager, FailureIsolator, CheckpointManager, ProgressReporter, EscalationTrigger | Active, in-memory |
| **orchestration_types** | `src/synthera/enterprise/orchestration/orchestration_types.py` | PackageState, MissionExecutionState (DEPRECATED) | Deprecated |
| **M006A cascade** | `src/synthera/enterprise/orchestration/m006a/` | Specific mission cascade | Active |

#### Workflow System

| Component | File | Purpose | Status |
|---|---|---|---|
| **SyntheraWorkflow** | `src/synthera/workflow.py` | LangGraph pipeline (INTAKE→COMPLETE), 1349 lines | Active, MemorySaver |
| **WorkflowObserver** | `src/synthera/enterprise/workflow_observer.py` | Progress visibility | Active |

#### Planning System

| Component | File | Purpose | Status |
|---|---|---|---|
| **PlanningService** | `src/synthera/enterprise/planning/planning_service.py` | Plan missions from manifests | Active |
| **MissionClassifier** | `src/synthera/enterprise/planning/mission_classifier.py` | Classify mission type | Active |

#### Other Orchestration-Adjacent Services

| Component | File | Purpose | Status |
|---|---|---|---|
| **ExecutiveService** | `src/synthera/enterprise/executive/executive_service.py` | Executive decisions, committee management | Active |
| **SupervisionService** | `src/synthera/enterprise/supervision/supervision_service.py` | Quality gate enforcement | Active |
| **ReviewQueueService** | `src/synthera/enterprise/review_queue/review_queue_service.py` | Review queue management | Active |
| **TransparencyService** | `src/synthera/enterprise/transparency/transparency_service.py` | Decision transparency | Active |
| **FederationService** | `src/synthera/enterprise/federation/federation_service.py` | Cross-tenant federation | Active |
| **WorkforceService** | `src/synthera/enterprise/workforce/workforce_service.py` | Workforce management | Active |

---

### B. Worker/Capability Inventory

#### Real Capabilities (in workflow.py):

| Capability | Executor | Domain | Durable? |
|---|---|---|---|
| Literature pipeline | `LiteraturePipeline` | Discovery | No |
| Ethnomedicine pipeline | `EthnomedicinePipeline` | Discovery | No |
| RWE pipeline | `RWEPipeline` | Discovery | No |
| Serendipity pipeline | `SerendipityPipeline` | Discovery | No |
| Mechanism pipeline | `MechanismPipeline` | Discovery | No |
| Omics pipeline | `OmicsPipeline` | Discovery | No |
| Translational pipeline | `TranslationalPipeline` | Discovery | No |
| Portfolio pipeline | `PortfolioPipeline` | Discovery | No |
| PostMarket pipeline | `PostMarketPipeline` | Discovery | No |
| TDC adapter | `TDCAdapter` | Modeling | No |
| TxGNN adapter | `TxGNNAdapter` | Modeling | No |
| DeepChem adapter | `DeepChemAdapter` | Modeling | No |

#### Specialist Registry Plugins:

| Specialist | Domain | Status |
|---|---|---|
| SpecialistRegistry | Plugin-based, 10 agent slots | Active |

---

### C. Duplicate-System Matrix

| Responsibility | Competing Implementations | Canonical | Disposition |
|---|---|---|---|
| **Mission state** | LifecycleStage (30) vs MissionExecutionState (8) | LifecycleStage | MissionExecutionState → RETIRE |
| **Job state** | JobRecord vs PackageState (8) vs PackageExecutionRecord | JobRecord | PackageState/PackageExecutionRecord → RETIRE |
| **Persistence** | RuntimeStore (SQLite) vs MemorySaver (in-memory) vs CheckpointManager (in-memory) | RuntimeStore | MemorySaver → RETIRE, CheckpointManager → MERGE |
| **Orchestrator** | OrchestrationEngine vs workflow.py SyntheraWorkflow | SyntheraWorkflow (wired to RuntimeStore) | OrchestrationEngine → MERGE into workflow |
| **Executor** | WaveExecutor (ThreadPool) vs InProcessBackend | InProcessBackend | WaveExecutor → RETIRE |
| **Scheduler** | WaveScheduler vs LangGraph StateGraph | LangGraph StateGraph | WaveScheduler → RETIRE |
| **Artifact store** | ArtifactBus (in-memory) vs RuntimeStore checkpoints | RuntimeStore | ArtifactBus → RETIRE |
| **Audit** | AuditService vs audit_journal table | audit_journal (RuntimeStore) | AuditService → MERGE |
| **Retry** | RetryManager vs RuntimeStore lease recovery | RuntimeStore | RetryManager → RETIRE |
| **Checkpoint** | CheckpointManager vs RuntimeStore checkpoints table vs LangGraph checkpointer | RuntimeStore checkpoints table | CheckpointManager → RETIRE |

---

## Phase 2: Canonical Wave 2 Architecture

### Design Decision: Keep workflow.py as the SINGLE authoritative orchestrator

The existing `workflow.py` (LangGraph StateGraph, 1349 lines) is the production mission execution path. It already:
- Uses the 30-state LifecycleStage
- Has FORWARD_FLOW transitions
- Knows about TERMINAL_STATES
- Has governance limits
- Has commented wiring points for RuntimeStore

**DO NOT build a second orchestrator.** Wire workflow.py to the certified Wave 1 foundation.

### Architecture: Durable LangGraph + RuntimeStore Backend

```
Mission intake
  ↓
workflow.py (SyntheraWorkflow)
  ├── Uses LifecycleStage (30 states, 77 transitions)
  ├── Uses FORWARD_FLOW / TERMINAL_STATES
  ├── Runs LangGraph nodes (intake → normalization → discovery → ... → complete)
  ├── PERSISTED via RuntimeStoreSaver (checkpoint adapter) ← WAVE 2 WIRING
  └── Produces artifacts → RuntimeStore checkpoints table
```

### Component Mapping

| Wave 2 Component | Implementation |
|---|---|
| **Orchestration Authority** | `workflow.py` SyntheraWorkflow (already authoritative) |
| **Durable Dispatcher** | LangGraph StateGraph + RuntimeStoreSaver (no separate dispatcher needed) |
| **Worker Protocol** | LangGraph nodes as workers; each node transitions state |
| **Worker Registry** | Already exists: `SpecialistRegistry` + workflow node registry |
| **Job Dependency Model** | LangGraph DAG (built-in, fan-out, fan-in, conditionals) |
| **Result Validator** | GateEvaluator + StageRouter (already in workflow.py) |
| **Orchestration Recovery** | LangGraph checkpointer → RuntimeStoreSaver (reconstruct from SQLite) |

### What Gets Built (vs Already Exists)

| What | Status | Wave 2 Action |
|---|---|---|
| RuntimeStoreSaver | EXISTS (`checkpoint_adapter.py`) | ✅ Already wired |
| workflow.py checkpointer | MemorySaver (fragile) | → Replace with RuntimeStoreSaver |
| InProcessBackend | EXISTS | → Use as worker execution backend |
| Durable lease safety | EXISTS in RuntimeStore | → Integrate into workflow node execution |
| Multi-process workers | NOT yet built | → Build WorkerProcess protocol |
| Real capability integration | Pipelines in workflow.py | → Wire to RuntimeStore for durability |
| Audit events | AuditService + audit_journal | → Merge into single audit stream |
| Production entry points | workflow.py ENTRY_POINT | → Already production |
