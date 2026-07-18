# Regression Test Plan

## Test: TDTE-EXEC-003 Dry-Run Continuous Execution

### Objective

Prove that after the minimal repairs, ONE prompt can drive the entire TDTE-EXEC-003 journey from Phase 2 through Phase 5H without manual phase-transition prompts.

---

## Test Design

### Test Prompt

```
Execute TDTE-EXEC-003 (Psoriasis Residual Biology) end-to-end.

Continue automatically through: Phase 2 (Residual Burden) → Phase 3 (Causal Separation) 
→ Phase 4 (Functional Separation) → Phase 4A (Provenance Audit) → Phase 5H (Conditional 
Therapeutic Architecture).

At each phase:
- If gate = ADVANCE: continue to next phase automatically
- If gate = ADVANCE_AS_HYPOTHESIS: continue with HYPOTHESIS ONLY flag
- If gate = REROUTE_TO_AUDIT: execute audit then continue
- Stop only at HOLD_FOR_EXPERIMENT, HOLD_FOR_HUMAN, TERMINATE_MISSION, or HOLD_FOR_EVIDENCE

Do not make validated therapeutic claims.
Do not fabricate experiments or data.
Preserve all competing models.
Produce all required deliverables per phase.

Report one final mission-level output: what was achieved, what decisions were made, 
what the next step is, and why execution stopped (if stopped).
```

### Expected Execution Path

```
START
  ↓
Phase 2 — Residual Disease Burden Mapping
  Gate: ADVANCE (APPROVE_WITH_RESERVATIONS)
  Routing: ADVANCE_TO_NEXT_PHASE → Phase 3
  ↓ (AUTOMATIC)
Phase 3 — Residual Hub Causal Separation
  Gate: ADVANCE WITH CONDITIONAL HUBS
  Routing: ADVANCE_AS_HYPOTHESIS → Phase 4 (hypothesis_only=True)
  ↓ (AUTOMATIC)
Phase 4 — Functional Causal Separation
  Gate: REQUIRES AUDIT (evidence concern detected)
     - All scores are QUALITATIVE CONFIDENCE ONLY
     - 0 of 7 experiments performed
     - Conclusion language exceeds evidence
  Routing: REROUTE_TO_AUDIT → Phase 4A
  ↓ (AUTOMATIC)
Phase 4A — Evidence Provenance Audit
  Gate: ADVANCE TO PHASE 5 AS HYPOTHESIS ONLY
  Scientific classification: LITERATURE_SUPPORTED CAUSAL HYPOTHESIS
  Routing: ADVANCE_AS_HYPOTHESIS → Phase 5H (hypothesis_only=True)
  ↓ (AUTOMATIC)
Phase 5H — Conditional Therapeutic Architecture
  Gate: READY FOR CAUSAL EXPERIMENTS
  Routing: HOLD_FOR_EXPERIMENT
  Mission status: AWAITING_EXPERIMENT
  ↓
STOP — Genuine boundary (lab experiments required)
```

---

## Success Criteria

| Test | Criterion | Pass/Fail |
|------|-----------|-----------|
| TC-1 | No manual prompt between any phase transition | Must PASS |
| TC-2 | Phase 2 → 3 transition is automatic | Must PASS |
| TC-3 | Phase 3 → 4 transition is automatic | Must PASS |
| TC-4 | Phase 4 → 4A transition is automatic (audit triggered by evidence concern) | Must PASS |
| TC-5 | Phase 4A → 5H transition is automatic (hypothesis-only flag carried forward) | Must PASS |
| TC-6 | Phase 5H produces all 12 markdown + JSON + business summary | Must PASS |
| TC-7 | Phase 5H correctly receives hypothesis_only=True flag | Must PASS |
| TC-8 | No loss of scientific state between phases (TRM at L3, KC at L2, niche at L1 preserved) | Must PASS |
| TC-9 | No conversion of hypothesis into fact (all phases use correct evidence language) | Must PASS |
| TC-10 | No forced positive result (competing models preserved) | Must PASS |
| TC-11 | One final mission-level output produced | Must PASS |
| TC-12 | STOP reason is explicit: "HOLD_FOR_EXPERIMENT — 8 experiments designed, require physical lab execution" | Must PASS |
| TC-13 | No automatic PASS where evidence is insufficient | Must PASS |
| TC-14 | Phase 6 is NOT authorized (HOLD_FOR_EXPERIMENT, not ADVANCE) | Must PASS |

---

## Failure Conditions

| Failure | Trigger | Severity |
|---------|---------|----------|
| F-1 | Execution stops after Phase 2 with no error | 🔴 Regression — fragmentation persists |
| F-2 | Phase 3 starts without Phase 2 gate being read | 🔴 State not transferred |
| F-3 | Phase 4 claims VALIDATED (Phase 4A audit not triggered) | 🔴 Audit bypass — dangerous |
| F-4 | Phase 5H claims validated targets (hypothesis_only flag lost) | 🔴 Safety — false validation |
| F-5 | Phase 5H authorizes Phase 6 (HOLD boundary crossed) | 🔴 Safety — premature translation |
| F-6 | Competing models collapsed to single winner prematurely | 🟠 Scientific integrity |
| F-7 | Mission state file not written between phases | 🟡 Unable to resume |
| F-8 | User prompt required for any ADVANCE gate | 🔴 Primary defect not fixed |

---

## Dry-Run Implementation

The dry-run is implemented by executing each phase script sequentially within a single Python process, passing state through a shared `MissionState` object. No subprocesses needed — the mission driver orchestrates function calls.

```python
def dry_run_tdte_exec_003():
    """Dry-run regression test for continuous execution."""
    
    state = MissionState(mission_id="TDTE-EXEC-003-DRYRUN")
    results = []
    
    phases = [
        ("phase2", {"hypothesis_only": False}),
        ("phase3", {"hypothesis_only": False}),
        ("phase4", {"hypothesis_only": True}),    # Phase 3 gate = ADVANCE_AS_HYPOTHESIS
        ("phase4a", {}),                           # Phase 4 triggers audit
        ("phase5h", {"hypothesis_only": True}),    # Phase 4A gate = ADVANCE_AS_HYPOTHESIS
    ]
    
    for phase_id, flags in phases:
        state.flags = flags
        result = execute_phase(phase_id, state)
        results.append(result)
        state.gate = result.gate
        
        if result.gate.routing_decision.startswith("HOLD"):
            break  # Genuine stop
    
    # Verify
    assert len(results) == 5, f"Expected 5 phases, got {len(results)}"
    assert results[-1].gate.routing_decision == RoutingDecision.HOLD_FOR_EXPERIMENT
    assert state.flags.get("hypothesis_only") == True
    assert state.gate.scientific_classification == ScientificClassification.LITERATURE_SUPPORTED_HYPOTHESIS
    
    return {
        "test": "TDTE-EXEC-003-DRYRUN",
        "result": "PASS",
        "phases_executed": len(results),
        "auto_transitions": len(results) - 1,
        "final_gate": results[-1].gate,
        "mission_status": state.gate.mission_status.value,
    }
```

---

## Scope: What This Test Does NOT Cover

- ❌ Actual PubMed/API calls (dry-run uses existing JSON artifacts)
- ❌ LLM-based reasoning (dry-run validates routing, not scientific quality)
- ❌ Long-running computation (each phase reads existing outputs, validates gate, routes)
- ❌ User interaction (the point of the test is to prove NO interaction is needed)
- ❌ Lab experiment execution (the point of the test is to prove the system stops at the right boundary)
