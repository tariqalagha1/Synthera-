# Phase 0: Scientific Routing-Mesh Design
## Synthera Real Discovery-Chaining Implementation

**Date:** 2026-07-16
**Status:** DRAFT — Awaiting Tariq Review
**Phase:** 0 of 4 — Design Only, No Code

> **For Hermes:** This is the blocking Phase 0 design document. Do not write execution code.
> Proceed to Phase 1 only after explicit Tariq approval on this document.

---

## 1. Current State Assessment

### What Exists

The Synthera codebase already has substantial finding-chain infrastructure at `/data/workspace/Discovery-Engine/src/synthera/enterprise/findings/`:

| Component | File | Status |
|---|---|---|
| `FindingChainPlanner` | `finding_chain_planner.py` (1795 lines) | Generates hypotheses from findings using 8 chaining patterns (A-H) |
| `FindingChainCoordinator` | `finding_chain_coordinator.py` (349 lines) | Management workflow: specialist → manager → gate → execution |
| `ChainAuthorizationGate` | `chain_authorization_gate.py` (769 lines) | 15 pre-execution gates + drift detection |
| `ChainAssetGate` | `chain_asset_gate.py` (520+ lines) | Asset/financial validation, commercial reality checks |
| `ChainClaimClassifier` | `chain_claim_classifier.py` (275+ lines) | Classifies claims as fact/inference/hypothesis/simulation |
| `FindingsGraph` | `findings_graph.py` (139+ lines) | Persistent graph storage for findings |
| `finding_types.py` | Full type system | FindingNode, ChainHypothesis, 25+ enums |

### What's Missing for This Mission

1. **No formal engine abstraction** — The three engines (EVIDENCE, MECHANISM, ASSET) exist conceptually but are not typed or routed explicitly
2. **Keyword-based pattern matching** — `evaluate_chain_pattern()` uses substring matching on finding text, not structural attribute matching
3. **No engine-to-engine routing matrix** — Hypotheses are generated within a domain, not dispatched cross-engine
4. **No continuous feedback loop** — Planner generates hypotheses but there's no runtime that takes execution results and re-enters the planner
5. **No budget/depth/duplicate guards** — Chain continuation is unbounded
6. **No termination model** — Branches can drift without explicit stop states

### Integration Strategy

The new routing mesh must be **additive** — it extends the existing `FindingChainPlanner` rather than replacing it. The existing patterns (A-H) become the "pattern library" that routing rules reference. The new `ScientificRouter` sits between finding production and hypothesis generation, providing engine-aware dispatch.

---

## 2. Engine Definitions

### Engine 1 — Evidence Intelligence (`EVIDENCE`)

**Canonical ID:** `EVIDENCE`
**Existing Synthera mapping:** `FunctionPerspective.EVIDENCE`, `FindingNodeType.PUBLISHED_EVIDENCE`, `FindingNodeType.OBSERVATION`

**Capabilities:**
- Literature discovery (PubMed, semantic scholar, preprint servers)
- Patent and prior-art analysis
- Clinical trial intelligence (ClinicalTrials.gov, EU CTR, pharma pipelines)
- Omics and disease-data analysis (GWAS, expression, proteomics, single-cell)
- Epidemiology and unmet-need assessment
- Competitor and pipeline intelligence
- Regulatory precedent discovery
- Market and buyer evidence
- Evidence-quality assessment (tiering, GRADE, Bradford Hill)
- Contradiction and knowledge-gap identification

### Engine 2 — Mechanism & Validation (`MECHANISM`)

**Canonical ID:** `MECHANISM`
**Existing Synthera mapping:** `FunctionPerspective.CAUSAL_INFERENCE`, `FunctionPerspective.BIOLOGY`, `FindingNodeType.CAUSAL_MODEL`

**Capabilities:**
- Disease-system modeling (causal graphs, network biology)
- Causal mechanism analysis (L0-L6 causal ladder)
- Target validation (genetic, pharmacologic, structural)
- Pathway and network analysis (upstream/downstream/compensatory)
- Tissue and cell specificity
- Biomarker identification (diagnostic, prognostic, predictive, pharmacodynamic)
- Patient stratification (subgroups, responder/non-responder)
- Translational plausibility (animal→human, in vitro→in vivo)
- Safety-liability analysis (on-target toxicity, off-target, tissue-specific)
- Resistance and compensatory-pathway analysis
- Experimental validation design (in vitro, in vivo, clinical)
- Falsification and termination tests

### Engine 3 — Asset & Commercialization (`ASSET`)

**Canonical ID:** `ASSET`
**Existing Synthera mapping:** `FunctionPerspective.THERAPEUTICS`, `FunctionPerspective.COMMERCIAL`, `FunctionPerspective.IP_OWNERSHIP`, `FindingNodeType.ASSET_FORMATION_OPPORTUNITY`

**Capabilities:**
- Therapeutic concept generation (drug, biologic, combination, device, diagnostic, platform)
- Modality selection (small molecule, antibody, RNA, cell therapy, gene therapy)
- Molecule/biologic/combination design
- Indication and patient-segment selection
- Target product profile (TPP) development
- Differentiation analysis
- IP and freedom-to-operate strategy
- Development-path design (preclinical → Phase I/II/III → filing)
- Partnership and buyer identification
- Licensing strategy
- Near-term product or service design
- Cost, timeline, risk, and revenue modeling

---

## 3. Routing Rule Schema

Every routing rule in the matrix uses this typed schema:

```python
@dataclass
class RoutingRule:
    """A single engine-to-engine scientific routing rule."""
    # ── Identity ──
    rule_id: str                        # e.g. "R_E2M_001"
    version: int = 1

    # ── Direction ──
    source_engine: str                  # "EVIDENCE" | "MECHANISM" | "ASSET"
    target_engine: str                  # "EVIDENCE" | "MECHANISM" | "ASSET"

    # ── Matching (AND logic across all four fields) ──
    canonical_finding_type: str         # FindingNodeType value
    required_attributes: dict[str, Any] # e.g. {"affected_diseases": "__any__",
                                        #        "evidence_quality": ["HIGH_QUALITY_MULTI_SOURCE",
                                        #                            "MODERATE_QUALITY_SINGLE_SOURCE"]}
    prohibited_conditions: dict[str, Any]  # e.g. {"disposition_status": ["TERMINATED", "FALSIFIED"]}
    minimum_evidence_confidence: str    # ConfidenceClass value

    # ── Action ──
    action_type: str                    # e.g. "MECHANISTIC_RECONCILIATION",
                                        #      "REPURPOSING_ASSESSMENT",
                                        #      "TARGET_VALIDATION_SEARCH"
    action_description: str             # Human-readable action template

    # ── Scientific Rationale ──
    scientific_rationale: str           # Why this routing makes scientific sense
    expected_information_gain: str      # What new knowledge this hop should produce
    scientific_risk: str                # What could make this hop uninformative

    # ── Resource Estimation ──
    estimated_cost: str                 # LO/MED/HI + justification
    estimated_duration: str             # LO/MED/HI + justification

    # ── Commercial Relevance ──
    commercial_relevance: str           # How this hop advances the discovery-to-income chain

    # ── Parameter Mapping ──
    parameter_mapping_function: str     # Name of the function that transforms source finding
                                        # attributes into target engine dispatch parameters

    # ── Governance ──
    applicable_governance_gates: list[str]  # GATE_01 through GATE_15 that must pass
    termination_implications: list[str]     # Termination states this hop may reach
```

### Matching Algorithm

```python
def match(source_engine, finding_node) -> list[RoutingRule]:
    """Match a finding against all routing rules. AND logic across four fields:
       1. source_engine == rule.source_engine
       2. finding.node_type == rule.canonical_finding_type (or subtypes match)
       3. All required_attributes present in finding with matching values
       4. No prohibited_conditions present
       5. finding.evidence_quality >= rule.minimum_evidence_confidence
    """
```

No substring matching on title/description. Matching is structural.

---

## 4. Finding Taxonomy

Every finding that enters the router is typed using the existing `FindingNodeType` enum, extended with engine-origin tracking:

| Category | FindingNodeType | Source Engine | Canonical Example |
|---|---|---|---|
| **Raw Observations** | `OBSERVATION` | Any | Disease-tissue expression detected |
| **Published Evidence** | `PUBLISHED_EVIDENCE` | EVIDENCE | Clinical trial result, GWAS hit |
| **Internal Evidence** | `INTERNAL_EVIDENCE` | EVIDENCE | Synthera-generated data analysis |
| **Synthesized Findings** | `FINDING` | Any | Interpreted result with confidence |
| **Contradictions** | `CONTRADICTION` | Any | Two studies disagree |
| **Hypotheses** | `HYPOTHESIS` | Any | Proposed explanation |
| **Assumptions** | `ASSUMPTION` | Any | Unverified premise |
| **Causal Models** | `CAUSAL_MODEL` | MECHANISM | Disease pathway model |
| **Residual Biology** | `RESIDUAL_BIOLOGY_HUB` | MECHANISM | What survives treatment |
| **Treatment Escape** | `TREATMENT_ESCAPE` | MECHANISM | Compensatory pathway |
| **Asset Opportunities** | `ASSET_FORMATION_OPPORTUNITY` | ASSET | Patentable differentiation found |
| **Owned Assets** | `OWNED_ASSET` | ASSET | Property with ownership path |
| **Commercial Hypotheses** | `COMMERCIAL_HYPOTHESIS` | ASSET | Buyer/partner hypothesis |
| **Terminations** | `TERMINATION` | Any | Branch end-state |

---

## 5. Action Taxonomy

Actions that routing rules dispatch:

| Action Type | Description | Target Engine |
|---|---|---|
| `MECHANISTIC_RECONCILIATION` | Reconcile conflicting evidence via mechanism modeling | MECHANISM |
| `CAUSAL_DIRECTION_TEST` | Determine whether association is causal, compensatory, or incidental | MECHANISM |
| `PATHWAY_DEPENDENCY_MAP` | Map upstream regulators, downstream effects, escape routes | MECHANISM |
| `BIOMARKER_VALIDATION` | Validate proposed biomarker against clinical datasets | MECHANISM |
| `TISSUE_SPECIFICITY_MODEL` | Model tissue-specific expression/activity/toxicity | MECHANISM |
| `SUBGROUP_MECHANISM_MODEL` | Model mechanism explaining differential patient response | MECHANISM |
| `COMPENSATION_NETWORK_MODEL` | Model compensatory pathways predicting monotherapy failure | MECHANISM |
| `COMBINATION_SYNERGY_MODEL` | Model synergy/antagonism/sequencing for combination assets | MECHANISM |
| `TARGET_VALIDATION_SEARCH` | Search all evidence sources for target validation data | EVIDENCE |
| `SAFETY_EVIDENCE_SEARCH` | Retrieve human genetics, adverse events, knockout/expression data | EVIDENCE |
| `CONTRADICTION_EXPANSION` | Search for disease-stage/cell-type/species/dose explanations | EVIDENCE |
| `BIOMARKER_FEASIBILITY_SEARCH` | Search assay feasibility, clinical precedent, validation datasets | EVIDENCE |
| `COMPETITOR_LANDSCAPE_REFRESH` | Verify competitor pipelines, patents, trials, market activity | EVIDENCE |
| `MODALITY_PRECEDENT_SEARCH` | Retrieve modality-specific precedents, failures, constraints | EVIDENCE |
| `LICENSING_LANDSCAPE_SEARCH` | Retrieve comparable transactions, deal precedents, partner portfolios | EVIDENCE |
| `PRIOR_ART_DEEP_DIVE` | Expand patent family: continuations, assignees, citations, expiry | EVIDENCE |
| `CLINICAL_TRIAL_EXPANSION` | Retrieve results, secondary endpoints, subgroups, related trials | EVIDENCE |
| `SOURCE_QUALITY_AUDIT` | Source-quality analysis for contradictory publication | EVIDENCE |
| `REPURPOSING_ASSESSMENT` | Initiate repurposing + differentiation assessment | ASSET |
| `MODALITY_SELECTION` | Design modality-specific therapeutic concepts | ASSET |
| `COMBINATION_ASSET_DESIGN` | Design rational combination from compensatory pathway model | ASSET |
| `TARGETED_DELIVERY_DESIGN` | Design targeted delivery/local-treatment strategy | ASSET |
| `COMPANION_DIAGNOSTIC_DESIGN` | Design patient-selection companion diagnostic | ASSET |
| `IP_DIFFERENTIATION_STRATEGY` | Create alternative composition/formulation/use strategies | ASSET |
| `BRIDGE_PRODUCT_DESIGN` | Generate lower-cost service/diagnostic/data-product route | ASSET |
| `MODALITY_VARIANT_COMPARISON` | Compare small molecule vs antibody vs RNA vs cell therapy variants | ASSET |
| `BIOMARKER_GUIDED_PRODUCT` | Design biomarker-guided therapeutic or diagnostic product | ASSET |
| `REFORMULATION_OPPORTUNITY` | Evaluate reformulation/combination/delivery/new-indication paths | ASSET |

---

## 6. Routing Matrix — 27 Concrete Rules

### 6.1 EVIDENCE → MECHANISM (3 rules)

#### R_E2M_001 — Expression → Causal Test
| Field | Value |
|---|---|
| `rule_id` | `R_E2M_001` |
| `source_engine` | `EVIDENCE` |
| `target_engine` | `MECHANISM` |
| `canonical_finding_type` | `FINDING`, `PUBLISHED_EVIDENCE`, `OBSERVATION` |
| `required_attributes` | `{"affected_diseases": "__any__", "node_type": ["FINDING", "PUBLISHED_EVIDENCE", "OBSERVATION"]}` |
| `prohibited_conditions` | `{"disposition_status": ["TERMINATED", "FALSIFIED"]}` |
| `minimum_evidence_confidence` | `MODERATE` |
| `action_type` | `CAUSAL_DIRECTION_TEST` |
| `scientific_rationale` | "An observed disease-tissue association may be causal, compensatory, incidental, or a downstream consequence. Without causal adjudication, the finding cannot support therapeutic decision-making." |
| `expected_information_gain` | "Determines whether the association represents a therapeutic target, a biomarker, or a bystander." |
| `estimated_cost` | "MED — requires causal modeling + literature integration, 2-4 specialist hours" |
| `estimated_duration` | "MED — 1-2 hours compute + analysis" |
| `applicable_governance_gates` | `["GATE_01", "GATE_02", "GATE_04", "GATE_11", "GATE_14"]` |
| `termination_implications` | `["MECHANISTICALLY_INVALID", "SUPPORTED_FOR_FURTHER_VALIDATION"]` |

#### R_E2M_002 — Subgroup → Mechanism Model
| Field | Value |
|---|---|
| `rule_id` | `R_E2M_002` |
| `source_engine` | `EVIDENCE` |
| `target_engine` | `MECHANISM` |
| `canonical_finding_type` | `FINDING`, `PUBLISHED_EVIDENCE` |
| `required_attributes` | `{"affected_populations": "__not_empty__", "evidence_type": ["clinical", "epidemiological", "real_world"]}` |
| `minimum_evidence_confidence` | `MODERATE` |
| `action_type` | `SUBGROUP_MECHANISM_MODEL` |
| `scientific_rationale` | "Differential clinical response across populations suggests biological mechanism differences that may be therapeutically exploitable." |
| `expected_information_gain` | "Mechanistic explanation for differential response enabling precision targeting." |
| `estimated_cost` | "HIGH — requires multi-omics integration + causal modeling, 4-8 specialist hours" |
| `estimated_duration` | "MED — 2-4 hours" |
| `applicable_governance_gates` | `["GATE_01", "GATE_02", "GATE_04", "GATE_06", "GATE_11", "GATE_14"]` |
| `termination_implications` | `["INSUFFICIENT_EVIDENCE", "SUPPORTED_FOR_FURTHER_VALIDATION"]` |

#### R_E2M_003 — Conflicting Studies → Reconciliation
| Field | Value |
|---|---|
| `rule_id` | `R_E2M_003` |
| `source_engine` | `EVIDENCE` |
| `target_engine` | `MECHANISM` |
| `canonical_finding_type` | `CONTRADICTION` |
| `required_attributes` | `{"contradiction_ids": "__not_empty__"}` |
| `minimum_evidence_confidence` | `MODERATE` |
| `action_type` | `MECHANISTIC_RECONCILIATION` |
| `scientific_rationale` | "Conflicting studies often reflect unrecognized biological context-dependence (cell type, disease stage, species, dose). Mechanistic reconciliation identifies the discriminating conditions." |
| `expected_information_gain` | "Conditions under which each conflicting result is correct, enabling context-appropriate therapeutic decisions." |
| `estimated_cost` | "MED — 2-4 specialist hours" |
| `estimated_duration` | "MED — 1-2 hours" |
| `applicable_governance_gates` | `["GATE_01", "GATE_02", "GATE_04", "GATE_06"]` |
| `termination_implications` | `["INSUFFICIENT_EVIDENCE", "MECHANISTICALLY_INVALID", "SUPPORTED_FOR_FURTHER_VALIDATION"]` |

---

### 6.2 EVIDENCE → ASSET (3 rules)

#### R_E2A_001 — Validated Target, No Program → Modality Generation
| Field | Value |
|---|---|
| `rule_id` | `R_E2A_001` |
| `source_engine` | `EVIDENCE` |
| `target_engine` | `ASSET` |
| `canonical_finding_type` | `FINDING`, `CAUSAL_MODEL` |
| `required_attributes` | `{"scientific_status": ["VALIDATED", "PARTIALLY_VALIDATED"], "causal_level": ["L4_SUFFICIENCY", "L5_NECESSITY"]}` |
| `prohibited_conditions` | `{"asset_status": ["OWNED_OR_CONTROLLED"]}` |
| `minimum_evidence_confidence` | `HIGH` |
| `action_type` | `MODALITY_SELECTION` |
| `scientific_rationale` | "A validated, tractable target without active commercial protection represents a formation opportunity. Modality-agnostic assessment prevents premature commitment." |
| `expected_information_gain` | "Rank-ordered modality concepts with differentiation analysis, feasibility filters, and IP whitespace assessment." |
| `commercial_relevance` | "DIRECT — may generate protectable asset from validated biology." |
| `estimated_cost` | "HIGH — 4-8 specialist hours across therapeutic design + IP + commercial" |
| `estimated_duration` | "MED — 2-4 hours" |
| `applicable_governance_gates` | `["GATE_01", "GATE_02", "GATE_03", "GATE_07", "GATE_11", "GATE_12"]` |
| `termination_implications` | `["PROMOTED_TO_LEAD_ASSET", "IP_BLOCKED", "COMMERCIALLY_WEAK"]` |

#### R_E2A_002 — Known Drug, Overlooked Effect → Repurposing
| Field | Value |
|---|---|
| `rule_id` | `R_E2A_002` |
| `source_engine` | `EVIDENCE` |
| `target_engine` | `ASSET` |
| `canonical_finding_type` | `FINDING`, `PUBLISHED_EVIDENCE` |
| `required_attributes` | `{"evidence_type": ["clinical", "epidemiological", "real_world"], "node_type": ["FINDING", "PUBLISHED_EVIDENCE"]}` |
| `minimum_evidence_confidence` | `MODERATE` |
| `action_type` | `REPURPOSING_ASSESSMENT` |
| `scientific_rationale` | "Known drugs with disease-relevant effects overlooked in original development represent the fastest path to patient impact. Repurposing skips preclinical safety." |
| `expected_information_gain` | "Differentiation from standard of care, dose feasibility, formulation barriers, exclusivity pathway, and commercial whitespace." |
| `commercial_relevance` | "DIRECT — 3-5 year path vs 10-15 for de novo." |
| `estimated_cost` | "MED — 2-4 specialist hours" |
| `estimated_duration` | "MED — 1-2 hours" |
| `applicable_governance_gates` | `["GATE_01", "GATE_02", "GATE_03", "GATE_04", "GATE_07", "GATE_12"]` |
| `termination_implications` | `["PROMOTED_TO_BACKUP_ASSET", "IP_BLOCKED", "INSUFFICIENT_EVIDENCE"]` |

#### R_E2A_003 — Weak/Expiring Patent → Reformulation Opportunity
| Field | Value |
|---|---|
| `rule_id` | `R_E2A_003` |
| `source_engine` | `EVIDENCE` |
| `target_engine` | `ASSET` |
| `canonical_finding_type` | `IP_CONDITION`, `FINDING` |
| `required_attributes` | `{"asset_status": ["PROTECTABLE_DIFFERENTIATION", "ASSET_FORMATION_UNDER_REVIEW"]}` |
| `minimum_evidence_confidence` | `MODERATE` |
| `action_type` | `REFORMULATION_OPPORTUNITY` |
| `scientific_rationale` | "Expiring composition-of-matter on a validated mechanism opens formulation, combination, delivery, diagnostic, and new-indication opportunities that may be independently protectable." |
| `expected_information_gain` | "Prioritized list of protectable differentiation strategies with FTO assessment." |
| `commercial_relevance` | "DIRECT — creates new IP where composition-of-matter is expiring." |
| `estimated_cost` | "MED — 2-4 specialist hours" |
| `estimated_duration` | "MED — 1-2 hours" |
| `applicable_governance_gates` | `["GATE_01", "GATE_02", "GATE_03", "GATE_07", "GATE_12"]` |
| `termination_implications` | `["IP_BLOCKED", "DUPLICATE_OR_NONDIFFERENTIATED", "PROMOTED_TO_BACKUP_ASSET"]` |

---

### 6.3 MECHANISM → EVIDENCE (3 rules)

#### R_M2E_001 — Uncertain Interaction → Literature Search
| Field | Value |
|---|---|
| `rule_id` | `R_M2E_001` |
| `source_engine` | `MECHANISM` |
| `target_engine` | `EVIDENCE` |
| `canonical_finding_type` | `CAUSAL_MODEL`, `HYPOTHESIS`, `ASSUMPTION` |
| `required_attributes` | `{"confidence_classification": ["LOW", "MODERATE", "QUALITATIVE_CONFIDENCE_ONLY"], "causal_level": ["L0_OBSERVATION", "L1_ASSOCIATION", "L2_TEMPORAL", "L3_PREDICTION"]}` |
| `minimum_evidence_confidence` | `LOW` — this rule fires BECAUSE confidence is low |
| `action_type` | `TARGET_VALIDATION_SEARCH` |
| `scientific_rationale` | "A mechanistic model built on uncertain protein interactions or low-confidence causal links needs evidence reinforcement before it can support therapeutic decisions. The specific uncertainty determines the search target." |
| `expected_information_gain` | "Experimental evidence confirming or refuting the uncertain interaction, upgrading causal confidence." |
| `estimated_cost` | "LO — 1-2 specialist hours, literature + database search" |
| `estimated_duration` | "LO — 30-60 minutes" |
| `applicable_governance_gates` | `["GATE_01", "GATE_02", "GATE_04", "GATE_14"]` |
| `termination_implications` | `["INSUFFICIENT_EVIDENCE", "SUPPORTED_FOR_FURTHER_VALIDATION", "MECHANISTICALLY_INVALID"]` |

#### R_M2E_002 — Safety Concern → Human Evidence Search
| Field | Value |
|---|---|
| `rule_id` | `R_M2E_002` |
| `source_engine` | `MECHANISM` |
| `target_engine` | `EVIDENCE` |
| `canonical_finding_type` | `FINDING`, `CAUSAL_MODEL` |
| `required_attributes` | `{"node_type": ["FINDING", "CAUSAL_MODEL"]}` |
| `minimum_evidence_confidence` | `MODERATE` |
| `action_type` | `SAFETY_EVIDENCE_SEARCH` |
| `scientific_rationale` | "Predicted tissue toxicity from mechanism modeling must be validated against human genetics (knockout phenotypes, GWAS), adverse event databases (FAERS, Vigibase), and tissue expression data before becoming a development decision." |
| `expected_information_gain` | "Human evidence of on-target toxicity risk — or absence thereof — enabling go/no-go on tissue-specific safety." |
| `estimated_cost` | "MED — 2-3 specialist hours" |
| `estimated_duration` | "MED — 1-2 hours" |
| `applicable_governance_gates` | `["GATE_01", "GATE_02", "GATE_04", "GATE_11"]` |
| `termination_implications` | `["SAFETY_BLOCKED", "SUPPORTED_FOR_FURTHER_VALIDATION"]` |

#### R_M2E_003 — Biomarker Proposed → Feasibility Search
| Field | Value |
|---|---|
| `rule_id` | `R_M2E_003` |
| `source_engine` | `MECHANISM` |
| `target_engine` | `EVIDENCE` |
| `canonical_finding_type` | `FINDING`, `CAUSAL_MODEL` |
| `required_attributes` | `{"node_type": ["FINDING", "CAUSAL_MODEL"]}` |
| `minimum_evidence_confidence` | `MODERATE` |
| `action_type` | `BIOMARKER_FEASIBILITY_SEARCH` |
| `scientific_rationale` | "A mechanistically plausible biomarker must be validated against assay feasibility, clinical precedent, disease-stage prevalence, and existing validation datasets before it can anchor a patient-selection strategy." |
| `expected_information_gain` | "Assay availability, clinical sensitivity/specificity, regulatory precedent, and companion diagnostic feasibility." |
| `estimated_cost` | "LO — 1-2 specialist hours, assay database + clinical literature" |
| `estimated_duration` | "LO — 30-60 minutes" |
| `applicable_governance_gates` | `["GATE_01", "GATE_02", "GATE_04"]` |
| `termination_implications` | `["INSUFFICIENT_EVIDENCE", "CONVERTED_TO_DIAGNOSTIC_PRODUCT", "SUPPORTED_FOR_FURTHER_VALIDATION"]` |

---

### 6.4 MECHANISM → ASSET (3 rules)

#### R_M2A_001 — Validated Causal Target → Modality Concepts
| Field | Value |
|---|---|
| `rule_id` | `R_M2A_001` |
| `source_engine` | `MECHANISM` |
| `target_engine` | `ASSET` |
| `canonical_finding_type` | `CAUSAL_MODEL`, `FINDING` |
| `required_attributes` | `{"scientific_status": "VALIDATED", "causal_level": ["L4_SUFFICIENCY", "L5_NECESSITY", "L6_DURABLE_PREVENTION"]}` |
| `minimum_evidence_confidence` | `HIGH` |
| `action_type` | `MODALITY_SELECTION` |
| `scientific_rationale` | "A target validated at L4+ causal level with confirmed tractability is the inflection point where mechanism work converts to asset formation. The modality must match the target biology (intracellular vs surface, enzyme vs PPI, tissue accessibility)." |
| `expected_information_gain` | "Ranked modality concepts with TPP sketches, IP whitespace, and kill criteria." |
| `commercial_relevance` | "DIRECT — the primary mechanism→asset conversion point." |
| `estimated_cost` | "HIGH — 6-10 specialist hours across therapeutics, IP, commercial, and regulatory" |
| `estimated_duration` | "HIGH — 3-6 hours" |
| `applicable_governance_gates` | `["GATE_01", "GATE_02", "GATE_03", "GATE_07", "GATE_11", "GATE_12", "GATE_15"]` |
| `termination_implications` | `["PROMOTED_TO_LEAD_ASSET", "PROMOTED_TO_BACKUP_ASSET", "IP_BLOCKED", "COMMERCIALLY_WEAK"]` |

#### R_M2A_002 — Compensatory Pathway → Combination Design
| Field | Value |
|---|---|
| `rule_id` | `R_M2A_002` |
| `source_engine` | `MECHANISM` |
| `target_engine` | `ASSET` |
| `canonical_finding_type` | `TREATMENT_ESCAPE`, `RESIDUAL_BIOLOGY_HUB` |
| `required_attributes` | `{"node_type": ["TREATMENT_ESCAPE", "RESIDUAL_BIOLOGY_HUB"]}` |
| `minimum_evidence_confidence` | `MODERATE` |
| `action_type` | `COMBINATION_ASSET_DESIGN` |
| `scientific_rationale` | "A predicted monotherapy failure via compensatory pathway activation creates a rational combination opportunity. The combination must be designed so Component B blocks the escape triggered by Component A." |
| `expected_information_gain` | "Rational combination design with synergy prediction, toxicity intersection analysis, and sequencing strategy." |
| `commercial_relevance` | "DIRECT — combinations with synergistic IP are more defensible than single agents." |
| `estimated_cost` | "MED — 3-5 specialist hours" |
| `estimated_duration` | "MED — 2-3 hours" |
| `applicable_governance_gates` | `["GATE_01", "GATE_02", "GATE_03", "GATE_06", "GATE_07", "GATE_11", "GATE_15"]` |
| `termination_implications` | `["PROMOTED_TO_LEAD_ASSET", "MECHANISTICALLY_INVALID", "IP_BLOCKED"]` |

#### R_M2A_003 — Tissue-Specific Mechanism → Targeted Delivery Design
| Field | Value |
|---|---|
| `rule_id` | `R_M2A_003` |
| `source_engine` | `MECHANISM` |
| `target_engine` | `ASSET` |
| `canonical_finding_type` | `CAUSAL_MODEL`, `FINDING` |
| `required_attributes` | `{"scientific_status": ["VALIDATED", "PARTIALLY_VALIDATED"], "causal_level": ["L4_SUFFICIENCY", "L5_NECESSITY"]}` |
| `minimum_evidence_confidence` | `HIGH` |
| `action_type` | `TARGETED_DELIVERY_DESIGN` |
| `scientific_rationale` | "A disease mechanism confined to a specific tissue or cell type enables targeted delivery strategies that increase therapeutic index by avoiding systemic exposure. This is especially valuable when the target has essential functions elsewhere." |
| `expected_information_gain` | "Delivery modality options ranked by tissue access, selectivity, manufacturability, and IP position." |
| `commercial_relevance` | "DIRECT — targeted delivery creates independent IP even on known mechanisms." |
| `estimated_cost` | "HIGH — 4-6 specialist hours" |
| `estimated_duration` | "MED — 2-4 hours" |
| `applicable_governance_gates` | `["GATE_01", "GATE_02", "GATE_03", "GATE_07", "GATE_11", "GATE_12"]` |
| `termination_implications` | `["PROMOTED_TO_LEAD_ASSET", "PROMOTED_TO_BACKUP_ASSET", "COMMERCIALLY_WEAK"]` |

---

### 6.5 ASSET → EVIDENCE (3 rules)

#### R_A2E_001 — Differentiation Claim → Competitor Verification
| Field | Value |
|---|---|
| `rule_id` | `R_A2E_001` |
| `source_engine` | `ASSET` |
| `target_engine` | `EVIDENCE` |
| `canonical_finding_type` | `ASSET_FORMATION_OPPORTUNITY`, `OWNED_ASSET`, `COMMERCIAL_HYPOTHESIS` |
| `required_attributes` | `{"asset_status": ["PROTECTABLE_DIFFERENTIATION", "OWNED_OR_CONTROLLED", "OWNERSHIP_PATH_ESTABLISHED"]}` |
| `minimum_evidence_confidence` | `MODERATE` |
| `action_type` | `COMPETITOR_LANDSCAPE_REFRESH` |
| `scientific_rationale` | "A differentiation claim is only as strong as the competitor landscape it was built against. Pipeline movement, new patent filings, and trial readouts between analysis and now can invalidate a differentiation thesis." |
| `expected_information_gain` | "Current competitor pipeline status, recent IP filings, active trials, market activity — confirming or invalidating differentiation." |
| `estimated_cost` | "LO — 1-2 specialist hours, pipeline databases + patent search" |
| `estimated_duration` | "LO — 30-60 minutes" |
| `applicable_governance_gates` | `["GATE_01", "GATE_02", "GATE_03", "GATE_04"]` |
| `termination_implications` | `["DUPLICATE_OR_NONDIFFERENTIATED", "COMMERCIALLY_WEAK", "SUPPORTED_FOR_FURTHER_VALIDATION"]` |

#### R_A2E_002 — Modality Selected → Precedent & Constraint Search
| Field | Value |
|---|---|
| `rule_id` | `R_A2E_002` |
| `source_engine` | `ASSET` |
| `target_engine` | `EVIDENCE` |
| `canonical_finding_type` | `OWNED_ASSET`, `INTERVENTION_CONCEPT` |
| `required_attributes` | `{"node_type": ["OWNED_ASSET", "INTERVENTION_CONCEPT"]}` |
| `minimum_evidence_confidence` | `MODERATE` |
| `action_type` | `MODALITY_PRECEDENT_SEARCH` |
| `scientific_rationale` | "Every modality class has a failure signature — specific molecular properties, tissue types, or disease contexts where it systematically underperforms. Understanding precedent failures prevents repeating them." |
| `expected_information_gain` | "Modality-specific failure modes, manufacturing constraints, regulatory precedent, and historical success rates in the target indication." |
| `estimated_cost` | "LO — 1-2 specialist hours" |
| `estimated_duration` | "LO — 30-60 minutes" |
| `applicable_governance_gates` | `["GATE_01", "GATE_02", "GATE_04", "GATE_06"]` |
| `termination_implications` | `["MECHANISTICALLY_INVALID", "INSUFFICIENT_EVIDENCE", "SUPPORTED_FOR_FURTHER_VALIDATION"]` |

#### R_A2E_003 — Buyer Thesis → Transaction Evidence Search
| Field | Value |
|---|---|
| `rule_id` | `R_A2E_003` |
| `source_engine` | `ASSET` |
| `target_engine` | `EVIDENCE` |
| `canonical_finding_type` | `COMMERCIAL_HYPOTHESIS`, `BUYER_SIGNAL` |
| `required_attributes` | `{"commercial_status": ["COMMERCIAL_HYPOTHESIS", "BUYER_INTEREST_INDICATED"]}` |
| `minimum_evidence_confidence` | `MODERATE` |
| `action_type` | `LICENSING_LANDSCAPE_SEARCH` |
| `scientific_rationale` | "A buyer or licensing thesis must be tested against real transaction precedents — comparable deal structures, valuations, partner portfolio priorities, and strategic fit indicators." |
| `expected_information_gain` | "Comparable transaction terms, partner strategic priorities, deal precedent ranges, and realistic valuation anchors." |
| `estimated_cost` | "LO — 1-2 specialist hours, deal databases + corporate filings" |
| `estimated_duration` | "LO — 30-60 minutes" |
| `applicable_governance_gates` | `["GATE_01", "GATE_02", "GATE_03", "GATE_04"]` |
| `termination_implications` | `["COMMERCIALLY_WEAK", "PARTNERSHIP_REQUIRED", "LICENSING_PACKAGE_READY"]` |

---

### 6.6 ASSET → MECHANISM (3 rules)

#### R_A2M_001 — Uncertain Mechanism → Target Engagement Validation
| Field | Value |
|---|---|
| `rule_id` | `R_A2M_001` |
| `source_engine` | `ASSET` |
| `target_engine` | `MECHANISM` |
| `canonical_finding_type` | `OWNED_ASSET`, `INTERVENTION_CONCEPT` |
| `required_attributes` | `{"confidence_classification": ["LOW", "MODERATE", "QUALITATIVE_CONFIDENCE_ONLY"]}` |
| `minimum_evidence_confidence` | `LOW` |
| `action_type` | `TARGET_VALIDATION_SEARCH` |
| `scientific_rationale` | "An asset concept built on uncertain mechanism is speculative. The mechanism must survive target engagement analysis, downstream effect modeling, and alternative explanation exclusion before asset development proceeds." |
| `expected_information_gain` | "Mechanistic confidence upgrade or downgrade — go/no-go on mechanism validity." |
| `estimated_cost` | "MED — 2-4 specialist hours" |
| `estimated_duration` | "MED — 1-2 hours" |
| `applicable_governance_gates` | `["GATE_01", "GATE_02", "GATE_04", "GATE_06", "GATE_15"]` |
| `termination_implications` | `["MECHANISTICALLY_INVALID", "SUPPORTED_FOR_FURTHER_VALIDATION"]` |

#### R_A2M_002 — Combination Proposed → Synergy/Antagonism Model
| Field | Value |
|---|---|
| `rule_id` | `R_A2M_002` |
| `source_engine` | `ASSET` |
| `target_engine` | `MECHANISM` |
| `canonical_finding_type` | `INTERVENTION_CONCEPT`, `OWNED_ASSET` |
| `required_attributes` | `{"node_type": ["INTERVENTION_CONCEPT", "OWNED_ASSET"]}` |
| `minimum_evidence_confidence` | `MODERATE` |
| `action_type` | `COMBINATION_SYNERGY_MODEL` |
| `scientific_rationale` | "A combination asset must model synergy (Bliss independence, Loewe additivity), antagonism, sequencing dependence, toxicity intersection, and resistance emergence. Without this, combinations are guesses." |
| `expected_information_gain` | "Predicted synergy score, antagonism risk, optimal sequencing, toxicity overlap, and resistance probability." |
| `estimated_cost` | "HIGH — 4-6 specialist hours" |
| `estimated_duration` | "MED — 2-4 hours" |
| `applicable_governance_gates` | `["GATE_01", "GATE_02", "GATE_06", "GATE_11", "GATE_15"]` |
| `termination_implications` | `["MECHANISTICALLY_INVALID", "SUPPORTED_FOR_FURTHER_VALIDATION"]` |

#### R_A2M_003 — Differentiation Failure → Alternative Mechanism Search
| Field | Value |
|---|---|
| `rule_id` | `R_A2M_003` |
| `source_engine` | `ASSET` |
| `target_engine` | `MECHANISM` |
| `canonical_finding_type` | `ASSET_FORMATION_OPPORTUNITY`, `OWNED_ASSET` |
| `required_attributes` | `{"disposition_status": ["BLOCKED", "DEFERRED"]}` |
| `minimum_evidence_confidence` | `MODERATE` |
| `action_type` | `PATHWAY_DEPENDENCY_MAP` |
| `scientific_rationale` | "When an asset fails differentiation against competitors, the target may still be valid but the specific mechanism angle may be wrong. Searching for alternative mechanisms, biomarkers, dosing strategies, or patient segments can reveal undefended territory." |
| `expected_information_gain` | "Alternative mechanistic angles that competitors have not claimed, enabling repositioning of the asset concept." |
| `estimated_cost` | "MED — 2-4 specialist hours" |
| `estimated_duration` | "MED — 1-2 hours" |
| `applicable_governance_gates` | `["GATE_01", "GATE_02", "GATE_04", "GATE_06"]` |
| `termination_implications` | `["MECHANISTICALLY_INVALID", "PROMOTED_TO_BACKUP_ASSET", "DUPLICATE_OR_NONDIFFERENTIATED"]` |

---

### 6.7 EVIDENCE → EVIDENCE (3 rules)

#### R_E2E_001 — New Target → Expansion Search
| Field | Value |
|---|---|
| `rule_id` | `R_E2E_001` |
| `source_engine` | `EVIDENCE` |
| `target_engine` | `EVIDENCE` |
| `canonical_finding_type` | `FINDING`, `PUBLISHED_EVIDENCE`, `OBSERVATION` |
| `required_attributes` | `{"confidence_classification": ["MODERATE", "HIGH"]}` |
| `minimum_evidence_confidence` | `MODERATE` |
| `action_type` | `TARGET_VALIDATION_SEARCH` |
| `scientific_rationale` | "A newly discovered target must be expanded: synonyms, paralogs, pathway neighbors, disease associations, existing patents, active clinical programs. This prevents reinvention and identifies collaboration opportunities." |
| `expected_information_gain` | "Complete target landscape: all known interactions, disease links, prior art, active programs." |
| `estimated_cost` | "LO — 1-2 specialist hours" |
| `estimated_duration` | "LO — 30-60 minutes" |
| `applicable_governance_gates` | `["GATE_01", "GATE_02", "GATE_04", "GATE_14"]` |
| `termination_implications` | `["DUPLICATE_OR_NONDIFFERENTIATED", "SUPPORTED_FOR_FURTHER_VALIDATION"]` |

#### R_E2E_002 — Clinical Trial → Deep Dive
| Field | Value |
|---|---|
| `rule_id` | `R_E2E_002` |
| `source_engine` | `EVIDENCE` |
| `target_engine` | `EVIDENCE` |
| `canonical_finding_type` | `PUBLISHED_EVIDENCE` |
| `required_attributes` | `{"evidence_type": ["clinical"]}` |
| `minimum_evidence_confidence` | `MODERATE` |
| `action_type` | `CLINICAL_TRIAL_EXPANSION` |
| `scientific_rationale` | "Published trial results often hide the most valuable data in secondary endpoints, subgroup analyses, and post-hoc findings. Expanding to the full trial record — including registry entries, CSRs if available, and related trials — extracts signal beyond the abstract." |
| `expected_information_gain` | "Secondary endpoint patterns, subgroup signals, safety detail, and related trial context invisible in primary publication." |
| `estimated_cost` | "LO — 1-2 specialist hours" |
| `estimated_duration` | "LO — 30-60 minutes" |
| `applicable_governance_gates` | `["GATE_01", "GATE_02", "GATE_04"]` |
| `termination_implications` | `["INSUFFICIENT_EVIDENCE", "SUPPORTED_FOR_FURTHER_VALIDATION"]` |

#### R_E2E_003 — Contradictory Publication → Source Quality Audit
| Field | Value |
|---|---|
| `rule_id` | `R_E2E_003` |
| `source_engine` | `EVIDENCE` |
| `target_engine` | `EVIDENCE` |
| `canonical_finding_type` | `CONTRADICTION` |
| `required_attributes` | `{"node_type": "CONTRADICTION"}` |
| `minimum_evidence_confidence` | `LOW` |
| `action_type` | `SOURCE_QUALITY_AUDIT` |
| `scientific_rationale` | "When publications contradict, source quality often explains the contradiction: study design, power, population, assay, confounding, or fraud. Auditing source quality before accepting either side prevents garbage-in-garbage-out chaining." |
| `expected_information_gain` | "Which source(s) are reliable, which are flawed, and whether the contradiction is real or artifactual." |
| `estimated_cost` | "LO — 1-2 specialist hours" |
| `estimated_duration` | "LO — 30-60 minutes" |
| `applicable_governance_gates` | `["GATE_01", "GATE_02", "GATE_04", "GATE_06"]` |
| `termination_implications` | `["INSUFFICIENT_EVIDENCE", "MECHANISTICALLY_INVALID"]` |

---

### 6.8 MECHANISM → MECHANISM (3 rules)

#### R_M2M_001 — Target Validated → Network Expansion
| Field | Value |
|---|---|
| `rule_id` | `R_M2M_001` |
| `source_engine` | `MECHANISM` |
| `target_engine` | `MECHANISM` |
| `canonical_finding_type` | `CAUSAL_MODEL`, `FINDING` |
| `required_attributes` | `{"scientific_status": "VALIDATED", "causal_level": ["L4_SUFFICIENCY", "L5_NECESSITY"]}` |
| `minimum_evidence_confidence` | `HIGH` |
| `action_type` | `PATHWAY_DEPENDENCY_MAP` |
| `scientific_rationale` | "Validating a target is not the end of mechanism work — it's the beginning of understanding what regulates it, what it regulates, what escapes when it's blocked, and what networks depend on it. This prevents tunnel-vision on a single node." |
| `expected_information_gain` | "Complete network context: upstream regulators, downstream effectors, compensatory pathways, tissue-specific dependencies." |
| `estimated_cost` | "MED — 2-4 specialist hours" |
| `estimated_duration` | "MED — 1-2 hours" |
| `applicable_governance_gates` | `["GATE_01", "GATE_02", "GATE_04", "GATE_14"]` |
| `termination_implications` | `["SUPPORTED_FOR_FURTHER_VALIDATION", "MECHANISTICALLY_INVALID"]` |

#### R_M2M_002 — Toxicity Signal → Mitigation Model
| Field | Value |
|---|---|
| `rule_id` | `R_M2M_002` |
| `source_engine` | `MECHANISM` |
| `target_engine` | `MECHANISM` |
| `canonical_finding_type` | `FINDING`, `CAUSAL_MODEL` |
| `required_attributes` | `{"disposition_status": ["ACTIVE", "BLOCKED"]}` |
| `minimum_evidence_confidence` | `MODERATE` |
| `action_type` | `TISSUE_SPECIFICITY_MODEL` |
| `scientific_rationale` | "A toxicity prediction must be refined: which tissues, at what exposure, through what mechanism, with what therapeutic window. This determines whether the toxicity is avoidable (dosing, delivery, prodrug) or a dealbreaker." |
| `expected_information_gain` | "Tissue specificity, therapeutic window sizing, and mitigation strategy feasibility." |
| `estimated_cost` | "MED — 2-4 specialist hours" |
| `estimated_duration` | "MED — 1-2 hours" |
| `applicable_governance_gates` | `["GATE_01", "GATE_02", "GATE_04", "GATE_11"]` |
| `termination_implications` | `["SAFETY_BLOCKED", "SUPPORTED_FOR_FURTHER_VALIDATION"]` |

#### R_M2M_003 — Mechanism Heterogeneous → Subtype Split
| Field | Value |
|---|---|
| `rule_id` | `R_M2M_003` |
| `source_engine` | `MECHANISM` |
| `target_engine` | `MECHANISM` |
| `canonical_finding_type` | `CAUSAL_MODEL`, `FINDING` |
| `required_attributes` | `{"confidence_classification": ["LOW", "MODERATE"]}` |
| `minimum_evidence_confidence` | `LOW` |
| `action_type` | `SUBGROUP_MECHANISM_MODEL` |
| `scientific_rationale` | "When a mechanism appears heterogeneous — different patients seem to have different drivers — splitting into subtypes and modeling each independently prevents averaging artifacts that hide real biology." |
| `expected_information_gain` | "Distinct patient subtypes with independent mechanism models, enabling precision targeting." |
| `estimated_cost` | "HIGH — 4-8 specialist hours" |
| `estimated_duration` | "MED — 2-4 hours" |
| `applicable_governance_gates` | `["GATE_01", "GATE_02", "GATE_04", "GATE_06", "GATE_14"]` |
| `termination_implications` | `["SUPPORTED_FOR_FURTHER_VALIDATION", "INSUFFICIENT_EVIDENCE"]` |

---

### 6.9 ASSET → ASSET (3 rules)

#### R_A2A_001 — Therapeutic Concept → Modality Variant Comparison
| Field | Value |
|---|---|
| `rule_id` | `R_A2A_001` |
| `source_engine` | `ASSET` |
| `target_engine` | `ASSET` |
| `canonical_finding_type` | `INTERVENTION_CONCEPT`, `ASSET_FORMATION_OPPORTUNITY` |
| `required_attributes` | `{"asset_status": ["SCIENTIFIC_OPPORTUNITY", "ASSET_FORMATION_UNDER_REVIEW"]}` |
| `minimum_evidence_confidence` | `MODERATE` |
| `action_type` | `MODALITY_VARIANT_COMPARISON` |
| `scientific_rationale` | "A single modality commitment is premature at concept stage. Small molecule, antibody, RNA, cell therapy, gene therapy, and combination variants must be compared on target access, selectivity, manufacturability, IP, and development timeline before selecting the lead modality." |
| `expected_information_gain` | "Ranked modality variants with trade-off analysis and recommendation." |
| `commercial_relevance` | "DIRECT — modality choice is the most consequential early asset decision." |
| `estimated_cost` | "MED — 3-5 specialist hours" |
| `estimated_duration` | "MED — 2-3 hours" |
| `applicable_governance_gates` | `["GATE_01", "GATE_02", "GATE_03", "GATE_07", "GATE_12"]` |
| `termination_implications` | `["PROMOTED_TO_LEAD_ASSET", "COMMERCIALLY_WEAK", "IP_BLOCKED"]` |

#### R_A2A_002 — IP Differentiation Fails → Alternative Strategy
| Field | Value |
|---|---|
| `rule_id` | `R_A2A_002` |
| `source_engine` | `ASSET` |
| `target_engine` | `ASSET` |
| `canonical_finding_type` | `ASSET_FORMATION_OPPORTUNITY`, `OWNED_ASSET` |
| `required_attributes` | `{"disposition_status": ["BLOCKED"], "asset_status": ["PROTECTABLE_DIFFERENTIATION"]}` |
| `minimum_evidence_confidence` | `MODERATE` |
| `action_type` | `IP_DIFFERENTIATION_STRATEGY` |
| `scientific_rationale` = "When primary IP differentiation fails (composition-of-matter crowded), alternative strategies — formulation, method of use, combination, biomarker-selected population, delivery system — may create independent protection. Abandoning a validated mechanism due to crowded primary IP without exploring alternatives is leaving value on the table." |
| `expected_information_gain` | "Alternative IP strategies ranked by protectability, enforceability, and commercial value." |
| `commercial_relevance` | "DIRECT — the difference between abandoned biology and a defendable asset." |
| `estimated_cost` | "MED — 2-4 specialist hours" |
| `estimated_duration` | "MED — 1-2 hours" |
| `applicable_governance_gates` = ["GATE_01", "GATE_02", "GATE_03", "GATE_07", "GATE_12"] |
| `termination_implications` | `["IP_BLOCKED", "PROMOTED_TO_BACKUP_ASSET", "DUPLICATE_OR_NONDIFFERENTIATED"]` |

#### R_A2A_003 — Weak Near-Term Revenue → Bridge Product Design
| Field | Value |
|---|---|
| `rule_id` | `R_A2A_003` |
| `source_engine` | `ASSET` |
| `target_engine` | `ASSET` |
| `canonical_finding_type` | `COMMERCIAL_HYPOTHESIS`, `OWNED_ASSET` |
| `required_attributes` | `{"commercial_status": ["COMMERCIAL_HYPOTHESIS"]}` |
| `minimum_evidence_confidence` | `MODERATE` |
| `action_type` | `BRIDGE_PRODUCT_DESIGN` |
| `scientific_rationale` | "When the primary therapeutic asset has a long development timeline (>7 years), bridge products — proprietary datasets, screening services, biomarker panels, decision-support tools, licensing-ready evidence packages — can generate near-term revenue and validate the science commercially without waiting for Phase III." |
| `expected_information_gain` | "Ranked bridge product concepts with revenue potential, development timeline, and IP strategy." |
| `commercial_relevance` | "DIRECT — converts long-horizon science into near-term commercial reality." |
| `estimated_cost` | "MED — 2-4 specialist hours" |
| `estimated_duration` | "MED — 1-2 hours" |
| `applicable_governance_gates` | `["GATE_01", "GATE_02", "GATE_03", "GATE_07", "GATE_12"]` |
| `termination_implications` | `["CONVERTED_TO_DATA_PRODUCT", "CONVERTED_TO_SERVICE_OFFERING", "COMMERCIALLY_WEAK"]` |

---

## 7. Route Priority Model

When multiple routing rules match a finding, priority is determined by:

```python
def route_priority(rule: RoutingRule, finding: FindingNode) -> int:
    """Score 0-100. Higher = dispatch first."""
    score = 0

    # ── Scientific urgency (40%) ──
    # Contradictions and safety signals get highest priority
    if finding.node_type == FindingNodeType.CONTRADICTION:
        score += 30
    if finding.node_type == FindingNodeType.TREATMENT_ESCAPE:
        score += 25
    if "safety" in (finding.title + finding.description).lower():
        score += 20

    # ── Evidence quality alignment (25%) ──
    confidence_map = {
        "HIGH": 25, "MODERATE": 15, "LOW": 5,
        "QUALITATIVE_CONFIDENCE_ONLY": 0, "INSUFFICIENT_EVIDENCE": 0
    }
    score += confidence_map.get(finding.confidence_classification, 0)

    # ── Commercial proximity (20%) ──
    if rule.target_engine == "ASSET":
        score += 20
    elif rule.target_engine == "MECHANISM" and rule.source_engine == "ASSET":
        score += 10  # Asset back to mechanism = problem-solving priority

    # ── Cost efficiency (15%) ──
    cost_map = {"LO": 15, "MED": 8, "HIGH": 3}
    score += cost_map.get(rule.estimated_cost.split(" ")[0], 5)

    return min(score, 100)
```

Priority does NOT auto-authorize. It determines dispatch order; governance gates still apply.

---

## 8. Conflict Resolution Policy

When multiple routes match a finding and target different engines:

1. **Same-engine routes** (e.g., two MECHANISM→MECHANISM rules): Dispatch all that pass governance, ordered by priority. These represent independent scientific questions.
2. **Cross-engine routes to different targets** (e.g., EVIDENCE→MECHANISM and EVIDENCE→ASSET): Dispatch both in parallel. Evidence can simultaneously feed mechanism analysis and asset formation.
3. **Routes with contradictory implications** (e.g., one rule says PROMOTED_TO_LEAD_ASSET, another says MECHANISTICALLY_INVALID): Hold both. Flag for human review. This is a genuine scientific conflict, not a routing error.
4. **Routes with semantically equivalent targets**: Detect via parameter_hash and evidence_context_hash comparison. Suppress the lower-priority duplicate.
5. **Same engine, same action, same target**: Suppress duplicate. Only dispatch once.

---

## 9. Continuation State Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        SYNTHERA RUNTIME LOOP                            │
│                                                                         │
│  ┌──────────┐    ┌──────────────┐    ┌──────────────┐    ┌───────────┐ │
│  │ Finding  │───▶│ Scientific   │───▶│ Governance   │───▶│ Engine    │ │
│  │ Produced │    │ Router Match │    │ Gate Check   │    │ Dispatch  │ │
│  └──────────┘    └──────────────┘    └──────────────┘    └───────────┘ │
│       ▲                │                    │                  │        │
│       │                │                    │                  │        │
│       │         ┌──────┴──────┐      ┌──────┴──────┐    ┌──────┴──────┐ │
│       │         │ No Match    │      │ Gate Failed │    │ Execution   │ │
│       │         │ → Terminal  │      │ → Hold/     │    │ → Results   │ │
│       │         │   State     │      │   Reject    │    │   Produced  │ │
│       │         └─────────────┘      └─────────────┘    └──────┬──────┘ │
│       │                                                        │        │
│       └────────────────────────────────────────────────────────┘        │
│                          Results Normalized into New Findings            │
│                                                                         │
│  TERMINATION GATES (checked after every hop):                           │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │ Depth cap reached? │ Budget exhausted? │ Duplicate detected?    │    │
│  │ Safety blocked?    │ IP blocked?       │ Evidence insufficient? │    │
│  │ Scope exceeded?    │ Human required?   │ Asset ready?           │    │
│  └─────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────┘
```

**Chain lifecycle:**
- `FindingNode` enters router with `disposition_status=ACTIVE`
- Router produces `RouteCandidate` list, prioritized
- Governance gates review each candidate
- Authorized candidates become `ChainHypothesis(status=APPROVED)`
- Hypothesis dispatches to target engine via engine adapter
- Engine produces results → normalized into new `FindingNode(s)`
- New findings enter router (same loop)
- Loop continues until termination condition fires

---

## 10. Termination Model

### 10.1 Termination States

Every branch must explicitly terminate in one of:

| State | Meaning | Trigger |
|---|---|---|
| `SUPPORTED_FOR_FURTHER_VALIDATION` | Evidence supports but decisive validation not yet done | Confidence >= MODERATE, causal level <= L3 |
| `PROMOTED_TO_LEAD_ASSET` | Primary therapeutic asset candidate | Validated target + differentiable modality + IP path |
| `PROMOTED_TO_BACKUP_ASSET` | Secondary asset with different risk profile | Validated target + weaker differentiation or earlier stage |
| `CONVERTED_TO_DIAGNOSTIC_PRODUCT` | Biomarker → companion diagnostic | Validated biomarker with clinical utility |
| `CONVERTED_TO_DATA_PRODUCT` | Evidence → proprietary dataset | Unique data asset with commercial value |
| `CONVERTED_TO_SERVICE_OFFERING` | Capability → service | Screening, analysis, or decision-support service |
| `LICENSING_PACKAGE_READY` | Evidence package for out-licensing | Differentiated target + FTO + TPP + deal thesis |
| `PARTNERSHIP_REQUIRED` | Cannot proceed alone | Capability gap requiring external partner |
| `EXPERIMENT_REQUIRED` | Physical experiment needed | Hypothesis that cannot be resolved computationally |
| `INSUFFICIENT_EVIDENCE` | Evidence too weak to proceed | Confidence < MODERATE after maximum search depth |
| `MECHANISTICALLY_INVALID` | Mechanism disproven | Contradictory evidence stronger than supporting |
| `SAFETY_BLOCKED` | Safety concern cannot be mitigated | On-target toxicity with no therapeutic window |
| `IP_BLOCKED` | No protectable differentiation | All differentiation strategies exhausted |
| `COMMERCIALLY_WEAK` | Market/buyer interest insufficient | No comparable transactions, no buyer signals |
| `DUPLICATE_OR_NONDIFFERENTIATED` | Essentially same as existing asset | Semantic equivalence to prior finding |
| `OUT_OF_SCOPE` | Beyond mission boundaries | Disease, population, or treatment class mismatch |
| `BUDGET_EXHAUSTED` | Resource limit reached | Per-hypothesis, per-branch, or per-mission budget |
| `DEPTH_LIMIT_REACHED` | Max cascade depth reached | Default max_depth=4 |
| `HUMAN_DECISION_REQUIRED` | Needs human judgment | Safety/IP/commercial conflict requiring executive decision |

### 10.2 Budget Model

**Per-hypothesis budget:**
- Max searches: 50
- Max datasets: 20
- Max model calls: 10
- Max external tool calls: 25
- Max compute units: 100
- Max cost: $500 (estimated)
- Max execution time: 4 hours

**Per-branch budget (total descendants from one finding):**
- Max child hypotheses: 20
- Max total descendants: 50

**Per-mission budget (total cascade):**
- Max total hypotheses: 200
- Max total cost: $10,000 (estimated)

**Global depth cap:**
- Default `max_depth = 4` (root finding = depth 0)
- Configurable per-mission for certification cascades

### 10.3 Loop and Duplicate Guard

Detection uses a content-addressable operation fingerprint:

```python
operation_fingerprint = hash(
    target_engine + normalized_subject + action_type +
    parameter_hash + evidence_context_hash
)
```

Detects:
- Repeated investigation of the same target
- Repeated use of the same evidence
- Semantically equivalent hypotheses
- Repeated asset designs with cosmetic variation
- Cross-engine scientific ping-pong (A→B→A→B with same parameters)
- Recursive same-engine duplication

---

## 11. Data Model Extensions

### 11.1 New Types to Add

```python
class Engine(str, Enum):
    EVIDENCE = "EVIDENCE"
    MECHANISM = "MECHANISM"
    ASSET = "ASSET"

class RouteCandidate:
    """A matched routing rule ready for governance review."""
    candidate_id: str
    finding_id: str
    rule_id: str
    source_engine: str
    target_engine: str
    action_type: str
    matched_attributes: dict
    priority_score: int
    priority_rationale: str

class DispatchedJob:
    """A routing rule that passed governance and was dispatched."""
    job_id: str
    mission_id: str
    chain_id: str
    parent_finding_id: str
    parent_hypothesis_id: str
    source_engine: str
    target_engine: str
    routing_rule_id: str
    action_type: str
    normalized_subject: str
    structured_parameters: dict
    evidence_references: list[str]
    confidence: str
    expected_information_gain: str
    depth: int
    budget_allocation: dict
    governance_authorization: str
    idempotency_key: str

class ChainState:
    """Complete state of a discovery chain."""
    mission_id: str
    chain_id: str
    root_finding_id: str
    current_depth: int
    max_depth: int
    findings: list[FindingNode]
    hypotheses: list[ChainHypothesis]
    dispatched_jobs: list[DispatchedJob]
    route_history: list[RouteCandidate]
    termination_state: str | None
    termination_reason: str | None
```

### 11.2 Extensions to Existing Types

`FindingNode` gains:
```python
source_engine: str = ""             # Engine that produced this finding
depth: int = 0                      # Depth in the discovery chain
chain_id: str = ""                  # Which chain this finding belongs to
termination_relevance: str = ""     # Which termination state this finding points toward
```

`ChainHypothesis` gains:
```python
source_engine: str = ""             # Engine of the parent finding
target_engine: str = ""             # Engine this hypothesis targets
routing_rule_id: str = ""           # Which rule generated this hypothesis
parameter_hash: str = ""            # Content-addressable operation fingerprint
evidence_context_hash: str = ""     # Evidence context fingerprint for duplicate detection
```

`ChainEventType` gains:
```python
SYNTHERA_HYPOTHESIS_GENERATED
SYNTHERA_HYPOTHESIS_AUTHORIZED
SYNTHERA_HYPOTHESIS_REJECTED
SYNTHERA_HYPOTHESIS_EXECUTED
SYNTHERA_FINDING_CREATED
SYNTHERA_CASCADE_DEPTH_CHANGED
SYNTHERA_BRANCH_TERMINATED
SYNTHERA_ASSET_PROMOTED
SYNTHERA_ASSET_DEMOTED
SYNTHERA_ASSET_TERMINATED
SYNTHERA_COMMERCIAL_ROUTE_CREATED
SYNTHERA_HUMAN_REVIEW_REQUIRED
SYNTHERA_ROUTE_MATCHED
SYNTHERA_ROUTE_REJECTED
SYNTHERA_DUPLICATE_SUPPRESSED
```

---

## 12. Integration with Existing Synthera

### What Stays
- `FindingChainPlanner` — existing hypothesis generation logic becomes backend for `ScientificRouter`
- `ChainAuthorizationGate` — 15 gates remain the governance standard
- `ChainAssetGate` — asset/commercial validation unchanged
- `ChainClaimClassifier` — claim classification feeds into route matching
- `FindingsGraph` — persistent graph storage unchanged
- `FindingChainCoordinator` — management workflow extended with engine routing

### What's New
- `ScientificRouter` — new class that wraps the planner and adds engine-aware routing
- `RoutingRuleRegistry` — loadable, versioned rule definitions
- `EngineAdapter` (×3) — abstract interface + one implementation per engine
- `ChainBudgetTracker` — budget enforcement
- `DuplicateDetector` — operation fingerprint tracking
- `ChainTerminationEvaluator` — termination state detection

### File Layout
```
src/synthera/enterprise/findings/
├── finding_types.py              # EXTEND: Engine, RouteCandidate, DispatchedJob, ChainState
├── finding_chain_planner.py      # EXTEND: integrate with ScientificRouter
├── finding_chain_coordinator.py  # EXTEND: engine dispatch integration
├── chain_authorization_gate.py   # UNCHANGED
├── chain_asset_gate.py           # UNCHANGED
├── chain_claim_classifier.py     # UNCHANGED
├── findings_graph.py             # EXTEND: engine and chain state queries
├── scientific_router.py          # NEW: core routing engine
├── routing_rules.py              # NEW: 27+ rule definitions
├── engine_adapters.py            # NEW: EVIDENCE/MECHANISM/ASSET adapters
├── chain_budget.py               # NEW: budget tracking and enforcement
├── duplicate_detector.py         # NEW: operation fingerprint tracking
├── termination_evaluator.py      # NEW: termination state detection
└── __init__.py                   # EXTEND: new exports
```

---

## 13. Phase 0 Review Checklist

Before proceeding to Phase 1, confirm:

- [ ] Routing rule schema is typed and inspectable — all 18 fields defined
- [ ] 27+ concrete rules cover all 9 directions (3 per direction)
- [ ] Route matching is structural (source_engine + finding_type + attributes + evidence_quality) — no substring matching
- [ ] Finding taxonomy maps to existing `FindingNodeType` enum + engine origin
- [ ] Action taxonomy covers all engine capabilities
- [ ] Priority model handles urgency, evidence quality, commercial proximity, cost
- [ ] Conflict resolution handles same-engine, cross-engine, contradictory, and duplicate routes
- [ ] Continuation state diagram shows complete loop
- [ ] Termination model has 18 explicit states with triggers
- [ ] Budget model defines per-hypothesis, per-branch, per-mission, and depth caps
- [ ] Loop guard uses content-addressable fingerprints
- [ ] Data model extensions are compatible with existing types
- [ ] Integration plan is additive, not destructive — existing tests must continue to pass
- [ ] No generic substring matching in route detection
- [ ] Parent authorization does not auto-authorize descendants
- [ ] Evidence, inference, assumption, and recommendation remain distinguishable

---

## 14. BINDING DECISIONS (Tariq — 2026-07-16)

Phase 0 conditionally certified PASS. Five binding decisions recorded:

---

### DECISION 1 — Depth Model

- Root finding is depth 0.
- First dispatched investigation is depth 1.
- **Production default `max_depth = 4`.**
- A finding may be created at depth 4, but it may NOT dispatch a child unless an explicit mission-scoped override is authorized.
- Depth enforcement occurs BEFORE job creation.

---

### DECISION 2 — Budget Defaults

Initial configurable budget defaults:

| Parameter | Default |
|---|---|
| `max_requests_per_hypothesis` | 12 |
| `max_children_per_finding` | 3 |
| `max_hypotheses_per_branch` | 8 |
| `max_dispatches_per_branch` | 6 |
| `max_total_hypotheses` | 40 |
| `max_total_dispatches` | 24 |
| `max_parallel_dispatches` | 3 |
| `max_exact_operation_repeats` | 1 |
| `max_distinct_operations_per_subject` | 5 |
| `max_runtime_minutes` | 60 |

Track separately: external requests, model calls, agent tasks, compute jobs, elapsed runtime, and estimated monetary cost.

---

### DECISION 3 — Engine Adapters

- Implement one typed `ScientificEngineAdapter` contract.
- Implement `EvidenceEngineAdapter`, `MechanismEngineAdapter`, and `AssetEngineAdapter`.
- Adapters MUST wrap existing real Synthera capabilities — do NOT duplicate engine internals or build a second orchestration architecture.
- Each adapter implements `dispatch(DispatchedJob) -> EngineResult`.

---

### DECISION 4 — Parallelism

- Parallel dispatch permitted ONLY for independent, separately authorized sibling hypotheses.
- Reserve budget atomically before dispatch.
- Default concurrency: 3.
- Execute SEQUENTIALLY when one result may invalidate, parameterize, terminate, or materially alter another route.

---

### DECISION 5 — Rule Versioning

- Routing matrix uses semantic versioning: `MAJOR.MINOR.PATCH`.
- Each rule uses immutable integer revisions.
- Every route candidate, hypothesis, dispatch, finding, and event MUST preserve: `matrix_version`, `rule_id`, `rule_revision`.

---

**Phase 0 closed. Phase 1 authorized.**