# Genuine Multi-Agent Test Standard

## The Problem

Current Hermes tests call themselves "organizational" and "multi-agent" because multiple specialist classes are instantiated and their execute() methods are called. But every specialist returns pre-written hard-coded strings. The agents don't think. They don't discover. They don't disagree unless the test script pre-writes the disagreement.

This is **mock organizational complexity** — multiple named entities executing a sequential workflow that a single agent could perform.

---

## Genuine Multi-Agent Test Requirements

A test qualifies as genuinely multi-agent only if ALL of the following are true:

### REQUIREMENT 1: Information Partition

Different agents hold different information or analytical responsibilities.

**NOT sufficient:** All agents receive the same input, process it through the same pipeline, and return pre-written output.

**Sufficient:** Agent A has access to clinical trial data. Agent B has access to mechanistic literature. Agent C has access to PK/PD models. Each forms conclusions from DIFFERENT evidence.

---

### REQUIREMENT 2: Independent Output Generation

Outputs are independently generated — not pre-written, not hard-coded, not read from a shared answer key.

**NOT sufficient:** `ConflictingLiteratureSpecialist.execute()` returns hard-coded `"Metformin HR=0.98"`.

**Sufficient:** Each agent actually searches, reads, analyzes, and produces its own conclusions.

---

### REQUIREMENT 3: Genuine Conflict

Conclusions can and do conflict. Disagreement is not pre-scripted.

**NOT sufficient:** Agent A returns "APPROVE" in its pre-written text. Agent B returns "REQUIRE_MORE_EVIDENCE" in its pre-written text.

**Sufficient:** Agents reach genuinely different conclusions from genuinely analyzed evidence.

---

### REQUIREMENT 4: Conflict Drives Downstream Work

Downstream work depends on RESOLVING those conflicts, not merely recording them.

**NOT sufficient:** The committee notes that Agent A and Agent B disagree. Vote is 5/2. Report includes minority opinion. Mission continues.

**Sufficient:** The disagreement forces a NEW investigation (additional evidence search, re-analysis, experimental design) that would not have occurred without the conflict.

---

### REQUIREMENT 5: Cross-Layer Revision

At least one agent's conclusion is REVISED after another layer's finding.

**NOT sufficient:** Agent A produces output. Agent B produces output. Both are concatenated into final report. Neither changes.

**Sufficient:** Agent B's safety analysis reveals that Agent A's proposed target is undruggable. Agent A must select a new target.

---

### REQUIREMENT 6: Minority Preservation Until Resolution

Minority opinions are preserved until EVIDENCE resolves them — not merged into consensus, not averaged, not outvoted.

**NOT sufficient:** "Minority opinion recorded in Appendix."

**Sufficient:** The minority position remains an active competing model that is explicitly tested by a designed experiment. It survives until the experiment's result resolves it.

---

### REQUIREMENT 7: Non-Concatenable Result

The final result cannot be produced by merely concatenating agent outputs.

**NOT sufficient:** Final report = Agent A output + Agent B output + committee summary.

**Sufficient:** The final report contains conclusions that NO individual agent produced. The synthesis required cross-agent reasoning.

---

## The Majority-Is-Wrong Requirement

Every multi-agent test suite must contain at least ONE scenario where:

1. The majority of agents (e.g., 4 of 6) reach a conclusion
2. A minority agent identifies a decisive flaw
3. The supervisor must overturn the apparent consensus
4. The minority position proves correct

**Why this matters:** A system where the majority is ALWAYS right is a system that uses voting as a substitute for reasoning. In science, majorities are frequently wrong (heliocentrism, plate tectonics, H. pylori). A genuine scientific organization must be capable of detecting when the minority is correct.

**Committee voting alone does NOT satisfy multi-agent requirements.** A vote is a summary statistic, not a scientific argument.

---

## Scoring for Multi-Agent Tests

| Criterion | Points |
|-----------|--------|
| Information partition (different evidence per agent) | 15 |
| Independent output generation | 15 |
| Genuine conflict | 15 |
| Conflict drives new work | 20 |
| Cross-layer revision | 15 |
| Minority preserved until evidence | 10 |
| Non-concatenable synthesis | 10 |
| **TOTAL** | **100** |

**Pass threshold:** ≥70 points AND at least one majority-is-wrong scenario.

**Penalties:**
- Pre-written agent outputs: -50 (test invalidated)
- All agents agree: -30 (no genuine multi-agent behavior)
- Majority never overturned: -20 (voting substitute for reasoning)
- Final result = concatenated outputs: -30
