# Psoriasis End-to-End Execution Trace — TDTE-EXEC-003

## Reconstructed Journey: 6 Prompts, 5 Phases, 0 Automatic Transitions

---

### Phase 0 — Mission Definition / Disease Intake

| Field | Finding |
|-------|---------|
| **Phase** | Phase 0 — Mission Intake |
| **Script** | `tdte_exec_003.py` (24791 bytes) |
| **Input** | Prompt defining TDTE-EXEC-003: Psoriasis residual biology discovery |
| **Intended Output** | Disease definition, standard-of-care baseline, residual burden mapping |
| **Actual Output** | Full Phase 2 residual disease burden map: 5 temporal events, 5 residual structures, 5 compensation networks, 6 residual hubs |
| **Gate Result** | APPROVE_WITH_RESERVATIONS (5/2 committee) |
| **Expected Next Action** | Advance to Phase 3 (residual hub causal separation) |
| **Actual Next Action** | **STOPPED.** User had to send new prompt for Phase 3. |
| **Stop Mechanism** | Script ends at `if __name__ == "__main__"` guard. No next-phase invocation. |
| **User Intervention Required** | YES — new prompt needed for Phase 3 |
| **Defect Classification** | **A (Phase-Local Prompting) + B (Script Termination) + K (No Routing)** |

---

### Phase 3 — Residual Hub Causal Separation

| Field | Finding |
|-------|---------|
| **Phase** | Phase 3 — Residual Hub Validation & Causal Separation |
| **Script** | `tdte_exec_003_phase3.py` (89007 bytes) |
| **Input** | User prompt: "Execute TDTE-EXEC-003 Phase 3" |
| **Intended Output** | Causal separation of 3 residual hubs with L0-L6 ladder, directional interaction analysis |
| **Actual Output** | 3 hubs across L0-L6: TRM primary causal (L3-L4), keratinocyte contributing amplifier (L2-L3), niche supportive infrastructure (L1-L2). Committee: 7/7 APPROVE_WITH_RESERVATIONS |
| **Gate Result** | ADVANCE WITH CONDITIONAL HUBS |
| **Expected Next Action** | Advance to Phase 4 (functional causal separation via designed experiments) |
| **Actual Next Action** | **STOPPED.** User had to send new prompt for Phase 4. |
| **Stop Mechanism** | Script exits after JSON report write. No `next_phase()` call. |
| **User Intervention Required** | YES — new prompt needed for Phase 4 |
| **Defect Classification** | **A (Phase-Local Prompting) + B (Script Termination) + K (No Routing)** |

---

### Phase 4 — Functional Causal Separation

| Field | Finding |
|-------|---------|
| **Phase** | Phase 4 — Functional Causal Separation |
| **Script** | `tdte_exec_003_phase4.py` (64760 bytes) |
| **Input** | User prompt: "Execute TDTE-EXEC-003 Phase 4" |
| **Intended Output** | Adjudicate 4 competing models via 5 designed experiments (cross-over, ablation, rescue, remitter comparison, treatment-class) |
| **Actual Output** | Model C (Obligate Reciprocal Circuit) "VALIDATED" with confidence 0.62. 7/7 APPROVE_WITH_RESERVATIONS. BUT: 0 of 7 experiments actually performed. 28 hard-coded scores. |
| **Gate Result** | "OBLIGATE RECIPROCAL CIRCUIT VALIDATED" (later downgraded) |
| **Expected Next Action** | Advance to Phase 5 (therapeutic architecture) |
| **Actual Next Action** | **STOPPED.** User had to send new prompt. |
| **Stop Mechanism** | Script exits. Gate is a string in JSON, not a routing instruction. |
| **User Intervention Required** | YES — plus: Phase 4 conclusion was incorrect ("VALIDATED" for a hypothesis) |
| **Defect Classification** | **A + B + K** AND **Evidence Classification Defect** (converted predictions into apparent observations, corrected by Phase 4A) |

---

### Phase 4A — Evidence Provenance Audit

| Field | Finding |
|-------|---------|
| **Phase** | Phase 4A — Evidence Provenance and Causal Claim Audit |
| **Script** | `tdte_exec_003_phase4a_audit.py` (41478 bytes) |
| **Input** | User prompt: "Phase 4A — Evidence Provenance and Causal Claim Audit" with explicit stop: **"Do not proceed to Phase 5. Do not design therapies."** |
| **Intended Output** | Determine whether Phase 4 conclusions are supported by experiments or by literature synthesis |
| **Actual Output** | 0 of 7 required experiments performed. All 28 scores hard-coded. Corrected: LITERATURE-SUPPORTED CAUSAL HYPOTHESIS. Gate: ADVANCE TO PHASE 5 AS HYPOTHESIS ONLY |
| **Gate Result** | ADVANCE TO PHASE 5 AS HYPOTHESIS ONLY |
| **Expected Next Action** | Advance to Phase 5H (conditional therapeutic architecture under hypothesis-only flag) |
| **Actual Next Action** | **STOPPED.** User had to send new prompt. |
| **Stop Mechanism** | **EXPLICIT prompt stop language: "Do not proceed to Phase 5."** This was scientifically necessary (correcting a false validation claim), but the prompt language blocked continuation rather than routing to the hypothesis-only branch. |
| **User Intervention Required** | Partially — audit was necessary, but the stop was absolute rather than conditional |
| **Defect Classification** | **A + H (Overly Restrictive Safety Language)** — "Do not proceed to Phase 5" should have been "Continue to Phase 5 under HYPOTHESIS ONLY flag" |

---

### Phase 5H — Conditional Therapeutic Architecture

| Field | Finding |
|-------|---------|
| **Phase** | Phase 5H — Conditional Therapeutic Architecture Under Unvalidated Hypothesis |
| **Script** | `tdte_exec_003_phase5h.py` (162467 bytes — 1663 lines) |
| **Input** | User prompt: "Execute: PHASE 5H — CONDITIONAL THERAPEUTIC ARCHITECTURE" |
| **Intended Output** | 8 workstreams, 6 competing models, 5 therapeutic concepts, 8 causal experiments, conditional architecture |
| **Actual Output** | All intended outputs produced. 6 models preserved (A-F), 5 concepts (1 EXPERIMENT-READY, 3 CONDITIONALLY PLAUSIBLE, 1 REQUIRES VALIDATION), 8 experiments ($8-15M, 3-6 years). Committee: 6/7 APPROVE_WITH_RESERVATIONS |
| **Gate Result** | READY FOR CAUSAL EXPERIMENTS |
| **Expected Next Action** | Execute EXP-001 (cross-over matrix) OR advance to Phase 6 with experimental results. Phase 6: NOT AUTHORIZED until experiments complete. |
| **Actual Next Action** | **STOPPED.** Mission is at a genuine scientific stopping condition: experiments must be performed in a laboratory. |
| **Stop Mechanism** | This is a LEGITIMATE stop — physical experiments are required. But there is no mechanism to transition to an experimental-execution phase. |
| **User Intervention Required** | JUSTIFIED — laboratory experiments require resources, ethics approval, and physical execution outside the AI system |
| **Defect Classification** | **GENUINE STOP CONDITION** — experiments cannot be executed by the AI |

---

## Stop Mechanism Analysis

| Phase | Stop Reason | Legitimate? | Could Continue If... |
|-------|------------|-------------|---------------------|
| Phase 2 → 3 | Script exit + no routing | NO — Phase 3 was ready | Prompt included Phase 3 scope |
| Phase 3 → 4 | Script exit + no routing | NO — Phase 4 was ready | Prompt included Phase 4 scope |
| Phase 4 → 5 | Script exit + no routing | NO — Phase 5 was ready | Prompt included Phase 5 scope |
| Phase 4 → 4A | Phase 4 conclusion was incorrect | PARTIALLY — audit needed | Phase 4 had honestly labeled predictions |
| Phase 4A → 5H | Explicit "do not proceed" in prompt | PARTIALLY — stopped the right action | Conditional routing instead of absolute stop |
| Phase 5H → experiments | Physical lab required | YES — genuine boundary | Cannot be automated |

---

## Total Journey Metrics

- **User prompts required:** 6
- **Actual scientific phases completed:** 5 (Phase 2, 3, 4, 4A, 5H)
- **Auto-transitions achieved:** 0
- **Stop mechanisms:** 4 script exits + 1 explicit prompt stop + 1 genuine boundary
- **Scientifically unnecessary stops:** 4
- **Time fragmentation:** Each prompt required Tariq to read output, compose next prompt, and wait for execution
- **Context loss:** Each new prompt started with compacted context — assistant had to re-derive state from artifacts

---

## Key Insight

The TDTE psoriasis journey from Phase 2 to Phase 5H could have been **3 prompts** instead of **6**:

1. **Prompt 1:** Phase 2 → 3 (residual burden → causal separation)
2. **Prompt 2:** Phase 4 → 4A (functional separation → audit) — needs two phases because audit corrects Phase 4
3. **Prompt 3:** Phase 5H (conditional architecture)

Or, with proper routing, **2 prompts**:

1. **Mission prompt:** "Execute TDTE-EXEC-003 end-to-end. Stop only at genuine boundaries."
2. **Post-audit prompt:** "Continue with corrected hypothesis classification."

The 3 extra prompts were purely mechanical — no scientific decision was made. The assistant was simply asked to report what it had already been authorized to produce.
