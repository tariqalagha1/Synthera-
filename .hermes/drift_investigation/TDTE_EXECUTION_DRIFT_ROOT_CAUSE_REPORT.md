# TDTE Execution Drift — Root Cause Report

**Investigation:** Why TDTE repeatedly fragments one disease-discovery journey into many disconnected prompts, phases, audits, summaries, and manual restarts.

**Date:** 2026-07-13

**Final Verdict:** MULTIFACTOR EXECUTION FAILURE

**Repair Verdict:** PROMPT AND ROUTING REPAIR (no major architectural change required)

---

## Root Cause: Three Converging Defects

TDTE-EXEC-003 required **6 separate user prompts** to advance from Phase 2 to Phase 5H. The fragmentation has three converging root causes, none of which require major architectural change:

### PRIMARY — Phase-Local Prompting (Defect A)

Every prompt Tariq sent defined exactly ONE phase and included explicit or implicit stop boundaries:

- Phase 2: "Execute TDTE-EXEC-003 Phase 2" — one phase. Assistant delivered it and stopped.
- Phase 3: "Execute TDTE-EXEC-003 Phase 3" — one phase. Assistant delivered it and stopped.
- Phase 4: "Execute TDTE-EXEC-003 Phase 4" — one phase. Assistant delivered it and stopped.
- Phase 4A: "Do not proceed to Phase 5. Do not design therapies." — EXPLICIT stop directive.
- Phase 5H: "Execute: PHASE 5H — CONDITIONAL THERAPEUTIC ARCHITECTURE" — one phase. "Do not proceed as though Phase 4 experimentally validated... Do not rebuild Hermes architecture."

The assistant correctly followed each prompt's scope. The fragmentation is prompt-level: each prompt authorizes one phase, delivers it, and stops. No prompt ever said "continue through all phases until the disease journey is complete."

**Severity:** HIGH — This is the dominant cause. The assistant executed what was asked, not what was implied by the overall mission.

### SECONDARY — No Phase-to-Phase Routing Logic (Defect K+L)

The Synthera codebase has an orchestration engine (`OrchestrationEngine`), a state machine (`FORWARD_FLOW`), and a LangGraph workflow — but NONE of them implement the TDTE disease discovery pipeline.

What exists:
- `workflow.py`: A LangGraph graph for VS-0001 drug repurposing (INTAKE → NORMALIZATION → DISCOVERY → ... → COMPLETE) — a one-shot drug repurposing flow
- `orchestration_engine.py`: A wave-based parallel executor for specialist work packages within a SINGLE manifest — no multi-phase continuation
- `state_machine.py`: `FORWARD_FLOW` follows VS-0001 lifecycle stages, not TDTE phases

What does NOT exist:
- No TDTE phase router (Phase 0 → 1 → 2 → 3 → 4 → 5 → 6)
- No gate-to-phase mapping (ADVANCE → next_phase)
- No mission-level state machine spanning multiple phases
- No conditional branch routing (validated vs hypothesis-only vs negative result)

Each phase script (`tdte_exec_003_phase4.py`, etc.) is a standalone Python program with `if __name__ == "__main__"`. It runs, produces a JSON report, prints to stdout, and exits. There is no code that chains phases. Every phase transition requires an external prompt.

**Severity:** HIGH — This is why even an assistant that wants to continue cannot: there is no mechanism to invoke the next phase programmatically.

### TERTIARY — Gate Decisions Lack Routing Semantics (Defect C)

Gate decisions are scientific classifications, not routing instructions. Examples:

| Phase | Gate Value | Scientific Meaning | Routing Behavior |
|-------|-----------|-------------------|-----------------|
| Phase 3 | ADVANCE WITH CONDITIONAL HUBS | TRM primary, KC secondary, niche supportive | None — output is a string in JSON |
| Phase 4 | OBLIGATE RECIPROCAL CIRCUIT VALIDATED | Model C selected (later corrected) | None — output is a string in JSON |
| Phase 4A | ADVANCE TO PHASE 5 AS HYPOTHESIS ONLY | Evidence quality classified | None — no mechanism to route |
| Phase 5H | READY FOR CAUSAL EXPERIMENTS | Experimental package designed | None — no mechanism to route |

Every gate produces a text label embedded in a JSON report. No gate triggers a function call. No gate maps to a next-phase invocation. The gate is purely documentary — it records what the organization decided, but the organization cannot act on its own decision without a new user prompt.

**Severity:** MEDIUM — Gate semantics are correct for classification but incomplete for execution. The gate tells you what to do next but cannot do it.

---

## Defect Classification Summary

| Defect ID | Description | Confirmed | Root Cause | Severity |
|-----------|-------------|-----------|------------|----------|
| **A** — Phase-Local Prompting | Each prompt authorizes one phase, scope is phase-local | YES | User prompt design | HIGH |
| **B** — Hard-Coded Termination | Scripts exit after artifact generation | YES | No continuation logic in scripts | MEDIUM |
| **C** — Gate Misinterpretation | Gate = classification, not routing instruction | YES | Output, not action | MEDIUM |
| **D** — Excessive Human Approval | Every transition requires new prompt | YES | No auto-continuation mechanism | HIGH |
| **E** — Artifact-First Optimization | System optimized for report production, not disease resolution | PARTIAL | Process design | LOW |
| **F** — Context Reset | State lost between prompts; each starts fresh | YES | No persistent mission state between sessions | HIGH |
| **G** — No Mission-Level Completion | System knows how to finish phases, not missions | YES | No mission-level predicate | HIGH |
| **H** — Overly Restrictive Safety Language | "Do not proceed" prevents conditional continuation | YES | Prompt language + no conditional routing | MEDIUM |
| **I** — Business Workflow Interference | Summaries and PASS labels don't affect routing | NOT applicable | They're outputs, not routing inputs | NONE |
| **J** — Computational Limits | Token/runtime/memory limits forced fragmentation | PARTIAL | Phase 5H is ~162KB — too large for single turn | LOW |
| **K** — Orchestrator Design Defect | Orchestrator runs one manifest, then stops | YES | Design is single-manifest, not multi-phase | HIGH |
| **L** — Missing Conditional Branches | Only PASS/FAIL logic, no hypothesis-only/experimental branches | YES | Gate semantics incomplete | MEDIUM |

---

## Why This Is Not a Major Architectural Defect

The existing architecture has:
- ✅ A state machine with transition validation
- ✅ An orchestration engine capable of wave-based execution
- ✅ A pipeline of specialist plugins
- ✅ Gate evaluation logic
- ✅ Audit and provenance tracking

What's missing is NOT new architecture — it's a routing table, a continuation rule, and mission-level scope.

The repair does not require:
- New orchestration engine
- New governance framework
- New committee structure
- New organizational layers
- New pipeline stages (TDTE-PROD-001 already has all phases defined)

The repair requires:
- One mission-level completion contract
- One phase routing table
- One continuation rule in the mission prompt
- Gate semantics that include next-phase routing
- State persistence between phases

This is a **prompt design and routing configuration** defect, not an architectural failure.

---

## The Execution Journey in One Sentence

**Each prompt asked for one phase. Each phase script was standalone. No code chained phases. The gate decisions were documentary, not executable. The organization produced excellent science but had no mechanism to continue on its own.**

---

## Final Verdict

**MULTIFACTOR EXECUTION FAILURE** — caused primarily by:
1. Phase-local prompting (A) — each prompt scoped to one phase
2. No phase-to-phase routing logic (K+L) — programs are standalone, gates are text labels
3. No mission-level completion condition (G) — system doesn't know when the journey is done

**Repair:** PROMPT AND ROUTING REPAIR — no major architectural change needed.
