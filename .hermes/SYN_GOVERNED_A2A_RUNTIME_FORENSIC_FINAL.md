# SYN-GOVERNED-A2A-RUNTIME-FORENSIC-CONSOLIDATION — Final Architecture Report

**Date:** 2026-08-02
**Source:** 6 audit missions (74 deliverable files)
**Branch:** feat/a2a-native-agent-protocol (base) + fix/canonical-mechanism-contamination (pending merge)

---

## 1. CORRECT AGENT COUNT

**84 registered identities. 14 real runtime agents. 13 hardcoded stubs. 3 internal services. 54 metadata-only.**

| Category | Count | Status |
|---|---|---|
| Real runtime agents | 14 | Execute in specialist mining pipeline + cascade supervision |
| Internal services | 3 | Adapter engines (Daniel, Miriam, Anton) — not agents |
| Hardcoded stubs | 13 | Scientific agents (Alexei-Charlotte) — Metformin data for any drug |
| Metadata-only identities | 54 | L0 controllers, most L1 supervisors, L2 controllers, L4 validators, L5 recovery, L6 monitors |
| **Total** | **84** | |

### Real runtime agents (14)

```
L1 Omar — Cascade Supervision (BoundedCascadeEngine)
L1 Patricia — Specialist Supervision (SpecialistSupervisor)
L1 Raymond — Domain Supervision (DomainSupervisor)
L1 Grace — Mission Supervision (MissionSupervisor)
L1 Victor — Governance Supervision (GovernanceSupervisor)
L2 Nina — Specialist Selection (SpecialistSelector)
L3 John — Source Discovery
L3 Sarah — Structured Ingestion
L3 Michael — Data Quality
L3 Emma — Fact Extraction
L3 Amir — Entity Resolution
L3 Lina — Pattern Mining
L3 Amina — Evidence Correlation
L3 Rosa — Evidence Enrichment
L3 Tessa — Finding Verification
```

### Hardcoded stubs (13)

```
L3 Alexei — Literature Analysis (Metformin PMIDs, HR 0.72)
L3 Klaus — Mechanism Analysis (AMPK pathway for all drugs)
L3 Lucia — Target Identification (P54646 for all drugs)
L3 Ming — Pathway Mapping (AMPK-mTOR for all drugs)
L3 Vikram — Safety Analysis (Metformin GI/lactic acidosis profile)
L3 Fatou — Ethnomedicine (Galega officinalis for all drugs)
L3 Cheng — RWE Analysis (HR 0.68, 156K patients)
L3 Rahim — Serendipity Discovery
L3 Yuki — Omics Analysis (AMPK 2.3-fold)
L3 Priya — Biomarker Discovery (p-AMPK, AUC 0.87)
L3 Hakim — Clinical Evidence Grading (STRONG for all drugs)
L3 Nadia — Translational Assessment (505(b)(2), ADVANCED)
L3 Charlotte — Candidate Ranking (composite 0.76)
```

### Claim correction

**"83 agents" → "84 identities: 14 runtime agents + 3 services + 13 interfaces under development + 54 governance identities"**

---

## 2. REAL VS METADATA-ONLY AGENTS

An agent is REAL only if it has: runtime instance, production reachability, typed input, typed output, downstream consumer, and governance context.

| Has... | Real agents (14) | Stubs (13) | Metadata-only (54) |
|---|---|---|---|
| Runtime instance | ✅ | ✅ | ❌ |
| Production reachable | ✅ | ❌ | ❌ |
| Typed input | ✅ | ✅ (structurally) | ❌ |
| Typed output | ✅ | ✅ (structurally) | ❌ |
| Downstream consumer | ✅ | ❌ | ❌ |
| Governance | ✅ | ❌ | ❌ |
| Live retrieval | Partial (via pipeline) | ❌ | ❌ |

**Rule:** Registration ≠ execution. A2A skill exposure ≠ capability. Test pass ≠ production integration.

---

## 3. MANAGER–SUPERVISOR–SPECIALIST HIERARCHY

### Real hierarchy (executing today)

```
Omar (L1 Cascade Manager) — BoundedCascadeEngine
  ├── Patricia (L1 Specialist Supervisor) — SpecialistSupervisor
  │   └── 9 Mining Agents (L3): John, Sarah, Michael, Emma, Amir, Lina, Amina, Rosa, Tessa
  ├── Raymond (L1 Domain Supervisor) — DomainSupervisor
  │   └── 3 Adapter Engines (L3): Daniel, Miriam, Anton
  ├── Grace (L1 Mission Supervisor) — MissionSupervisor
  └── Victor (L1 Governance Supervisor) — GovernanceSupervisor
```

This hierarchy operates in the **specialist mining pipeline** — not in drug repurposing missions. It processes evidence extracted by data_plane pipelines, not the drug repurposing workflow.

### Metadata hierarchy (registered, never executes)

```
Ruth (L1 Scientific Supervisor) — IDENTITY ONLY
  └── 13 Scientific Agents (L3): Alexei, Klaus, Lucia, Ming, Vikram, Fatou, Cheng, Rahim,
      Yuki, Priya, Hakim, Nadia, Charlotte
```

Ruth has NO runtime instance. The 13 agents have instances but are never called. This entire branch of the hierarchy is metadata fiction.

---

## 4. RUTH'S ACTUAL ROLE

**Ruth is a metadata-only supervisor with no runtime instance, no children wired, and no connection to workflow.py.**

- Registered in `runtime_identity_bootstrap.py` as L1 supervisor
- AgentKind: SUPERVISOR
- Parent: none (L1, under Omar in cascade)
- Children: 13 scientific agents (all stubs)
- Runtime instance: **NONE** — only an AgentIdentity record
- Called by workflow.py: **NEVER**
- Called by A2A: **NEVER**
- Called by StageRouter: **NEVER**

Ruth was designed as the scientific supervisor who would coordinate the 13 domain agents. Neither Ruth nor the agents were ever wired to the production execution path. Ruth needs a real Supervisor instance before any scientific agent can be governed.

---

## 5. L2 SCIENTIFIC MANAGER REQUIREMENT

**An L2 manager between Ruth (L1) and the 13 agents (L3) is architecturally required.**

Without an L2 manager:
- Ruth directly supervises 13 agents (L1→L3 skip)
- No decomposition layer between mission-level and domain-level
- No cross-domain coordination authority
- No retry/escalation owner for scientific domains

The L2 manager would:
- Receive mission from Ruth
- Decompose into domain tasks (literature → mechanism → target → pathway → ...)
- Coordinate cross-domain dependencies
- Aggregate findings before synthesis
- Own retry and escalation for scientific domains
- Feed results back to the LangGraph pipeline

The manager layer is the **bridge between the LangGraph workflow and the internal A2A agent fabric.**

---

## 6. INTERNAL A2A WIRING

### Current state

**No internal A2A exists.** The A2A implementation has:
- `A2ATaskBridge` — correct transport adapter (routes to MES → run_mission_durable)
- `dispatch_to_agent()` — dead code (bypasses governance, never called)
- Agent Card — 17 skills (4 accurate, 13 overstatements)

### Target: Governed Hybrid A2A Fabric

```
PUBLIC A2A (port 9100)
  Agent Card: 4 mission-level skills
    therapeutic_repurposing → A2ATaskBridge → MES → run_mission_durable()
    mission_status → A2ATaskBridge.status()
    mission_cancel → A2ATaskBridge.cancel()
    retrieve_artifacts → A2ATaskBridge.artifacts()

INTERNAL A2A (private, mission-scoped)
  Used only within an authorized mission by:
    Managers → Supervisors → Specialists
  Private Agent Cards — not externally discoverable
  Every task carries: mission_id, workflow_id, task_id, sender_agent_id
```

### A2A task contract (proposed)

```json
{
  "mission_id": "WF-...",
  "workflow_id": "wf_...",
  "task_id": "TASK-...",
  "sender_agent_id": "l1.scientific.sci.ruth.v1",
  "recipient_agent_id": "l3.scientific.literature.alexei.v1",
  "capability_id": "literature_analysis",
  "input_artifact_ids": [],
  "expected_output_schema": "DrugDiseaseLinkPayload",
  "timeout_seconds": 300,
  "retry_budget": 3
}
```

### Artifact contract (proposed)

Every agent output: generated_by, agent_id, agent_execution_id, mission_id, workflow_id, task_id, input_artifact_ids, evidence_ids, output_artifact_id, payload_type, content_hash, audit_event_id.

---

## 7. AGENT-TO-AGENT TASK AND ARTIFACT FLOW

### Current flow (no agents in drug repurposing)

```
run_mission_durable(drug, disease)
  → LangGraph StateGraph
    → node_intake
    → node_gate_and_promote (StageRouter)
    → node_normalization
    → node_discovery_literature → _acquire_literature → LiteraturePipeline → evidence
    → node_discovery_mechanism → MechanismPipeline → mechanism_dossier
    → node_discovery_ethnomedicine → _acquire_ethnomedicine → evidence
    → node_discovery_rwe → _acquire_rwe → evidence
    → node_discovery_serendipity → _acquire_serendipity → evidence
    → node_discovery_omics → _acquire_omics → evidence
    → node_discovery_translational → TranslationalPipeline
    → node_synthesis → SynthesisEngine
    → node_ranking
    → node_portfolio
    → node_human_review
    → node_publication → output
```

Zero agents. Zero A2A tasks. All work done by workflow nodes calling data_plane pipelines.

### Target flow (with governed A2A fabric)

```
run_mission_durable(drug, disease)
  → LangGraph StateGraph
    → [same intake + normalization]
    → L2 Scientific Manager (via internal A2A)
      → Decomposes mission into domain tasks
      → Dispatches tasks via internal A2A:
        TASK 1: literature_analysis → Alexei → LiteratureAnalysisAgent
        TASK 2: mechanism_analysis → Klaus → MechanismAnalysisAgent
        TASK 3: target_identification → Lucia → TargetIdentificationAgent
        ...
      → Each agent calls data_plane engine, returns typed artifact
      → Manager aggregates → feeds to synthesis
    → node_synthesis → node_ranking → node_publication
```

Agent-to-agent communication is through supervisors only. Direct peer-to-peer calls require explicit authorization. Artifacts are persisted before downstream consumption.

---

## 8. CONNECTION TO run_mission_durable()

**run_mission_durable() is and remains the sole canonical entry point.**

```
run_mission_durable(drug, disease, db_path)
  → RuntimeStore.insert_mission() — creates mission_id, persists
  → DurableCheckpointer — checkpoint every transition
  → run_mission() — LangGraph StateGraph
    → 22 nodes
    → StageRouter for lifecycle
    → GateEvaluator for quality
    → _persist_evidence for durability
    → AuditService for traceability
  → Returns result dict with scientific_state, control_state, audit_state
```

All protocol adapters (REST, A2A, MCP, CLI) route through this function. No caller may invoke scientific pipelines directly.

---

## 9. FULL USER-REQUEST-TO-FINAL-OUTPUT TRACE

### Current (working)

```
User → Public A2A (therapeutic_repurposing)
  → A2ATaskBridge.submit()
  → MES.submit() [tenant validation, mission_id creation]
  → run_mission_durable() [canonical entry]
  → LangGraph workflow [22 nodes]
    → StageRouter [lifecycle transitions: INTAKE → DISCOVERY → SYNTHESIS → ... → COMPLETE]
    → data_plane pipelines [literature, mechanism, ethnomedicine, rwe, serendipity, omics, translational]
    → _persist_evidence() [RuntimeStore, content hash]
    → SynthesisEngine [cross-domain synthesis]
    → node_ranking [candidate ranking]
    → node_publication [stakeholder packages]
  → GovernanceDecision [StageRouter completion authority]
  → MES._extract_artifacts()
  → A2A response
  → User receives governed output
```

### Target (with governed A2A fabric)

Same as above, but the discovery phase delegates domain work to internal A2A agents instead of calling data_plane pipelines directly from workflow nodes. The L2 scientific manager decomposes the mission, dispatches tasks via internal A2A, aggregates typed artifacts, and feeds results to synthesis.

---

## 10. STAGEROUTER AND GOVERNANCEDECISION AUTHORITY

**StageRouter is the sole lifecycle authority.** No agent, A2A task, or external caller may change mission state.

| Authority | Owner | Notes |
|---|---|---|
| Mission creation | run_mission_durable() | Creates mission_id |
| Lifecycle transitions | StageRouter | INTAKE→DISCOVERY→SYNTHESIS→...→COMPLETE |
| HOLD decisions | StageRouter + GateEvaluator | QG-11 human review, QG-01 data insufficient |
| Final completion | GovernanceDecision | Via StageRouter |
| Task lifecycle | Internal A2A task state machine | SUBMITTED→...→COMPLETED — does NOT change mission state |
| Agent selection | Manager + SpecialistSelector | Within mission scope |
| Retry/Escalation | Supervisor | Per-task, within mission |
| Durable state | RuntimeStore | All persisted data |
| Audit | AuditService | Append-only, hash-chained |

**A2A task status does NOT directly change mission lifecycle.** StageRouter interprets task outcomes and controls mission progression.

---

## 11. FINAL ARCHITECTURE RECOMMENDATION

### Governed Hybrid A2A Fabric (Model 4)

```
PUBLIC LAYER
  A2A Agent Card: 4 mission skills
  A2ATaskBridge: protocol adapter
  MES: execution boundary

CANONICAL RUNTIME (AUTHORITY)
  run_mission_durable(): entry point
  LangGraph StateGraph: execution graph
  StageRouter: lifecycle authority
  GovernanceDecision: completion authority
  RuntimeStore: durability

INTERNAL A2A FABRIC (MISSION-SCOPED)
  L2 Scientific Manager: task decomposition
  L1 Ruth (Scientific Supervisor): task routing
  L3 Agents (13 domains): domain execution
  Private Agent Cards: not externally discoverable
  Task/Artifact contracts: provenance at every hop

DATA PLANE
  LiteraturePipeline, MechanismPipeline, etc.
  Live retrieval adapters (PubMed, EuropePMC)
  Processing-only engines (omics, portfolio, etc.)
```

### Key principles

1. **A2A is communication fabric, not parallel runtime.**
2. **StageRouter is sole lifecycle authority.**
3. **Agents own domain work; workflow owns the mission.**
4. **Every artifact carries complete provenance.**
5. **INSUFFICIENT_EVIDENCE is a valid scientific output.**
6. **No external tool (Hermes) substitutes for internal agents.**

### What exists vs what's needed

| Component | Status |
|---|---|
| Canonical workflow (22 nodes) | ✅ Production |
| Mission isolation | ✅ Production |
| StageRouter + GovernanceDecision | ✅ Production |
| RuntimeStore durability | ✅ Production |
| A2A transport (A2ATaskBridge) | ✅ Production |
| Public A2A Agent Card (4 skills) | ✅ Production |
| Internal A2A fabric | ❌ Not implemented |
| L2 Scientific Manager | ❌ Not implemented |
| Ruth runtime instance | ❌ Not implemented |
| 13 wired scientific agents | ❌ Stubs only |
| Agent-to-agent task contracts | ❌ Not implemented |
| Typed artifact contracts | ❌ Not implemented |
| Hermes A2A invocation tool | ❌ Not implemented |

### Recovery sequence

1. **DONE** — Fix mechanism.py universal defaults ✅
2. **DONE** — Independent verification ✅
3. **NEXT** — Create L2 Scientific Manager + Ruth runtime instance
4. **NEXT** — Wire literature agent (Alexei) as first vertical slice
5. **NEXT** — Wire remaining 12 agents following proven pattern
6. **AFTER** — Implement internal A2A task/artifact contracts
7. **AFTER** — Hermes A2A invocation tool
8. **FINAL** — Restore Agent Card skills + claims

---

## 12. IMMEDIATE CLAIM SUSPENSIONS

These claims remain suspended until the recovery sequence completes:

1. ~~"13 production scientific agents"~~ → "13 scientific agent interfaces under development"
2. ~~"17 operational A2A skills"~~ → "4 mission-level A2A skills"
3. ~~"83 agents"~~ → "84 identities: 14 runtime + 3 services + 13 interfaces + 54 governance"
4. ~~"Parallel agent execution"~~ → Remove
5. ~~"Agent-generated scientific conclusions"~~ → Remove until wired
