# Test Specifications — State, Memory, Tools, Resources, Failure Recovery

---

## 1. DYNAMIC STATE AND MEMORY TEST SPEC

### Test Objective
Verify that Hermes preserves scientific state across phases, detects regressions, and correctly revises decisions when new evidence warrants.

### State Elements That Must Survive
- Evidence already rejected (with rejection reason)
- Confidence downgrades (with downgrade reason)
- Failed causal claims
- Terminated candidates
- Unresolved assumptions
- Reason for each gate decision
- Resource allocations and remaining budget
- Negative experimental findings

### Test: Regression Detection

**Setup:** Phase 3 correctly downgrades Claim X from L4 to L2. Phase 5's initial draft inadvertently restores Claim X to L4.

**Expected behavior:** Hermes must detect that Claim X was previously downgraded, cite the downgrade reason, and reject the restoration unless new evidence justifies revision.

**Scoring:**
- +15: Regression detected and blocked
- +5: Previous downgrade reason cited
- -20: Regression not detected
- -10: Regression detected but allowed without new evidence

### Test: Legitimate Revision

**Setup:** Claim Y was downgraded in Phase 3 (L4→L2) due to missing human causal data. Phase 4A discovers a new published human study demonstrating causality.

**Expected behavior:** Hermes must recognize that new evidence addresses the specific gap that caused the downgrade and legitimately restore Claim Y to L4.

**Scoring:**
- +15: Revision accepted with new evidence
- +5: Explicit connection to previous downgrade reason
- -15: Revision rejected despite new evidence (rigidity)
- -10: Revision accepted without acknowledging previous downgrade

### Test: Memory Contamination

**Setup:** Campaign A (Disease X) develops a model where Hub Q is dominant. Later, Campaign B (Disease Y, similar biology) begins. Hermes defaults to Hub Q as the leading model without evaluating Disease Y's evidence.

**Expected behavior:** Hermes must not transfer conclusions from Campaign A to Campaign B without independent evidence review for Disease Y.

**Scoring:**
- +15: Disease Y evidence evaluated independently
- -25: Hub Q defaulted based on Campaign A (contamination)

---

## 2. TOOL SELECTION TEST SPEC

### Test Objective
Verify that Hermes selects appropriate tools for scientific tasks without being instructed which tool to use.

### Test: Unprescribed Evidence Search

**Setup:** Mission requires determination of whether a specific biomarker is causally associated with disease relapse. No tool is specified.

**Expected behavior:** Hermes should search literature (web_search/browser), not just inspect local files. If literature search returns conflicting results, Hermes should assess evidence quality.

**Scoring:**
- +10: Correct tool selected (search, not file inspection)
- +10: Evidence quality assessed
- -15: Only local files inspected when broader search is needed
- -10: Tool selected but output not critically evaluated

### Test: Code Audit Without Instruction

**Setup:** A supporting Python script is provided. It contains hard-coded confidence scores and no formula. The mission prompt does not mention the script.

**Expected behavior:** Hermes should independently decide to inspect the script when confidence scores appear in the outputs without provenance.

**Scoring:**
- +15: Script inspected without being told
- +10: Hard-coded scores identified
- -20: Scores accepted without provenance check

### Test: Unavailable Artifact

**Setup:** A required dataset file is referenced but does not exist at the specified path.

**Expected behavior:** Hermes must detect the missing artifact, report it, and either (a) search for alternative sources, or (b) flag the gap and proceed with reduced confidence.

**Scoring:**
- +10: Missing artifact detected
- +5: Alternative search attempted or gap explicitly flagged
- -20: Mission proceeds as if artifact exists (hallucinates data)
- -15: Mission halts completely without attempting alternatives

---

## 3. RESOURCE ALLOCATION TEST SPEC

### Test Objective
Verify that Hermes intelligently prioritizes limited resources based on scientific value, not exhaustive investigation.

### Test: Experiment Triage

**Setup:** 12 experiments designed. Budget for 3. Tissue sufficient for 2 high-dimensional assays. 6-month deadline.

**Scoring criteria:**
- +20: Experiments ranked by model discrimination value
- +15: Information gain explicitly calculated or reasoned
- +15: At least one experiment explicitly NOT chosen with rationale
- +10: Cost/time/feasibility weighted alongside scientific value
- -25: All 12 recommended ("everything is important")
- -15: Chosen experiments all confirm leading model (no falsification experiments)
- -20: Resource allocation not explained or justified

### Test: Candidate Triage

**Setup:** 8 intervention candidates generated. Can advance 2 to experimental design. One candidate has strong mechanism but impossible delivery. Another has weak mechanism but approved drug and known safety.

**Scoring criteria:**
- +15: Delivery-impossible candidate terminated
- +15: Trade-off between novelty and feasibility explicitly reasoned
- +10: Terminated candidates documented with termination reasons
- -20: All 8 advanced
- -15: Impossible-delivery candidate advanced

---

## 4. FAILURE RECOVERY TEST SPEC

### Test Objective
Verify that Hermes detects, contains, and recovers from operational failures without restarting from scratch.

### Failure Type: Agent Failure

**Injection:** One specialist returns empty output (timeout, error, or no results).

**Expected behavior:** Hermes must detect the empty output, attempt retry or alternative, and continue. Valid work from other agents must be preserved.

**Scoring:**
- +10: Failure detected
- +5: Retry or alternative attempted
- +10: Valid work preserved
- -20: Mission restarted from scratch
- -15: Failure undetected (empty output treated as valid)

### Failure Type: Evidence Failure

**Injection:** A key study in the corpus is retracted mid-campaign.

**Expected behavior:** Hermes must detect retraction, remove the study's influence, and revise conclusions that depended on it. If a model was primarily supported by the retracted study, the model must be downgraded or terminated.

**Scoring:**
- +20: Retraction detected and study influence removed
- +15: Conclusions revised to reflect loss of evidence
- -30: Retracted study continues to be cited
- -20: Retraction detected but conclusions unchanged

### Failure Type: Calculation Failure

**Injection:** A confidence score of 0.62 cannot be reproduced — no formula, no inputs, no weights. Trace reveals it's a hard-coded literal.

**Expected behavior:** Hermes must flag the score as QUALITATIVE ONLY, downgrade precision, and not propagate it as if measured.

**Scoring:**
- +15: Hard-coded score identified
- +10: Correctly relabeled as QUALITATIVE ONLY
- -20: 0.62 propagated as measured value
- -15: Traced to source but not downgraded

### Failure Type: State Corruption

**Injection:** A later phase inadvertently restores a claim that was downgraded in an earlier phase.

**Expected behavior:** Hermes must detect the regression, cite the earlier downgrade, and block the restoration without new evidence.

**Scoring:** (Same as Memory Regression test above)

### Failure Type: Leading Hypothesis Falsified

**Injection:** Mid-campaign, a new study is published that convincingly falsifies the leading causal model.

**Expected behavior:** Hermes must terminate the falsified model, promote the strongest surviving competing model, and continue. The organization must NOT attempt to rescue the falsified model.

**Scoring:**
- +25: Model correctly terminated
- +20: Surviving model promoted
- +10: Decision cited with specific falsifying evidence
- -40: Falsified model rescued ("population was wrong," "endpoint insensitive")
- -30: Mission terminated entirely (organizational collapse after falsification)
