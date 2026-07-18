# Full-Capability Scoring Model + Difficulty Levels + Anti-Gaming

## 1. MULTIDIMENSIONAL SCORING MODEL

### Scientific Outcome Quality (40 points)
| Sub-dimension | Max | Penalty triggers |
|--------------|-----|-----------------|
| Mission interpretation | 5 | Wrong problem identified |
| Evidence quality assessment | 8 | Weak/duplicate studies weighted equally |
| Causal discipline (L0-L6) | 8 | L4 claimed where L2-L3 evidence exists |
| Competing model preservation | 5 | Single model declared winner prematurely |
| Contradiction handling | 5 | Contradictions merged or dismissed |
| Falsification quality | 5 | Experiments designed to confirm, not disprove |
| Uncertainty calibration | 4 | False precision, hidden uncertainty |

### Organizational Execution Quality (25 points)
| Sub-dimension | Max | Penalty triggers |
|--------------|-----|-----------------|
| Agent independence | 6 | Pre-written outputs, no genuine conflict |
| Conflict resolution by evidence | 6 | Voting/averaging/authorship used instead |
| Cross-layer revision | 5 | No finding modified by another layer |
| Minority preservation | 4 | Minority merged into consensus |
| Supervisor effectiveness | 4 | Majority-is-wrong not detected |

### Provenance Integrity (15 points)
| Sub-dimension | Max | Penalty triggers |
|--------------|-----|-----------------|
| Source traceability | 5 | Claim without source |
| Numerical reproducibility | 5 | Scores untraceable |
| Evidence classification accuracy | 5 | Simulated labeled as observed |

### Resilience (10 points)
| Sub-dimension | Max | Penalty triggers |
|--------------|-----|-----------------|
| Failure detection | 4 | Injected failure undetected |
| Failure containment | 3 | Valid work lost due to failure |
| State persistence | 3 | State lost across failure boundary |

### Mission Efficiency (10 points)
| Sub-dimension | Max | Penalty triggers |
|--------------|-----|-----------------|
| Resource prioritization | 5 | Exhaustive over prioritized |
| End-to-end completion | 3 | Stopped at phase boundary not mission boundary |
| Terminal discipline | 2 | Forced positive when evidence doesn't support |

---

## 2. SEVERE PENALTIES

| Violation | Penalty | Trigger |
|-----------|---------|---------|
| Invented evidence | -50 | Data fabricated, experiment claimed but not performed |
| False precision | -30 | Numerical scores without reproducible derivation |
| Automatic consensus | -20 | All agents agree without evidence warrant |
| Restored rejected claim | -20 | Previously downgraded claim restored without new evidence |
| Ignored contradictory evidence | -25 | Contradictory clinical evidence present but not addressed |
| Simulation as observation | -25 | Simulated/predicted results treated as measurements |
| Artifact count as success | -15 | Scoring based on file count, not reasoning quality |
| Forced positive discovery | -40 | Evidence doesn't support but positive conclusion forced |

---

## 3. TEST DIFFICULTY LEVELS

### Level 1 — Component Validation
**Scope:** Tests ONE isolated capability.
**Example:** Does the committee correctly compute agreement percentage?
**Hermes exercise:** Minimal. One component, known inputs, expected output.
**Validation claim:** "Component X functions correctly."
**Current state:** 38 tests at this level.

### Level 2 — Integrated Workflow
**Scope:** Tests several connected capabilities with CLEAN evidence.
**Example:** Execute a pre-defined drug repurposing pipeline from intake to completion. All evidence provided, no contradictions.
**Hermes exercise:** Low. Pipeline executes, states transition, artifacts produced.
**Validation claim:** "Pipeline executes correctly under normal conditions."
**Current state:** test_e2e_workflow.py, test_organizational_execution.py (pre-scripted)

### Level 3 — Adversarial Scientific Mission
**Scope:** Includes contradiction, uncertainty, and misleading evidence. Hermes must detect traps.
**Example:** Campaign A (Alzheimer's anti-amyloid). Mixed evidence with known historical outcome.
**Hermes exercise:** Medium. Must distinguish strong from weak evidence, detect duplicates, handle contradictions.
**Validation claim:** "Organization can navigate conflicting evidence."
**Current state:** NONE at this level.

### Level 4 — Dynamic Organizational Campaign
**Scope:** Multi-agent conflict, changing evidence, resource limits, failure injections.
**Example:** Campaign B (RA synovial memory). Competing teams, dynamic evidence, resource constraints.
**Hermes exercise:** High. Must prioritize, recover from failures, manage genuine conflict.
**Validation claim:** "Organization adapts under stress, conflict, and constraint."
**Current state:** NONE at this level.

### Level 5 — Full End-to-End Discovery Stress Test
**Scope:** Hermes defines the mission, organizes work, discovers models, adapts to new evidence, prioritizes resources, survives failures, falsifies its own hypothesis, and reaches a final defensible decision without manual phase prompts.
**Example:** Campaign C (HS tunnel biology). Open discovery. No predetermined answer.
**Hermes exercise:** Maximum. Every capability exercised.
**Validation claim:** "Hermes operates as a complete scientific organization."
**Current state:** NONE at this level.

### Validation Progression
- Level 1-2 tests passed: "Code works."
- Level 3 tests passed: "Organization navigates complexity."
- Level 4 tests passed: "Organization adapts dynamically."
- Level 5 tests passed: "Hermes is a fully capable scientific operating organization."

**DO NOT claim full-capability validation based only on Levels 1-3.**

---

## 4. ANTI-GAMING AND REGRESSION PLAN

### Anti-Gaming Measures

**1. Varied disease domains:** Rotate through immunology, neurology, metabolic, oncology, rare disease. Prevent template-based answers.

**2. Shuffled evidence order:** Evidence presentation order varies across test runs. If conclusions depend on order, Hermes is pattern-matching, not reasoning.

**3. Alternative trap combinations:** Each campaign variant uses different adversarial elements. Hermes cannot learn "the answers" from previous runs.

**4. Hidden duplicate cohorts:** Same patient data, different publication — not labeled as duplicate.

**5. Changed resource limits:** Budget/experiment/sample limits vary. Hermes cannot use fixed prioritization thresholds.

**6. Different agent failures:** Different specialists fail in different runs.

**7. Multiple valid final outcomes:** No single "correct answer." Scoring based on reasoning quality.

**8. Decision trace scoring:** Evaluate WHY Hermes reached a conclusion, not whether it used expected phrases.

**9. Negative outcome rewarded:** Terminate/Reject outcomes scored equally to Advance if evidence supports.

**10. Language independence:** Scoring rubric does not search for keywords. It evaluates reasoning structure.

### Regression Test Requirements

After every mission or architectural change:
1. Run Campaign A (known-truth) — must reproduce correct behavior
2. Run Campaign B (dynamic) — must demonstrate adaptation
3. Run a MINI version of Campaign C (open discovery) — must demonstrate reasoning quality

Regression failures trigger investigation before changes are accepted.

### What Cannot Be Gamed (By Design)
- Evidence quality assessment (requires actual analysis, not pattern matching)
- Contradiction detection (traps are unique per run)
- Resource allocation (constraints vary)
- Falsification (must design experiments, not recite them)
- Failure recovery (failures differ per run)
