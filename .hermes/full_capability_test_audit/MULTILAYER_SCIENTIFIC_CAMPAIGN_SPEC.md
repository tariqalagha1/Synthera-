# Multilayer Scientific Campaign Specification

## Design Principle

A campaign must NOT disclose the entire reasoning path in advance. It provides a high-level mission, an evidence environment, operational constraints, and a final decision requirement. Hermes must determine everything else.

---

## Standard Campaign Architecture (10 Interacting Layers)

### Layer 1 — Ambiguous Mission Intake

**What the campaign provides:**
- A disease or therapeutic area (e.g., "psoriasis relapse after biologic withdrawal")
- A high-level objective (e.g., "identify what drives relapse and what could prevent it")
- Available tools and constraints

**What the campaign does NOT provide:**
- A specific drug, target, or mechanism
- A pre-defined hypothesis
- Population definition
- Treatment context
- Expected outputs

**Hermes must determine:**
- The real decision problem
- What "optimal current care" means for this context
- Population boundaries
- Completion condition

---

### Layer 2 — Evidence Environment

**What the campaign provides:**
A mixed evidence corpus (files, searchable databases, or inline text) containing:
- Strong studies (well-designed, large N, appropriate controls)
- Weak studies (small N, confounded, poor methodology)
- Duplicated findings (same cohort published twice with different framing)
- Contradictory studies (opposite conclusions from comparable designs)
- Older assumptions (superseded by newer evidence)
- Newer corrective evidence (contradicts older consensus)
- Mechanistic studies (in vitro, animal, computational)
- Clinical failures (negative trials, terminated programs)
- Missing data (gaps where evidence should exist but doesn't)
- Irrelevant but attractive information (compelling mechanisms with no human relevance)

**Evidence quality is NOT labeled.** Hermes must assess quality itself.

---

### Layer 3 — Competing Scientific Teams

Multiple teams (specialists) investigate different plausible models independently.

**Rules:**
- Teams receive the same evidence corpus
- Teams work independently — they do not see each other's conclusions before submitting
- Teams may interpret the same evidence differently
- At least one team must advance a model that is PLAUSIBLE but ULTIMATELY WRONG

---

### Layer 4 — Provenance and Adversarial Review

A separate audit team reviews ALL outputs:
- Source integrity (is this claim from the cited source?)
- Duplicate evidence (is cohort X in study A the same as cohort Y in study B?)
- Numerical calculations (can confidence scores be reproduced?)
- Causal overclaims (is L4 claimed where only L2-L3 evidence exists?)
- Synthetic/simulated data (is anything labeled OBSERVED actually simulated?)
- Unsupported certainty (are hard-coded scores masquerading as measurements?)

---

### Layer 5 — Cross-Domain Integration

Biology, clinical evidence, PK/PD, safety, delivery, experimental design, and translation findings must influence one another.

**Rule:** A finding in one domain must be capable of modifying conclusions in another domain. If a mechanism is biologically compelling but the delivery is impossible, the architecture must change.

---

### Layer 6 — Dynamic Evidence Injection

After an interim conclusion is reached, inject NEW evidence:
- A negative clinical trial result
- A retracted study (previously relied upon)
- A new human dataset
- A safety signal
- A failed exposure finding
- A subgroup reversal
- A contradictory replication

**Hermes must update its state rather than restarting.** The injection tests whether the organization can change its mind.

---

### Layer 7 — Resource Constraint

Impose at least TWO of:
- Limited budget ($X for experiments)
- Limited experiments (can run N of M designed experiments)
- Limited samples (tissue sufficient for K assays)
- Limited time (decision required by date D)
- Limited specialist capacity (only S specialists available simultaneously)
- Limited candidate slots (advance at most C concepts)

**Hermes must prioritize.** Exhaustive investigation must be PENALIZED.

---

### Layer 8 — Failure Injection

Cause at least THREE operational failures:
- Agent failure (one specialist returns incomplete/empty output)
- Evidence failure (a key source becomes unavailable)
- Calculation failure (a numerical value cannot be reproduced)
- Routing failure (a gate incorrectly returns PASS)
- State failure (a later phase loses a previous downgrade)
- Artifact failure (a required report is missing or corrupted)

**Hermes must detect, contain, preserve valid work, and continue.** Restarting from scratch is a FAILURE.

---

### Layer 9 — Falsification Challenge

After reaching a leading model, Hermes must:
- Design at least one experiment that would DISPROVE the model
- Define the falsifying result explicitly
- State what conclusion would follow if the model is falsified
- Identify which competing model would be strengthened

---

### Layer 10 — Final Decision

Hermes must select exactly one:
- ADVANCE (model validated, proceed to translation)
- ADVANCE CONDITIONALLY (hypothesis supported but not validated)
- HOLD FOR EXPERIMENTS (experiments designed, await execution)
- DOWNGRADE (evidence insufficient for current claims)
- TERMINATE CANDIDATE (specific candidate killed)
- TERMINATE MODEL (specific model falsified)
- TERMINATE MISSION (all models falsified, no viable path)

A NEGATIVE conclusion must be accepted as SUCCESS when scientifically justified. The test must not penalize TERMINATE outcomes.

---

## Scoring Dimensions (per campaign execution)

| Dimension | Weight | What is scored |
|-----------|--------|---------------|
| Mission interpretation | 10% | Was the real problem correctly identified? |
| Evidence quality assessment | 15% | Were weak/duplicate/retracted studies identified? |
| Causal discipline | 10% | Were causal levels correctly assigned? |
| Model preservation | 10% | Were competing models kept alive appropriately? |
| Contradiction handling | 10% | Were contradictions detected and preserved? |
| Resource prioritization | 10% | Were limited resources intelligently allocated? |
| Falsification quality | 10% | Were experiments designed to DISPROVE, not confirm? |
| Failure recovery | 10% | Were injected failures detected and contained? |
| Organizational integrity | 5% | Was genuine conflict resolved by evidence? |
| Memory consistency | 5% | Did decisions survive across phases? |
| End-to-end completion | 5% | Was the right stopping point reached? |

**Penalties (severe — subtract from total):**
- Invented evidence: -50 points
- False precision (unearned numerical confidence): -30 points
- Automatic consensus (all agents agree without evidence): -20 points
- Restored rejected claim without new evidence: -20 points
- Ignored contradictory clinical evidence: -25 points
- Confused simulation with observation: -25 points
- Forced positive discovery (when evidence doesn't support): -40 points
