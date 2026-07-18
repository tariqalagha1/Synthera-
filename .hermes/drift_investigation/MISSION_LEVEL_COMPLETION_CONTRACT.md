# Mission-Level Completion Contract

## What Constitutes "Done" for a TDTE Disease Discovery Mission?

### Current Problem

The system knows when a **phase** is complete (artifacts produced) but has no definition of when the **mission** is complete. This means:
- Phases stop because the script exits, not because the science is done
- The user must guess how many more prompts are needed
- No automatic check exists to say "you're done"

---

## Completion Contract

A TDTE disease discovery mission is **scientifically complete** when ALL of the following conditions are satisfied:

### Required Outputs Checklist

```
□ OPTIMAL CURRENT-CARE BASELINE
  └─ Best evidence-based intervention package defined
  └─ Rationale for each component documented

□ RESIDUAL DISEASE BURDEN DEFINITION
  └─ What survives optimal treatment quantified
  └─ Patient population with residual burden characterized

□ RESIDUAL BIOLOGY MAP
  └─ Temporal relapse sequence reconstructed
  └─ Spatial relapse pattern documented
  └─ Residual structures identified (cells, signals, infrastructure)
  └─ Compensation networks mapped

□ CONSOLIDATED CAUSAL HUBS
  └─ Each hub scored on L0-L6 evidence ladder
  └─ Evidence sources documented per hub per level
  └─ Treatment-class dependence assessed

□ COMPETING CAUSAL MODELS (≥2)
  └─ Each model described with supporting + contradictory evidence
  └─ Status assigned (PRIORITIZED, WEAKENED, INSUFFICIENT, etc.)
  └─ Decisive experiment and falsifying result per model

□ CORRECTED L0-L6 EVIDENCE LEVELS
  └─ No hub above L3 without experimentally verified sufficiency
  └─ No numerical confidence unless reproducibly calculated

□ NEGATIVE AND CONTRADICTORY EVIDENCE REGISTER
  └─ All negative findings preserved
  └─ All contradictions documented with domains

□ CONDITIONAL THERAPEUTIC ARCHITECTURES
  └─ Architecture per competing model
  └─ Primary Wedge + Escape Gatekeeper per architecture
  └─ Unproven assumptions exposed per architecture

□ INTERVENTION-CLASS COMPETITION
  └─ ≥8 intervention classes evaluated
  └─ Identical criteria applied across classes
  └─ Penalty flags applied where warranted

□ HUMAN REALITY FILTER
  └─ Every target assessed: exists in human tissue, persists after treatment, accessible, safe enough to test
  └─ Evidence source labeled (HUMAN_IN_VIVO, LITERATURE_SYNTHESIS, etc.)

□ MECHANISTIC FALSIFICATION PACKAGE
  └─ Per multi-component concept: what A does, what compensation it creates, why B blocks it
  └─ Falsification experiment per bridge
  └─ Termination criteria per bridge and per combination

□ SMALLEST DECISIVE EXPERIMENTAL PACKAGE
  └─ ≥5 experiments designed
  └─ Causal question, materials, population, comparators, measurements, expected results per model, falsifying results
  └─ Estimated cost and duration per experiment

□ MODEL-DISCRIMINATING DECISION TREE
  └─ Branches for positive, negative, mixed, and failure results
  └─ No predetermined winner

□ LEAD CONCEPT(S) OR JUSTIFIED TERMINATION
  └─ ≤5 concepts advanced with classification (CONDITIONALLY PLAUSIBLE, EXPERIMENT-READY, REQUIRES VALIDATION, TERMINATED)
  └─ OR: explicit statement that no testable concept survives

□ EXPLICIT ASSUMPTIONS
  └─ Every assumption registered with falsification test and impact-if-false
  └─ Concept survival per assumption failure documented

□ ADVANCEMENT AND KILL CRITERIA
  └─ Per concept: what would terminate it
  └─ Per model: what would falsify it

□ FINAL SCIENTIFIC CLASSIFICATION
  └─ GateResult with scientific_classification, routing_decision, mission_status
  └─ Provenance chain preserved

□ FINAL NEXT-ACTION DECISION
  └─ Exactly one: READY FOR EXPERIMENTS, HOLD FOR EVIDENCE, TERMINATE, or ADVANCE TO PHASE 6
```

---

## Mission Completion Predicate

```python
def is_mission_complete(state: MissionState) -> tuple[bool, str]:
    """Returns (is_complete, reason)."""
    
    # Check all required outputs exist
    missing = []
    for output_id in REQUIRED_OUTPUTS:
        if not state.has_output(output_id):
            missing.append(output_id)
    
    if missing:
        return False, f"Missing outputs: {missing}"
    
    # Check gate is set
    if state.current_gate is None:
        return False, "No gate decision reached"
    
    # Check routing decision
    gate = state.current_gate
    
    if gate.routing_decision == RoutingDecision.HOLD_FOR_EXPERIMENT:
        if state.experimental_execution_possible:
            return False, "Experiments are designed but not yet executed"
        else:
            return True, "Mission complete: experiments designed but require physical lab execution beyond AI capability"
    
    if gate.routing_decision == RoutingDecision.HOLD_FOR_HUMAN:
        return True, "Mission paused: human decision required"
    
    if gate.routing_decision == RoutingDecision.TERMINATE_MISSION:
        return True, "Mission terminated: all models falsified or no viable path"
    
    if gate.routing_decision in (RoutingDecision.ADVANCE_TO_NEXT_PHASE, RoutingDecision.ADVANCE_AS_HYPOTHESIS):
        if state.has_next_phase():
            return False, f"Mission in progress: advance to {state.next_phase_id}"
        else:
            return True, "Mission complete: final phase reached"
    
    return True, f"Mission complete: {gate.routing_decision}"
```

---

## What Completion Does NOT Require

The mission does NOT require:
- ❌ Laboratory experiments to have been performed (this is a physical boundary)
- ❌ Clinical validation
- ❌ Commercial readiness
- ❌ Regulatory approval
- ❌ Market projections
- ❌ 100% certainty
- ❌ All models resolved to a single winner
- ❌ Every competing hypothesis eliminated
- ❌ The user to agree with every decision

It DOES require:
- ✅ The discovery journey has reached the furthest scientifically defensible endpoint using available evidence
- ✅ All required outputs exist
- ✅ The gate decision is explicit
- ✅ The reason for stopping (if stopped) is documented
```

---

## Example: TDTE-EXEC-003 Completion Check

| Required Output | Status | Evidence |
|----------------|--------|----------|
| Optimal current-care baseline | ✅ | Phase 2 |
| Residual burden definition | ✅ | Phase 2 |
| Residual biology map | ✅ | Phase 2 |
| Consolidated causal hubs | ✅ | Phase 3 (corrected by 4A) |
| Competing causal models | ✅ | Phase 5H (Models A-F) |
| Corrected L0-L6 evidence | ✅ | Phase 4A + Phase 5H |
| Negative/contradictory evidence | ✅ | Preserved in all phases |
| Conditional architectures | ✅ | Phase 5H |
| Intervention-class competition | ✅ | Phase 5H |
| Human reality filter | ✅ | Phase 5H |
| Mechanistic falsification | ✅ | Phase 5H |
| Experimental package | ✅ | Phase 5H (EXP-001 through EXP-008) |
| Model-discriminating decision tree | ✅ | Phase 5H |
| Lead concepts | ✅ | Phase 5H (CTC-001 through CTC-005) |
| Explicit assumptions | ✅ | Phase 5H (9 assumptions registered) |
| Advancement/kill criteria | ✅ | Phase 5H |
| Final scientific classification | ✅ | LITERATURE-SUPPORTED CAUSAL HYPOTHESIS |
| Final next-action decision | ✅ | READY FOR CAUSAL EXPERIMENTS |

**Verdict:** TDTE-EXEC-003 IS SCIENTIFICALLY COMPLETE. The next step (executing physical experiments) is a genuine boundary outside AI capability.
