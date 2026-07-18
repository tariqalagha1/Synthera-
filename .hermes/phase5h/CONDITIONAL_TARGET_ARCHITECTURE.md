# Conditional Target Architecture — 6 Models

**Intervention functions defined before drug selection.**

## Model_A_Immune_Dominant

**Model Supported:** Model A — Resident Immune Memory Dominant

**Biological Function Targeted:** Selective depletion or functional silencing of relapse-associated tissue-resident immune cells (CD8+CD69+CD103+ TRM, tissue-resident Th17/Tc17)

**Primary Wedge:** Selective depletion of pathogenic TRM populations in resolved psoriatic skin

**Predicted Response:** Removal of the dominant causal reservoir — keratinocyte abnormalities resolve as downstream consequence. Relapse rate substantially reduced.

**Predicted Compensation:** 1. Circulating CCR6+ Th17 cells repopulate the niche (systemic reseeding)
2. Residual Th17/Tc22 populations expand (lineage plasticity)
3. Treg depletion paradoxically increases inflammation
4. KC epigenetic memory may persist despite TRM removal (if Model C is correct)

**Escape Gatekeeper:** Blockade of CCR6-CCL20 axis to prevent systemic repopulation of the skin niche after TRM depletion

**Gatekeeper Evidence:** CCL20 is produced by activated KCs and is the dominant chemokine recruiting CCR6+ Th17 cells to skin. Anti-CCR6/CCL20 antibodies exist preclinically.

**Delivery Architecture:** Local intradermal anti-CD122 (IL-15Rbeta) for TRM depletion + systemic CCR6 blockade for recruitment prevention. Staggered: deplete first, then blockade during repopulation window.

**Biomarker:** CD8+CD69+CD103+ cell count in resolved-lesion biopsies (pre/post depletion); serum CCL20 levels

**Unproven Assumption:** TRM depletion alone is sufficient — KC abnormalities and niche changes resolve without direct intervention

**Strongest Alternative Explanation:** Model C — KC memory and niche changes are independently causal; TRM depletion yields partial response

**Falsification Experiment:** TRM depletion + CCR6 blockade vs sham — if relapse rate is NOT substantially reduced, TRM-dominant model is falsified

**Termination Criterion:** TRM depletion reduces but does not prevent relapse; KC memory or niche components independently drive recurrence

---

## Model_B_KC_Dominant

**Model Supported:** Model B — Keratinocyte Memory Dominant

**Biological Function Targeted:** Epigenetic resetting or functional reprogramming of disease-residual keratinocytes in previously affected skin

**Primary Wedge:** Epigenetic reprogramming of residual-memory KCs (HDAC inhibition, BET bromodomain inhibition, or targeted chromatin modifier delivery)

**Predicted Response:** KC transcriptional memory erased — loss of trained-immunity-like responses to trigger stimuli. Relapse requires de novo immune-driven KC activation.

**Predicted Compensation:** 1. Immune cells remain present and can re-induce KC abnormalities de novo
2. HDAC/BET inhibitors are nonspecific — systemic effects on immune cells confound interpretation
3. Epigenetic memory may re-establish if immune drivers persist (if Model A or C is correct)
4. Off-target effects on non-lesional skin (toxicity)

**Escape Gatekeeper:** Topical or KC-restricted delivery to avoid systemic immune modulation; combine with transient immune suppression during reprogramming window

**Gatekeeper Evidence:** Topical HDAC inhibitors exist (romidepsin topical formulation). KC-specific promoters (K14, involucrin) could drive targeted expression. Evidence is IN VITRO only.

**Delivery Architecture:** Topical/intralesional chromatin modifier with KC-restricted activity + short-course topical corticosteroid to suppress immune-driven reactivation during reprogramming. Sequential: reprogram first, then test durability without immune suppression.

**Biomarker:** KC ATAC-seq signature at relapse-associated loci (pre/post reprogramming); IL-6, IL-8, CCL20 production after ex vivo stimulation

**Unproven Assumption:** KC epigenetic memory is causally sufficient — erasing it prevents relapse even with TRM present

**Strongest Alternative Explanation:** Model A — TRM are the dominant driver; KC changes are secondary and will re-emerge after reprogramming if TRM persist

**Falsification Experiment:** KC-restricted epigenetic reprogramming vs sham in TRM-containing explant model — if relapse phenotype is not substantially reduced, KC-dominant model is falsified

**Termination Criterion:** KC reprogramming alone does not reduce relapse rate, OR TRM persist and re-induce KC abnormalities after reprogramming window closes

---

## Model_C_Reciprocal

**Model Supported:** Model C — Reciprocal Immune-Epidermal Circuit (HYPOTHESIS ONLY)

**Biological Function Targeted:** Simultaneous interruption of both arms of the TRM↔KC reciprocal signaling circuit

**Primary Wedge:** Selective TRM depletion (anti-CD122 or anti-CD49a for tissue retention blockade)

**Predicted Response:** TRM removal interrupts the IL-17/IFN-gamma → KC arm. KC activation decreases. CCL20/IL-23 production drops. BUT: KCs retain epigenetic memory and may still respond to residual signals.

**Predicted Compensation:** 1. KC epigenetic memory persists — low-level IL-6/IL-8 production recruits new immune cells
2. Niche signals (mast cell IL-17, fibroblast IL-6) partially maintain KC activation
3. Circulating Th17 cells recruited via residual CCL20 gradients
4. IL-15 from KCs/niche maintains residual TRM populations

**Escape Gatekeeper:** KC epigenetic resetting or functional silencing to block the KC→TRM arm (CCL20 shutdown, IL-23 suppression, IL-15 blockade)

**Gatekeeper Evidence:** KC-derived CCL20 is well-established as dominant CCR6+ T cell chemoattractant. KC IL-23 production drives Th17 maintenance. KC IL-15 supports TRM survival. Evidence is LITERATURE-SYNTHESIS — no direct dual-intervention experiment.

**Delivery Architecture:** Staggered dual intervention: (1) TRM depletion first (anti-CD122 intradermal), (2) KC resetting during depleted window (targeted epigenetic modifier or local IL-23/CCL20/IL-15 triple blockade). Measure whether KC resetting prevents TRM repopulation when systemic pool remains.

**Biomarker:** Composite: TRM density + KC epigenetic score + CCL20 gradient + IL-23 tissue level

**Unproven Assumption:** Both arms must be interrupted — single-arm intervention fails because the untreated arm reactivates the treated arm

**Strongest Alternative Explanation:** Model A — TRM depletion alone is sufficient because KC/normalize without immune driver. Two-component intervention is unnecessary and adds toxicity.

**Falsification Experiment:** Compare TRM-only depletion vs TRM+KC dual intervention in explant model — if TRM-only achieves equivalent relapse prevention, dual requirement is falsified

**Termination Criterion:** TRM-alone = TRM+KC dual intervention (no added benefit of second component → circuit is not obligate)

---

## Model_D_Niche

**Model Supported:** Model D — Local Niche Dependence

**Biological Function Targeted:** Disruption of the permissive tissue microenvironment (mast cells, fibroblasts, ECM, lymphatics, neuronal signals) that sustains residual memory cells

**Primary Wedge:** Mast cell depletion (anti-c-Kit) as the most tractable niche entry point

**Predicted Response:** Loss of mast cell-derived IL-17, IL-22, TNF, tryptase → reduced TRM maintenance and KC activation threshold

**Predicted Compensation:** 1. Fibroblast-derived IL-6/TSLP compensates for mast cell loss
2. Endothelial activation maintains leukocyte trafficking
3. Neuronal substance P/CGRP maintains neurogenic inflammation
4. ECM-sequestered IL-17/IL-22 release continues

**Escape Gatekeeper:** Broad niche normalization: combine mast cell depletion with vascular normalization (anti-VEGF) or fibroblast reprogramming

**Gatekeeper Evidence:** Weak. Mast cell-IL-17 axis demonstrated in psoriasis (Henno 2010). Fibroblast contribution is associative. VEGF elevated in resolved lesions — anti-VEGF effects unknown in this context.

**Delivery Architecture:** Intradermal anti-c-Kit for local mast cell depletion. Consider combination with topical mast cell stabilizer (cromolyn) for maintenance. Add anti-VEGF if vascular contribution confirmed.

**Biomarker:** Mast cell density (tryptase+), VEGF tissue levels, fibroblast activation markers (alpha-SMA, FAP)

**Unproven Assumption:** Niche components are independently necessary — TRM/KC memory is insufficient without niche support

**Strongest Alternative Explanation:** Model A/C — niche changes are secondary; directly targeting TRM or KC memory is more efficient

**Falsification Experiment:** Mast cell depletion vs sham in explant model — if TRM and KC activation are unchanged, niche-dominant model weakened

**Termination Criterion:** All tested niche-component ablations fail to alter relapse biology beyond small additive effects

---

## Model_E_TreatmentClass

**Model Supported:** Model E — Treatment-Class-Specific Residual Biology

**Biological Function Targeted:** Treatment-class-tailored residual memory intervention — different architectures depending on whether clearance was achieved with IL-17i, IL-23i, TNFi, phototherapy, or topicals

**Primary Wedge:** VARIES by treatment class:
- Post-IL-17i: TRM persistence is dominant; wedge = TRM depletion
- Post-IL-23i: KC memory may be proportionally more important; wedge = KC reprogramming
- Post-TNFi: vascular/stromal changes prominent; wedge = vascular normalization + TRM depletion
- Post-phototherapy: broad residual; wedge = TRM+KC dual
- Post-topicals: minimal systemic effect; residual = untreated disease

**Predicted Response:** Class-specific wedges produce superior results compared to one-size-fits-all architecture

**Predicted Compensation:** Class-specific compensation patterns — different escape pathways predominate after different treatments

**Escape Gatekeeper:** Treatment-class-specific gatekeepers matched to predicted compensation per class

**Gatekeeper Evidence:** INFERENCE ONLY — no class-specific residual biology experiments exist

**Delivery Architecture:** Biomarker-stratified: measure residual TRM density, KC epigenetic score, and niche markers post-clearance. Select architecture based on dominant residual hub.

**Biomarker:** Treatment-class-specific residual hub composite score

**Unproven Assumption:** Treatment-class differences are QUALITATIVE (different biology) not QUANTITATIVE (same biology, different magnitude)

**Strongest Alternative Explanation:** Models A-C — same residual hubs operate across treatment classes; quantitative differences in magnitude explain differential remission durability

**Falsification Experiment:** Head-to-head residual biology comparison — if the same hubs drive relapse across all classes (differing only in magnitude), class-specific architectures are unnecessary

**Termination Criterion:** Residual hub hierarchy is identical across treatment classes; class-specific architectures provide no advantage over universal architecture

---

## Model_F_SystemicReseeding

**Model Supported:** Model F — Systemic Reseeding

**Biological Function Targeted:** Prevention of systemic pathogenic T cell recruitment to previously conditioned skin

**Primary Wedge:** Blockade of skin-homing receptors (CLA, CCR4, CCR6, CCR10) on circulating pathogenic T cells

**Predicted Response:** Circulating Th17/Tc17 cells cannot enter previously affected skin. Local TRM eventually senesce without replacement. Relapse prevented or substantially delayed.

**Predicted Compensation:** 1. Existing local TRM maintain inflammation without systemic input
2. Alternative homing receptors (CXCR3, CCR8) compensate
3. Skin-homing blockade is systemic — infection risk (gut/lung immune surveillance)
4. Local TRM self-renewal independent of circulating pool

**Escape Gatekeeper:** Combine skin-homing blockade with local TRM depletion — block recruitment + clear existing residents

**Gatekeeper Evidence:** CLA and CCR4 blockade reduce skin inflammation in early clinical studies (atopic dermatitis). CCR6 blockade not tested clinically for psoriasis. Evidence is INDIRECT.

**Delivery Architecture:** Systemic anti-CCR6 or anti-CLA antibody + intradermal TRM depletion. Staggered: block recruitment first, then deplete existing residents after recruitment blockade established.

**Biomarker:** Circulating CLA+CCR6+ Th17 frequency; clonotype overlap between blood and skin compartments

**Unproven Assumption:** Systemic reseeding is the DOMINANT relapse mechanism — blocking recruitment prevents relapse even with local memory intact

**Strongest Alternative Explanation:** Model A/C — local TRM persistence is the dominant mechanism; systemic recruitment is a minor contributor

**Falsification Experiment:** Clonotype tracking — if >80% of relapse clones are identical to baseline resident clones, systemic reseeding is a minor mechanism

**Termination Criterion:** Recruitment blockade alone does not reduce relapse rate; local TRM self-renewal sustains disease without systemic input

---

