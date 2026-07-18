# Conditional Therapeutic Concepts (max 5)

All concepts are CONDITIONAL — depending on unproven assumptions. None is clinically ready.

## CTC-001: TRM Elimination + Recruitment Firewall

**Classification:** CONDITIONALLY PLAUSIBLE
**Causal Model Branch:** Model C — Reciprocal Circuit (or Model A if immune-dominant)
**Required Unproven Assumption:** TRM depletion is sufficiently selective and complete to meaningfully reduce relapse; CCR6 blockade prevents systemic repopulation of the skin niche

**Primary Wedge:** Intradermal anti-CD122 (IL-15Rbeta blockade) — depletes pathogenic CD8+CD69+CD103+ TRM via IL-15 survival signal withdrawal

**Escape Gatekeeper:** Systemic anti-CCR6 or anti-CCL20 — blocks recruitment of circulating CCR6+ Th17/Tc17 cells to the TRM-depleted skin niche

**Delivery Architecture:** Staggered: (1) Intradermal anti-CD122 every 2 weeks x 3 doses for TRM depletion, (2) Anti-CCR6 starting after dose 2 and continuing for 12 weeks to cover repopulation window. Topical JAKi as maintenance if KC activation threshold remains elevated.

**Novelty Source:** First-in-concept TRM-targeted therapy for autoimmune disease. CCR6/CCL20 axis not industrially targeted for psoriasis residual memory.

**Supporting Human Evidence:** TRM persistence in resolved human psoriatic lesions (Cheuk, Vo, Gallais-Serezal). CCL20-CCR6 axis validated in human psoriasis pathogenesis (Homey 2000). IL-15-TRM survival data from mouse (Mackay 2013).

**Contradictory Evidence:** No human TRM depletion study in psoriasis. Anti-CD122 not tested outside oncology. CCR6 blockade may impair Treg recruitment (paradoxical). IL-15 redundancy (IL-7, TGF-beta) may maintain TRM.

**Expected Compensation:** IL-7/TGF-beta maintain surviving TRM. KC-derived CCL20 recruits CCR6+ cells despite blockade. Mast cell IL-17 partially compensates for TRM loss.

**Mechanistic Bridge:** Bridge #1: TRM depletion creates empty niche → CCL20 recruits systemic Th17. Anti-CCR6 blocks this recruitment. Bridge evidence: CCL20-CCR6 biology is well-established. The specific combination is INFERRED.

**Falsification Experiment:** TRM depletion + CCR6 blockade vs TRM depletion alone in human explant — if CCR6 blockade adds no benefit, recruitment bridge is disproved

**Reality Filter Result:** TRM target: PARTIALLY PASSED — accessible, testable, manufacturable. Concerns: safety (NK depletion), compensation (redundant survival signals). CCR6: PARTIALLY PASSED — validated chemokine biology but no clinical psoriasis data.

**Principal Safety Risk:** NK cell depletion → viral infection and malignancy surveillance risk. CCR6+ Treg depletion → paradoxical autoimmunity. Combined: infection risk in non-life-threatening disease. Unacceptable risk/benefit until safety demonstrated.

**Biomarker Strategy:** Pre-treatment: TRM density (CD8+CD69+CD103+ IHC), serum IL-15. On-treatment: TRM depletion kinetics (biopsy day 14, 28), CCR6 receptor occupancy. Efficacy: Psoriatic Reactivation Score in explant model.

**Manufacturing Feasibility:** Anti-CD122: standard monoclonal antibody — feasible. Anti-CCR6: standard monoclonal antibody — feasible. Intradermal formulation: requires development but precedented.

**Termination Criteria:** 1. TRM depletion <50% (incomplete depletion). 2. CCR6 blockade does not reduce TRM repopulation. 3. Combined safety signal unacceptable for psoriasis. 4. Single-arm TRM depletion = dual arm (CCR6 adds no benefit). 5. Mast cell compensation eliminates benefit.

**Development Horizon:** 8-12 years to Phase II proof-of-concept (preclinical → Phase 0 intradermal microdosing → Phase I safety → Phase IIa explant PD → Phase IIb relapse prevention)

---

## CTC-002: Circuit Collapse: Dual TRM-KC Intervention

**Classification:** REQUIRES CAUSAL VALIDATION
**Causal Model Branch:** Model C — Obligate Reciprocal Circuit (only if dual necessity demonstrated)
**Required Unproven Assumption:** Both TRM and KC memory are independently necessary for relapse — single-arm intervention will fail because the untreated arm reactivates the treated arm

**Primary Wedge:** Intradermal anti-CD122 — TRM depletion

**Escape Gatekeeper:** KC epigenetic resetting via topical chromatin modifier or KC-targeted JAK-STAT blockade

**Delivery Architecture:** Sequential: (1) TRM depletion (anti-CD122, 3 doses over 6 weeks), (2) KC resetting during TRM-depleted window (topical HDACi or topical JAKi, 12 weeks). Maintenance: intermittent KC resetting to prevent epigenetic memory re-establishment.

**Novelty Source:** First reciprocal circuit-targeted combination in inflammatory disease. Concept of sequential compartment resetting is novel.

**Supporting Human Evidence:** Pasquali 2022 (KC epigenetic memory) + Conrad 2023 (TRM sufficiency) together support the circuit's existence. But: neither study tested the combination.

**Contradictory Evidence:** No experiment has demonstrated that both compartments are necessary. Dual intervention may be unnecessary — TRM depletion alone may suffice (Model A). KC resetting tools are nonspecific.

**Expected Compensation:** After TRM depletion: KC memory sustains low-level chemokine production, niche mast cells produce IL-17. After KC resetting: TRM repopulate from systemic pool if recruitment not blocked.

**Mechanistic Bridge:** Bridge #2: TRM→KC via IL-17/IFN-gamma. KC→TRM via CCL20/IL-23/IL-15. Both well-established in active psoriasis. Bridge in RESIDUAL (post-treatment) setting is INFERRED.

**Falsification Experiment:** TRM-only vs TRM+KC dual intervention in explant. If TRM-only = TRM+KC, dual requirement is falsified.

**Reality Filter Result:** TRM: PARTIALLY PASSED. KC: FAILED — no selective tool exists. HDAC/BET inhibitors are nonspecific. KC-targeted delivery not available. This is the concept's Achilles heel.

**Principal Safety Risk:** KC targeting without selectivity — epidermal atrophy, barrier disruption, off-target dermal effects. Combined with TRM depletion: additive risk.

**Biomarker Strategy:** TRM density + KC ATAC-seq signature + CCL20 tissue levels

**Manufacturing Feasibility:** TRM component: feasible. KC component: NOT FEASIBLE with current technology — no KC-selective delivery system exists.

**Termination Criteria:** 1. KC-selective tool fails to achieve specificity. 2. Single-arm = dual-arm. 3. KC intervention toxicity unacceptable. 4. Circuit not obligate (TRM alone sufficient).

**Development Horizon:** 10-15 years (requires invention of KC-selective delivery technology before therapeutic development can begin)

---

## CTC-003: KC Desensitization Monotherapy — Raising the Activation Threshold

**Classification:** EXPERIMENT-READY
**Causal Model Branch:** Model A or Model B — single compartment dominant (or as maintenance after TRM clearance)
**Required Unproven Assumption:** KC activation threshold is the rate-limiting step in relapse — preventing KC response to residual TRM/niche signals is sufficient to prevent clinical recurrence

**Primary Wedge:** Topical JAK1/2 inhibition (ruxolitinib or topical JAKi) — blocks STAT1/STAT3-dependent KC activation by IL-17, IFN-gamma, IL-22

**Escape Gatekeeper:** Topical NF-kB inhibitor (to block alternative KC activation pathway) OR intermittent topical corticosteroid (to suppress breakthrough inflammation)

**Delivery Architecture:** Topical JAKi applied to previously affected skin sites (maintenance therapy). Intermittent topical corticosteroid for breakthrough. Chronic suppression model — not curative, but may prevent relapse flares.

**Novelty Source:** LOW — topical JAKi is not novel. NOVELTY IS IN THE APPLICATION: using JAKi to normalize KC activation threshold in the RESIDUAL (post-clearance) setting rather than treating active inflammation.

**Supporting Human Evidence:** Topical ruxolitinib Phase II in active psoriasis showed modest efficacy (PASI 75 ~30-50%). No data in residual/prevention setting. JAK-STAT biology in KC is well-validated.

**Contradictory Evidence:** Modest efficacy in active psoriasis suggests KC JAK-STAT is only one of several activation pathways. NF-kB, AP-1, C/EBP may compensate. In residual setting with fewer cytokine drivers, JAKi may perform better — or may be unnecessary.

**Expected Compensation:** NF-kB pathway activation in KCs independent of JAK-STAT. TRM-derived TNF activates NF-kB. If JAKi blocks STAT but not NF-kB, partial effect.

**Mechanistic Bridge:** JAK-STAT is the dominant KC signaling pathway downstream of IL-17, IL-22, IFN-gamma, and IL-23. Blocking JAK-STAT should raise KC activation threshold. Evidence is STRONG for pathway biology, INFERRED for residual prevention setting.

**Falsification Experiment:** Topical JAKi vs vehicle in explant model with TRM present — if JAKi does not reduce KC activation or relapse phenotype, KC JAK-STAT pathway is not rate-limiting in the residual setting

**Reality Filter Result:** PASSED — approved topical drug exists (ruxolitinib cream). PK/PD characterized. Safety favorable (topical). Biomarker available (pSTAT1/pSTAT3 IHC).

**Principal Safety Risk:** Low — topical JAKi safety profile is favorable. Chronic use: theoretical skin atrophy, infection risk (low). No systemic JAKi black box concerns with topical.

**Biomarker Strategy:** pSTAT1/pSTAT3 IHC in epidermis; KC-derived chemokines (CCL20, IL-8) in skin tape strips

**Manufacturing Feasibility:** Approved topical formulation — manufacturing established. Scale-up feasible.

**Termination Criteria:** 1. Topical JAKi does not reduce relapse rate in residual setting. 2. NF-kB compensation eliminates JAKi benefit. 3. TRM/niche signals overwhelm JAK-STAT blockade. 4. Sustained BID application compliance is poor.

**Development Horizon:** 3-5 years to proof-of-concept (Phase II relapse prevention trial, assuming topical JAKi already approved for active psoriasis)

---

## CTC-004: Local Clear + Systemic Block — Two-Compartment Immune Elimination

**Classification:** REQUIRES CAUSAL VALIDATION
**Causal Model Branch:** Model F — Systemic Reseeding (or Model A + F hybrid)
**Required Unproven Assumption:** Relapse depends on ongoing systemic recruitment — local TRM depletion alone fails because circulating cells repopulate the niche

**Primary Wedge:** Intradermal anti-CD122 (local TRM depletion)

**Escape Gatekeeper:** Systemic anti-CCR6 + anti-CLA (dual skin-homing blockade — prevents both CCR6+ and CLA+ T cell recruitment)

**Delivery Architecture:** Local intradermal anti-CD122 (3 doses, weeks 0-4) + systemic dual anti-CCR6/CLA antibody (weeks 2-16). After depletion+blockade window: assess whether TRM niche remains empty or repopulates despite blockade.

**Novelty Source:** First demonstration of whether systemic recruitment vs local persistence drives psoriasis relapse. Dual skin-homing blockade is novel combination.

**Supporting Human Evidence:** Circulating CLA+CCR6+ Th17 cells elevated in psoriasis (Kagami 2010). New-site relapse argues for systemic component. Anti-CCR6 preclinical. Anti-CLA not clinically tested.

**Contradictory Evidence:** Same-site predominant relapse argues for local component dominance. Clonotype tracking has NOT been performed — local vs systemic contribution is unknown.

**Expected Compensation:** Alternative homing receptors (CXCR3, CCR4, CCR8, CCR10) compensate for CCR6/CLA blockade. Local TRM self-renewal maintains population without recruitment. Bone marrow and lymph node reservoirs.

**Mechanistic Bridge:** Bridge #4: local depletion + recruitment prevention = sustained clearance. CCR6 and CLA are the two dominant skin-homing axes. Evidence for individual homing receptors is STRONG. Evidence for dual blockade is INFERRED. Evidence that recruitment is the dominant repopulation mechanism (vs local self-renewal) is UNSOURCED.

**Falsification Experiment:** Clonotype tracking — if >80% of relapse clones are identical to baseline residents, systemic reseeding is minor → recruitment blockade unnecessary

**Reality Filter Result:** TRM: PARTIALLY PASSED. Dual skin-homing blockade: FAILED — anti-CLA does not exist as clinical agent. Dual blockade infection risk is high (skin + mucosal immune compromise).

**Principal Safety Risk:** Dual skin-homing blockade = severe cutaneous and mucosal immune deficiency. Infection risk (skin, oral, GI, respiratory) likely unacceptable for psoriasis.

**Biomarker Strategy:** Circulating CLA+CCR6+ Th17 frequency; skin TRM density; clonotype overlap blood vs skin

**Manufacturing Feasibility:** Anti-CD122 + anti-CCR6: feasible. Anti-CLA: no drug exists — requires de novo development.

**Termination Criteria:** 1. Clonotype tracking shows local persistence is dominant. 2. Dual skin-homing blockade safety unacceptable. 3. Recruitment blockade does not reduce TRM repopulation.

**Development Horizon:** 10-15 years (requires anti-CLA development + clonotype tracking validation + local vs systemic contribution determination)

---

## CTC-005: Treatment-Class-Tailored Residual Architecture

**Classification:** CONDITIONALLY PLAUSIBLE
**Causal Model Branch:** Model E — Treatment-Class-Specific Residual Biology
**Required Unproven Assumption:** Residual biology differs QUALITATIVELY across treatment classes — different therapeutic architectures are required depending on how clearance was achieved

**Primary Wedge:** CLASS-TAILORED:
- Post-IL-17i: TRM depletion (TRM survive IL-17 blockade; this is the dominant residual hub)
- Post-IL-23i: KC reprogramming (IL-23i depletes TRM more completely; KC memory is proportionally more important)
- Post-TNFi: combined TRM+vascular normalization (TNFi spares both TRM and vascular changes)
- Post-phototherapy: TRM+KC dual (broad residual, both compartments intact)
- Post-topicals: escalate to systemic + TRM depletion (topicals achieve minimal residual memory clearance)

**Escape Gatekeeper:** Class-tailored gatekeepers matching predicted class-specific escape pathways

**Delivery Architecture:** Biomarker-driven: measure residual TRM density, KC epigenetic score, and niche markers at clearance. Select architecture based on dominant residual hub. This is personalized medicine within the residual memory paradigm.

**Novelty Source:** First treatment-class-stratified residual memory intervention strategy. Concept that 'how you cleared matters for what's left behind' is not currently operationalized in clinical practice.

**Supporting Human Evidence:** Differential remission durability across treatment classes (IL-23i > IL-17i > TNFi > phototherapy > topicals) is well-documented in observational studies and trial extensions.

**Contradictory Evidence:** No head-to-head comparison of residual biology across treatment classes exists. Differential remission durability could be quantitative (same biology, different magnitude) rather than qualitative (different biology).

**Expected Compensation:** Class-specific compensation as described in Architecture E. Universal: all classes leave some TRM — no class achieves complete immunological memory clearance.

**Mechanistic Bridge:** Bridge logic: clearance mechanism → residual biology → class-tailored intervention. Each step is biologically plausible but NONE has been experimentally demonstrated.

**Falsification Experiment:** EXP-007: head-to-head residual biology comparison. If same hubs dominate across all classes (differing only in magnitude), class-tailored architecture is unnecessary — universal architecture suffices.

**Reality Filter Result:** MIXED — the biological rationale is strong but the experimental evidence is absent. Classification is HYPOTHESIS-DRIVEN, not evidence-supported.

**Principal Safety Risk:** Class-specific: range from well-characterized (approved biologics) to unknown (TRM depletion). Most concerning: causing harm by applying wrong architecture (e.g., TRM depletion post-IL-23i where KC memory is dominant — depleting the wrong target)

**Biomarker Strategy:** Pre-architecture: residual TRM density, KC epigenetic score, niche composite by treatment class. Post-architecture: class-specific efficacy biomarkers.

**Manufacturing Feasibility:** Varies by architecture. Some components approved (biologics, JAKi), some investigational (anti-CD122), some unavailable (KC-selective tools).

**Termination Criteria:** 1. EXP-007 shows same hubs across all classes. 2. Class-tailored architecture does not outperform universal architecture. 3. Personalization complexity exceeds clinical feasibility.

**Development Horizon:** 8-15 years (requires EXP-007 results + class-specific tool development + Phase II across multiple treatment classes)

---

