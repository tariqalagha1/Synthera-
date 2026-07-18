# Gate Semantics Correction

## Problem: Three Independent State Dimensions Collapsed Into One Text Label

The current TDTE system emits a single text string for each phase decision:

```
"OBLIGATE RECIPROCAL CIRCUIT VALIDATED"
"ADVANCE TO PHASE 5 AS HYPOTHESIS ONLY"
"READY FOR CAUSAL EXPERIMENTS"
```

These strings conflate THREE independent dimensions:

1. **Scientific Classification** — What does the evidence say?
2. **Routing Decision** — What should the system do next?
3. **Mission Status** — Is the overall disease mission complete?

---

## Current Gate Values and Their Ambiguities

| Current Gate Text | Scientific Classification | Routing Decision | Mission Status |
|------------------|--------------------------|-----------------|----------------|
| "OBLIGATE RECIPROCAL CIRCUIT VALIDATED" | Implies L4-L5 evidence (WRONG — corrected to hypothesis) | Implies advance to Phase 5 | Implies mission continues |
| "ADVANCE TO PHASE 5 AS HYPOTHESIS ONLY" | Hypothesis, not validated | Advance (but text label, not action) | Implies mission continues |
| "READY FOR CAUSAL EXPERIMENTS" | Experimental package designed, not executed | Hold for lab execution (but says "READY") | Unknown — is the mission done? |
| "ADVANCE WITH CONDITIONAL HUBS" | Some hubs validated, some conditional | Advance (to Phase 4) | Mission continues |
| "APPROVE_WITH_RESERVATIONS" | Committee vote label | Unknown — depends on phase context | Unknown |

---

## Corrected Gate Schema

Every gate decision must separate:

```python
from dataclasses import dataclass
from enum import Enum

class ScientificClassification(str, Enum):
    EXPERIMENTALLY_VALIDATED = "EXPERIMENTALLY_VALIDATED"
    LITERATURE_SUPPORTED_HYPOTHESIS = "LITERATURE_SUPPORTED_HYPOTHESIS"
    PARTIALLY_EXPERIMENTALLY_SUPPORTED = "PARTIALLY_EXPERIMENTALLY_SUPPORTED"
    COMPUTATIONALLY_PRIORITIZED = "COMPUTATIONALLY_PRIORITIZED"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    FALSIFIED = "FALSIFIED"

class RoutingDecision(str, Enum):
    ADVANCE_TO_NEXT_PHASE = "ADVANCE_TO_NEXT_PHASE"  # validated path
    ADVANCE_AS_HYPOTHESIS = "ADVANCE_AS_HYPOTHESIS"  # hypothesis-only path
    HOLD_FOR_EVIDENCE = "HOLD_FOR_EVIDENCE"           # need more data
    HOLD_FOR_EXPERIMENT = "HOLD_FOR_EXPERIMENT"       # lab experiments needed
    HOLD_FOR_HUMAN = "HOLD_FOR_HUMAN"                 # requires user decision
    TERMINATE_MODEL = "TERMINATE_MODEL"               # specific model killed
    TERMINATE_MISSION = "TERMINATE_MISSION"           # all models falsified
    REROUTE_TO_AUDIT = "REROUTE_TO_AUDIT"            # evidence quality concern

class MissionStatus(str, Enum):
    IN_PROGRESS = "IN_PROGRESS"          # more phases remain
    AWAITING_EXPERIMENT = "AWAITING_EXPERIMENT"  # lab execution needed
    AWAITING_HUMAN = "AWAITING_HUMAN"    # user decision needed
    COMPLETE = "COMPLETE"                # all phases done
    TERMINATED = "TERMINATED"            # killed

@dataclass
class GateResult:
    scientific_classification: ScientificClassification
    routing_decision: RoutingDecision
    mission_status: MissionStatus
    next_phase_id: str | None           # e.g., "phase5h", "phase6"
    rationale: str
    evidence_summary: dict
```

---

## TDTE-EXEC-003 Gates, Corrected

| Phase | Current Gate | Scientific Classification | Routing Decision | Mission Status | Next Phase |
|-------|-------------|--------------------------|-----------------|----------------|-----------|
| Phase 2 | "APPROVE_WITH_RESERVATIONS" | LITERATURE_SUPPORTED_HYPOTHESIS | ADVANCE_TO_NEXT_PHASE | IN_PROGRESS | Phase 3 |
| Phase 3 | "ADVANCE WITH CONDITIONAL HUBS" | PARTIALLY_EXPERIMENTALLY_SUPPORTED (TRM at L3, KC at L2) | ADVANCE_AS_HYPOTHESIS | IN_PROGRESS | Phase 4 |
| Phase 4 | "OBLIGATE RECIPROCAL CIRCUIT VALIDATED" | **WAS WRONG** → Corrected to LITERATURE_SUPPORTED_HYPOTHESIS | **SHOULD HAVE BEEN** REROUTE_TO_AUDIT | IN_PROGRESS | Phase 4A |
| Phase 4A | "ADVANCE TO PHASE 5 AS HYPOTHESIS ONLY" | LITERATURE_SUPPORTED_HYPOTHESIS | ADVANCE_AS_HYPOTHESIS | IN_PROGRESS | Phase 5H |
| Phase 5H | "READY FOR CAUSAL EXPERIMENTS" | LITERATURE_SUPPORTED_HYPOTHESIS | HOLD_FOR_EXPERIMENT | AWAITING_EXPERIMENT | Phase 6 (BLOCKED) |

---

## Gate Routing Table

```python
GATE_ROUTING_TABLE = {
    # Scientific classification → routing decision → next action
    RoutingDecision.ADVANCE_TO_NEXT_PHASE: "invoke_next_phase()",
    RoutingDecision.ADVANCE_AS_HYPOTHESIS: "invoke_next_phase(hypothesis_only=True)",
    RoutingDecision.HOLD_FOR_EVIDENCE: "persist_state() + await_evidence()",
    RoutingDecision.HOLD_FOR_EXPERIMENT: "persist_state() + flag_for_lab_execution()",
    RoutingDecision.HOLD_FOR_HUMAN: "persist_state() + notify_user()",
    RoutingDecision.TERMINATE_MODEL: "remove_model_from_state() + advance_with_surviving_models()",
    RoutingDecision.TERMINATE_MISSION: "finalize_and_stop()",
    RoutingDecision.REROUTE_TO_AUDIT: "invoke_audit_phase()",
}
```

---

## Implemented: What Happens When a Gate Says "ADVANCE"

Currently: `"ADVANCE TO PHASE 5 AS HYPOTHESIS ONLY"` → text in JSON → user reads it → user types new prompt → Phase 5H starts.

Corrected: `RoutingDecision.ADVANCE_AS_HYPOTHESIS` → router maps to `invoke_next_phase(hypothesis_only=True)` → Phase 5H script executes automatically with hypothesis flag.

---

## The Critical Distinction

"ADVANCE AS HYPOTHESIS ONLY" is:
- A **scientific classification** (the model is a hypothesis, not validated)
- A **routing decision** (advance — don't stop)
- Not a **mission completion signal** (the disease mission continues)

Currently, the system treats it as a text label that implies all three but triggers none.

The fix: Gate is a structured type. The routing field triggers automatic action. The classification field governs behavior within the next phase. The mission status field determines whether the overall journey continues.
