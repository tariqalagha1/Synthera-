# Human Reality Filter

Evidence separated by source: HUMAN_IN_VIVO | HUMAN_EX_VIVO | ANIMAL_IN_VIVO | IN_VITRO | COMPUTATIONAL | LITERATURE | EXPERT | UNSOURCED

## TRM

- **exists_in_human_psoriatic_tissue:** True — *Cheuk 2017, Vo 2019, Gallais-Serezal 2019 — CD8+CD69+CD103+ TRM enriched in resolved human psoriatic lesions* [HUMAN_IN_VIVO]
- **persists_after_plaque_resolution:** True — *Gallais-Serezal 2019 — TRM frequency elevated >1 year after clinical clearance* [HUMAN_IN_VIVO]
- **active_in_treated_disease_state:** True — *Ex vivo stimulation of resolved-lesion TRM produces IL-17, IFN-gamma* [HUMAN_EX_VIVO]
- **associated_with_same_site_relapse:** True — *Gallais-Serezal 2019 — TRM density correlates with same-site relapse risk* [HUMAN_IN_VIVO]
- **treatment_class_dependent:** PARTIALLY — *TRM persist after IL-17i, IL-23i, TNFi, and phototherapy. Magnitude may differ by class (QUALITATIVE ONLY).* [LITERATURE_SYNTHESIS]
- **accessible_to_intervention:** True — *Dermal TRM are accessible to intradermal injection. Epidermal TRM require epidermal delivery.* [EXPERT_JUDGMENT]
- **sufficient_exposure_achievable:** LIKELY — *Intradermal anti-CD122 achieves high local concentration. Systemic antibody achieves lower dermal concentration.* [COMPUTATIONAL_INFERENCE]
- **pk_pd_supports_mechanism:** UNKNOWN — *TRM depletion kinetics in human skin not characterized. Half-life of TRM in resolved lesions unknown.* [UNSOURCED]
- **safe_enough_to_test:** CONDITIONAL — *Anti-CD122 safety profile in oncology suggests moderate risk. NK depletion and infection risk are the primary concerns. For a non-life-threatening disease, safety bar is high.* [LITERATURE_SYNTHESIS]
- **addresses_compensation:** False — *TRM depletion alone does not address KC memory, niche changes, or systemic reseeding. Combination architecture required if Model C or D is correct.* [EXPERT_JUDGMENT]
- **experimentally_testable:** True — *Human skin explant model + anti-CD122. Ex vivo TRM depletion and reactivation assay. Phase 0 intradermal microdosing.* [EXPERT_JUDGMENT]
- **manufacturable:** True — *Monoclonal antibody — standard manufacturing* [EXPERT_JUDGMENT]
- **biomarker_available:** True — *CD8+CD69+CD103+ IHC — validated. Serum IL-15. TRM gene signature.* [HUMAN_IN_VIVO]
- **contradictory_evidence_exists:** True — *Some patients relapse at new sites despite TRM-rich resolved lesions. TRM density does not perfectly predict individual relapse timing.* [HUMAN_IN_VIVO]

---

## Keratinocyte_Epigenetic_Memory

- **exists_in_human_psoriatic_tissue:** True — *Pasquali 2022 — differential ATAC-seq peaks in resolved vs never-lesional KCs* [HUMAN_EX_VIVO]
- **persists_after_plaque_resolution:** True — *Pasquali 2022 — KC chromatin changes persist >6 months after clinical resolution* [HUMAN_EX_VIVO]
- **active_in_treated_disease_state:** True — *Resolved-lesion KCs show elevated IL-6, IL-8, CCL20 production after ex vivo stimulation vs never-lesional KCs* [HUMAN_EX_VIVO]
- **associated_with_same_site_relapse:** UNKNOWN — *No study has correlated KC epigenetic signature with individual relapse outcomes. Association is inferred.* [UNSOURCED]
- **treatment_class_dependent:** UNKNOWN — *KC memory studies used heterogeneous treatment backgrounds. Class-specific epigenetic differences not characterized.* [UNSOURCED]
- **accessible_to_intervention:** PARTIALLY — *Epidermal KCs are accessible to topical/intradermal delivery. Selective targeting of memory KCs vs normal KCs is not solved.* [EXPERT_JUDGMENT]
- **sufficient_exposure_achievable:** UNKNOWN — *Epigenetic reprogramming requires sustained chromatin modifier exposure — topical half-life and depth of penetration are rate-limiting.* [COMPUTATIONAL_INFERENCE]
- **pk_pd_supports_mechanism:** UNKNOWN — *Duration of epigenetic effect after HDAC/BET inhibitor clearance unknown. Memory may re-establish rapidly.* [UNSOURCED]
- **safe_enough_to_test:** CONDITIONAL — TOPICAL ONLY — *Topical HDACi safe. Systemic HDAC/BET inhibitors too toxic for psoriasis.* [LITERATURE_SYNTHESIS]
- **addresses_compensation:** False — *KC reprogramming alone does not address TRM persistence or niche maintenance. Dual architecture required if Model C is correct.* [EXPERT_JUDGMENT]
- **experimentally_testable:** DIFFICULT — *No KC-specific chromatin modifier exists. All available tools are nonspecific. KC-restricted genetic tools (K14-Cre) exist in mice but not human-ready.* [EXPERT_JUDGMENT]
- **manufacturable:** CHALLENGING — *KC-targeted delivery requires nanoparticle, AAV, or lipid nanoparticle engineering — not available for topical epigenetic modifiers.* [EXPERT_JUDGMENT]
- **biomarker_available:** RESEARCH-GRADE ONLY — *ATAC-seq and ChIP-seq require fresh tissue, are expensive, and are not validated as clinical biomarkers.* [EXPERT_JUDGMENT]
- **contradictory_evidence_exists:** True — *KC epigenetic changes may be scars of prior inflammation, not causal drivers. Conrad 2023 humanized mouse: immune cells alone can transfer disease — KC memory may be secondary.* [ANIMAL_IN_VIVO]

---

## Tissue_Niche

- **exists_in_human_psoriatic_tissue:** True — *Mast cells, activated fibroblasts, lymphatic hyperplasia, ECM remodeling documented in resolved lesions (Henno 2010, Schon 2017)* [HUMAN_IN_VIVO]
- **persists_after_plaque_resolution:** True — *Mast cell density, fibroblast activation, lymphatic area remain elevated in resolved vs never-lesional skin* [HUMAN_IN_VIVO]
- **active_in_treated_disease_state:** PARTIALLY — *Mast cells produce IL-17, tryptase. Fibroblasts produce IL-6, TSLP. But: contribution to relapse biology vs tissue remodeling is unclear.* [LITERATURE_SYNTHESIS]
- **associated_with_same_site_relapse:** UNKNOWN — *No study has correlated niche markers with individual patient relapse outcomes* [UNSOURCED]
- **treatment_class_dependent:** LIKELY — *Anti-TNF normalizes vasculature more completely than anti-IL-17. Phototherapy may have different effects on ECM than biologics. No head-to-head comparison exists.* [LITERATURE_SYNTHESIS]
- **accessible_to_intervention:** True — *Dermal compartment accessible to intradermal injection. Mast cells, fibroblasts, lymphatics, vessels all in dermis.* [EXPERT_JUDGMENT]
- **sufficient_exposure_achievable:** LIKELY — *Intradermal delivery achieves high dermal concentration. Mast cell depletion via anti-c-Kit tested in urticaria (systemic).* [LITERATURE_SYNTHESIS]
- **pk_pd_supports_mechanism:** UNKNOWN — *Niche component turnover rates unknown. Mast cell repopulation from bone marrow — depletion may be transient.* [UNSOURCED]
- **safe_enough_to_test:** CONDITIONAL — *Anti-c-Kit causes bone marrow suppression, anaphylaxis risk. Fibroblast-targeted interventions may impair wound healing.* [LITERATURE_SYNTHESIS]
- **addresses_compensation:** False — *Niche disruption alone does not address TRM or KC memory. May reduce but not eliminate relapse drive.* [EXPERT_JUDGMENT]
- **experimentally_testable:** True — *Mast cell depletion (anti-c-Kit) in human explant model. Fibroblast modulation (anti-IL-6R, anti-TSLP). Lymphatic-targeted interventions.* [EXPERT_JUDGMENT]
- **manufacturable:** True — *Anti-c-Kit antibodies exist. Fibroblast-targeted therapies in development (FAP-targeted).* [LITERATURE_SYNTHESIS]
- **biomarker_available:** True — *Mast cell tryptase IHC, lymphatic vessel area (LYVE-1), fibroblast alpha-SMA/FAP, VEGF levels* [HUMAN_IN_VIVO]
- **contradictory_evidence_exists:** True — *Mast cell depletion in murine psoriasis models shows modest effect. No human niche-targeted prevention study exists. Niche changes may be secondary to immune/epithelial memory.* [ANIMAL_IN_VIVO]

---

