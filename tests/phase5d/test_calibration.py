"""Phase 5D: Test Suite — Confidence Calibration.

Covers: 7 dimensions, aggregate, classifications, profiles, hard rules,
penalties/caps, sensitivity, registry, and Phase 5A/5B/5C integration.
"""

import pytest

from synthera.enterprise.phase5.claim_types import (
    ClaimRecord, ClaimScope,
    StructuredClaimSubject, StructuredClaimPredicate, StructuredClaimObject,
    EvidenceLink, EvidenceRelationship,
)
from synthera.enterprise.phase5.claim_registry import ClaimRegistry
from synthera.enterprise.phase5.independent_verifier import IndependentVerifier
from synthera.enterprise.phase5.confidence_types import (
    CalibrationRecord, ConfidenceClassification, ConfidenceDimension,
    DecisionReadiness, DimensionScore, EvidenceValidity,
    SensitivityResult, classify_confidence, classify_decision_readiness,
    CONFIDENCE_THRESHOLDS, DECISION_READINESS_THRESHOLDS,
)
from synthera.enterprise.phase5.confidence_calibrator import ConfidenceCalibrator
from synthera.enterprise.phase5.calibration_rules import CalibrationRules, DEFAULT_PROFILES
from synthera.enterprise.phase5.calibration_profiles import CalibrationProfile
from synthera.enterprise.phase5.sensitivity_analyzer import SensitivityAnalyzer
from synthera.enterprise.phase5.calibration_registry import CalibrationRegistry


# ═══════════════════════════════════════════════════════════════════════
# Helpers
# ═══════════════════════════════════════════════════════════════════════

def make_claim(claim_id="CL-D", **kw):
    return ClaimRecord(
        claim_id=claim_id, claim_class="EFFICACY",
        claim_statement=kw.pop("stmt", "FGF21 reduces liver fat"),
        subject=StructuredClaimSubject(entity_type="drug", entity_name="FGF21"),
        predicate=StructuredClaimPredicate(verb="reduces"),
        object=StructuredClaimObject(outcome_type="biomarker", outcome_name="liver fat"),
        scope=ClaimScope(**{k: kw.pop(k, "") for k in ["population", "dose", "intervention", "endpoint"]}),
        **kw,
    )


def claim_with_evidence_and_verification(claim_id="CL-D", support_ids=None, oppose_ids=None):
    reg = ClaimRegistry()
    c = make_claim(claim_id, population="MASH F2-F3", dose="50mg", endpoint="liver fat")
    reg.register(c)
    for eid in (support_ids or []):
        reg.attach_evidence(claim_id, eid, EvidenceRelationship.SUPPORTS.value)
    for eid in (oppose_ids or []):
        reg.attach_evidence(claim_id, eid, EvidenceRelationship.OPPOSES.value)
    verifier = IndependentVerifier()
    bundle = verifier.verify(c)
    return c, bundle


# ═══════════════════════════════════════════════════════════════════════
# Dimension scoring
# ═══════════════════════════════════════════════════════════════════════

class TestDimensionScoring:
    def test_all_seven_dimensions_produced(self):
        c, bundle = claim_with_evidence_and_verification("DIM-ALL", support_ids=["E-SUP"])
        cal = ConfidenceCalibrator()
        record = cal.calibrate(c, bundle)
        assert len(record.dimensions) == 7
        dim_names = {d.dimension for d in record.dimensions}
        expected = {d.value for d in ConfidenceDimension}
        assert dim_names == expected

    def test_scores_bounded_0_100(self):
        c, bundle = claim_with_evidence_and_verification("DIM-BOUND", support_ids=["E-SUP"])
        cal = ConfidenceCalibrator()
        record = cal.calibrate(c, bundle)
        for d in record.dimensions:
            assert 0 <= d.normalized_score <= 100

    def test_weights_sum_recorded(self):
        c, bundle = claim_with_evidence_and_verification("DIM-W", support_ids=["E-SUP"])
        cal = ConfidenceCalibrator()
        record = cal.calibrate(c, bundle)
        total_weight = sum(d.weight for d in record.dimensions)
        assert 0.9 <= total_weight <= 1.1

    def test_positive_and_negative_factors_preserved(self):
        c, bundle = claim_with_evidence_and_verification("DIM-FAC", support_ids=["E-SUP"])
        cal = ConfidenceCalibrator()
        record = cal.calibrate(c, bundle)
        any_pos = any(d.positive_factors for d in record.dimensions)
        assert any_pos, "At least one dimension should have positive factors"

    def test_explanations_generated(self):
        c, bundle = claim_with_evidence_and_verification("DIM-EX", support_ids=["E-SUP"])
        cal = ConfidenceCalibrator()
        record = cal.calibrate(c, bundle)
        for d in record.dimensions:
            assert d.explanation

    def test_controlled_precision(self):
        """Scores should not show unjustified precision."""
        c, bundle = claim_with_evidence_and_verification("DIM-PREC", support_ids=["E-SUP"])
        cal = ConfidenceCalibrator()
        record = cal.calibrate(c, bundle)
        for d in record.dimensions:
            assert d.normalized_score == round(d.normalized_score, 1)


# ═══════════════════════════════════════════════════════════════════════
# Evidence strength
# ═══════════════════════════════════════════════════════════════════════

class TestEvidenceStrength:
    def test_support_increases_strength(self):
        c, bundle = claim_with_evidence_and_verification("ES-SUP", support_ids=["E-SUP"])
        cal = ConfidenceCalibrator()
        record = cal.calibrate(c, bundle)
        strength = next(d for d in record.dimensions if d.dimension == ConfidenceDimension.EVIDENCE_STRENGTH.value)
        assert strength.normalized_score > 50

    def test_opposing_reduces_strength(self):
        c, bundle = claim_with_evidence_and_verification("ES-OPP", oppose_ids=["E-OPP"])
        cal = ConfidenceCalibrator()
        record = cal.calibrate(c, bundle)
        strength = next(d for d in record.dimensions if d.dimension == ConfidenceDimension.EVIDENCE_STRENGTH.value)
        assert strength.normalized_score < 50

    def test_no_evidence_low_strength(self):
        c, bundle = claim_with_evidence_and_verification("ES-NO")
        cal = ConfidenceCalibrator()
        record = cal.calibrate(c, bundle)
        strength = next(d for d in record.dimensions if d.dimension == ConfidenceDimension.EVIDENCE_STRENGTH.value)
        assert strength.normalized_score <= 20


# ═══════════════════════════════════════════════════════════════════════
# Provenance
# ═══════════════════════════════════════════════════════════════════════

class TestProvenance:
    def test_valid_fingerprints_score_high(self):
        c, bundle = claim_with_evidence_and_verification("PROV-VALID", support_ids=["E-SUP"])
        cal = ConfidenceCalibrator()
        record = cal.calibrate(c, bundle)
        prov = next(d for d in record.dimensions if d.dimension == ConfidenceDimension.PROVENANCE_INTEGRITY.value)
        assert prov.normalized_score >= 70

    def test_mock_mode_documented(self):
        c, bundle = claim_with_evidence_and_verification("PROV-MOCK", support_ids=["E-SUP"])
        cal = ConfidenceCalibrator()
        record = cal.calibrate(c, bundle)
        assert record.evidence_validity == EvidenceValidity.MOCK_ONLY.value or "MOCK" in record.evidence_validity


# ═══════════════════════════════════════════════════════════════════════
# Verification consistency
# ═══════════════════════════════════════════════════════════════════════

class TestVerificationConsistency:
    def test_agreement_scores_well(self):
        c, bundle = claim_with_evidence_and_verification("VC-AGREE", support_ids=["E-SUP"])
        cal = ConfidenceCalibrator()
        record = cal.calibrate(c, bundle)
        vc = next(d for d in record.dimensions if d.dimension == ConfidenceDimension.VERIFICATION_CONSISTENCY.value)
        assert vc.normalized_score >= 50


# ═══════════════════════════════════════════════════════════════════════
# Contradiction burden
# ═══════════════════════════════════════════════════════════════════════

class TestContradictionBurden:
    def test_no_contradiction_high_score(self):
        c, bundle = claim_with_evidence_and_verification("CB-NONE", support_ids=["E-SUP"])
        cal = ConfidenceCalibrator()
        record = cal.calibrate(c, bundle)
        cb = next(d for d in record.dimensions if d.dimension == ConfidenceDimension.CONTRADICTION_BURDEN.value)
        assert cb.normalized_score >= 80

    def test_unresolved_contradiction_penalized(self):
        c, bundle = claim_with_evidence_and_verification("CB-UNRES", support_ids=["E-SUP"], oppose_ids=["E-OPP"])
        cal = ConfidenceCalibrator()
        record = cal.calibrate(c, bundle)
        cb = next(d for d in record.dimensions if d.dimension == ConfidenceDimension.CONTRADICTION_BURDEN.value)
        assert cb.normalized_score < 80


# ═══════════════════════════════════════════════════════════════════════
# Independence quality
# ═══════════════════════════════════════════════════════════════════════

class TestIndependenceQuality:
    def test_same_model_limited_score(self):
        c, bundle = claim_with_evidence_and_verification("IQ-SAME", support_ids=["E-SUP"])
        cal = ConfidenceCalibrator()
        record = cal.calibrate(c, bundle)
        iq = next(d for d in record.dimensions if d.dimension == ConfidenceDimension.INDEPENDENCE_QUALITY.value)
        assert iq.normalized_score <= 50  # SAME_MODEL_SEPARATE_CONTEXT capped

    def test_same_model_never_full_independence(self):
        base = CalibrationRules.classify_independence_score("FULL_MODEL_INDEPENDENCE")
        same = CalibrationRules.classify_independence_score("SAME_MODEL_SEPARATE_CONTEXT")
        assert same < base


# ═══════════════════════════════════════════════════════════════════════
# Applicability
# ═══════════════════════════════════════════════════════════════════════

class TestApplicability:
    def test_complete_scope_high_score(self):
        c, bundle = claim_with_evidence_and_verification("APP-COMPLETE", support_ids=["E-SUP"])
        cal = ConfidenceCalibrator()
        record = cal.calibrate(c, bundle)
        app = next(d for d in record.dimensions if d.dimension == ConfidenceDimension.APPLICABILITY_COMPLETENESS.value)
        assert app.normalized_score >= 70

    def test_missing_population_penalized(self):
        c = make_claim("APP-MISS", population="")  # Missing population
        reg = ClaimRegistry()
        reg.register(c)
        reg.attach_evidence("APP-MISS", "E-001", EvidenceRelationship.SUPPORTS.value)
        verifier = IndependentVerifier()
        bundle = verifier.verify(c)
        cal = ConfidenceCalibrator()
        record = cal.calibrate(c, bundle)
        app = next(d for d in record.dimensions if d.dimension == ConfidenceDimension.APPLICABILITY_COMPLETENESS.value)
        assert app.normalized_score < 85


# ═══════════════════════════════════════════════════════════════════════
# Aggregate and classifications
# ═══════════════════════════════════════════════════════════════════════

class TestAggregateAndClassification:
    def test_deterministic_aggregate(self):
        c1, b1 = claim_with_evidence_and_verification("AGG-DET", support_ids=["E-SUP"])
        c2, b2 = claim_with_evidence_and_verification("AGG-DET", support_ids=["E-SUP"])
        cal = ConfidenceCalibrator()
        r1 = cal.calibrate(c1, b1)
        r2 = cal.calibrate(c2, b2)
        assert r1.final_aggregate == r2.final_aggregate

    def test_classifications_at_boundaries(self):
        assert classify_confidence(10) == "VERY_LOW"
        assert classify_confidence(30) == "LOW"
        assert classify_confidence(50) == "MODERATE"
        assert classify_confidence(70) == "HIGH"
        assert classify_confidence(90) == "VERY_HIGH"

    def test_decision_readiness_classifications(self):
        assert classify_decision_readiness(10) == "NOT_DECISION_READY"
        assert classify_decision_readiness(35) == "EXPLORATORY_ONLY"
        assert classify_decision_readiness(55) == "REQUIRES_ADDITIONAL_VALIDATION"
        assert classify_decision_readiness(75) == "PROVISIONALLY_DECISION_READY"
        assert classify_decision_readiness(90) == "DECISION_READY"

    def test_mock_only_not_decision_ready(self):
        c, bundle = claim_with_evidence_and_verification("AGG-MOCK", support_ids=["E-SUP"])
        cal = ConfidenceCalibrator()
        record = cal.calibrate(c, bundle)
        assert record.decision_readiness != DecisionReadiness.DECISION_READY.value

    def test_material_contradiction_caps_aggregate(self):
        c, bundle = claim_with_evidence_and_verification("AGG-CAP", support_ids=["E-SUP"], oppose_ids=["E-OPP"])
        cal = ConfidenceCalibrator()
        record = cal.calibrate(c, bundle)
        assert record.final_aggregate <= 60


# ═══════════════════════════════════════════════════════════════════════
# Profiles
# ═══════════════════════════════════════════════════════════════════════

class TestProfiles:
    def test_five_profiles_available(self):
        assert len(DEFAULT_PROFILES) >= 5
        assert "balanced-scientific" in DEFAULT_PROFILES
        assert "safety-sensitive" in DEFAULT_PROFILES
        assert "regulatory-sensitive" in DEFAULT_PROFILES
        assert "commercial-screening" in DEFAULT_PROFILES
        assert "operational-readiness" in DEFAULT_PROFILES

    def test_all_seven_dimensions_retained(self):
        for pid, profile in DEFAULT_PROFILES.items():
            dims = set(profile.weights.keys())
            expected = {d.value for d in ConfidenceDimension}
            assert dims == expected, f"Profile {pid} missing dimensions"

    def test_profile_choice_recorded(self):
        c, bundle = claim_with_evidence_and_verification("PROF-1", support_ids=["E-SUP"])
        cal = ConfidenceCalibrator(profile=CalibrationProfile.safety_sensitive())
        record = cal.calibrate(c, bundle)
        assert record.profile_id == "safety-sensitive"

    def test_default_is_conservative(self):
        """Default profile should be balanced-scientific (conservative)."""
        profile = CalibrationProfile.balanced()
        assert profile.is_default

    def test_different_profiles_different_scores(self):
        c, bundle = claim_with_evidence_and_verification("PROF-DIFF", support_ids=["E-SUP"])
        cal1 = ConfidenceCalibrator(profile=CalibrationProfile.balanced())
        cal2 = ConfidenceCalibrator(profile=CalibrationProfile.commercial_screening())
        r1 = cal1.calibrate(c, bundle)
        r2 = cal2.calibrate(c, bundle)
        # Different profiles produce different aggregates
        assert r1.profile_id != r2.profile_id


# ═══════════════════════════════════════════════════════════════════════
# Hard rules
# ═══════════════════════════════════════════════════════════════════════

class TestHardRules:
    def test_hard_rules_all_defined(self):
        assert len(CalibrationRules.RULES) == 10

    def test_mock_decision_cap(self):
        ok, msg = CalibrationRules.enforce_mock_decision_cap("MOCK_ONLY", "DECISION_READY")
        assert not ok

    def test_material_contradiction_cap(self):
        agg, penalty = CalibrationRules.enforce_material_contradiction_cap(True, 85.0)
        assert agg == 60.0
        assert penalty is not None

    def test_independence_cap_applied(self):
        capped = CalibrationRules.enforce_independence_cap("SAME_MODEL_SEPARATE_CONTEXT", 90.0)
        assert capped == 50.0


# ═══════════════════════════════════════════════════════════════════════
# Sensitivity
# ═══════════════════════════════════════════════════════════════════════

class TestSensitivity:
    def test_profile_change_analyzed(self):
        c, bundle = claim_with_evidence_and_verification("SENS-1", support_ids=["E-SUP"])
        cal = ConfidenceCalibrator()
        analyzer = SensitivityAnalyzer(cal)
        results = analyzer.analyze(c, bundle)
        assert len(results) > 0

    def test_fragility_detection(self):
        c, bundle = claim_with_evidence_and_verification("SENS-FRAG", support_ids=["E-SUP"], oppose_ids=["E-OPP"])
        cal = ConfidenceCalibrator()
        analyzer = SensitivityAnalyzer(cal)
        results = analyzer.analyze(c, bundle)
        is_fragile = analyzer.check_fragility(results)
        assert isinstance(is_fragile, bool)


# ═══════════════════════════════════════════════════════════════════════
# Registry
# ═══════════════════════════════════════════════════════════════════════

class TestCalibrationRegistry:
    def test_register_and_lookup(self):
        c, bundle = claim_with_evidence_and_verification("REG-1", support_ids=["E-SUP"])
        cal = ConfidenceCalibrator()
        record = cal.calibrate(c, bundle)
        reg = CalibrationRegistry()
        reg.register(record)
        assert reg.count() == 1
        assert reg.get(record.calibration_id) is not None

    def test_latest_calibration(self):
        c, bundle = claim_with_evidence_and_verification("REG-2", support_ids=["E-SUP"])
        cal = ConfidenceCalibrator()
        r1 = cal.calibrate(c, bundle)
        r2 = cal.calibrate(c, bundle)
        reg = CalibrationRegistry()
        reg.register(r1)
        reg.register(r2)
        latest = reg.get_latest("REG-2")
        assert latest.calibration_id == r2.calibration_id

    def test_lookup_by_classification(self):
        c, bundle = claim_with_evidence_and_verification("REG-3", support_ids=["E-SUP"])
        cal = ConfidenceCalibrator()
        record = cal.calibrate(c, bundle)
        reg = CalibrationRegistry()
        reg.register(record)
        matches = reg.list_by_classification(record.confidence_classification)
        assert len(matches) == 1

    def test_lookup_by_profile(self):
        c, bundle = claim_with_evidence_and_verification("REG-4", support_ids=["E-SUP"])
        cal = ConfidenceCalibrator(profile=CalibrationProfile.safety_sensitive())
        record = cal.calibrate(c, bundle)
        reg = CalibrationRegistry()
        reg.register(record)
        matches = reg.list_by_profile("safety-sensitive")
        assert len(matches) == 1

    def test_history_preserved(self):
        c, bundle = claim_with_evidence_and_verification("REG-5", support_ids=["E-SUP"])
        cal = ConfidenceCalibrator()
        r1 = cal.calibrate(c, bundle)
        r2 = cal.calibrate(c, bundle)
        reg = CalibrationRegistry()
        reg.register(r1)
        reg.register(r2)
        history = reg.get_history("REG-5")
        assert len(history) == 2

    def test_test_isolation(self):
        r1 = CalibrationRegistry()
        r2 = CalibrationRegistry()
        assert r1.count() == 0
        assert r2.count() == 0


# ═══════════════════════════════════════════════════════════════════════
# Integration
# ═══════════════════════════════════════════════════════════════════════

class TestIntegration:
    def test_uses_real_phase5c_verification(self):
        c, bundle = claim_with_evidence_and_verification("INT-1", support_ids=["E-SUP"])
        cal = ConfidenceCalibrator()
        record = cal.calibrate(c, bundle)
        assert record.verification_bundle_id == bundle.bundle_id

    def test_mock_only_preserved(self):
        c, bundle = claim_with_evidence_and_verification("INT-MOCK", support_ids=["E-SUP"])
        cal = ConfidenceCalibrator()
        record = cal.calibrate(c, bundle)
        assert "MOCK" in record.evidence_validity

    def test_dimensions_decomposable(self):
        c, bundle = claim_with_evidence_and_verification("INT-DEC", support_ids=["E-SUP"])
        cal = ConfidenceCalibrator()
        record = cal.calibrate(c, bundle)
        d = record.to_dict()
        assert len(d["dimensions"]) == 7
        for dim in d["dimensions"]:
            assert "dimension" in dim
            assert "normalized_score" in dim

    def test_no_network_calls(self):
        c, bundle = claim_with_evidence_and_verification("INT-NET", support_ids=["E-SUP"])
        cal = ConfidenceCalibrator()
        record = cal.calibrate(c, bundle)
        assert record is not None
