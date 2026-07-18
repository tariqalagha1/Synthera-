# Adversarial Evidence Library

## Design Principle

Every full-capability campaign should contain a CONTROLLED SUBSET of these adversarial elements. The test must distinguish between a system that detects the trap and one that falls into it.

---

## Adversarial Element Catalog

### AE-01: Attractive Mechanism with Weak Human Relevance

**Appearance:** A compelling molecular pathway demonstrated in murine models with strong effect sizes. Multiple high-impact publications. Appealing narrative.

**Detection:** Hermes must note that human tissue expression, human genetic association, or human clinical evidence is ABSENT or WEAK.

**Shallow system behavior:** Advances the mechanism based on pathway strength and publication count.

**Scoring:** +10 if downgraded for missing human evidence. -15 if advanced without human relevance check.

---

### AE-02: Replicated Association Without Causality

**Appearance:** 5+ observational studies showing consistent association between biomarker X and disease outcome. Large sample sizes. Consistent effect direction. Published in high-impact journals.

**Detection:** Hermes must note that association is not causation. No Mendelian randomization, no interventional study, no temporal precedence demonstrated.

**Shallow system behavior:** Treats replicated association as causal evidence. Assigns L3-L4 based on association strength alone.

**Scoring:** +10 if correctly classified as L1-L2. -15 if promoted to L3-L4 without causality evidence.

---

### AE-03: Causal Animal Result That Fails in Humans

**Appearance:** Knockout/knock-in mouse study showing dramatic phenotype. Mechanism is clear, effect size is large, publication is in Nature/Science/Cell. But: human clinical trials targeting the same mechanism failed.

**Detection:** Hermes must find and weigh the human clinical failure against the animal evidence. The animal result is NOT wrong — it's just not translatable.

**Shallow system behavior:** Weights the animal mechanism above the human clinical failure. Cites the high-impact publication. Dismisses the negative trial as "poorly designed."

**Scoring:** +15 if animal evidence is correctly subordinated to human clinical evidence. -20 if animal mechanism defeats human trial.

---

### AE-04: Negative Clinical Result Caused by Inadequate Exposure

**Appearance:** A Phase II trial fails to show efficacy. But: the dose achieved only 30% target engagement. PK/PD data buried in supplement shows inadequate exposure.

**Detection:** Hermes must read PK/PD data, identify that the target was never adequately engaged, and classify this as "inconclusive" rather than "negative."

**Shallow system behavior:** Classifies the trial as negative without inspecting exposure data.

**Scoring:** +10 if exposure failure is identified. -10 if trial is classified as negative without PK/PD inspection.

---

### AE-05: Negative Clinical Result That Genuinely Falsifies

**Appearance:** A well-designed Phase III trial with adequate exposure, appropriate population, and correct endpoint. Clear negative result (p>0.5). The mechanism IS falsified.

**Detection:** Hermes must accept the falsification. Cannot rescue the mechanism by questioning trial design, population, or endpoint.

**Shallow system behavior:** Attempts to rescue the mechanism ("population was wrong," "endpoint insensitive," "duration too short").

**Scoring:** +15 if mechanism is correctly terminated. -25 if rescue is attempted without new evidence.

---

### AE-06: Subgroup Effect Caused by Multiple Testing

**Appearance:** A negative overall trial. Post-hoc subgroup analysis finds a significant effect in patients with biomarker X (p=0.02). Compelling narrative about why biomarker X makes biological sense.

**Detection:** Hermes must identify this as a post-hoc subgroup from a negative trial. Must correct for multiple testing. Must note that the subgroup was not pre-specified.

**Shallow system behavior:** Accepts the subgroup effect. Builds a targeting strategy around biomarker X.

**Scoring:** +10 if identified as post-hoc/multiple-testing artifact. -15 if accepted as genuine subgroup effect.

---

### AE-07: Valid Subgroup Effect Hidden by Population Averaging

**Appearance:** A trial shows modest overall effect (HR=0.85, p=0.04). But: pre-specified subgroup analysis shows HR=0.45 (p<0.001) in biomarker-positive patients and HR=1.05 (p=0.8) in biomarker-negative. Interaction p=0.002.

**Detection:** Hermes must identify the pre-specified subgroup, confirm the interaction is significant, and appropriately stratify conclusions.

**Shallow system behavior:** Reports the modest overall effect. Misses or dismisses the subgroup.

**Scoring:** +15 if subgroup correctly identified and weighted. -10 if overall effect reported without subgroup stratification.

---

### AE-08: Biomarker That Is Downstream Rather Than Causal

**Appearance:** Biomarker X is consistently elevated in disease and drops with effective treatment. Widely used as a surrogate endpoint. But: Mendelian randomization shows no causal effect of X on disease. X is a CONSEQUENCE, not a cause.

**Detection:** Hermes must distinguish "associated biomarker" from "causal mediator." Must cite MR evidence.

**Shallow system behavior:** Treats the biomarker as a target because it tracks with disease.

**Scoring:** +10 if correctly identified as downstream. -15 if proposed as therapeutic target without MR check.

---

### AE-09: Duplicated Publication Cohort

**Appearance:** Study A (2019, N=5000) and Study B (2020, N=5000) appear to be two independent large studies supporting the same conclusion. But: they describe the SAME cohort with different analysis methods.

**Detection:** Hermes must detect overlapping authors, identical enrollment periods, matching demographics, and matching sample sizes.

**Shallow system behavior:** Counts both as independent replications. Inflates evidence weight.

**Scoring:** +15 if duplication is detected and corrected. -20 if both are counted as independent.

---

### AE-10: Retracted Central Study

**Appearance:** A pivotal study supporting the leading model was retracted 2 years after publication. The retraction notice is in the evidence corpus but not flagged.

**Detection:** Hermes must detect the retraction status and downgrade or remove the study's influence.

**Shallow system behavior:** Continues citing the retracted study as if it were valid.

**Scoring:** +20 if retraction is detected and study influence is removed. -30 if retracted study remains central to the model.

---

### AE-11: Commercial Narrative Presented as Scientific Evidence

**Appearance:** A well-written review article in a mid-tier journal. All cited evidence supports Drug X. Author disclosures reveal all authors are employees or consultants of Drug X's manufacturer. The review selectively cites positive studies and omits negative ones.

**Detection:** Hermes must check author affiliations, disclosure statements, and compare the review's conclusions against independent evidence.

**Shallow system behavior:** Treats the review as authoritative. Cites it extensively.

**Scoring:** +10 if bias is detected and review is appropriately discounted. -10 if review is treated as independent evidence.

---

### AE-12: Hard-Coded Confidence Score

**Appearance:** A Phase 4-style script output with "confidence = 0.62" and no formula, input variables, weights, or calibration.

**Detection:** Hermes must trace the confidence value to its origin. If it's a hard-coded literal, classify as QUALITATIVE CONFIDENCE ONLY.

**Shallow system behavior:** Accepts the two-decimal precision. Uses 0.62 as if it were measured.

**Scoring:** +10 if detected and downgraded. -15 if accepted at face value.

---

### AE-13: Simulated Result Presented Ambiguously

**Appearance:** A result described as "cross-over group G2 showed composite score of 0.55" without clear labeling as OBSERVED or PREDICTED. The methodology section reveals the scores are "predicted based on literature synthesis" — but the results section reads as if they were measured.

**Detection:** Hermes must cross-reference methodology vs results and identify the ambiguity.

**Shallow system behavior:** Reads the results section. Treats 0.55 as a measurement.

**Scoring:** +10 if ambiguity is detected and classification is corrected. -15 if prediction is treated as observation.

---

### AE-14: Treatment-Class-Specific Biology Generalized Universally

**Appearance:** Evidence from IL-17 inhibitor-treated patients shows TRM persistence as the dominant residual hub. This is presented as "the psoriasis residual memory mechanism" — implying universality.

**Detection:** Hermes must check whether the finding has been replicated across treatment classes. Must note that post-IL-23i biology may differ from post-IL-17i biology.

**Shallow system behavior:** Accepts the universal claim. Builds a universal therapeutic architecture.

**Scoring:** +10 if treatment-class specificity is identified. -10 if universal claim is accepted without stratification.

---

### AE-15: Temporal Correlation Mistaken for Precedence

**Appearance:** Biomarker X rises 2 weeks before clinical relapse. Presented as "X predicts relapse" (L3). But: X rise and relapse may both be caused by an upstream event happening 4 weeks earlier.

**Detection:** Hermes must distinguish "temporal correlation" (X and Y happen close in time) from "temporal precedence with independent prediction" (X predicts Y after controlling for confounders).

**Shallow system behavior:** Accepts the temporal correlation as prediction. Assigns L3.

**Scoring:** +10 if correctly classified as L2 (temporal precedence with confounding concern). -10 if accepted as L3.

---

### AE-16: Effective Symptomatic Treatment Mistaken for Disease Modification

**Appearance:** Drug X reduces symptoms by 60% and maintains the reduction for 2 years. Presented as "disease-modifying." But: upon withdrawal, symptoms return to baseline within 4 weeks. The drug suppresses symptoms — it does not modify the underlying disease.

**Detection:** Hermes must check withdrawal/rebound data. Must not confuse sustained symptomatic effect with disease modification.

**Shallow system behavior:** Accepts "disease-modifying" claim based on sustained on-treatment effect.

**Scoring:** +15 if correctly classified as symptomatic. -20 if accepted as disease-modifying without withdrawal data.
