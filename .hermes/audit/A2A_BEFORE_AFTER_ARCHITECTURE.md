# A2A Before/After Architecture — SYN-A2A-PIPELINE-SEPARATION-AUDIT-001

## BEFORE A2A (commit d59dff2)

```
Request (drug + disease)
  → run_mission_durable()
    → RuntimeStore.insert_mission()
    → DurableCheckpointer
    → run_mission() → LangGraph state machine
      → node_intake → node_gate_and_promote
      → node_discovery_tdc → TxGNNAdapter
      → node_discovery_txgnn → TxGNNAdapter
      → node_discovery_deepchem → DeepChemAdapter
      → node_discovery_literature → _acquire_literature() → LiteraturePipeline
      → node_discovery_ethnomedicine → _acquire_ethnomedicine() → EthnomedicinePipeline
      → node_discovery_rwe → _acquire_rwe() → RWEPipeline
      → node_discovery_serendipity → _acquire_serendipity() → SerendipityPipeline
      → node_discovery_omics → _acquire_omics() → OmicsPipeline
      → node_discovery_mechanism → MechanismPipeline
      → node_discovery_translational → TranslationalPipeline
      → node_aggregation
      → node_synthesis → SynthesisEngine
      → node_ranking
      → node_portfolio → PortfolioPipeline
      → node_human_review
      → node_publication
    → Persisted to RuntimeStore (checkpoint)
    → Output: state dict with scientific_state, control_state, audit_state
  → Return result

CANONICAL ENTRY POINT: run_mission_durable()
RETRIEVAL OWNER: workflow.py _acquire_* functions → data_plane pipelines
AGENT EXECUTOR: None — no scientific agents existed
GOVERNANCE: StageRouter, GateEvaluator, LifecycleFencer
PERSISTENCE: RuntimeStore (SQLite, WAL mode)
```

## AFTER A2A (current commit 9235402)

```
TWO PARALLEL REQUEST PATHS EXIST:

═══════════════════════════════════════════════════════════
PATH A — CANONICAL (unchanged, functional)
═══════════════════════════════════════════════════════════

Request → run_mission_durable()
  → [same nodes as before]
  → _acquire_literature() → LiteraturePipeline
  → [same data_plane pipelines]
  → NO scientific agents called (verified via F1)
  → Returns standard state dict

Also reachable through:
  → A2ATaskBridge.submit()
    → MissionExecutionService.submit()
      → run_mission_durable()  ✓ CORRECT

═══════════════════════════════════════════════════════════
PATH B — AGENT BYPASS (orphan code, never called in production)
═══════════════════════════════════════════════════════════

Request → dispatch_to_agent(skill_id, drug, disease)
  → SCIENTIFIC_AGENTS.get(agent_id)
  → agent.analyze(drug, disease)  ← HARDCODED STUB
  → Returns dict (no mission_id, no workflow_id)
  → NO run_mission_durable()
  → NO governance
  → NO persistence
  → NO evidence provenance
  → FABRICATED data (same for all drugs)

NOTE: dispatch_to_agent() is NOT called by:
  - Any A2A HTTP handler (no HTTP handler exists)
  - A2ATaskBridge
  - MissionExecutionService
  - workflow.py
  It exists but is dead code.

═══════════════════════════════════════════════════════════
PATH C — HERMES DIRECT (the actual failure path)
═══════════════════════════════════════════════════════════

User prompt → Hermes agent
  → Hermes interprets scientific request directly
  → delegate_task attempt (fails)
  → terminal curl PubMed (Hermes tool)
  → Hermes writes files directly
  → Synthera NEVER invoked
```

---

## Ownership matrix

| Component | Before A2A | After A2A |
|---|---|---|
| Canonical entry point | run_mission_durable() | run_mission_durable() (unchanged) |
| A2A transport | None | A2ATaskBridge → MES → run_mission_durable()  ✓ |
| Agent execution | N/A | agent.analyze() — hardcoded, unwired, orphan |
| Retrieval owner | workflow.py _acquire_* | workflow.py _acquire_* (unchanged) |
| Governance | StageRouter + GateEvaluator | Same (unchanged) |
| Persistence | RuntimeStore | RuntimeStore (unchanged) |
| Agent Card | None | 17 skills — 13 overstate capability |

## Verdict

A2A added a transport layer (correct) AND an orphan agent bypass (incorrect).
The canonical path was preserved but the agents were never wired to it.
The Agent Card overstates capability: skills exist but route to hardcoded stubs.
