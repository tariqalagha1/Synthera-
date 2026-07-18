# Phase Termination Defect Register

## Defects Ordered by Severity

---

### DEFECT-001 — No Phase-to-Phase Routing Logic

| Field | Detail |
|-------|--------|
| **Defect ID** | DEFECT-001 |
| **Severity** | 🔴 CRITICAL |
| **Classification** | Orchestration Routing Failure (K) + Missing Conditional Branches (L) |
| **File** | `src/synthera/enterprise/orchestration/orchestration_engine.py` |
| **Function** | `execute_manifest()` (line 99) |
| **Relevant Logic** | Executes work packages within a single manifest in waves. After `for wave_num, wave_package_ids in enumerate(waves)` completes, marks mission COMPLETE and returns. |
| **Observed Behavior** | After a manifest's work packages complete, `state_tracker.mark_complete(mission_id)` is called (line 253). The engine returns execution results. No next-manifest is loaded. No next-phase is invoked. |
| **Expected Behavior** | After manifest completion, check if mission has a next phase. If gate = ADVANCE, load next manifest and execute. Only mark mission COMPLETE when all phases complete or a genuine stop condition is reached. |
| **Minimal Repair** | Add a `phase_router` dict mapping gate decisions to next manifest IDs. After `execute_manifest()`, check if `phase_router[gate]` exists. If yes, recursively invoke `execute_manifest(next_manifest)`. |
| **Affected Phases** | All phases (2→3, 3→4, 4→5H) |

---

### DEFECT-002 — Phase-Local Prompting (No Mission-Level Scope)

| Field | Detail |
|-------|--------|
| **Defect ID** | DEFECT-002 |
| **Severity** | 🔴 CRITICAL |
| **Classification** | Prompt Design Failure (A) |
| **Location** | User prompts (not in code) |
| **Relevant Logic** | Each prompt: "Execute [PHASE NAME only]" — scope is explicitly one phase. No prompt authorizes continuation. |
| **Observed Behavior** | Assistant delivers the requested phase, produces deliverables, and awaits next instruction. Scope is honored correctly. |
| **Expected Behavior** | Mission-level prompt: "Execute TDTE-EXEC-003 end-to-end through all defined phases. Continue automatically at each ADVANCE gate. Stop only at genuine scientific, safety, or resource boundaries." |
| **Minimal Repair** | One mission-level prompt that authorizes continuous execution. Phase-specific prompts replaced with phase routing instructions within the mission. |
| **Affected Phases** | All |

---

### DEFECT-003 — Standalone Script Architecture (No Continuation)

| Field | Detail |
|-------|--------|
| **Defect ID** | DEFECT-003 |
| **Severity** | 🟠 HIGH |
| **Classification** | Hard-Coded Termination (B) |
| **Files** | `tdte_exec_003_phase3.py`, `tdte_exec_003_phase4.py`, `tdte_exec_003_phase4a_audit.py`, `tdte_exec_003_phase5h.py` |
| **Relevant Logic** | All scripts use `if __name__ == "__main__":` guard. Main function produces artifacts, writes JSON, prints summary, exits. No `invoke_next_phase()` call. No return value indicating continuation intent. |
| **Observed Behavior** | After Phase N completes, Python process exits. Next phase requires a completely new Python invocation. |
| **Expected Behavior** | Script returns a structured result including gate decision and routing instruction. A mission-level driver reads this result and invokes the next script. |
| **Minimal Repair** | Each script's main() returns a dict with `{"gate": "...", "next_phase": "phaseN", "status": "CONTINUE"}`. A mission driver (`tdte_exec_003_master.py`) chains these results. |
| **Affected Phases** | Phase 3, 4, 4A, 5H |

---

### DEFECT-004 — No Persistent Mission State

| Field | Detail |
|-------|--------|
| **Defect ID** | DEFECT-004 |
| **Severity** | 🟠 HIGH |
| **Classification** | Context Reset (F) + State-Persistence Failure |
| **Location** | Sessions — Hermes context resets between sessions |
| **Relevant Logic** | Each Hermes session starts fresh. Context from previous sessions is compacted into a summary. Scientific state (model weights, competing hypotheses, evidence levels) must be reconstructed from JSON artifacts. |
| **Observed Behavior** | Phase 4A began by loading Phase 4's JSON report. Phase 5H began by loading Phase 4A's JSON report. Each phase re-derives state from artifacts rather than inheriting it. |
| **Expected Behavior** | Mission state is persisted in a structured format (`mission_state.json`). Each phase loads state, appends its outputs, updates gate, and saves. No re-derivation needed. |
| **Minimal Repair** | Add `load_mission_state()` and `save_mission_state()` to each script. State file includes: disease, phase history, current gate, evidence levels per hub, competing models, surviving assumptions. |
| **Affected Phases** | All |

---

### DEFECT-005 — Gate-as-Text-Not-Action

| Field | Detail |
|-------|--------|
| **Defect ID** | DEFECT-005 |
| **Severity** | 🟡 MEDIUM |
| **Classification** | Gate Misinterpretation (C) |
| **Files** | All phase scripts |
| **Relevant Logic** | Gate decisions are strings/JSON fields: `"ADVANCE WITH CONDITIONAL HUBS"`, `"ADVANCE TO PHASE 5 AS HYPOTHESIS ONLY"`, `"READY FOR CAUSAL EXPERIMENTS"`. They describe what should happen next but do not trigger it. |
| **Observed Behavior** | Gate is embedded in JSON report under `output_N_phase_decision` or `gate_decision`. No code reads this value to determine next action. |
| **Expected Behavior** | Gate is a structured type with fields: `{scientific_classification, routing_decision, mission_status, next_phase_id}`. A router reads `routing_decision` and invokes the appropriate next action. |
| **Minimal Repair** | Define `GateResult` dataclass with routing field. Add `GATE_ROUTING_TABLE` mapping each gate value to next phase script path. Phase scripts return `GateResult`, master driver routes. |
| **Affected Phases** | All |

---

### DEFECT-006 — Overly Restrictive Stop Language

| Field | Detail |
|-------|--------|
| **Defect ID** | DEFECT-006 |
| **Severity** | 🟡 MEDIUM |
| **Classification** | Prompt Language (H) |
| **Location** | Phase 4A prompt: "Do not proceed to Phase 5. Do not design therapies." |
| **Observed Behavior** | This was the CORRECT action (Phase 5 should not proceed with false validation). But the language was ABSOLUTE (do not proceed) rather than CONDITIONAL (proceed under hypothesis-only flag). |
| **Expected Behavior** | "Correct the evidence classification. If the hypothesis survives audit, continue to conditional therapeutic architecture under HYPOTHESIS ONLY flag. Do not make validated therapeutic claims." |
| **Minimal Repair** | Replace absolute stops with conditional routing language. Preserve safety constraints but enable hypothesis-conditioned continuation. |
| **Affected Phases** | Phase 4A → 5H transition |

---

### DEFECT-007 — No Mission-Level Completion Predicate

| Field | Detail |
|-------|--------|
| **Defect ID** | DEFECT-007 |
| **Severity** | 🟡 MEDIUM |
| **Classification** | Missing Completion Condition (G) |
| **Location** | No such logic exists in the codebase |
| **Observed Behavior** | The system knows how to finish a phase (produce artifacts → exit). It does not know when the disease mission is complete. |
| **Expected Behavior** | `is_mission_complete()` predicate: returns True when all required outputs exist AND the gate is READY_FOR_EXPERIMENTS, TERMINATED, or at a genuine stop boundary. |
| **Minimal Repair** | Define `MISSION_COMPLETION_CONTRACT` (see separate deliverable). Add `is_mission_complete()` to mission driver. |

---

## Defect Interaction Diagram

```
User sends Phase 2 prompt (DEFECT-002: phase-local scope)
    ↓
Script executes Phase 2 (DEFECT-003: standalone)
    ↓
Gate = ADVANCE (DEFECT-005: text, not action)
    ↓
Script exits (DEFECT-003: no continuation)
    ↓
State lost between sessions (DEFECT-004: no persistence)
    ↓
User must send new prompt for Phase 3 (DEFECT-002: phase-local)
    ↓
... repeats for Phase 3, 4, 4A, 5H ...
    ↓
Phase 4A prompt says "do not proceed" (DEFECT-006: absolute stop)
    ↓
No mission-level completion check (DEFECT-007: no predicate)
    ↓
Total: 6 prompts for something that needed 2-3
```
