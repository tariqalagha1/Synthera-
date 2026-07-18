# Competing Causal Model Register — Psoriasis Residual Memory

**Authoritative Constraint:** Phase 4A audit — LITERATURE-SUPPORTED CAUSAL HYPOTHESIS only. No experimental validation.

## Models A-F

### Model A — Resident Immune Memory Dominant

**Status:** PRIORITIZED HYPOTHESIS

**Description:** Resident immune cells (TRM, tissue-resident Th17/Tc17) are the principal causal reservoir of psoriasis relapse. Keratinocyte abnormalities are downstream, permissive, reversible, or secondary consequences of immune-driven inflammation. Remove the immune memory and the epidermis returns to normal function.

**Strongest Supporting Evidence:**
- Conrad 2023 humanized mouse model: TRM transfer sufficient to induce psoriasiform inflammation
- Cheuk 2017: CD8+ TRM persist in resolved human psoriatic lesions after clinical clearance
- Gallais-Serezal 2019: TRM frequency in resolved lesions predicts same-site relapse
- Vo 2019: IL-17-producing CD8+ TRM enriched in previously lesional skin
- Clinical observation: IL-23 inhibitors produce longer remission than IL-17 inhibitors (consistent with upstream TRM maintenance disruption)

**Strongest Contradictory Evidence:**
- No human TRM-selective ablation study exists — necessity unproven
- KC epigenetic memory (Pasquali 2022) persists independently of immune infiltrate
- Some patients relapse at new sites, not only previous lesions — inconsistent with purely local memory
- TRM frequency alone does not perfectly predict relapse timing

**Verified Causal Level:** L3 (independent prediction from published literature; sufficiency partial in humanized mouse; necessity not demonstrated)

**Unresolved Assumptions:**
- TRM persistence alone is sufficient for disease reactivation in humans
- Keratinocyte abnormalities fully reverse upon TRM removal
- Relapse always initiates from resident populations, not systemic recruitment
- IL-23-driven TRM maintenance is the dominant relapse pathway across all treatment classes

**Treatment-Class Dependence:** Strongest support in IL-17 and IL-23 inhibitor-treated patients. Less characterized after TNF inhibition, phototherapy, or topicals.

**Predicted Relapse Pattern:** Same-site predominant; relapse timing correlates with TRM density

**Distinguishing Biomarker:** CD8+CD69+CD103+ TRM density in resolved-lesion biopsies

**Decisive Experiment:** Selective TRM ablation (anti-CD122) in human explant model — if TRM removal prevents reactivation without KC intervention, Model A strengthened

**Falsifying Result:** TRM ablation fails to prevent reactivation, OR KC-only transfer into non-lesional environment reconstructs phenotype without TRM

---

### Model B — Keratinocyte Memory Dominant

**Status:** WEAKENED

**Description:** Disease-residual keratinocytes carry stable epigenetic and transcriptional memory that initiates or strongly reconstructs pathological inflammation upon perturbation. Resident immune cells mainly amplify the epidermal abnormality rather than initiate it.

**Strongest Supporting Evidence:**
- Pasquali 2022: KC epigenetic memory persists >6 months after clinical resolution
- Reynolds 2021: resolved-lesion KCs show trained immunity-like transcriptional programs
- Tsoi 2020: KC transcriptomic signature in resolved skin distinct from never-lesional
- In vitro: stimulated resolved-lesion KCs produce higher IL-6, IL-8, CCL20 than never-lesional KCs

**Strongest Contradictory Evidence:**
- No KC-selective ablation tool exists — sufficiency cannot be tested directly
- In humanized mouse, immune cells alone (without abnormal KCs) can transfer disease (Conrad 2023)
- Temporal precedence conflicting — which cell type activates first at relapse onset is unknown
- KC epigenetic changes may be a scar of prior inflammation, not a driver of recurrence
- HDAC/BET inhibitors that reverse KC memory are nonspecific — cannot attribute effects to KC memory alone

**Verified Causal Level:** L2 (temporal precedence conflicting across studies; independent prediction not established after TRM adjustment)

**Unresolved Assumptions:**
- KC epigenetic memory is causally sufficient to initiate inflammation
- KC memory is independent of ongoing TRM-derived signals
- Reversing KC memory alone would prevent relapse
- Epigenetic scars are functional, not passive marks

**Treatment-Class Dependence:** Unknown — most KC memory studies used heterogeneous treatment backgrounds

**Predicted Relapse Pattern:** Same-site predominant but requires external trigger to manifest

**Distinguishing Biomarker:** KC-specific chromatin accessibility signature (ATAC-seq) at relapse-associated loci

**Decisive Experiment:** Mix resolved-lesion KCs with never-lesional immune cells — if phenotype transfers through KCs alone (G3 in cross-over matrix), Model B strengthened

**Falsifying Result:** KC-only cross-over produces weak/no phenotype (predicted G3 composite = 0.32), AND TRM-only cross-over produces strong phenotype (predicted G2 = 0.55)

---

### Model C — Reciprocal Immune-Epidermal Circuit

**Status:** PRIORITIZED HYPOTHESIS

**Description:** Resident immune memory and keratinocyte memory reinforce one another through bidirectional signaling. Neither compartment alone may be independently sufficient to reconstruct full disease, but together they form a self-sustaining relapse circuit. This model does NOT claim the circuit is obligate — cross-over, isolation, and reconstruction experiments are required to determine whether both compartments are necessary.

**Strongest Supporting Evidence:**
- TRM produce IL-17/IFN-gamma which activates KC STAT3/NF-kB pathways
- Activated KCs produce CCL20 (recruits CCR6+ T cells), IL-23, IL-1beta which maintain Th17/TRM
- Pasquali 2022 + Conrad 2023 together: both compartments show persistent disease memory
- Clinical: IL-23 blockade (upstream of both) gives longest remissions
- Predicted cross-over matrix: G1 (TRM+KC together) = 0.78 > G2 (TRM alone) = 0.55 > G3 (KC alone) = 0.32 (QUALITATIVE ONLY)

**Strongest Contradictory Evidence:**
- No cross-over experiment has been performed — it remains a PREDICTION
- Directional dominance (TRM→KC = 0.75) is a QUALITATIVE JUDGMENT, not a measured value
- Model C confidence (0.62) is a hard-coded literal, not empirically calibrated
- Some patients relapse at new sites — inconsistent with localized TRM-KC circuit
- The circuit has never been demonstrated to be obligate (no dual-ablation experiment)
- Treatment-class heterogeneity could mean different circuits operate after different therapies

**Verified Causal Level:** L3 for TRM component (published literature); L2 for KC component; L4 (sufficiency of the circuit) is PREDICTED, not demonstrated

**Unresolved Assumptions:**
- Both compartments are necessary for durable relapse (not demonstrated)
- TRM→KC is the dominant directional signal (qualitative only)
- The circuit is the SAME across all treatment classes (untested)
- Interrupting either compartment is sufficient to collapse the circuit (untested)
- The circuit is autonomous once established (competing Model F: systemic reseeding)

**Treatment-Class Dependence:** Likely present — IL-23 inhibitors may disrupt the circuit more completely than IL-17 inhibitors, but this is INFERENCE, not direct evidence

**Predicted Relapse Pattern:** Same-site predominant; slower relapse with IL-23 vs IL-17 blockade

**Distinguishing Biomarker:** Dual TRM density + KC epigenetic signature composite score

**Decisive Experiment:** Cross-over matrix (Experiment 1) + dual ablation (ABL-7) + rescue — determines whether both compartments are individually sufficient, separately necessary, or only jointly sufficient

**Falsifying Result:** Either compartment alone reconstructs full phenotype (falsifies circuit necessity), OR dual ablation fails to outperform single ablation (falsifies codependence)

---

### Model D — Local Niche Dependence

**Status:** INSUFFICIENT EVIDENCE

**Description:** A third tissue component is necessary for residual memory-driven relapse. Candidate niche components include mast cells, fibroblasts, dendritic cells, endothelial structures, lymphatic alterations, ECM signals, neuronal signals, or local survival factors. TRM and KC memory operate within a permissive microenvironment; removing the niche may prevent relapse even if cellular memory persists.

**Strongest Supporting Evidence:**
- Henno 2010: mast cell density elevated in resolved psoriatic lesions
- Schon 2017: dermal fibroblasts in previously lesional skin show activated phenotype
- Lymphatic hyperplasia persists in resolved plaques (spatial memory)
- ECM remodeling incomplete after clinical resolution (collagen, tenascin)
- Neuronal sprouting observed in resolved lesions (substance P, CGRP)

**Strongest Contradictory Evidence:**
- No niche-component ablation experiment has been performed — ZERO causal evidence
- Predicted niche ablation effects are small (ABL-3 through ABL-6: 15-25% suppression, QUALITATIVE ONLY)
- Niche changes may be secondary to immune/epidermal memory, not independent drivers
- Mast cell density normalization after prolonged remission (suggests reversibility)
- No single niche component is strongly and consistently associated with relapse risk

**Verified Causal Level:** L1 (association only; temporal precedence not established; no prediction after TRM/KC adjustment)

**Unresolved Assumptions:**
- Niche components are independently necessary (not demonstrated)
- Niche changes persist independently of TRM/KC signals
- A specific niche component is therapeutically tractable
- Niche disruption alone prevents relapse

**Treatment-Class Dependence:** Unknown — niche changes may differ by treatment mechanism (e.g., anti-TNF normalizes vasculature differently than anti-IL-17)

**Predicted Relapse Pattern:** Exact same-site relapse (niche memory is spatially precise)

**Distinguishing Biomarker:** Composite niche score (mast cell density + lymphatic area + fibroblast activation + ECM abnormality)

**Decisive Experiment:** Niche-component ablation (mast cell depletion via anti-c-Kit, DC ablation, fibroblast modulation, endothelial normalization, neuronal blockade) — if any niche ablation prevents relapse independently of TRM/KC intervention, Model D strengthened

**Falsifying Result:** All individual niche-component ablations fail to substantially reduce relapse (predicted: each 15-25%), AND dual TRM+KC ablation (no niche intervention) is sufficient

---

### Model E — Treatment-Class-Specific Residual Biology

**Status:** SUPPORTED ASSOCIATION

**Description:** Residual disease biology differs fundamentally depending on which treatment class achieved clinical clearance. IL-17 inhibition, IL-23 inhibition, TNF inhibition, phototherapy, and topical therapy each leave different residual cellular and molecular states. The 'psoriasis residual memory circuit' may not be a single circuit but multiple treatment-class-specific circuits requiring different therapeutic strategies.

**Strongest Supporting Evidence:**
- Differential remission durability: IL-23 > IL-17 > TNF > phototherapy > topicals in observational studies
- IL-17 blockade spares IL-23/Th17 axis upstream — TRM may remain intact
- IL-23 blockade depletes pathogenic Th17 more completely
- TNF inhibition has broader vascular/stromal effects beyond IL-17/IL-23
- Phototherapy induces apoptosis broadly — residual biology may differ qualitatively from biologic-treated skin
- Different relapse kinetics: IL-17 rebound typically faster than IL-23 rebound

**Strongest Contradictory Evidence:**
- No head-to-head residual biology comparison exists — all treatment-class analyses in Phase 4 were hard-coded predictions
- Core histological features (acanthosis, parakeratosis) recur similarly regardless of treatment class
- TRM persistence documented after multiple treatment classes (though quantification differs)
- Common relapse-predicting biomarkers (IL-17+ CD8+ TRM) appear across treatment classes

**Verified Causal Level:** L1-L2 (association with differential remission durability; no causal demonstration that residual biology is qualitatively different vs quantitatively different)

**Unresolved Assumptions:**
- Residual biology is QUALITATIVELY different across classes (not just QUANTITATIVELY different)
- Treatment-class-specific therapeutic architectures are necessary (vs one architecture works across classes)
- Simultaneous multi-class blockade approximates normal care (it does not — this is artificial)
- Treatment-class differences are large enough to justify separate development strategies

**Treatment-Class Dependence:** This model IS about treatment-class dependence — it is the defining feature

**Predicted Relapse Pattern:** Different relapse kinetics and spatial patterns per treatment class

**Distinguishing Biomarker:** Treatment-class-specific residual transcriptomic/proteomic signatures

**Decisive Experiment:** Head-to-head residual biology comparison across 5 treatment classes with matched clinical clearance — determine whether residual hubs differ qualitatively or only quantitatively

**Falsifying Result:** Residual biology is quantitatively different but qualitatively identical across treatment classes (same hubs, different magnitudes)

---

### Model F — Systemic Reseeding

**Status:** PARTIALLY FUNCTIONALLY SUPPORTED

**Description:** Previously affected skin remains locally susceptible due to vascular/lymphatic/ECM changes, but clinical relapse depends substantially on recruitment or reseeding from systemic immune compartments (blood, lymph nodes, bone marrow). Local TRM persistence is a contributing factor but not the dominant relapse mechanism — circulating pathogenic T cells re-enter previously conditioned skin.

**Strongest Supporting Evidence:**
- Relapse at new anatomical sites occurs frequently (inconsistent with purely local memory)
- Circulating CLA+CCR6+ Th17 cells elevated in psoriasis patients even during remission
- Tonsillectomy/streptococcal infection triggers guttate psoriasis at new sites (proof of systemic trigger)
- Bone marrow transplantation can transfer psoriasis susceptibility (murine models)
- Systemic therapies (methotrexate, cyclosporine) suppress circulating populations, not tissue-resident cells specifically

**Strongest Contradictory Evidence:**
- Same-site relapse is more common than new-site relapse (suggests local predisposition matters)
- TRM persistence at previously lesional sites is well-documented (Cheuk, Vo, Gallais-Serezal)
- Skin-explant models can reactivate without systemic circulation
- No clonotype-tracking study has formally partitioned local persistence vs systemic reseeding in psoriasis

**Verified Causal Level:** L1-L2 (association — circulating pathogenic cells exist; no clonotype-tracking to establish local vs systemic contribution)

**Unresolved Assumptions:**
- Systemic reseeding is the DOMINANT mechanism, not a contributing one
- Blocking systemic recruitment is sufficient to prevent relapse
- Local predisposition does not independently cause relapse without systemic input
- Clonotypes at relapse are predominantly new (systemic) rather than resident (local)

**Treatment-Class Dependence:** Likely — systemic therapies may reduce circulating pools while local therapies do not

**Predicted Relapse Pattern:** Both same-site and new-site relapse; systemic therapies produce different relapse geography than local therapies

**Distinguishing Biomarker:** TCR clonotype tracking: overlap between circulating and skin-resident pathogenic clones at relapse

**Decisive Experiment:** Clonotype tracking: compare TCR sequences in relapsing lesions vs circulating compartment vs baseline resolved lesion — determine whether relapse clones are local residents (same as baseline) or new recruits (different from baseline)

**Falsifying Result:** Relapse clones are >80% identical to baseline resident clones (suggests local persistence is dominant)

---

