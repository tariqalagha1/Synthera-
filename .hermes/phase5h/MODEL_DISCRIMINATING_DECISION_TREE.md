
MODEL-DISCRIMINATING DECISION TREE — Psoriasis Residual Memory Circuit

START: Execute cross-over matrix (EXP-001)

BRANCH 1: Which compartment(s) reconstruct the disease phenotype?
├── G1 only (TRM+KC together): → complex circuit → go to BRANCH 2
├── G2 only (TRM alone): → Model A strongly supported → go to BRANCH 3
├── G3 only (KC alone): → Model B strongly supported → go to BRANCH 4
├── G1 > G2 > G3 > G4 (all contribute, hierarchy): → Model C prioritized → go to BRANCH 5
├── G1+G5/niche > G1 alone (niche required/amplifies): → Model D supported → go to BRANCH 6
└── None reconstruct (G1-G9 all weak): → HYPOTHESIS FAILS — central hypothesis incorrect; OR ex vivo model inadequate

BRANCH 2: Both compartments required (G1 only)
├── Execute TRM ablation (EXP-002): Does TRM depletion prevent reconstruction?
│   ├── YES (>60% reduction): TRM are necessary → Model A component of circuit confirmed at L5
│   └── NO (<30% reduction): TRM are not individually necessary → go deeper
├── Execute KC reprogramming (EXP-003): Does KC resetting prevent reconstruction?
│   ├── YES (>50% reduction): KC memory is necessary → Model B component at L5
│   └── NO (<30% reduction): KC memory not individually necessary
├── Execute dual ablation (ABL-7 in EXP-002): Does TRM+KC co-ablation prevent reconstruction?
│   ├── YES (>70% reduction, > single ablation): → Model C obligate circuit supported
│   │   └── RESULT: OBLIGATE RECIPROCAL CIRCUIT — BOTH COMPARTMENTS NECESSARY
│   └── NO (dual = single): → go to BRANCH 5 (partial codependence)
└── Execute rescue (EXP-005): Does TRM reconstitution restore phenotype after depletion?
    ├── YES: TRM necessity at L5 confirmed
    └── NO: TRM depletion effect was non-specific → downgrade

BRANCH 3: TRM alone sufficient (G2 near G1)
├── RESULT: Model A — RESIDENT IMMUNE MEMORY DOMINANT
├── KC memory and niche changes are downstream, reversible, or secondary
├── Therapeutic focus: TRM depletion or functional silencing
└── Verify: does TRM depletion (EXP-002) prevent relapse in human explant?
    ├── YES (>60%): Model A at L5 (TRM necessity confirmed) → advance TRM-targeted therapy
    └── NO: Model A weakened — unexpected; re-examine cross-over result

BRANCH 4: KC alone sufficient (G3 near G1)
├── RESULT: Model B — KERATINOCYTE MEMORY DOMINANT
├── This outcome is UNEXPECTED given current evidence (predicted G3=0.32)
├── If this occurs, re-examine: Was TRM contamination in KC isolation? Culture artifact?
├── Verify: does KC reprogramming (EXP-003) prevent relapse?
│   ├── YES: Model B at L5 → advance KC-targeted reprogramming
│   └── NO: KC sufficiency in cross-over was artifact → revisit
└── If confirmed: major paradigm shift — KC memory is the engine, TRM are amplifiers

BRANCH 5: Partial codependence — hierarchy but not obligate
├── TRM dominant but KC contributes (G1 > G2 >> G3)
├── Execute TRM ablation + monitor KC response
│   ├── KC memory fades after TRM removal → KC is secondary, not independent
│   │   └── RESULT: Model A moderately supported — one-component architecture sufficient
│   ├── KC memory persists and partially drives residual inflammation
│   │   └── RESULT: Model C moderate support — two-component architecture may be optimal but not mandatory
│   └── KC memory intensifies after TRM removal (compensatory)
│       └── RESULT: Model C strong support — obligate reciprocal circuit with compensation
└── Execute KC reprogramming + monitor TRM
    ├── TRM persist after KC resetting
    │   └── KC→TRM arm not dominant — TRM maintenance signals come from niche or systemic
    └── TRM decline after KC resetting
        └── KC→TRM arm is functionally important — bidirectional circuit confirmed

BRANCH 6: Niche required
├── Which niche component?
│   ├── Mast cells: anti-c-Kit → if phenotype reduced, mast cell contribution confirmed
│   ├── Fibroblasts: anti-IL-6R/TSLP → if phenotype reduced, fibroblast contribution confirmed
│   ├── Endothelial: anti-VEGF → if phenotype reduced, vascular contribution confirmed
│   ├── Lymphatic: anti-VEGF-R3 → if phenotype reduced, lymphatic contribution confirmed
│   └── Neuronal: capsazepine → if phenotype reduced, neuronal contribution confirmed
├── Execute niche ablation + TRM/KC measures
│   ├── Niche ablation alone reduces phenotype → niche independently necessary
│   └── Niche ablation + TRM depletion > TRM depletion alone → niche additive to immune memory
└── RESULT: Model D — LOCAL NICHE DEPENDENCE at the level of the specific niche component confirmed

BRANCH 7: Treatment-class heterogeneity
├── Execute EXP-007 (class-stratified residual biology)
├── Are residual hubs qualitatively different across classes?
│   ├── YES (different dominant hubs per class): → Model E — treatment-class-specific residual biology
│   │   └── Therapeutic architecture must be class-tailored
│   └── NO (same hubs, different magnitudes): → Model E weakened
│       └── Universal architecture sufficient; dosing/duration differs by class
└── RESULT based on EXP-007 + cross-over class-stratified analysis

BRANCH 8: Systemic reseeding vs local persistence
├── Execute EXP-008 (clonotype tracking)
├── What is the clonal origin of relapse T cells?
│   ├── >80% identical to baseline resident clones → local persistence dominates → Model F weakened
│   ├── >50% new (not in baseline resident pool) → systemic reseeding substantial → Model F supported
│   └── Mixed (30-70% new): → both mechanisms contribute → Model F partially supported
└── RESULT: Degree of systemic reseeding contribution quantified

NEGATIVE BRANCHES:
├── All ablation arms fail (none prevents reconstruction): → HYPOTHESIS FAILS — no compartment is necessary
│   └── Possible explanations: (1) ex vivo model cannot recapitulate relapse biology, (2) relapse requires in vivo systemic factors, (3) the critical residual hub was not tested
├── All cross-over groups weak (inadequate model): → TECHNICAL FAILURE — optimize explant model
├── Complete failure of central hypothesis: → Psoriasis relapse may NOT be driven by residual tissue memory
│   └── Alternative: de novo inflammation initiation each time (stochastic, trigger-dependent, not memory-driven)
└── Patient subgroup heterogeneity: → single model cannot explain all patients
    └── Develop patient stratification before causal experiments continue

FINAL NODE — after all experiments:
└── Model with highest causal evidence level + most robust experimental support
    └── If no model reaches L4 experimentally: HOLD — insufficient causal evidence for therapeutic architecture
    └── If one model reaches L4-L5: ADVANCE that model's architecture to therapeutic design
    └── If multiple models reach L4 (competing): PORTFOLIO APPROACH — advance all, let experiments decide
