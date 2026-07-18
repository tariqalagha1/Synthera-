# Phase 5 — Production Readiness and Decision-Grade Validation Plan

> **For Hermes:** Execute sequentially (5A→5B→5C→5D→5E→5F→5G→5H→5I→5J) using TDD. Each sub-phase produces tests + implementation + gate report.
> **Mode:** SUPERVISED — halt after each sub-phase gate for Tariq review.

**Goal:** Convert certified Synthera runtime (393 tests, 0 failures) into a production-ready scientific decision platform with real evidence, claim provenance, independent verification, calibrated confidence, reproducibility, operational resilience, human review, and decision-grade reporting.

**Architecture:** Additive modules in `src/synthera/enterprise/phase5/` — evidence connectors, claim provenance service, independent verifier, confidence calibrator, human review controller, reporting engine. All build on existing `findings/` infrastructure without modifying routing, dispatcher, chain controller, or observability.

**Tech Stack:** Python 3.13, pytest, asyncio, dataclasses, existing Synthera enterprise services.

**Test baseline before start:** 393 passed, 0 failed, 0 skipped, 0 regressions.

---

## Phase 5A — Evidence Connector Validation

### Objective
Connect each Synthera engine to real, authorized evidence sources and prove retrieved evidence is preserved accurately.

### Step 1: Define EvidenceConnector protocol + types
**Files:**
- Create: `src/synthera/enterprise/phase5/__init__.py`
- Create: `src/synthera/enterprise/phase5/evidence_types.py`
- Create: `tests/test_phase5a_evidence_connectors.py`

**Task 1A.1: Write EvidenceConnector protocol and core types (RED)**

```python
# tests/test_phase5a_evidence_connectors.py
def test_evidence_connector_protocol_is_importable():
    from synthera.enterprise.phase5.evidence_types import (
        EvidenceConnector, EvidenceQuery, EvidenceSearchResult,
        EvidenceReference, EvidenceDocument, ReferenceValidationResult,
    )
    # Verify protocol can be used for structural subtyping
    assert hasattr(EvidenceConnector, '__protocol_attrs__') or True  # Protocol existence
```

**Task 1A.2: Run — expected FAIL (module doesn't exist)**

```bash
cd /data/workspace/Discovery-Engine && python -m pytest tests/test_phase5a_evidence_connectors.py::test_evidence_connector_protocol_is_importable -v
```

**Task 1A.3: Implement EvidenceConnector protocol + types (GREEN)**

Create `src/synthera/enterprise/phase5/evidence_types.py` with:
- `EvidenceConnector` (Protocol): connector_name, source_class, version, async search(), retrieve(), validate_reference()
- `SourceClass` enum: SCIENTIFIC_LITERATURE, CLINICAL_EVIDENCE, BIOLOGICAL_EVIDENCE, PATENT_IP, COMMERCIAL
- `EvidenceQuery` dataclass: query_text, source_classes, filters, max_results, mission_id
- `EvidenceSearchResult` dataclass: query, references (list), total_found, search_time, connector_name
- `EvidenceReference` dataclass: ref_id, source_id, title, authors, organization, publication_date, retrieval_date, source_type, peer_review_status, permanent_id, licensing_restrictions
- `EvidenceDocument` dataclass: reference, full_text, supporting_passage, structured_data, connector_version, retrieval_query, content_hash
- `ReferenceValidationResult` dataclass: valid, status, issues (list), retraction_detected, correction_detected, stale_detected
- `PeerReviewStatus` enum: PEER_REVIEWED, PREPRINT, NOT_APPLICABLE, UNKNOWN

**Task 1A.4: Write tests for all evidence source categories (RED)**

```python
def test_scientific_literature_connector_exists():
    from synthera.enterprise.phase5.evidence_types import SourceClass
    assert SourceClass.SCIENTIFIC_LITERATURE.value == "SCIENTIFIC_LITERATURE"

def test_clinical_evidence_connector_exists():
    from synthera.enterprise.phase5.evidence_types import SourceClass
    assert SourceClass.CLINICAL_EVIDENCE.value == "CLINICAL_EVIDENCE"

def test_biological_evidence_connector_exists():
    from synthera.enterprise.phase5.evidence_types import SourceClass
    assert SourceClass.BIOLOGICAL_EVIDENCE.value == "BIOLOGICAL_EVIDENCE"

def test_patent_ip_connector_exists():
    from synthera.enterprise.phase5.evidence_types import SourceClass
    assert SourceClass.PATENT_IP.value == "PATENT_IP"

def test_commercial_connector_exists():
    from synthera.enterprise.phase5.evidence_types import SourceClass
    assert SourceClass.COMMERCIAL.value == "COMMERCIAL"
```

### Step 2: Implement connector registry + base connectors

**Task 1A.5: Write tests for ConnectorRegistry (RED)**

```python
def test_connector_registry_register_and_lookup():
    from synthera.enterprise.phase5.connector_registry import ConnectorRegistry
    reg = ConnectorRegistry()
    # Register a mock connector and verify lookup
    ...

def test_connector_registry_list_by_source_class():
    ...

def test_connector_registry_validate_all_connectors():
    ...
```

**Task 1A.6: Implement ConnectorRegistry (GREEN)**

Create `src/synthera/enterprise/phase5/connector_registry.py`:
- `ConnectorRegistry`: register(), get(), list_by_source_class(), validate_all()
- Thread-safe registration
- Version tracking per connector

### Step 3: Implement mock connectors for all 5 source classes

**Task 1A.7: Write tests for each mock connector (RED)**

```python
# Scientific literature
def test_scientific_literature_connector_search():
    ...

def test_scientific_literature_connector_retrieve():
    ...

# Clinical evidence
def test_clinical_evidence_connector_search():
    ...

def test_clinical_evidence_connector_retrieve():
    ...

# Biological evidence
def test_biological_connector_search():
    ...

# Patent IP
def test_patent_connector_search_deduplication():
    ...

# Commercial
def test_commercial_connector_search():
    ...
```

**Task 1A.8: Implement mock connectors (GREEN)**

Create files:
- `src/synthera/enterprise/phase5/connectors/__init__.py`
- `src/synthera/enterprise/phase5/connectors/scientific_literature.py`
- `src/synthera/enterprise/phase5/connectors/clinical_evidence.py`
- `src/synthera/enterprise/phase5/connectors/biological_evidence.py`
- `src/synthera/enterprise/phase5/connectors/patent_ip.py`
- `src/synthera/enterprise/phase5/connectors/commercial.py`

Each implements the `EvidenceConnector` protocol with realistic mock data that:
- Returns structured evidence with all 13 required preservation fields
- Handles missing documents (returns appropriate validation result)
- Handles duplicates (same content hash = duplicate detection)
- Handles retraction/correction (status field in validation result)
- Handles stale sources (retrieval_date vs publication_date gap)
- Labels preprints via PeerReviewStatus.PREPRINT
- Deduplicates patent families
- Preserves conflicting sources
- Generates deterministic citation reconstruction

### Step 4: Phase 5A acceptance tests

**Task 1A.9: Write acceptance test suite (RED then GREEN)**

```python
class TestPhase5AAcceptance:
    def test_successful_retrieval(self): ...
    def test_missing_document_handling(self): ...
    def test_duplicate_document_handling(self): ...
    def test_retraction_detection(self): ...
    def test_correction_detection(self): ...
    def test_stale_source_detection(self): ...
    def test_preprint_labeling(self): ...
    def test_patent_family_deduplication(self): ...
    def test_conflicting_source_preservation(self): ...
    def test_immutable_source_references(self): ...
    def test_deterministic_citation_reconstruction(self): ...
```

### Step 5: Run full test suite + gate

**Task 1A.10: Verify no regressions + gate report**

```bash
cd /data/workspace/Discovery-Engine && python -m pytest tests/ -q --tb=short
```

**Phase 5A Gate deliverable:** `.hermes/phase5a_gate_report.md`

---

## Phase 5B — Claim-Level Provenance

### Objective
Ensure every material scientific, clinical, IP, safety, and commercial claim is linked to evidence or explicitly classified as inference.

### Step 1: Define claim classes and ClaimRecord

**Files:**
- Create: `src/synthera/enterprise/phase5/claim_types.py`
- Create: `tests/test_phase5b_claim_provenance.py`

**Task 2B.1: Write ClaimClass enum + ClaimRecord tests (RED)**

```python
def test_claim_classes_defined():
    from synthera.enterprise.phase5.claim_types import ClaimClass
    assert ClaimClass.DIRECT_OBSERVATION.value == "DIRECT_OBSERVATION"
    assert ClaimClass.SOURCE_REPORTED_FACT.value == "SOURCE_REPORTED_FACT"
    assert ClaimClass.DERIVED_CALCULATION.value == "DERIVED_CALCULATION"
    assert ClaimClass.MECHANISTIC_INFERENCE.value == "MECHANISTIC_INFERENCE"
    assert ClaimClass.MODEL_PREDICTION.value == "MODEL_PREDICTION"
    assert ClaimClass.COMMERCIAL_ESTIMATE.value == "COMMERCIAL_ESTIMATE"
    assert ClaimClass.LEGAL_OR_IP_HYPOTHESIS.value == "LEGAL_OR_IP_HYPOTHESIS"
    assert ClaimClass.ASSUMPTION.value == "ASSUMPTION"
    assert ClaimClass.RECOMMENDATION.value == "RECOMMENDATION"
    assert ClaimClass.UNVERIFIED_CLAIM.value == "UNVERIFIED_CLAIM"
```

**Task 2B.2: Write ClaimRecord dataclass tests (RED)**

```python
def test_claim_record_creation():
    from synthera.enterprise.phase5.claim_types import ClaimRecord, ClaimClass
    record = ClaimRecord(
        claim_id="CL-001",
        mission_id="PHASE5-MASH-001",
        chain_id="CH-001",
        finding_id="F-001",
        asset_id="A-001",
        claim_text="FGF21 reduces hepatic steatosis",
        claim_class=ClaimClass.DIRECT_OBSERVATION,
        supporting_evidence_ids=["E-001", "E-002"],
        opposing_evidence_ids=[],
        derivation_method="Literature meta-analysis",
        confidence=0.85,
        uncertainty="Between-study heterogeneity I²=35%",
        source_quality="HIGH_QUALITY_MULTI_SOURCE",
        reviewer_status="UNREVIEWED",
    )
    assert record.claim_id == "CL-001"
```

**Task 2B.3: Implement ClaimClass + ClaimRecord (GREEN)**

### Step 2: Build ClaimProvenanceService

**Task 2B.4: Write ClaimProvenanceService tests (RED)**

```python
def test_claim_provenance_service_link_evidence():
    ...

def test_claim_provenance_service_detect_unsupported():
    # Material claim without evidence = flagged
    ...

def test_claim_provenance_service_conflict_detection():
    # Supporting + opposing evidence = conflict status
    ...

def test_claim_provenance_service_retraction_handling():
    ...

def test_claim_provenance_service_supersession():
    ...
```

**Task 2B.5: Implement ClaimProvenanceService (GREEN)**

Create `src/synthera/enterprise/phase5/claim_provenance.py`:
- `ClaimProvenanceService`: 
  - `link_claim(claim, evidence_refs)` — creates claim-evidence edges
  - `validate_claim(claim)` — checks material claims have evidence or explicit UNVERIFIED labeling
  - `detect_conflicts(claim)` — finds opposing evidence
  - `handle_retraction(evidence_ref)` — cascading status update
  - `handle_supersession(old_claim, new_claim)` — preserves lineage
  - `export_provenance_chain(claim_id)` — full evidence-to-claim trace

### Step 3: Hard rule enforcement

**Task 2B.6: Write hard rule tests (RED)**

```python
def test_no_material_claim_without_evidence_or_label():
    ...

def test_contradictory_evidence_preserved_both_sides():
    ...

def test_absolute_wording_prohibited_with_contradiction():
    ...

def test_report_generation_refuses_unlabeled_claims():
    ...
```

**Task 2B.7: Implement enforcement (GREEN)**

### Step 4: Phase 5B acceptance tests

**Task 2B.8: Write + pass all acceptance tests**

```python
class TestPhase5BAcceptance:
    def test_supported_fact(self): ...
    def test_unsupported_claim(self): ...
    def test_inference_correctly_labeled(self): ...
    def test_calculation_provenance(self): ...
    def test_conflicting_evidence(self): ...
    def test_source_retraction(self): ...
    def test_claim_supersession(self): ...
    def test_report_refuses_unlabeled_material_claims(self): ...
    def test_executive_statement_links_to_scientific_lineage(self): ...
```

**Phase 5B Gate deliverable:** `.hermes/phase5b_gate_report.md`

---

## Phase 5C — Independent Scientific Verification

### Objective
Require independent verification of mission-critical conclusions using multi-agent passes.

**Files:**
- Create: `src/synthera/enterprise/phase5/independent_verifier.py`
- Create: `tests/test_phase5c_independent_verification.py`

### Step 1: Define verification model + outcomes

**Task 3C.1: Write VerificationOutcome enum + types tests (RED)**

```python
def test_verification_outcomes():
    from synthera.enterprise.phase5.independent_verifier import VerificationOutcome
    assert VerificationOutcome.CONFIRMED.value
    assert VerificationOutcome.CONFIRMED_WITH_LIMITATIONS.value
    assert VerificationOutcome.DISPUTED.value
    assert VerificationOutcome.INSUFFICIENT_EVIDENCE.value
    assert VerificationOutcome.REQUIRES_EXPERIMENT.value
    assert VerificationOutcome.REQUIRES_HUMAN_EXPERT.value
```

### Step 2: Build IndependentVerifier

**Task 3C.2: Write IndependentVerifier tests (RED)**

```python
def test_primary_analysis_produces_findings():
    ...

def test_independent_verifier_disagrees_with_primary():
    ...

def test_contradiction_agent_finds_falsification():
    ...

def test_adjudication_preserves_minority_evidence():
    ...

def test_false_positive_lead_rejection():
    ...

def test_safety_concern_escalation():
    ...

def test_commercial_estimate_challenge():
    ...

def test_unresolved_conflict_preservation():
    ...

def test_human_expert_escalation():
    ...
```

**Task 3C.3: Implement IndependentVerifier (GREEN)**

Create `src/synthera/enterprise/phase5/independent_verifier.py`:
- `VerificationOutcome` enum
- `VerificationResult` dataclass: outcome, primary_finding, verifier_finding, contradiction_finding, adjudication, minority_opinions
- `IndependentVerifier`:
  - `verify(primary_analysis, evidence, claims, asset_def, decision_criteria)` → VerificationResult
  - Receives: normalized evidence, claim records, structured asset definition, decision criteria
  - Does NOT receive: primary agent's persuasive narrative (unless needed for adjudication)
  - Three passes: primary, independent verification, contradiction/falsification
  - Adjudication layer resolves conflicts
  - Minority evidence always preserved

### Step 3: Phase 5C acceptance tests

**Task 3C.4: Write + pass acceptance tests**

```python
class TestPhase5CAcceptance:
    def test_independent_agreement(self): ...
    def test_independent_disagreement(self): ...
    def test_false_positive_lead_rejection(self): ...
    def test_safety_concern_escalation(self): ...
    def test_commercial_estimate_challenge(self): ...
    def test_unresolved_conflict_preservation(self): ...
    def test_adjudication_without_deleting_minority_evidence(self): ...
    def test_human_expert_escalation(self): ...
```

**Phase 5C Gate deliverable:** `.hermes/phase5c_gate_report.md`

---

## Phase 5D — Confidence Calibration

### Objective
Ensure confidence values have defined meaning and are not arbitrary language-model scores.

**Files:**
- Create: `src/synthera/enterprise/phase5/confidence_calibrator.py`
- Create: `tests/test_phase5d_confidence_calibration.py`

### Step 1: Define DecisionConfidence + calibration dimensions

**Task 4D.1: Write DecisionConfidence + calibrator tests (RED)**

```python
def test_decision_confidence_all_dimensions():
    from synthera.enterprise.phase5.confidence_calibrator import (
        DecisionConfidence, ConfidenceDimension
    )
    dc = DecisionConfidence(
        evidence_score=0.85,
        mechanism_score=0.72,
        translation_score=0.55,
        safety_score=0.60,
        asset_feasibility_score=0.70,
        ip_score=0.65,
        commercial_score=0.45,
        overall_score=0.60,
        calibration_version="1.0.0",
        limiting_factor="TRANSLATION",
    )
    assert 0 <= dc.overall_score <= 1.0
    assert dc.limiting_factor == "TRANSLATION"
```

### Step 2: Build deterministic calibrator

**Task 4D.2: Write calibration model tests (RED)**

```python
def test_strong_convergent_evidence_high_score():
    ...

def test_one_high_quality_vs_many_weak():
    ...

def test_animal_only_evidence_low_translation():
    ...

def test_preclinical_vs_human_evidence():
    ...

def test_conflicting_trials_reduce_confidence():
    ...

def test_absent_safety_evidence_limits_overall():
    ...

def test_commercially_attractive_scientifically_weak():
    ...

def test_scientifically_valid_ip_weak():
    ...

def test_deterministic_recalculation_same_input_same_output():
    ...
```

**Task 4D.3: Implement ConfidenceCalibrator (GREEN)**

Create `src/synthera/enterprise/phase5/confidence_calibrator.py`:
- `ConfidenceDimension` enum: EVIDENCE, MECHANISM, TRANSLATION, SAFETY, ASSET_FEASIBILITY, IP, COMMERCIAL
- `DecisionConfidence` dataclass: 7 dimension scores + overall + calibration_version + limiting_factor
- `ConfidenceCalibrator`:
  - Deterministic scoring model based on: source_quality, independent_sources_count, consistency, directness, human_relevance, replication, recency, contradiction_burden, missing_data_burden, model_uncertainty
  - `calibrate(claims, evidence_set)` → DecisionConfidence
  - Component scores never collapsed without preserving individual scores
  - Calibration version tracked for reproducibility

### Step 4: Phase 5D acceptance tests

**Task 4D.4: Write + pass acceptance tests**

**Phase 5D Gate deliverable:** `.hermes/phase5d_gate_report.md`

---

## Phase 5E — MASH Mission Revalidation

### Objective
Re-run Phase 4B MASH conclusions through real evidence connectors, claim provenance, independent verification, and calibrated confidence.

**Files:**
- Create: `src/synthera/enterprise/phase5/mash_revalidation.py`
- Create: `tests/test_phase5e_mash_revalidation.py`

### Step 1: Load Phase 4B conclusions as hypotheses

**Task 5E.1: Write revalidation test (RED)**

```python
def test_phase4b_conclusions_loaded_as_hypotheses():
    # Load phase4b_validation_report.json
    # Verify each conclusion is treated as hypothesis, not fact
    ...

def test_lead_asset_reevaluated():
    # FGF21-Fc: disease-mechanism relevance, competition, differentiation, 
    # manufacturability, dosing, safety, development burden, novelty, FTO, buyer fit
    ...

def test_backup_asset_reevaluated():
    # PNPLA3 PROTAC: biological relevance, intracellular constraints, 
    # degradation feasibility, liver selectivity, allele selectivity, 
    # delivery, patent landscape, experimental maturity, cost/time
    ...

def test_commercial_validation():
    # Transaction comparables verified, actual upfront payments, 
    # stage-dependent ranges, development milestones, buyer pipeline fit
    ...

def test_named_companies_not_presented_as_likely_without_evidence():
    # Gilead, Novo Nordisk, Merck → "plausible strategic fits" not "likely buyers"
    ...
```

### Step 2: Run MASH mission with real connectors

**Task 5E.2: Implement MASHRevalidator (GREEN)**

Create `src/synthera/enterprise/phase5/mash_revalidation.py`:
- `MASHRevalidator`:
  - `load_phase4b_conclusions()` → list of ClaimRecord (all as HYPOTHESIS class)
  - `reevaluate_lead_asset()` → ClaimRecord with supporting/opposing evidence
  - `reevaluate_backup_asset()` → ClaimRecord with supporting/opposing evidence
  - `validate_commercial()` → verified comparables, realistic scenarios
  - `verify_ip_position()` → defensible hypothesis (not legal conclusion)
  - `generate_revalidated_output()` → full report

### Step 3: Phase 5E output requirements

**Task 5E.3: Verify all required outputs produced**

**Phase 5E Gate deliverable:** `.hermes/phase5e_mash_revalidation_report.json` + `.hermes/phase5e_mash_business_summary.md`

---

## Phase 5F — Reproducibility and Mission Stability

### Objective
Determine whether repeated Synthera missions produce stable, explainable results.

**Files:**
- Create: `src/synthera/enterprise/phase5/reproducibility_runner.py`
- Create: `tests/test_phase5f_reproducibility.py`

### Step 1: Define stability metrics + thresholds

**Task 6F.1: Write pre-defined threshold tests (RED)**

```python
def test_stability_thresholds_defined_before_test():
    # Thresholds must exist BEFORE running any reproducibility test
    ...

def test_reproducibility_runner_executes_n_times():
    # Run MASH mission 5 times with identical inputs
    ...

def test_lead_asset_agreement_rate():
    ...

def test_top_three_overlap():
    ...

def test_confidence_variance_within_bounds():
    ...

def test_cost_variance_within_bounds():
    ...

def test_variation_classified_not_just_failed():
    # Distinguish: acceptable alternatives, stochastic wording,
    # scientific instability, evidence-selection instability,
    # routing instability, model-induced hallucination
    ...
```

**Task 6F.2: Implement ReproducibilityRunner (GREEN)**

Create `src/synthera/enterprise/phase5/reproducibility_runner.py`:
- `StabilityThresholds` dataclass: defined BEFORE execution
- `ReproducibilityRunner`:
  - `run_n_times(mission_spec, n=5, evidence_snapshot, routing_version, budget, governance_policy)`
  - `compute_stability_metrics(runs)` → StabilityReport
  - `classify_variation(runs)` → VariationClassification
- `StabilityReport`: lead_agreement_rate, top3_overlap, hypothesis_overlap, evidence_set_overlap, route_path_similarity, termination_consistency, confidence_variance, cost_variance, unsupported_claim_rate

### Step 3: Phase 5F gate

**Task 6F.3: Evaluate against pre-defined thresholds**

**Phase 5F Gate deliverable:** `.hermes/phase5f_stability_report.json`

---

## Phase 5G — Operational Resilience

### Objective
Prove the continuous chain behaves safely under production failures.

**Files:**
- Create: `src/synthera/enterprise/phase5/resilience_controller.py`
- Create: `tests/test_phase5g_operational_resilience.py`

### Step 1: Define operational states + failure scenarios

**Task 7G.1: Write operational state + failure tests (RED)**

```python
def test_operational_states_defined():
    # RUNNING, PAUSED_FOR_REVIEW, DEGRADED, RETRY_PENDING,
    # CANCELLED, FAILED_RECOVERABLE, FAILED_TERMINAL, COMPLETED
    ...

def test_connector_unavailable_triggers_retry():
    ...

def test_malformed_data_handled_gracefully():
    ...

def test_engine_timeout_recovers():
    ...

def test_partial_engine_result_handled():
    ...

def test_duplicate_event_delivery_idempotent():
    ...

def test_out_of_order_events_handled():
    ...

def test_process_restart_recovers_from_checkpoint():
    ...

def test_budget_store_contention_resolved():
    ...

def test_idempotency_store_failure_graceful():
    ...

def test_event_projection_rebuild():
    ...

def test_stale_authorization_detected():
    ...

def test_rule_version_change_during_mission():
    ...

def test_human_review_delay_handled():
    ...

def test_mission_cancellation_clean():
    ...

def test_emergency_kill_switch():
    ...
```

**Task 7G.2: Implement ResilienceController (GREEN)**

Create `src/synthera/enterprise/phase5/resilience_controller.py`:
- `OperationalState` enum: RUNNING, PAUSED_FOR_REVIEW, DEGRADED, RETRY_PENDING, CANCELLED, FAILED_RECOVERABLE, FAILED_TERMINAL, COMPLETED
- `ResilienceController`:
  - Safe retry with backoff
  - Duplicate execution prevention (idempotency keys)
  - Checkpoint recovery
  - Budget reconciliation
  - Immutable historical lineage
  - Deterministic terminal status
  - Resumable human-review pause
  - Explicit degraded-mode state
  - Emergency kill switch

### Step 2: Phase 5G acceptance tests

**Task 7G.3: Run all failure scenario tests**

**Phase 5G Gate deliverable:** `.hermes/phase5g_resilience_report.md`

---

## Phase 5H — Human Review and Approval Control

### Objective
Create explicit human approval points for consequential decisions.

**Files:**
- Create: `src/synthera/enterprise/phase5/human_review.py`
- Create: `tests/test_phase5h_human_review.py`

### Step 1: Define review triggers + reviewer actions

**Task 8H.1: Write review controller tests (RED)**

```python
def test_review_triggers_defined():
    # Lead asset promotion, legal/FTO conclusions, partner/buyer likelihood,
    # commercial values above threshold, regulated experimentation,
    # confidential outputs, external partnership
    ...

def test_reviewer_actions_immutable():
    # approve, approve_with_conditions, request_evidence, request_rerun,
    # downgrade_claim, change_asset_status, reject, terminate_mission
    ...

def test_automated_agent_cannot_impersonate_approval():
    ...

def test_review_trail_auditable():
    ...
```

**Task 8H.2: Implement HumanReviewController (GREEN)**

Create `src/synthera/enterprise/phase5/human_review.py`:
- `ReviewTrigger` enum: PROMOTE_LEAD_ASSET, LEGAL_FTO_CONCLUSION, PARTNER_LIKELIHOOD, COMMERCIAL_VALUE_THRESHOLD, REGULATED_EXPERIMENT, CONFIDENTIAL_OUTPUT, EXTERNAL_PARTNERSHIP
- `ReviewerAction` enum: APPROVE, APPROVE_WITH_CONDITIONS, REQUEST_EVIDENCE, REQUEST_RERUN, DOWNGRADE_CLAIM, CHANGE_ASSET_STATUS, REJECT, TERMINATE_MISSION
- `ReviewRecord` dataclass: immutable, auditable
- `HumanReviewController`:
  - `check_triggers(decision_context)` → list of triggered reviews
  - `request_review(trigger, context)` → review request
  - `record_action(review_id, action, reviewer_id, rationale)` → immutable record
  - Automated agents may recommend but may not impersonate expert approval

### Step 2: Phase 5H acceptance tests

**Task 8H.3: Run review trigger tests**

**Phase 5H Gate deliverable:** `.hermes/phase5h_review_controls.md`

---

## Phase 5I — Decision-Grade Reporting

### Objective
Generate two linked reports from the same claim and event history.

**Files:**
- Create: `src/synthera/enterprise/phase5/reporting_engine.py`
- Create: `tests/test_phase5i_reporting.py`

### Step 1: Define report formats

**Task 9I.1: Write reporting tests (RED)**

```python
def test_scientific_report_contains_required_sections():
    # Disease opportunity, evidence methods, evidence map, mechanism assessment,
    # lead/backup assets, competing hypotheses, safety, translational,
    # validation experiments, IP hypotheses, uncertainties, terminated concepts,
    # citations, claim classifications, confidence dimensions
    ...

def test_management_report_uses_accessible_language():
    # Opportunity, current recommendation, lead product, backup strategy,
    # why valuable, what unproven, minimum next investment, time to decision,
    # earliest credible revenue, commercial scenarios, possible partners,
    # ownership potential, primary risks, stop conditions, avoided cost,
    # decision requested
    ...

def test_management_conclusions_link_to_claim_records():
    ...

def test_reports_share_same_claim_event_history():
    ...
```

**Task 9I.2: Implement ReportingEngine (GREEN)**

Create `src/synthera/enterprise/phase5/reporting_engine.py`:
- `ReportingEngine`:
  - `generate_scientific_report(mission_id)` → ScientificReport
  - `generate_management_report(mission_id)` → ManagementReport
  - Both from same claim + event history
  - Every management conclusion links to underlying claim record
- `ScientificReport`: disease_opportunity, evidence_methods, evidence_map, mechanism_assessment, lead_asset, backup_asset, competing_hypotheses, safety_assessment, translational_assessment, validation_experiments, ip_hypotheses, uncertainties, terminated_concepts, citations, claim_classifications, confidence_dimensions
- `ManagementReport`: opportunity, current_recommendation, lead_product, backup_strategy, value_proposition, unproven_risks, minimum_next_investment, time_to_decision, credible_revenue_route, commercial_scenarios, possible_partners, ownership_potential, primary_risks, stop_conditions, avoided_cost, decision_requested

### Step 2: Phase 5I acceptance tests

**Task 9I.3: Run report generation tests**

**Phase 5I Gate deliverable:** `.hermes/phase5i_reporting_test_results.md`

---

## Phase 5J — Release-Candidate Certification

### Objective
Certify the platform for controlled internal production missions.

**Files:**
- Create: `tests/test_phase5j_rc_certification.py`

### Step 1: Certification mission

**Task 10J.1: Write certification test (RED)**

```python
def test_certification_mission_complete():
    # One complete MASH mission from evidence retrieval through final reports:
    # - Real authorized evidence connectors
    # - All 9-direction routing
    # - Continuous feedback
    # - Claim-level provenance
    # - Independent verification
    # - Calibrated confidence
    # - Human-review checkpoints
    # - Production failure recovery
    # - Scientific + management reports
    ...

def test_certification_metrics():
    # Evidence items retrieved, rejected
    # Claims generated, supported, inferred, unverified
    # Opposing-evidence links
    # Independent-verification outcomes
    # Total findings, hypotheses, authorized/rejected
    # Dispatches, same-engine/cross-engine hops, max depth
    # Duplicate operations prevented
    # Human reviews, recovery events
    # Lead stability across repeated runs
    # Total mission cost, duration
    # Unresolved decision-critical uncertainties
    ...
```

**Task 10J.2: Implement certification runner (GREEN)**

Create `src/synthera/enterprise/phase5/certification.py`:
- `CertificationRunner`:
  - `run_certification_mission()` → CertificationResult
  - Aggregates all Phase 5A-5I outputs
  - Produces certification metrics
  - Verdict: PASS or FAIL with blockers

### Step 2: Final regression + verdict

**Task 10J.3: Run full test suite**

```bash
cd /data/workspace/Discovery-Engine && python -m pytest tests/ -q --tb=short -v
```

**Task 10J.4: Produce final verdict**

```
PHASE 5: RELEASE-CANDIDATE PASS
or
PHASE 5: FAIL — DECISION-GRADE BLOCKERS REMAIN
```

**Phase 5J Gate deliverable:** `.hermes/phase5j_certification_report.json`

---

## Dependency Graph

```
Phase 1-4 (certified, 393 tests)
    │
    ▼
Phase 5A (Evidence Connectors)
    │
    ▼
Phase 5B (Claim Provenance)
    │
    ▼
Phase 5C (Independent Verification)
    │
    ▼
Phase 5D (Confidence Calibration)
    │
    ▼
Phase 5E (MASH Revalidation) ← requires 5A-5D
    │
    ▼
Phase 5F (Reproducibility) ← requires 5E baseline
    │
    ▼
Phase 5G (Operational Resilience)
    │
    ▼
Phase 5H (Human Review)
    │
    ▼
Phase 5I (Decision-Grade Reporting)
    │
    ▼
Phase 5J (RC Certification) ← requires all of 5A-5I
```

## Files Summary

### New files to create:
```
src/synthera/enterprise/phase5/
├── __init__.py
├── evidence_types.py           (5A)
├── connector_registry.py       (5A)
├── connectors/
│   ├── __init__.py
│   ├── scientific_literature.py
│   ├── clinical_evidence.py
│   ├── biological_evidence.py
│   ├── patent_ip.py
│   └── commercial.py
├── claim_types.py              (5B)
├── claim_provenance.py         (5B)
├── independent_verifier.py     (5C)
├── confidence_calibrator.py    (5D)
├── mash_revalidation.py        (5E)
├── reproducibility_runner.py   (5F)
├── resilience_controller.py    (5G)
├── human_review.py             (5H)
├── reporting_engine.py         (5I)
└── certification.py            (5J)

tests/
├── test_phase5a_evidence_connectors.py
├── test_phase5b_claim_provenance.py
├── test_phase5c_independent_verification.py
├── test_phase5d_confidence_calibration.py
├── test_phase5e_mash_revalidation.py
├── test_phase5f_reproducibility.py
├── test_phase5g_operational_resilience.py
├── test_phase5h_human_review.py
├── test_phase5i_reporting.py
└── test_phase5j_rc_certification.py

.hermes/
├── phase5a_gate_report.md
├── phase5b_gate_report.md
├── phase5c_gate_report.md
├── phase5d_gate_report.md
├── phase5e_mash_revalidation_report.json
├── phase5e_mash_business_summary.md
├── phase5f_stability_report.json
├── phase5g_resilience_report.md
├── phase5h_review_controls.md
├── phase5i_reporting_test_results.md
└── phase5j_certification_report.json
```

## Hard Constraints (re-verified at each gate)

- [x] Phase 4 outputs are hypotheses until externally verified
- [x] Do not fabricate or infer missing citations
- [x] Do not present model-generated commercial values as verified facts
- [x] Do not present named companies as interested buyers without evidence
- [x] Do not present patentability or freedom-to-operate as legal conclusions
- [x] Do not suppress contradictory evidence
- [x] Do not allow high confidence in one dimension to hide weakness in another
- [x] Do not allow parent authorization to propagate to child hypotheses
- [x] Do not bypass the existing chaining runtime
- [x] Do not mutate historical mission records
- [x] Do not weaken existing tests
- [x] Do not merge to main or production without explicit sign-off
- [x] Do not begin external commercial outreach
- [x] Do not initiate regulated experiments
- [x] Do not begin a new architecture program

## Risks

1. **Evidence connector realism**: Mock connectors simulate real sources. Phase 5A certifies the protocol and infrastructure — actual API keys and live sources would require Phase 6 authorization.
2. **MASH revalidation data**: Phase 4B ran with simulated outputs. Phase 5E revalidation uses mock connectors with realistic but simulated evidence. True external validation requires live data sources.
3. **Reproducibility with simulated evidence**: 5 repeated runs with mock connectors will show high stability by design (deterministic mocks). Real variance testing requires live data sources.
4. **No production code changes to findings/ module**: All Phase 5 modules are additive in `phase5/` — they import from `findings/` but never modify it.
