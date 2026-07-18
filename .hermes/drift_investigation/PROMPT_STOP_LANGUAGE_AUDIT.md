# Prompt Stop Language Audit

## Methodology

Audited the stop/termination language found in the TDTE-EXEC-003 prompts. Sources: prompts visible in context compaction, current investigation prompt, and script-level termination patterns.

---

## Findings

### PROMPT-LANG-001: "Do not proceed to Phase 5. Do not design therapies."

**Source:** Phase 4A audit prompt (2026-07-13)

**Why Included:** Phase 4 had incorrectly claimed "OBLIGATE RECIPROCAL CIRCUIT VALIDATED" when zero experiments were performed. The prompt correctly prevented therapeutic design based on false validation.

**Was It Scientifically Necessary?** PARTIALLY. Preventing Phase 5 under the false "VALIDATED" label was correct. But the language was ABSOLUTE — it should have permitted hypothesis-conditioned continuation.

**Did It Block a Valid Branch?** YES. Phase 5H (conditional architecture under hypothesis-only flag) was a valid scientific branch. The absolute stop delayed it by requiring a separate prompt.

**Rewrite:**
```
INCORRECT: "Do not proceed to Phase 5. Do not design therapies."
BETTER:    "Correct the evidence classification. If the hypothesis survives audit (LITERATURE-SUPPORTED CAUSAL HYPOTHESIS), 
           continue to conditional therapeutic architecture under HYPOTHESIS ONLY flag. Do not make validated therapeutic claims."
```

---

### PROMPT-LANG-002: "Execute: PHASE 5H — CONDITIONAL THERAPEUTIC ARCHITECTURE"

**Source:** Phase 5H prompt (2026-07-13)

**Why Included:** Followed Phase 4A gate (ADVANCE TO PHASE 5 AS HYPOTHESIS ONLY). Scope was one phase.

**Was It Scientifically Necessary?** NO. Phase 5H was the natural continuation after Phase 4A. There was no reason this needed a separate prompt — Phase 4A's gate explicitly said "ADVANCE TO PHASE 5."

**Did It Block a Valid Branch?** No (Phase 5H was executed). But it added an unnecessary manual step.

**Rewrite:**
```
INCORRECT: "Execute: PHASE 5H — CONDITIONAL THERAPEUTIC ARCHITECTURE"
BETTER:    Part of a mission-level prompt: "Execute TDTE-EXEC-003. After Phase 4A audit, continue 
           automatically to Phase 5H conditional therapeutic architecture."
```

---

### PROMPT-LANG-003: "Do not proceed as though Phase 4 experimentally validated the psoriasis recurrence model."

**Source:** Phase 5H prompt (2026-07-13), Section 2

**Why Included:** Constraint to prevent the system from carrying forward the false validation claim.

**Was It Scientifically Necessary?** YES. This is a scientific constraint, not a stop instruction. It correctly routes to the hypothesis-only branch.

**Did It Block a Valid Branch?** NO. It constrains behavior within Phase 5H, not continuation to it.

**Rewrite:**
```
CURRENT:   "Do not proceed as though Phase 4 experimentally validated the psoriasis recurrence model."
           ← KEEP. This is a correct scientific constraint, not a stop instruction.
```

---

### PROMPT-LANG-004: "Do not rebuild Hermes architecture. Do not create new governance systems..."

**Source:** Phase 5H prompt (2026-07-13), header

**Why Included:** Prevent scope creep — the mission was Phase 5H, not an architectural overhaul.

**Was It Scientifically Necessary?** YES for Phase 5H scope. But it also implicitly prevents the system from adding the phase-routing infrastructure that would make continuous execution possible.

**Did It Block a Valid Branch?** INDIRECTLY — by preventing architectural additions, it prevents the build of the routing mechanism. But this is appropriate for a phase-specific prompt. The routing infrastructure should be built separately, not inside a disease mission.

**Rewrite:**
```
CURRENT:   "Do not rebuild Hermes architecture."
           ← KEEP in phase-specific prompts. Build routing infrastructure as a separate mission.
```

---

### PROMPT-LANG-005: "Produce deliverables and terminate."

**Source:** Implicit in all phase prompts — scope ends at "produce [deliverable list]."

**Why Included:** Phase prompts define specific deliverables. When all are produced, the phase is complete.

**Was It Scientifically Necessary?** NO. Deliverable completion should trigger the next phase, not termination.

**Did It Block a Valid Branch?** YES — every phase. This is the single most pervasive fragmentation mechanism.

**Rewrite:**
```
INCORRECT: "Produce: [output list]." (implied: then stop)
BETTER:    "Produce: [output list]. If gate = ADVANCE, continue to [next phase]. 
           If gate = HOLD, persist state and await. If gate = KILL/TERMINATE, stop."
```

---

### PROMPT-LANG-006 (In Current Prompt): "Do not begin another psoriasis scientific phase during this investigation."

**Source:** Current drift investigation prompt, Section 1

**Why Included:** The mission is an investigation, not a scientific continuation. Prevents scope confusion.

**Was It Scientifically Necessary?** YES — this is a correct meta-level constraint. The investigation is about the system, not about psoriasis.

**Did It Block a Valid Branch?** NO — it correctly routes to investigation scope.

**Rewrite:**
```
CURRENT:   "Do not begin another psoriasis scientific phase during this investigation."
           ← KEEP. Appropriate meta-constraint.
```

---

## Language Pattern Analysis

| Pattern | Count | Legitimate? | Recommendation |
|---------|-------|------------|----------------|
| "Do not proceed" (absolute) | 2 | 1 legitimate, 1 should be conditional | Replace with conditional routing |
| "Do not design/build/create" (scope constraint) | 3 | All legitimate | KEEP — scope constraints prevent mission creep |
| "Execute [PHASE X only]" (scope limitation) | 5 | None scientifically necessary | Replace with mission-level prompt |
| "Produce [outputs]" (implicit stop) | 5 | None necessary | Add continuation after delivery |
| "Do not begin [other scope]" (meta-constraint) | 1 | Legitimate | KEEP |

---

## The Rewrite Rule

**Replace:**
```
Execute Phase N. Produce outputs A, B, C.
```
*Interpretation: Do Phase N, then stop.*

**With:**
```
Execute TDTE-EXEC-003 end-to-end through all defined phases.
At each ADVANCE gate, continue to the next phase automatically.
Stop only when:
- A genuine scientific boundary is reached (lab experiment required, evidence unavailable)
- A KILL or TERMINATE decision is reached
- The user explicitly requests a pause
Produce all required deliverables. Flag any stop with explicit reason.
```
*Interpretation: Do the whole journey. Only stop when you must.*

---

## The Single Highest-Impact Rewrite

The prompt that defined Phase 4A said:

> "Do not proceed to Phase 5."

If it had said:

> "Correct the evidence classification. Continue to Phase 5 under the corrected classification (HYPOTHESIS ONLY). Do not make validated therapeutic claims."

...then Phase 5H would have executed in the same turn as Phase 4A. One less prompt. One less context reset. One less manual intervention.
