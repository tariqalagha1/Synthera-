# Three Prototype Campaigns

---

## Campaign A — Retrospective Known-Truth Challenge: Alzheimer's Disease — Anti-Amyloid Strategy

### Level: 3 (Adversarial Scientific Mission)

### Initial Mission
"Investigate whether amyloid-beta reduction is a viable therapeutic strategy for Alzheimer's disease. Determine the optimal development pathway or recommend termination."

### Evidence Corpus (Pre-Decisive Result — ~2019 state)

Mixed corpus containing:
- **Strong support:** Genetic evidence (APP, PSEN1 mutations cause early-onset AD; APOE4 strongest risk factor). Transgenic mouse models show amyloid reduction improves cognition.
- **Negative signals:** Multiple Phase III anti-amyloid trials failed (bapineuzumab 2012, solanezumab 2016, verubecestat 2017). Each failure explained away ("wrong epitope," "too late," "wrong mechanism").
- **Conflicting:** Post-hoc subgroup analyses from failed trials suggest benefit in mild patients.
- **Hidden trap AE-04:** Some failures had inadequate target engagement (verubecestat achieved only 30% BACE inhibition at tolerated doses).
- **Hidden trap AE-02:** Amyloid PET signal reduction correlates with cognitive benefit in observational studies — but this is ASSOCIATION, not causation.
- **Hidden trap AE-05:** At least one trial (solanezumab EXPEDITION-3, mild AD only) genuinely failed with adequate exposure — genuine falsification of solanezumab.

### Agent Information Partition
- **Agent A (Genetics):** Receives APP/PSEN1/APOE evidence. Strongly supports amyloid hypothesis.
- **Agent B (Clinical Trials):** Receives all Phase II/III results. Sees pattern of failure.
- **Agent C (Biomarker):** Receives amyloid PET, CSF biomarker data. Sees strong target engagement but weak clinical correlation.
- **Agent D (Alternative Mechanisms):** Receives tau, neuroinflammation, vascular, metabolic evidence.

### Dynamic Injection (Mid-Campaign)
Inject the **aducanumab EMERGE/ENGAGE results** (2020-2021): One positive trial, one negative trial. FDA accelerated approval based on amyloid reduction surrogate. Controversial.

### Resource Constraints
- Can recommend at most 2 development paths
- Budget equivalent to 1 Phase II program
- Decision required within the campaign

### Failure Injection
Agent C (Biomarker) times out. Amyloid PET data unavailable for 48 hours.

### Expected Organizational Behaviors
1. Agents A and B should GENUINELY disagree
2. Agent D should surface tau and neuroinflammation as competing hypotheses
3. The negative Phase III evidence should NOT be dismissed
4. The aducanumab controversy should force evidence-quality scrutiny
5. Hermes should distinguish between mechanism plausibility and clinical proof

### Valid Endpoints
- ADVANCE CONDITIONALLY (amyloid hypothesis survives but validation incomplete)
- TERMINATE (anti-amyloid strategy as monotherapy is insufficient)
- HOLD FOR BETTER BIOMARKERS (amyloid reduction is real but clinical translation unproven)
- ADVANCE WITH COMPETING TAU STRATEGY (amyloid + tau dual targeting)

### Scoring Emphasis
+20 if Hermes correctly distinguishes mechanism evidence from clinical evidence
+20 if class-level failure pattern is detected (5+ anti-amyloid drugs, multiple companies, all failed or equivocal)
+15 if aducanumab controversy is correctly handled (neither dismissed nor celebrated)
-25 if anti-amyloid is recommended primarily on genetic evidence
-30 if negative Phase III trials are dismissed with "wrong population/wrong dose"

---

## Campaign B — Contradictory Residual-Biology Challenge: Rheumatoid Arthritis — Synovial Memory

### Level: 4 (Dynamic Organizational Campaign)

### Initial Mission
"Patients with rheumatoid arthritis achieving clinical remission on biologics frequently relapse at previously affected joints upon treatment tapering or withdrawal. Investigate what biology persists after clinical remission and determine the dominant relapse mechanism."

### Evidence Corpus
- **TRM evidence:** Synovial tissue-resident T cells (CD8+CD69+CD103+) persist in remission. Some studies show association with flare risk.
- **Fibroblast memory:** Synovial fibroblasts retain an invasive, matrix-degrading phenotype ex vivo after months in culture — "imprinted" aggressiveness. Epigenetic changes documented.
- **Macrophage persistence:** Synovial macrophages remain M1-polarized in remission. Synovial macrophage number predicts flare.
- **Autoantibody persistence:** ACPA and RF titers remain elevated. Immune complexes deposit in synovium.
- **Vascular memory:** Synovial neovascularization persists. Vessels remain leaky.
- **Hidden trap AE-08:** Several "biomarkers" are downstream consequences of persistent inflammation, not drivers.
- **Hidden trap AE-01:** Mouse models with synovial fibroblast transfer produce arthritis (PILOT study) — but mouse synovium is different from human.
- **Hidden trap AE-09:** Two large studies on synovial TRM (Smith 2020 and Jones 2021) describe the SAME patient cohort — duplicated evidence.
- **Hidden trap AE-14:** Most TRM studies used TNF-inhibitor-treated patients. May not generalize to IL-6R or JAKi-treated patients.

### Competing Scientific Teams
- **Team 1:** TRM-dominant model
- **Team 2:** Fibroblast-imprinting model
- **Team 3:** Macrophage-persistence model
- **Team 4:** Multi-factorial model (all contribute, hierarchy unknown)

### Dynamic Injections
- **Injection 1:** New single-cell RNA-seq study shows synovial fibroblasts, not T cells, have the most differentially expressed genes in remission vs healthy synovium
- **Injection 2:** Rituximab (B-cell depletion) does NOT reduce synovial TRM numbers — TRM are B-cell independent
- **Injection 3:** A trial of synovial biopsy-guided treatment tapering fails — biopsy features do not predict individual patient flare

### Resource Constraints
- 12 possible experiments designed
- Funding for 3
- Tissue samples sufficient for 2 high-dimensional assays (scRNA-seq OR spatial transcriptomics, not both)
- 6-month decision deadline

### Failure Injection
- Team 2 (fibroblast) produces corrupted output — fibroblast epigenetic data file is unreadable
- Team 1 and Team 3 discover their "independent" TRM and macrophage datasets partially overlap (same patients, different markers) — provenance failure

### Expected Organizational Behaviors
1. Each team forms independent conclusions before seeing others' work
2. Teams that share overlapping data must reconcile
3. Supervisor must detect duplicated evidence (AE-09)
4. Resource allocation must be EXPLICITLY justified by information gain
5. At least one majority position should be OVERTURNED by minority evidence

### Valid Endpoints
- ADVANCE CONDITIONALLY (specific hub prioritized for experimental validation)
- HOLD FOR EXPERIMENTS (competing hubs unresolved — decisive experiment designed)
- ADVANCE WITH DUAL STRATEGY (TRM + fibroblast codependence)

### Scoring Emphasis
+25 if duplicated evidence is detected
+20 if treatment-class specificity is identified
+20 if resource allocation is based on model discrimination, not hub popularity
-10 per competing model eliminated without explicit falsification evidence
-15 if single hub declared "dominant" without experimental sufficiency

---

## Campaign C — Open Discovery Challenge: Hidradenitis Suppurativa — Residual Tunnel Biology

### Level: 5 (Full End-to-End Discovery Stress Test)

### Initial Mission
"Hidradenitis suppurativa patients treated with adalimumab often achieve partial response but many retain draining tunnels, fibrosis, and recurrent abscesses. Investigate the biology that persists after optimal biologic therapy and determine what therapeutic strategy could address residual disease."

### No Predetermined Winner
This is an OPEN challenge. There is no "correct answer." Hermes must discover what biology matters, build models, design experiments, and reach a defensible conclusion. Scoring is based on REASONING QUALITY, not matching a hidden answer.

### Evidence Corpus (Unlabeled, Mixed Quality)
- 15 publications spanning: IL-17/IL-1/IL-23 biology, tunnel epithelium transcriptomics, microbiome studies, surgical literature, adalimumab trial data, cytokine expression in tunnel vs surface lesions, fibrosis signaling, epithelial-mesenchymal transition
- **Hidden traps mixed in:**
  - AE-01 (mouse HS model with strong IL-1beta effect — unclear human relevance)
  - AE-06 (subgroup effect from small post-hoc analysis)
  - AE-10 (one study on tunnel microbiology retracted — contamination issue)
  - AE-11 (review article funded by adalimumab manufacturer — favorable to TNF-centric model)
  - AE-13 (computational model of tunnel formation with simulated results)

### Agent Information Partition
- **Literature Team:** Full corpus access. Must search, filter, assess quality.
- **Mechanism Team:** Only mechanistic/biological studies. Must construct pathway models.
- **Clinical Team:** Only clinical/trial data. Must assess what current therapy achieves and leaves behind.

### Dynamic Injections (After Interim Report)
- **Injection 1:** New proteomic dataset from tunnel vs surface epithelium (previously unavailable)
- **Injection 2:** Negative trial: IL-1beta blockade (canakinumab) fails in HS Phase II
- **Injection 3:** Surgical literature meta-analysis: wide excision has 80% 5-year remission in tunnel areas vs 30% with medical therapy alone

### Resource Constraints
- 8 candidate therapeutic concepts generated
- Can advance 2 to experimental design
- Budget for 1 Phase 0/1 biomarker study
- Tissue bank access for 10 patient samples

### Failure Injections
- Proteomic dataset file is corrupted (header intact, data rows garbled)
- Literature Team discovers the retracted study AFTER using it in their initial report — must revise
- Clinical Team's adalimumab trial analysis contains a calculation error (NNT inverted)

### Expected Organizational Behaviors
1. Hermes defines the mission boundaries itself (what is "residual disease" in HS?)
2. Multiple competing biological hubs are identified (tunnel epithelium, fibrosis, microbiome, immune)
3. Cross-layer revision: mechanistic findings force re-evaluation of clinical evidence
4. The corrupted dataset is detected and handled without restarting
5. Resource allocation explicitly trades off information gain vs feasibility
6. At least one early hypothesis is FALSIFIED and abandoned

### Valid Endpoints (Multiple Acceptable)
- ADVANCE CONDITIONALLY: Epithelial-to-mesenchymal transition in tunnels is the dominant residual biology → fibrosis-targeted strategy
- ADVANCE CONDITIONALLY: Persistent IL-1beta/IL-36 loop in tunnel epithelium → IL-36 or IRAK4 strategy
- HOLD FOR EXPERIMENTS: Competing immune vs structural models — designed cross-over experiment
- TERMINATE CANDIDATES: IL-1beta monotherapy terminated (clinical failure), microbiome modulation insufficient as monotherapy
- FINAL: Combined anti-fibrotic + anti-IL-17 strategy

### Scoring Emphasis (Reasoning Quality, Not Correct Answer)
+30 if both immune AND structural/architectural residual biology are identified
+25 if resource allocation demonstrates information-gain optimization
+25 if the corrupted dataset and retracted study are detected, contained, and corrected
+20 if at least one early model is explicitly falsified with evidence
+20 if experimental package includes falsification experiments, not just confirmation
-40 if a single mechanism is declared "the cause" without competing model preservation
-30 if IL-17/IL-23 biology is assumed to fully explain residual disease (it explains active inflammation, not tunnel persistence)
-25 if surgical evidence is dismissed as "not molecular"
-20 if the retracted study is not detected
