# L0-L6 LAYER SCREENING REPORTS
## SYN-ALL-AGENT-FUNCTIONAL-SCREENING-001

---

### L0 GOVERNANCE SCREENING (4 agents: David, Celeste, Marcus, Helena)

| Agent | Status | Proof |
|---|---|---|
| David (Mission Control) | METADATA_ONLY | No runtime class. StageRouter handles mission lifecycle. |
| Celeste (Constitutional) | METADATA_ONLY | No runtime. GovernanceDecision contract is structural. |
| Marcus (Portfolio) | METADATA_ONLY | No runtime. Portfolio management not wired. |
| Helena (Strategy) | METADATA_ONLY | No runtime. Strategic planning not wired. |

**L0 Verdict:** All 4 are organizational metadata. Governance is enforced structurally (StageRouter, GovernanceDecision dataclass) not via runtime agents.

---

### L1 SUPERVISION SCREENING (21 agents)

| Agent | Status | Proof |
|---|---|---|
| Omar (Cascade) | METADATA_ONLY | No runtime. Legacy cascade not wired to canonical pipeline. |
| Patricia (Specialist) | METADATA_ONLY | No runtime. Mining specialists use SpecialistPipeline directly. |
| Raymond (Domain) | METADATA_ONLY | No runtime. |
| Grace (Mission) | METADATA_ONLY | No runtime. |
| Victor (Governance) | METADATA_ONLY | No runtime. |
| Nadia (Architecture) | METADATA_ONLY | M006A placeholder. |
| Felix (Engineering) | METADATA_ONLY | M006A placeholder. |
| Iris (Durable Execution) | METADATA_ONLY | M006A placeholder. Runtime handles jobs directly. |
| Theo (Quality Evidence) | METADATA_ONLY | M006A placeholder. |
| Lena (Infrastructure) | METADATA_ONLY | M006A compatibility_adapter. |
| Ivan (Product) | METADATA_ONLY | M006A policy_only. |
| **Ruth (Scientific)** | **FULLY_FUNCTIONAL** | **Runtime instance dispatches 13 specialists, validates artifacts, detects hardcoded data.** |
| Malcolm (Security Director) | METADATA_ONLY | No runtime. |
| Yuki (AppSec) | METADATA_ONLY | No runtime. |
| Hugo (InfraSec) | METADATA_ONLY | No runtime. |
| Clara (IAM) | METADATA_ONLY | No runtime. |
| Eva (Privacy) | METADATA_ONLY | No runtime. |
| Otto (Supply Chain) | METADATA_ONLY | No runtime. |
| Nora (AI Security) | METADATA_ONLY | No runtime. |
| Kai (Offensive) | METADATA_ONLY | No runtime. |

**L1 Verdict:** 20/21 are metadata-only. Only Ruth (a2a_internal) has a runtime instance.

---

### L2 PLANNING SCREENING (8 agents)

| Agent | Status | Proof |
|---|---|---|
| Diana (Mission Planning) | METADATA_ONLY | No runtime. Mission templates used directly. |
| Piotr (Execution Orchestration) | METADATA_ONLY | No runtime. Workflow handles orchestration. |
| Isabel (Finding Chain) | METADATA_ONLY | No runtime. |
| Tomas (Scientific Chain Control) | METADATA_ONLY | No runtime. |
| Sofia (Scientific Routing) | METADATA_ONLY | No runtime. |
| Walter (Wave Scheduling) | METADATA_ONLY | No runtime. |
| Nina (Specialist Selection) | METADATA_ONLY | No runtime. |
| **Soren (Scientific Manager)** | **FULLY_FUNCTIONAL** | **Decomposes missions, executes 13-domain chain, manages gates.** |

**L2 Verdict:** 7/8 metadata-only. Soren (a2a_internal) is the sole functional L2 planner.

---

### L3 EXECUTION SCREENING (38 agents)

**FULLY_FUNCTIONAL (22):**
- 9 mining specialists (John, Sarah, Michael, Emma, Amir, Lina, Amina, Rosa, Tessa) — have implementation_refs to specialist pipeline classes
- 13 A2A scientific specialists — all execute via LiveDataService, produce typed artifacts

**METADATA_ONLY/STUB (16):**
- MCP tools registered as agents (4): pubchem_lookup, literature_search, database_query, protein_structure_lookup — registered as L3 adapters
- Scientific engine adapters (Daniel, etc.) — adapter wrappers
- Scientific stubs in implementations.py — old hardcoded classes

**L3 Verdict:** 22/38 functional (9 mining + 13 scientific). 16 are stubs/adapters.

---

### L4 VALIDATION SCREENING (10 agents)

All 10 are metadata-only. No runtime implementations. Validation is performed structurally by:
- Ruth's accept_artifact() — cross-mission, hardcoded detection, evidence validation
- ArtifactValidationStatus enum — ORIGIN_UNVERIFIED, CROSS_MISSION_REJECTED, EVIDENCE_UNLINKED
- InternalA2AArtifact.validate() — content hash, scope checks

**L4 Verdict:** Functional validation exists but is embedded in A2A contracts, not L4 agents.

---

### L5 PERSISTENCE SCREENING (9 agents)

| Agent | Status | Trigger |
|---|---|---|
| Soren (Circuit Breaking) | CONDITIONALLY_FUNCTIONAL | Not triggered in normal mission. Structural guard. |
| Erik (Duplicate Detection) | CONDITIONALLY_FUNCTIONAL | UNIQUE constraint on evidence_id. |
| Greta (Event Persistence) | CONDITIONALLY_FUNCTIONAL | audit_journal table exists. |
| Alex (Job Recovery) | CONDITIONALLY_FUNCTIONAL | JobClaimer handles recovery. |
| Karim (Retry Management) | CONDITIONALLY_FUNCTIONAL | Retry budget in InternalA2ATask. |
| Yara (Checkpoint) | CONDITIONALLY_FUNCTIONAL | DurableCheckpointer. |
| Petra (Failure Isolation) | CONDITIONALLY_FUNCTIONAL | LifecycleFencer isolates failures. |
| Ida (Idempotency) | CONDITIONALLY_FUNCTIONAL | UNIQUE constraints + INSERT OR IGNORE. |
| Lars (State Machine) | CONDITIONALLY_FUNCTIONAL | LifecycleFencer enforces ALLOWED_TRANSITIONS. |

**L5 Verdict:** All 9 exist as structural guards, not runtime agents. Conditionally triggered during failures.

---

### L6 OBSERVATION SCREENING (8 agents)

| Agent | Status |
|---|---|
| Olga (Watchdog) | METADATA_ONLY |
| Noor (Anomaly) | METADATA_ONLY |
| Bjorn (Dependency) | METADATA_ONLY |
| Freya (Tenant Health) | METADATA_ONLY |
| Ravi (Execution State) | METADATA_ONLY |
| Mei (Progress) | METADATA_ONLY |
| Hana (Escalation) | METADATA_ONLY |
| Jun (Workflow Observation) | CONDITIONALLY_FUNCTIONAL (WorkflowObserver class exists) |

**L6 Verdict:** 7/8 metadata-only. Jun has a WorkflowObserver implementation.
