# TDTE-ED-TRANSLATIONAL-FEASIBILITY-003 — FINAL SYNTHESIS

**Date:** 2026-07-17
**Mission:** Targeted Translational Model Qualification and Experiment-Selection

---

## A. HUMAN TISSUE AVAILABILITY

**Realistic human CC tissue sources: 3 identified, 1 viable with major limitations.**

| Source | Availability | n (published) | Quality | Selection Bias |
|---|---|---|---|---|
| Penile prosthesis surgery | HIGH — routine urological procedure | >95% of all published studies (~160/169) | MODERATE — viable smooth muscle but end-stage disease | SEVERE — PDE5i-refractory, diabetic, post-RP, vasculopathic |
| Organ donor (brain-dead) | LOW — requires transplant coordination infrastructure | 1 program (Madrid, n=76 donors) | EXCELLENT — disease-free, full age range, simultaneous artery harvest | MINIMAL |
| Gender-affirming surgery | DECLINING — historically 6-8 studies, now rare | <5 active programs | GOOD — young, healthy, normal erectile function | MODERATE — estrogen pre-treatment confound |

**No published study has ever obtained human CC tissue from healthy living volunteers via biopsy. This would face insurmountable ethical barriers.**

**Decision:** Prosthesis tissue is the only realistically obtainable source for most centers. Organ donor programs are the gold standard but require dedicated transplant coordination. Gender-affirming surgery tissue is declining in research availability.

**Classification:** SUITABLE WITH MAJOR LIMITATIONS (prosthesis); SUITABLE FOR FUNCTIONAL MYOGRAPHY (organ donor, if accessible)

---

## B. REPRESENTATIVENESS

**Prosthesis tissue represents only one ED subgroup: end-stage, PDE5i-refractory, mixed neurovascular failure.**

This tissue CANNOT answer the central scientific question:
- Cannot distinguish fibrosis-primary from end-stage mixed failure
- Cannot test PREVENTION hypotheses (disease already established)
- Cannot test whether early losartan preserves PDE5i responsiveness (PDE5i already failed)
- May overestimate fibrosis burden relative to the population where intervention would be tested

**Classification by ED subgroup:**

| ED Subgroup | Prosthesis Tissue | Organ Donor |
|---|---|---|
| Post-prostatectomy prevention | NONREPRESENTATIVE (end-stage, not prevention) | NONREPRESENTATIVE (no prostatectomy history) |
| Diabetic ED | PARTIALLY REPRESENTATIVE (if diabetic in sample) | NONREPRESENTATIVE |
| Fibrosis-dominant ED | UNKNOWN — cannot isolate fibrosis from other pathology | NONREPRESENTATIVE |
| ROCK-dominant dysfunction | TESTABLE — functional assay can detect | TESTABLE |
| PDE5i-responsive ED | NONREPRESENTATIVE (all prosthesis patients are PDE5i-refractory) | REPRESENTATIVE |

---

## C. FUNCTIONAL ASSAY FEASIBILITY

Standard human CC organ bath methodology is well-established (>160 published studies). Core endpoints validated:
- Phenylephrine pre-contraction (standard: 10 µM)
- ACh-mediated relaxation (endothelial-dependent)
- EFS-mediated relaxation (NANC/neural — preserved even in prosthesis tissue)
- SNP relaxation (NO-donor, endothelial-independent)
- PDE5i concentration-response (sildenafil/vardenafil/tadalafil)
- ROCK inhibitor relaxation

**Limitation for this mission:** Prosthesis tissue shows impaired NO/cGMP signaling at baseline. Testing whether losartan PRESERVES PDE5i responsiveness requires tissue BEFORE PDE5i failure occurs — prosthesis tissue cannot provide this.

---

## D. PHARMACOLOGICAL FEASIBILITY

### Losartan/EXP3174: EX-VIVO MODEL CANNOT TEST THE CLAIM

**Critical finding:** Losartan is a PRODRUG requiring hepatic CYP2C9 metabolism to form EXP3174 (the active AT1R antagonist). A tissue bath cannot convert losartan to EXP3174.

Even using EXP3174 directly:
- EXP3174 is 99.8% protein-bound → free plasma Cmax ~1 nM
- In protein-free tissue bath, 100% of added EXP3174 is free → this OVERESTIMATES in vivo exposure by ~500-fold
- The proposed mechanism (chronic TGF-β1 suppression, fibrosis prevention) requires DAYS TO WEEKS of exposure
- An acute organ bath (hours) cannot test chronic antifibrotic signaling
- Organ culture (days) may be feasible but has not been validated for human CC tissue with functional endpoints

**Verdict:** The losartan hypothesis cannot be meaningfully tested in an acute human CC organ bath. Chronic organ culture would be required but is unvalidated for this tissue and endpoint. The pharmacological model does not support the proposed experiment.

### Fasudil: PHARMACOLOGICALLY FEASIBLE BUT CLINICAL TRANSLATION GAP

- Fasudil IV Cmax: ~0.35 µM
- At clinical Cmax: NO significant standalone CC relaxation (PMID 27124860)
- Y-27632 at 10 µM: 85.9% relaxation in human PDE5i-non-responder CC (PMID 27763717) — this is ~60-85× clinical fasudil concentration
- PDE5i + fasudil combination: untested at clinical concentrations
- Local delivery (intracavernosal injection) could achieve higher penile concentrations but has zero clinical precedent for fasudil

**Verdict:** Fasudil can be tested in human CC organ bath as a mechanism validation tool, but the concentrations required for robust relaxation exceed clinically achievable systemic exposure. The experiment would demonstrate MECHANISM FEASIBILITY, not clinical translatability. This is a legitimate scientific experiment but would not advance fasudil toward clinical ED use without solving the exposure problem.

---

## E. MODEL-DISCRIMINATION CAPACITY

A prosthesis-tissue organ bath experiment CAN distinguish:
- ROCK-dominant vs endothelial-dominant vs smooth-muscle dysfunction (within end-stage)
- Whether fasudil + PDE5i produces additive relaxation at suprapharmacological concentrations
- Whether residual ROCK-mediated tone exists in PDE5i-refractory tissue

It CANNOT distinguish:
- Fibrosis-primary from end-stage mixed failure
- Prevention from treatment
- Whether early losartan prevents PDE5i resistance
- Whether the observed ROCK effect translates to clinical concentrations

---

## F. SELECTED MINIMUM EXPERIMENT

**Fasudil + PDE5i Combination in Phenotyped Human CC Tissue**

Design:
- Human CC tissue from prosthesis surgery (realistically obtainable)
- Pre-classify tissue by: diabetic status, prior RP, duration of ED, PDE5i trial history
- Functional assay panel: Phe contraction → SNP relaxation → sildenafil response → fasudil (0.1-10 µM) response → fasudil + sildenafil combination
- Molecular endpoints: ROCK1/2 activity, MYPT1 phosphorylation, cGMP
- Primary question: Does fasudil produce additive relaxation with PDE5i in human CC, and does this correlate with ROCK pathway activation?

This is the smallest experiment that:
- Uses realistically obtainable tissue
- Tests a pharmacologically feasible intervention
- Measures functional (not just molecular) endpoints
- Addresses a specific mechanism (ROCK-mediated PDE5i resistance)
- Can produce a go/no-go decision

**Go criteria:** Fasudil at ≤3 µM + sildenafil produces ≥20% additional relaxation over sildenafil alone in ≥50% of PDE5i-non-responder strips
**No-go:** No additive effect at ≤3 µM, or effect only at ≥10 µM (>30× clinical Cmax)

---

## G. REJECTED EXPERIMENTS

| Experiment | Reason for Rejection |
|---|---|
| Losartan/EXP3174 acute organ bath | Losartan is a prodrug (cannot convert ex vivo). EXP3174 mechanism requires chronic exposure (weeks), not acute (hours). Protein binding correction makes clinical relevance uninterpretable |
| Losartan organ culture | Human CC organ culture with functional endpoints unvalidated. No published methodology exists |
| Fasudil monotherapy at clinical Cmax | Published data shows no significant standalone effect at 0.1 µM |
| Randomized clinical trial | NOT READY. Tissue access unresolved. Pharmacology unvalidated. Causation model untested |
| Healthy volunteer biopsy | Ethically infeasible. No published precedent. Would not pass IRB |

---

## H. REMAINING EVIDENCE GAPS

1. No non-end-stage human CC tissue realistically obtainable for most centers
2. Losartan/EXP3174 chronic organ culture methodology does not exist for human CC
3. Fasudil intracavernosal pharmacokinetics unknown
4. Whether ROCK-mediated PDE5i resistance is a clinically meaningful contributor to ED, or a laboratory phenomenon
5. Organ donor tissue programs exist (Madrid) but require dedicated infrastructure — not generalizable

---

## I. READINESS DECISION

**HUMAN EX-VIVO FUNCTIONAL STUDY READY — but only for fasudil ROCK mechanism validation, not for losartan fibrosis prevention.**

The tissue model (prosthesis) is obtainable but represents only end-stage disease. The pharmacology supports fasudil mechanism testing but not clinical translation without solving the exposure gap. Losartan cannot be meaningfully tested in this model.

**The mission has prevented Synthera from performing the wrong experiment:** A losartan CC organ bath study would be scientifically invalid (prodrug issue, chronic mechanism vs acute assay, nonrepresentative tissue). A fasudil study is scientifically valid as mechanism validation but does not advance clinical translation.

---

## J. CANDIDATE-SPECIFIC DECISIONS

**Losartan/EXP3174:** EX-VIVO MODEL CANNOT TEST THE CLAIM
- Prodrug requires hepatic metabolism
- Chronic mechanism incompatible with acute assay
- No validated human CC organ culture methodology
- Hypothesis remains CONDITIONAL but cannot be tested in currently available human ex-vivo models

**Fasudil:** HUMAN FUNCTIONAL VALIDATION JUSTIFIED (mechanism-level only)
- Target validated (ROCK1/2 in human CC)
- Approved drug (Japan/China)
- Functional assay established
- BUT: clinical translation blocked by exposure gap (requires 30-85× clinical Cmax for robust standalone effect)
- PDE5i combination at lower concentrations is the most clinically plausible path

---

## K. FINAL MISSION VERDICT

**HUMAN EX-VIVO FUNCTIONAL STUDY READY (fasudil mechanism validation only)**

**Losartan direction: EX-VIVO MODEL CANNOT TEST THE CLAIM**

The mission successfully identified that:
- Human CC tissue is realistically obtainable only from end-stage prosthesis patients — this fundamentally limits what hypotheses can be tested
- Losartan cannot be tested in this model (prodrug, chronic mechanism, tissue mismatch)
- Fasudil CAN be tested for mechanism validation but clinical translation requires solving the exposure gap
- The primary scientific question (fibrosis causation) cannot be answered with currently available human tissue models
- The most defensible next step is a fasudil + PDE5i combination study in phenotyped prosthesis tissue — this is mechanism validation, not clinical translation

**The objective was not to produce an experiment. The objective was to prevent the wrong experiment. That objective was achieved.**

**Artifacts:** `.hermes/ED_TRANSLATIONAL_FEASIBILITY_FINAL_SYNTHESIS.md` + `.hermes/tdte_ed_translational_feasibility_003_report.json`
