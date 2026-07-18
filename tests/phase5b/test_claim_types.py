"""Phase 5B: Test Suite — Claim Types, Identity, and Lifecycle.

Covers: 10 claim classes, ClaimRecord creation/serialization,
ClaimIdentity (deterministic identity rules), ClaimStatus lifecycle
(valid/invalid/admin transitions, transition events).
"""

import pytest

from synthera.enterprise.phase5.claim_types import (
    ClaimClass, ClaimIdentity, ClaimRecord, ClaimScope, ClaimStatus,
    DerivationType, EvidenceLink, EvidenceRelationship,
    StructuredClaimSubject, StructuredClaimPredicate, StructuredClaimObject,
    ValidationClassification,
)
from synthera.enterprise.phase5.claim_rules import ClaimRuleEngine, TransitionEvent
from synthera.enterprise.phase5.claim_errors import (
    ClaimLifecycleError, ClaimTransitionBlockedError,
    ClaimMissingClassError, ClaimUnsupportedPromotionError,
)


# ═══════════════════════════════════════════════════════════════════════
# Helpers
# ═══════════════════════════════════════════════════════════════════════

def make_claim(claim_id="CL-001", claim_class="EFFICACY", status="PROPOSED", **kw):
    return ClaimRecord(
        claim_id=claim_id, claim_class=claim_class, status=status,
        claim_statement=kw.pop("claim_statement", "FGF21 reduces liver fat"),
        subject=StructuredClaimSubject(entity_type="drug", entity_name=kw.pop("entity", "FGF21")),
        predicate=StructuredClaimPredicate(verb="reduces"),
        object=StructuredClaimObject(outcome_type="biomarker", outcome_name="liver fat", direction="decrease"),
        scope=ClaimScope(population=kw.pop("population", "MASH F2-F3"), dose=kw.pop("dose", "50mg")),
        **kw,
    )


# ═══════════════════════════════════════════════════════════════════════
# Claim classes
# ═══════════════════════════════════════════════════════════════════════

class TestClaimClasses:
    def test_all_ten_classes_exist(self):
        assert len(ClaimClass) == 10
        classes = {c.value for c in ClaimClass}
        expected = {"IDENTITY", "MECHANISM", "ASSOCIATION", "EFFICACY",
                    "SAFETY", "CLINICAL_DEVELOPMENT", "REGULATORY",
                    "INTELLECTUAL_PROPERTY", "COMMERCIAL", "OPERATIONAL"}
        assert classes == expected

    def test_each_class_instantiates(self):
        for c in ClaimClass:
            claim = make_claim(claim_class=c.value)
            assert claim.claim_class == c.value

    def test_invalid_class_rejected(self):
        with pytest.raises(ClaimMissingClassError):
            engine = ClaimRuleEngine()
            claim = make_claim(claim_class="")
            engine._enforce_rule_05(claim)

    def test_serialization_preserves_class(self):
        claim = make_claim(claim_class=ClaimClass.MECHANISM.value)
        d = claim.to_dict()
        assert d["claim_class"] == "MECHANISM"


# ═══════════════════════════════════════════════════════════════════════
# ClaimRecord
# ═══════════════════════════════════════════════════════════════════════

class TestClaimRecord:
    def test_default_status_is_proposed(self):
        c = ClaimRecord(claim_class=ClaimClass.IDENTITY.value)
        assert c.status == ClaimStatus.PROPOSED.value

    def test_default_validation_is_no_evidence(self):
        c = ClaimRecord(claim_class=ClaimClass.IDENTITY.value)
        assert c.validation_classification == ValidationClassification.NO_EVIDENCE.value

    def test_fingerprints_generated(self):
        c = make_claim()
        assert c.claim_fingerprint
        assert c.record_fingerprint
        assert len(c.claim_fingerprint) == 32
        assert len(c.record_fingerprint) == 32

    def test_claim_fingerprint_changes_with_scope(self):
        c1 = make_claim(population="MASH F2-F3")
        c2 = make_claim(population="MASH F4")
        assert c1.claim_fingerprint != c2.claim_fingerprint

    def test_record_fingerprint_changes_with_evidence(self):
        c1 = make_claim()
        c2 = make_claim()
        c2.evidence_links.append(EvidenceLink(evidence_id="E-001"))
        c2.recalculate_fingerprints()
        assert c1.record_fingerprint != c2.record_fingerprint
        # But same conceptual claim
        assert c1.claim_fingerprint == c2.claim_fingerprint

    def test_serialization_complete(self):
        c = make_claim()
        d = c.to_dict()
        assert d["claim_id"] == "CL-001"
        assert d["claim_class"] == "EFFICACY"
        assert d["subject"]["entity_name"] == "FGF21"
        assert d["scope"]["population"] == "MASH F2-F3"

    def test_version_starts_at_1(self):
        c = make_claim()
        assert c.version == 1

    def test_secondary_tags(self):
        c = make_claim(secondary_tags=["metabolic", "liver"])
        assert "metabolic" in c.secondary_tags


# ═══════════════════════════════════════════════════════════════════════
# Claim identity
# ═══════════════════════════════════════════════════════════════════════

class TestClaimIdentity:
    def test_same_conceptual_claim(self):
        a = make_claim()
        b = make_claim()
        assert ClaimIdentity.same_conceptual_claim(a, b)

    def test_same_statement_different_formatting(self):
        a = make_claim(claim_statement="FGF21 reduces liver fat")
        b = make_claim(claim_statement="FGF21 reduces  liver fat")
        assert ClaimIdentity.same_statement_different_formatting(a, b)

    def test_different_population_different_identity(self):
        a = make_claim(population="MASH F2-F3")
        b = make_claim(population="MASH F4")
        assert a.claim_fingerprint != b.claim_fingerprint

    def test_different_dose_different_identity(self):
        a = make_claim(dose="50mg")
        b = make_claim(dose="100mg")
        assert a.claim_fingerprint != b.claim_fingerprint

    def test_different_endpoint_different_identity(self):
        a = make_claim()
        b = make_claim()
        b.object = StructuredClaimObject(outcome_type="endpoint", outcome_name="fibrosis", direction="decrease")
        b.recalculate_fingerprints()
        assert a.claim_fingerprint != b.claim_fingerprint

    def test_new_evidence_same_claim_identity(self):
        a = make_claim()
        b = make_claim()
        b.evidence_links.append(EvidenceLink(evidence_id="E-001"))
        b.recalculate_fingerprints()
        assert ClaimIdentity.new_evidence_same_claim(a, b)

    def test_revised_claim_text_changes_identity(self):
        a = make_claim(claim_statement="FGF21 reduces liver fat")
        b = make_claim(claim_statement="FGF21 resolves NASH")
        assert ClaimIdentity.revised_claim_text(a, b)

    def test_identity_not_free_text_hash_only(self):
        """Claim identity uses structured fields, not just free text."""
        a = make_claim(claim_statement="Same thing", entity="DrugA", population="Adult")
        b = make_claim(claim_statement="Same thing", entity="DrugB", population="Adult")
        # Different subjects → different identity even with same text
        assert a.claim_fingerprint != b.claim_fingerprint


# ═══════════════════════════════════════════════════════════════════════
# Claim lifecycle
# ═══════════════════════════════════════════════════════════════════════

class TestClaimLifecycle:
    @pytest.fixture
    def engine(self):
        return ClaimRuleEngine()

    def test_valid_transition_proposed_to_evidence_attached(self, engine):
        c = make_claim(status=ClaimStatus.PROPOSED.value)
        event = engine.execute_transition(c, ClaimStatus.EVIDENCE_ATTACHED.value, "test")
        assert c.status == ClaimStatus.EVIDENCE_ATTACHED.value
        assert event.prior_status == ClaimStatus.PROPOSED.value

    def test_valid_transition_proposed_to_withdrawn(self, engine):
        c = make_claim(status=ClaimStatus.PROPOSED.value)
        engine.execute_transition(c, ClaimStatus.WITHDRAWN.value, "test")
        assert c.status == ClaimStatus.WITHDRAWN.value

    def test_invalid_transition_proposed_to_supported_blocked(self, engine):
        c = make_claim(status=ClaimStatus.PROPOSED.value)
        # PROPOSED → SUPPORTED is not in any allowed path (standard or admin)
        with pytest.raises(ClaimLifecycleError):
            engine.execute_transition(c, ClaimStatus.SUPPORTED.value, "test")

    def test_admin_can_promote_to_supported(self, engine):
        c = make_claim(status=ClaimStatus.EVIDENCE_ATTACHED.value)
        c.evidence_links.append(EvidenceLink(evidence_id="E-001"))
        event = engine.execute_transition(
            c, ClaimStatus.SUPPORTED.value, "admin promotion",
            administrative=True,
        )
        assert c.status == ClaimStatus.SUPPORTED.value

    def test_normal_code_cannot_promote_to_refuted(self, engine):
        c = make_claim(status=ClaimStatus.EVIDENCE_ATTACHED.value)
        c.evidence_links.append(EvidenceLink(evidence_id="E-001"))
        with pytest.raises(ClaimTransitionBlockedError):
            engine.execute_transition(c, ClaimStatus.REFUTED.value, "test")

    def test_transition_event_preserves_metadata(self, engine):
        c = make_claim(status=ClaimStatus.PROPOSED.value)
        event = engine.execute_transition(
            c, ClaimStatus.EVIDENCE_ATTACHED.value,
            reason="Evidence added", actor="test-agent",
            evidence_added=["E-001"],
        )
        assert event.reason == "Evidence added"
        assert event.actor == "test-agent"
        assert "E-001" in event.evidence_added

    def test_invalid_transition_leaves_claim_unchanged(self, engine):
        c = make_claim(status=ClaimStatus.PROPOSED.value)
        orig_status = c.status
        try:
            engine.execute_transition(c, ClaimStatus.SUPPORTED.value, "test")
        except (ClaimLifecycleError, ClaimTransitionBlockedError):
            pass
        assert c.status == orig_status

    def test_same_status_transition_is_noop(self, engine):
        c = make_claim(status=ClaimStatus.PROPOSED.value)
        event = engine.execute_transition(c, ClaimStatus.PROPOSED.value, "no-op")
        assert c.status == ClaimStatus.PROPOSED.value

    def test_invalid_status_raises(self, engine):
        c = make_claim(status=ClaimStatus.PROPOSED.value)
        with pytest.raises(ClaimLifecycleError):
            engine.execute_transition(c, "NOT_A_REAL_STATUS", "test")

    def test_superseded_terminal(self, engine):
        c = make_claim(status=ClaimStatus.EVIDENCE_ATTACHED.value)
        c.evidence_links.append(EvidenceLink(evidence_id="E-001"))
        engine.execute_transition(c, ClaimStatus.SUPERSEDED.value, "superseded")
        assert c.status == ClaimStatus.SUPERSEDED.value
        # Superseded cannot transition further
        with pytest.raises(ClaimLifecycleError):
            engine.execute_transition(c, ClaimStatus.PROPOSED.value, "try")

    def test_withdrawn_terminal(self, engine):
        c = make_claim(status=ClaimStatus.PROPOSED.value)
        engine.execute_transition(c, ClaimStatus.WITHDRAWN.value, "withdrawn")
        assert c.status == ClaimStatus.WITHDRAWN.value

    def test_all_statuses_enumerated(self):
        assert len(ClaimStatus) == 9
        statuses = {s.value for s in ClaimStatus}
        assert "PROPOSED" in statuses
        assert "EVIDENCE_ATTACHED" in statuses
        assert "CONTESTED" in statuses
        assert "UNRESOLVED" in statuses
        assert "SUPPORTED" in statuses
        assert "REFUTED" in statuses
        assert "SUPERSEDED" in statuses
        assert "WITHDRAWN" in statuses
        assert "INVALID" in statuses
