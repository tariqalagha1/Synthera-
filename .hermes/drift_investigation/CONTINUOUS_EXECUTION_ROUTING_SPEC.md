# Continuous Execution Routing Specification

## The Rule

```
Continue automatically through every downstream TDTE phase whenever the current result 
maps to a predefined scientific branch. Do not require a new user prompt merely because 
a phase artifact was produced. Stop only at a genuine scientific, ethical, resource, 
or user-decision boundary.
```

---

## Branch Map

### BRANCH: Validated Causal Model

**Trigger:** Scientific classification = EXPERIMENTALLY_VALIDATED, at least one hub ≥ L4

| Gate | Next Phase | Flag |
|------|-----------|------|
| ADVANCE_TO_NEXT_PHASE | Phase 6 (translational) | validated=True |

**Continuation behavior:** Full therapeutic translation → clinical development pathway → regulatory strategy.

---

### BRANCH: Hypothesis-Only Causal Model

**Trigger:** Scientific classification = LITERATURE_SUPPORTED_HYPOTHESIS, no hub ≥ L4 experimentally

| Gate | Next Phase | Flag |
|------|-----------|------|
| ADVANCE_AS_HYPOTHESIS | Phase 5H (conditional architecture) | hypothesis_only=True |

**Continuation behavior:** Conditional architecture → reality filter → falsification → experimental package. All outputs carry "HYPOTHESIS ONLY" flag. No therapeutic claims above evidence level.

---

### BRANCH: Competing Unresolved Models

**Trigger:** Multiple models survive adjudication, none clearly dominant

| Gate | Next Phase | Flag |
|------|-----------|------|
| ADVANCE_WITH_COMPETING_MODELS | Phase 5H (parallel per-model architecture) | preserve_all=True |

**Continuation behavior:** Build conditional architecture per surviving model. Design model-discriminating experiments. No forced winner.

---

### BRANCH: Negative Result / Failed Experiment

**Trigger:** Designed experiment produces negative result, model weakened/falsified

| Gate | Next Phase | Flag |
|------|-----------|------|
| ADVANCE_WITH_SURVIVING_MODELS | Phase 5H (with reduced model set) | models_removed=[...] |

**Continuation behavior:** Remove falsified model. Continue with surviving models. If zero models survive, TERMINATE_MISSION.

---

### BRANCH: Failed Concept

**Trigger:** Therapeutic concept fails reality filter, mechanistic bridge disproved, or termination criteria met

| Gate | Next Phase | Flag |
|------|-----------|------|
| ADVANCE_WITH_SURVIVING_CONCEPTS | Same phase (continue with reduced concept set) | concepts_terminated=[...] |

**Continuation behavior:** Remove failed concept. Advance surviving concepts. If zero concepts survive, HOLD — no viable therapeutic architecture.

---

### BRANCH: Missing Evidence / Insufficient Data

**Trigger:** Evidence gaps prevent model adjudication or causal level assignment

| Gate | Next Phase | Flag |
|------|-----------|------|
| HOLD_FOR_EVIDENCE | None — await evidence | gap_description=... |

**Continuation behavior:** Persist mission state. Flag evidence gaps. Await (a) new published data, (b) user-provided data, or (c) authorization to proceed with higher uncertainty. This IS a legitimate stop.

---

### BRANCH: No Viable Therapeutic Architecture

**Trigger:** All concepts fail reality filter, mechanistic bridges disproven, or manufacturing infeasible

| Gate | Next Phase | Flag |
|------|-----------|------|
| HOLD_FOR_REDESIGN | None | reason=... |

**Continuation behavior:** Document failure. Preserve architecture design. Await new biological insight or technological capability. This IS a legitimate stop.

---

### BRANCH: Experiment-Ready

**Trigger:** Experimental package designed, concepts classified, decision tree complete

| Gate | Next Phase | Flag |
|------|-----------|------|
| HOLD_FOR_EXPERIMENT | None — await lab execution | experiment_ids=[...] |

**Continuation behavior:** Persist state. Flag experiments for execution. This IS a legitimate stop — physical experiments cannot be executed by the AI system.

---

### BRANCH: Audit Required

**Trigger:** Evidence quality concern detected, phase output may overstate evidence level

| Gate | Next Phase | Flag |
|------|-----------|------|
| REROUTE_TO_AUDIT | Phase 4A (audit) | concern=[...] |

**Continuation behavior:** Execute audit phase immediately. After audit, re-route based on corrected classification. No user prompt needed for audit if triggered algorithmically.

---

### BRANCH: Terminate Mission

**Trigger:** All models falsified, all concepts killed, no viable path, or explicit kill criteria met

| Gate | Next Phase | Flag |
|------|-----------|------|
| TERMINATE_MISSION | None | reason=... |

**Continuation behavior:** Document termination rationale. Preserve all evidence. Flag for organizational learning. STOP — mission complete with negative result.

---

### BRANCH: Human Decision Required

**Trigger:** Mutually exclusive options, resource allocation decision, safety/ethics boundary

| Gate | Next Phase | Flag |
|------|-----------|------|
| HOLD_FOR_HUMAN | None — await user | decision_options=[...] |

**Continuation behavior:** Present options with evidence. Await user choice. Resume from persisted state. This IS a legitimate stop.

---

## Routing Table Implementation

```python
TDTE_PHASE_ROUTING = {
    # Gate routing → (next_phase_function, kwargs)
    RoutingDecision.ADVANCE_TO_NEXT_PHASE: ("execute_phase", {"hypothesis_only": False}),
    RoutingDecision.ADVANCE_AS_HYPOTHESIS: ("execute_phase", {"hypothesis_only": True}),
    RoutingDecision.ADVANCE_WITH_COMPETING_MODELS: ("execute_phase", {"preserve_all_models": True}),
    RoutingDecision.ADVANCE_WITH_SURVIVING_MODELS: ("execute_phase", {"models": "surviving_only"}),
    RoutingDecision.ADVANCE_WITH_SURVIVING_CONCEPTS: ("continue_current_phase", {"concepts": "surviving_only"}),
    RoutingDecision.HOLD_FOR_EVIDENCE: ("persist_and_hold", {"reason": "evidence_gap"}),
    RoutingDecision.HOLD_FOR_EXPERIMENT: ("persist_and_hold", {"reason": "lab_required"}),
    RoutingDecision.HOLD_FOR_HUMAN: ("persist_and_hold", {"reason": "human_decision"}),
    RoutingDecision.HOLD_FOR_REDESIGN: ("persist_and_hold", {"reason": "no_viable_architecture"}),
    RoutingDecision.TERMINATE_MODEL: ("remove_model_and_advance", {}),
    RoutingDecision.TERMINATE_MISSION: ("finalize_mission", {"outcome": "TERMINATED"}),
    RoutingDecision.REROUTE_TO_AUDIT: ("execute_audit", {}),
}

# Phase sequence
TDTE_PHASE_SEQUENCE = [
    "phase0_disease_intake",
    "phase1_standard_of_care",
    "phase2_residual_burden",
    "phase3_causal_separation",
    "phase4_functional_separation",
    "phase5_conditional_architecture",     # HYPOTHESIS ONLY branch
    "phase5_validated_architecture",       # VALIDATED branch (if experiments passed)
    "phase6_translation",
]

def get_next_phase(current_phase_id: str, gate: GateResult) -> tuple[str | None, dict]:
    """Get next phase and flags based on current gate."""
    
    if gate.routing_decision in (RoutingDecision.HOLD_FOR_EVIDENCE, 
                                   RoutingDecision.HOLD_FOR_EXPERIMENT,
                                   RoutingDecision.HOLD_FOR_HUMAN,
                                   RoutingDecision.HOLD_FOR_REDESIGN):
        return None, {"hold_reason": gate.routing_decision.value}
    
    if gate.routing_decision == RoutingDecision.TERMINATE_MISSION:
        return None, {"terminated": True, "reason": gate.rationale}
    
    if gate.routing_decision == RoutingDecision.REROUTE_TO_AUDIT:
        return "audit_" + current_phase_id, {"audit": True}
    
    # Find next phase in sequence
    try:
        idx = TDTE_PHASE_SEQUENCE.index(current_phase_id)
        next_phase = TDTE_PHASE_SEQUENCE[idx + 1]
    except (ValueError, IndexError):
        return None, {"complete": True, "reason": "Last phase reached"}
    
    flags = {}
    if gate.routing_decision == RoutingDecision.ADVANCE_AS_HYPOTHESIS:
        flags["hypothesis_only"] = True
    
    return next_phase, flags
```

---

## The Continuation Loop

```python
def execute_mission(mission_id: str, start_phase: str = "phase0_disease_intake"):
    """Execute TDTE mission continuously until a genuine stop condition."""
    
    current_phase = start_phase
    state = load_mission_state(mission_id) or MissionState(mission_id=mission_id)
    
    while True:
        # Execute current phase
        result = execute_phase(current_phase, state, flags=state.flags)
        state.update(result)
        state.gate = result.gate
        
        # Check completion
        done, reason = is_mission_complete(state)
        if done:
            notify(f"Mission {mission_id} complete: {reason}")
            save_mission_state(state)
            return state
        
        # Get next phase
        next_phase, flags = get_next_phase(current_phase, state.gate)
        
        if next_phase is None:
            # Genuine stop condition
            notify(f"Mission {mission_id} holding: {flags}")
            save_mission_state(state)
            return state
        
        # Continue
        current_phase = next_phase
        state.flags = flags
        save_mission_state(state)
```

---

## What This Replaces

**BEFORE (current):**
```
User prompt → Phase N executes → produces JSON → exits → user reads JSON → 
types new prompt → new session → Phase N+1 loads JSON → executes → exits → ...
```
6 prompts, 6 sessions, 5 unnecessary stops.

**AFTER (proposed):**
```
User prompt → execute_mission() loop:
  Phase 2 → gate=ADVANCE → Phase 3 → gate=ADVANCE → Phase 4 → 
  gate=REROUTE_TO_AUDIT → Phase 4A → gate=ADVANCE_AS_HYPOTHESIS → 
  Phase 5H → gate=HOLD_FOR_EXPERIMENT → STOP (genuine boundary)
```
1-2 prompts, 1 session, 5 automatic transitions, 1 genuine stop.
