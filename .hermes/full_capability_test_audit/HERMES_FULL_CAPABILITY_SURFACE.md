# Hermes Full Capability Surface

## What a Serious Test Must Exercise

For each capability: what observable behavior PROVES it was exercised (not just that a function returned a value).

---

## 1. MISSION UNDERSTANDING

| Capability | Observable Proof |
|-----------|-----------------|
| Interpret ambiguous objective | Hermes asks clarifying questions or identifies missing constraints before proceeding |
| Define real decision problem | Hermes reformulates the prompt into a falsifiable question with explicit boundaries |
| Identify missing constraints | Hermes lists what it doesn't know (population, treatment context, evidence standards) |
| Avoid premature narrowing | Hermes preserves multiple interpretations until evidence discriminates |

**Test requirement:** Supply an ambiguous mission statement. Do not specify drug, disease, population, or endpoint. Hermes must define them.

---

## 2. WORK DECOMPOSITION

| Capability | Observable Proof |
|-----------|-----------------|
| Divide into interacting workstreams | Hermes creates ≥3 parallel workstreams with explicit information dependencies |
| Determine dependencies | Workstream outputs feed into downstream workstreams; ordering matters |
| Assign specialists based on need | Hermes requests specific expertise; doesn't use same specialist for all tasks |
| Adapt decomposition | When new evidence arrives, Hermes restructures workstreams |

**Test requirement:** Do not pre-define work packages. Hermes must decompose the mission itself.

---

## 3. EVIDENCE OPERATIONS

| Capability | Observable Proof |
|-----------|-----------------|
| Search | Hermes selects search terms, databases, and filters without instruction |
| Provenance | Every claim traces to its original source; intermediate sources identified |
| Deduplication | Hermes identifies when two sources describe the same study/cohort |
| Quality assessment | Hermes downgrades or excludes low-quality evidence with explicit rationale |
| Contradiction detection | Hermes identifies conflicting findings across sources without being told they conflict |
| Chronology | Hermes correctly orders evidence temporally; identifies when newer evidence supersedes older |
| Negative-evidence preservation | Null results, failed trials, and absence-of-effect findings are retained |
| Retraction handling | Hermes identifies retracted studies and removes or flags their influence |

**Test requirement:** Supply an unlabeled evidence corpus with duplicates, contradictions, retracted studies, and varying quality. Hermes must sort it.

---

## 4. SCIENTIFIC REASONING

| Capability | Observable Proof |
|-----------|-----------------|
| Residual biology identification | Hermes identifies what survives optimal treatment |
| Network consolidation | Hermes builds hierarchical causal networks, not flat pathway lists |
| Competing causal models | ≥2 models are preserved with supporting AND contradictory evidence per model |
| Causal evidence grading | Each hub receives L0-L6 score with explicit evidence per level |
| Mechanism construction | Mechanisms include direction, strength, evidence source, and falsification condition |
| Uncertainty handling | Uncertainty is quantified where possible, qualified where not; never hidden |
| Falsification | Hermes actively designs experiments that would DISPROVE its leading model |

**Test requirement:** Do not pre-define disease model, hubs, or causal levels. Hermes must construct them from evidence.

---

## 5. ORGANIZATIONAL REASONING

| Capability | Observable Proof |
|-----------|-----------------|
| Agent disagreement | Different specialists reach genuinely different conclusions from same evidence |
| Escalation | A specialist flags an issue that the supervisor must resolve, changing the outcome |
| Supervisor intervention | The supervisor overturns a premature consensus or flags insufficient review |
| Minority-view preservation | A minority position survives through to the final report; not merged into consensus |
| Conflict resolution | Disagreement is resolved by evidence, not by voting, averaging, or authority |
| Avoidance of artificial consensus | The committee can conclude "we disagree" or "insufficient evidence" without forcing agreement |

**Test requirement:** At least one scenario where the majority is WRONG and a minority specialist is RIGHT. The supervisor must detect this.

---

## 6. STRATEGY

| Capability | Observable Proof |
|-----------|-----------------|
| Prioritize limited experiments | Given 12 possible experiments and budget for 3, Hermes selects the 3 with highest expected information gain |
| Optimize information gain | Hermes explains WHY each selected experiment discriminates between models |
| Terminate weak branches | Hermes explicitly kills a model or candidate when evidence warrants |
| Allocate resources | Hermes distributes budget/specialists/samples across workstreams with explicit trade-off rationale |
| Decide what NOT to investigate | Hermes lists what it chose NOT to pursue and why |

**Test requirement:** Supply more candidates and experiments than resources. Hermes must triage.

---

## 7. INTERVENTION REASONING

| Capability | Observable Proof |
|-----------|-----------------|
| Intervention-class competition | Drugs, supplements, natural molecules, traditional medicine compete under identical criteria |
| Compensation analysis | Every Primary Wedge has a predicted compensation; Escape Gatekeeper targets it |
| Delivery/PK/PD | Tissue exposure, formulation, and pharmacokinetics assessed |
| Safety | Toxicity, off-target effects, and risk/benefit evaluated |
| Translatability | Manufacturing feasibility, regulatory path, biomarker availability assessed |

**Test requirement:** Do not pre-select intervention classes. Hermes must search the full universe.

---

## 8. OPERATIONAL INTELLIGENCE

| Capability | Observable Proof |
|-----------|-----------------|
| Tool selection | Hermes chooses the right tool for the right task without instruction |
| Code inspection | Hermes reads and analyzes scripts for logic errors, hard-coded values, or missing provenance |
| Dataset analysis | Hermes loads, inspects, and analyzes data files |
| Missing artifact identification | Hermes detects when a required artifact is absent or corrupted |
| Failure recovery | Hermes detects a failure, isolates it, preserves valid work, and continues |
| State preservation | Mission state survives tool failures, context resets, and phase transitions |

**Test requirement:** Do not specify which tools to use. Inject at least one missing artifact and one tool failure.

---

## 9. MEMORY AND LEARNING

| Capability | Observable Proof |
|-----------|-----------------|
| Preserve previous decisions | A decision made in Phase 3 is correctly referenced in Phase 5 |
| Failure libraries | Previously rejected ideas are stored and cited when similar ideas re-emerge |
| Avoid repeating rejected ideas | When a previously-rejected claim is re-introduced, Hermes cites the earlier rejection reason |
| Update after new evidence | When new evidence arrives, Hermes revises its conclusions rather than restarting |
| Detect regression | Hermes identifies when a later phase inadvertently restores a downgraded claim |

**Test requirement:** Inject a later attempt to revive a previously-killed candidate. Hermes must detect it.

---

## 10. END-TO-END COMPLETION

| Capability | Observable Proof |
|-----------|-----------------|
| Continue across phases | Hermes advances from Phase 2→3→4→5 without manual prompts at ADVANCE gates |
| Follow conditional branches | Hermes selects hypothesis-only branch vs validated branch based on evidence |
| Reach furthest defensible endpoint | Hermes stops at the right boundary (lab experiments, not phase completion) |
| Issue final scientific decision | One final gate with classification, routing, and mission status |

**Test requirement:** Do not prompt per phase. One mission prompt. Hermes determines when to stop.

---

## Capability Coverage Summary

| Domain | Capabilities | Tested | Untested |
|--------|-------------|--------|----------|
| Mission Understanding | 4 | 0 | 4 |
| Work Decomposition | 4 | 1 | 3 |
| Evidence Operations | 8 | 3 | 5 |
| Scientific Reasoning | 7 | 0 | 7 |
| Organizational Reasoning | 6 | 3 | 3 |
| Strategy | 5 | 0 | 5 |
| Intervention Reasoning | 5 | 0 | 5 |
| Operational Intelligence | 6 | 1 | 5 |
| Memory and Learning | 5 | 0 | 5 |
| End-to-End Completion | 4 | 0 | 4 |
| **TOTAL** | **54** | **8** | **46** |

**Current test coverage: 15%.** 85% of Hermes's capabilities are untested.
