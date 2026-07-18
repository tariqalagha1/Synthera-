# Minimal Repair Plan

## Principle

Do not rebuild Hermes. Add the smallest possible components that enable continuous multi-phase execution.

## Repairs (6 Items)

---

### REPAIR-1: Mission-Level Prompt Template

**What:** One prompt template that authorizes end-to-end execution rather than phase-local execution.

**Location:** `~/.hermes/templates/tdte_mission_prompt.md`

**Content:**
```markdown
Execute [MISSION_ID] — [DISEASE] [OBJECTIVE] end-to-end.

Continue automatically through every downstream TDTE phase according to the 
TDTE-PROD-001 production protocol. At each phase completion:
- If gate = ADVANCE: continue to next phase automatically
- If gate = ADVANCE_AS_HYPOTHESIS: continue with hypothesis-only flag
- If gate = REROUTE_TO_AUDIT: execute audit, then continue
- If gate = HOLD_FOR_EXPERIMENT: persist state, flag for lab execution, stop
- If gate = HOLD_FOR_HUMAN: present options, persist state, stop
- If gate = TERMINATE: document termination, stop

Do not stop merely because a phase artifact was produced.
Do not require a new prompt for ADVANCE gates.
Produce all required deliverables per phase.
Stop only at genuine scientific, safety, resource, or user-decision boundaries.
```

**Effort:** Write one markdown file. No code changes.

---

### REPAIR-2: GateResult Dataclass (Structured Gate)

**What:** Replace text-only gate labels with structured `GateResult` that includes routing.

**Location:** `src/synthera/state/schema.py` (add to existing file)

**Code:**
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
    ADVANCE_TO_NEXT_PHASE = "ADVANCE_TO_NEXT_PHASE"
    ADVANCE_AS_HYPOTHESIS = "ADVANCE_AS_HYPOTHESIS"
    ADVANCE_WITH_COMPETING_MODELS = "ADVANCE_WITH_COMPETING_MODELS"
    ADVANCE_WITH_SURVIVING_MODELS = "ADVANCE_WITH_SURVIVING_MODELS"
    HOLD_FOR_EVIDENCE = "HOLD_FOR_EVIDENCE"
    HOLD_FOR_EXPERIMENT = "HOLD_FOR_EXPERIMENT"
    HOLD_FOR_HUMAN = "HOLD_FOR_HUMAN"
    HOLD_FOR_REDESIGN = "HOLD_FOR_REDESIGN"
    TERMINATE_MODEL = "TERMINATE_MODEL"
    TERMINATE_MISSION = "TERMINATE_MISSION"
    REROUTE_TO_AUDIT = "REROUTE_TO_AUDIT"

class MissionStatus(str, Enum):
    IN_PROGRESS = "IN_PROGRESS"
    AWAITING_EXPERIMENT = "AWAITING_EXPERIMENT"
    AWAITING_HUMAN = "AWAITING_HUMAN"
    COMPLETE = "COMPLETE"
    TERMINATED = "TERMINATED"

@dataclass
class GateResult:
    scientific_classification: ScientificClassification
    routing_decision: RoutingDecision
    mission_status: MissionStatus
    next_phase_id: str | None = None
    rationale: str = ""
```

**Effort:** Add ~50 lines to existing schema file. Backward compatible (old gate values remain as text labels for reports).

---

### REPAIR-3: Phase Return Contract (Script Modification)

**What:** Each phase script's `main()` returns a structured result instead of just exiting.

**Location:** All `tdte_exec_003_phase*.py` scripts

**Change:** At the end of each script's `if __name__ == "__main__"` block, add:
```python
# Return structured result for mission driver
result = {
    "phase": "phase4a",
    "gate": GateResult(
        scientific_classification=ScientificClassification.LITERATURE_SUPPORTED_HYPOTHESIS,
        routing_decision=RoutingDecision.ADVANCE_AS_HYPOTHESIS,
        mission_status=MissionStatus.IN_PROGRESS,
        next_phase_id="phase5h",
        rationale="Phase 4 conclusions corrected: LITERATURE-SUPPORTED HYPOTHESIS"
    ),
    "state_file": "/data/workspace/.hermes/mission_state_tdte_exec_003.json",
}
print(json.dumps({"__tdte_gate__": result["gate"].__dict__}))
```

**Effort:** ~10 lines per script. 5 scripts = ~50 lines total. Only the return statement changes.

---

### REPAIR-4: Mission State Persistence

**What:** A single JSON file that tracks the mission across phases.

**Location:** `.hermes/mission_state_{mission_id}.json`

**Schema:**
```json
{
  "mission_id": "TDTE-EXEC-003",
  "disease": "Psoriasis",
  "phases_completed": ["phase2", "phase3", "phase4", "phase4a"],
  "current_phase": "phase5h",
  "current_gate": {
    "scientific_classification": "LITERATURE_SUPPORTED_HYPOTHESIS",
    "routing_decision": "HOLD_FOR_EXPERIMENT",
    "mission_status": "AWAITING_EXPERIMENT"
  },
  "flags": {"hypothesis_only": true},
  "state_summary": {
    "hubs": {"TRM": "L3", "KC": "L2", "niche": "L1"},
    "surviving_models": ["A", "C", "E", "F"],
    "killed_models": ["B"],
    "concepts_advanced": 5,
    "experiments_designed": 8
  },
  "started_at": "2026-07-13T00:00:00",
  "last_updated": "2026-07-13T20:15:00"
}
```

**Effort:** Add `save_mission_state()` and `load_mission_state()` functions (~30 lines). Each phase script calls these at start and end.

---

### REPAIR-5: Conditional Stop Language Replacement

**What:** Replace absolute stop instructions with conditional routing in user prompts.

**Location:** Not in code — this is a prompt-authoring guideline.

**Before:**
```
Do not proceed to Phase 5. Do not design therapies.
```

**After:**
```
Correct the evidence classification. Continue to Phase 5 under the corrected 
classification (HYPOTHESIS ONLY). Do not make validated therapeutic claims.
```

**Effort:** Guidelines for prompt authors. No code changes.

---

### REPAIR-6: Mission Driver Script (Optional — for automated chaining)

**What:** A thin wrapper that chains phase scripts based on gate decisions.

**Location:** `tdte_exec_003_master.py`

**Pseudocode:**
```python
#!/usr/bin/env python3
"""TDTE-EXEC-003 — End-to-end mission driver."""
import subprocess, json, sys, os

PHASE_SCRIPTS = {
    "phase2": "tdte_exec_003.py",
    "phase3": "tdte_exec_003_phase3.py",
    "phase4": "tdte_exec_003_phase4.py",
    "phase4a": "tdte_exec_003_phase4a_audit.py",
    "phase5h": "tdte_exec_003_phase5h.py",
}

def run_phase(phase_id, flags=None):
    script = PHASE_SCRIPTS[phase_id]
    env = os.environ.copy()
    if flags:
        env["TDTE_FLAGS"] = json.dumps(flags)
    result = subprocess.run([sys.executable, script], capture_output=True, text=True, env=env)
    # Parse gate from stdout
    for line in result.stdout.split('\n'):
        if '__tdte_gate__' in line:
            return json.loads(line)['__tdte_gate__']
    return None

def main():
    current = "phase2"  # or load from state
    flags = {}
    
    while current:
        print(f"Executing {current}...")
        gate = run_phase(current, flags)
        
        if gate is None:
            print(f"ERROR: {current} returned no gate")
            break
        
        routing = gate.get('routing_decision', '')
        
        if routing.startswith('HOLD') or routing == 'TERMINATE_MISSION':
            print(f"STOP: {routing} — {gate.get('rationale', '')}")
            break
        
        next_phase = gate.get('next_phase_id')
        if not next_phase:
            print("Mission complete — no next phase")
            break
        
        current = next_phase
        flags = {"hypothesis_only": routing == "ADVANCE_AS_HYPOTHESIS"}

if __name__ == "__main__":
    main()
```

**Effort:** ~50 lines. Optional — the routing spec works without this if the assistant performs the chaining in-process.

---

## Repair Summary

| Repair | Type | Effort | Lines Changed | Impact |
|--------|------|--------|--------------|--------|
| REPAIR-1 | Prompt template | 5 min | New file | HIGH — enables continuous execution |
| REPAIR-2 | Schema addition | 15 min | +50 lines | HIGH — structured gate semantics |
| REPAIR-3 | Script modification | 30 min | +50 lines (5 scripts) | MEDIUM — enables phase chaining |
| REPAIR-4 | State persistence | 30 min | +30 lines + new functions | HIGH — prevents context loss |
| REPAIR-5 | Prompt guideline | 5 min | Documentation | MEDIUM — prevents unnecessary stops |
| REPAIR-6 | Driver script (optional) | 30 min | +50 lines | MEDIUM — automated chaining |
| **TOTAL** | | **~2 hours** | **~180 lines** | |

---

## What This Repair Does NOT Change

- ❌ No new orchestration engine
- ❌ No new governance framework  
- ❌ No new committee structure
- ❌ No new organizational layers
- ❌ No new pipeline stages
- ❌ No changes to the Synthera enterprise codebase (only schema additions)
- ❌ The existing OrchestrationEngine, StateMachine, and LangGraph workflow remain untouched

The repair adds the minimal routing metadata that converts "text labels that describe what to do" into "structured decisions that trigger the next action."
