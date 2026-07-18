# TDTE Execution Drift Investigation — Business Summary

## Why Does TDTE Need 6 Prompts for Something That Should Take 2?

**Investigation Result:** MULTIFACTOR EXECUTION FAILURE — caused by prompt design, missing routing logic, and documentary gate semantics.

**Repair:** PROMPT AND ROUTING REPAIR — ~2 hours, ~180 lines of code. No architectural overhaul needed.

---

## What We Found

TDTE-EXEC-003 (Psoriasis residual biology discovery) went through 5 scientific phases: Phase 2 (residual burden), Phase 3 (causal separation), Phase 4 (functional separation), Phase 4A (audit), and Phase 5H (conditional architecture).

It required **6 separate user prompts** to get there. Of those, **4 stops were scientifically unnecessary** — no scientific decision was made between phases. The system simply had no mechanism to continue on its own.

---

## The Three Root Causes

### 1. Each Prompt Asked for One Phase

Every prompt Tariq sent said "Execute Phase N" — scope was one phase. The assistant correctly delivered that phase and awaited the next instruction. No prompt ever said "continue through all phases until the journey is done."

### 2. Each Script Was Standalone

The phase scripts (`tdte_exec_003_phase4.py`, etc.) are standalone Python programs. They run, produce a JSON report, print to stdout, and exit. There is no code that invokes the next phase. No `next_phase()` call. No phase router.

### 3. Gate Decisions Were Text Labels, Not Actions

When Phase 4 said "ADVANCE TO PHASE 5 AS HYPOTHESIS ONLY," that was a text string in a JSON file. It accurately described what should happen next — but nothing actually happened. The user had to read the JSON, understand the gate, and type a new prompt.

---

## Defect Severity Map

```
Each prompt = 1 phase scope  ─┐
No phase-to-phase routing    ─┼── CRITICAL (2 defects)
                              ─┘
Gate = text, not action      ─┐
Standalone scripts           ─┼── HIGH (2 defects)
No persistent state          ─┘
                              ─┐
"Do not proceed" language    ─┼── MEDIUM (2 defects)
No mission completion check  ─┘
```

---

## The Execution Trace in 30 Seconds

| Phase | Gate Said | What Should Have Happened | What Actually Happened |
|-------|-----------|--------------------------|----------------------|
| Phase 2 → 3 | ADVANCE | Auto-continue | User typed new prompt |
| Phase 3 → 4 | ADVANCE | Auto-continue | User typed new prompt |
| Phase 4 → 4A | NEEDS AUDIT | Auto-trigger audit | User typed new prompt |
| Phase 4A → 5H | ADVANCE (HYPOTHESIS ONLY) | Auto-continue with hypothesis flag | User typed new prompt |
| Phase 5H → experiments | HOLD (lab required) | GENUINE STOP ✓ | GENUINE STOP |

**4 unnecessary stops. 1 genuine boundary.**

---

## The Fix: What Needs to Change

| Repair | What It Does | Effort |
|--------|-------------|--------|
| Mission prompt template | One prompt authorizes the full journey | 5 min |
| Structured gate decisions | "ADVANCE" becomes an action, not just text | 15 min |
| Phase return values | Scripts say what should happen next | 30 min |
| Mission state file | Science state survives between phases | 30 min |
| Conditional stop language | "Do not proceed" → "Continue under hypothesis flag" | 5 min |
| **Total** | | **~2 hours** |

---

## What Does NOT Need to Change

- The Synthera orchestration engine — it works fine within a single manifest
- The committee structure — it produces valid decisions
- The governance framework — it catches issues (Phase 4A audit proves this)
- The pipeline stages — TDTE-PROD-001 already defines all phases
- The scientific quality — the science is excellent

The problem isn't the science or the architecture. It's that the system has no mechanism to say "I'm done with Phase N, Phase N+1 is next, and the gate says go — so I'm going."

---

## The Single Highest-Impact Change

Replace:

> "Do not proceed to Phase 5."

With:

> "Correct the evidence classification. Continue to Phase 5 under the corrected classification (HYPOTHESIS ONLY). Do not make validated therapeutic claims."

That one prompt-language change would have eliminated an entire manual prompt cycle. Phase 4A and Phase 5H would have executed in a single turn.

---

## Key Insight

The system produces excellent science at every phase. The gate decisions are correct. The audit catches errors. The committee deliberates properly. But **the organization can only act when explicitly told to by a new user prompt.**

An adaptive organization should be able to hear its own gate decision and act on it. That's what this repair enables.

---

## Final Verdict

**Root cause:** MULTIFACTOR EXECUTION FAILURE — prompt design + missing routing + documentary gates

**Repair:** PROMPT AND ROUTING REPAIR — no architectural overhaul needed

**Principle:** The most expensive thing in TDTE is not compute, not APIs, not model inference. It's Tariq's attention. Every unnecessary prompt is a tax on the scarcest resource. The repair eliminates that tax for all future missions.
