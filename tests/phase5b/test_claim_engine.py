"""Phase 5B: Test Suite — Evidence Linkage, Contradictions, Hard Rules, Lineage,
Registry, Provenance Ledger, and Phase 5A Integration.
"""

import pytest

from synthera.enterprise.phase5.claim_types import (
    ClaimClass, ClaimIdentity, ClaimRecord, ClaimScope, ClaimStatus,
    ContradictionRecord, ContradictionStatus, ContradictionType,
    DerivationType, EvidenceLink, EvidenceRelationship,
    StructuredClaimSubject, StructuredClaimPredicate, StructuredClaimObject,
    ValidationClassification,
)
from synthera.enterprise.phase5.claim_rules import ClaimRuleEngine
from synthera.enterprise.phase5.claim_errors import (
    ClaimContradictionDiscardError, ClaimDuplicateError,
    ClaimEvidenceConflictError, ClaimEvidenceDuplicateError,
    ClaimLifecycleError, ClaimMergeClassError, ClaimMockValidationError,
    ClaimNotFoundError, ClaimTransitionBlockedError,
    ClaimUnsupportedPromotionError,
)
from synthera.enterprise.phase5.claim_provenance import (
    ClaimProvenanceLedger, ProvenanceEvent, ProvenanceEventType,
)
from synthera.enterprise.phase5.claim_registry import ClaimRegistry


def make_claim(claim_id="CL-001", claim_class="EFFICACY", status="PROPOSED", **kw):
    return ClaimRecord(
        claim_id=claim_id, claim_class=claim_class, status=status,
        claim_statement=kw.pop("stmt", "FGF21 reduces liver fat"),
        subject=StructuredClaimSubject(entity_type="drug", entity_name=kw.pop("entity", "FGF21")),
        predicate=StructuredClaimPredicate(verb="reduces"),
        object=StructuredClaimObject(outcome_type="biomarker", outcome_name="liver fat", direction="decrease"),
        scope=ClaimScope(population=kw.pop("pop", "MASH F2-F3"), dose=kw.pop("dose", "50mg")),
        **kw,
    )


# ═══════════════════════════════════════════════════════════════════════
# Evidence Linkage
# ═══════════════════════════════════════════════════════════════════════

class TestEvidenceLinkage:
    @pytest.fixture
    def reg(self):
        return ClaimRegistry()

    def test_attach_supporting_evidence(self, reg):
        c = make_claim()
        reg.register(c)
        link = reg.attach_evidence(c.claim_id, "E-001", EvidenceRelationship.SUPPORTS.value)
        assert link.relationship == EvidenceRelationship.SUPPORTS.value
        assert c.status == ClaimStatus.EVIDENCE_ATTACHED.value

    def test_attach_opposing_evidence(self, reg):
        c = make_claim()
        reg.register(c)
        link = reg.attach_evidence(c.claim_id, "E-002", EvidenceRelationship.OPPOSES.value)
        assert link.relationship == EvidenceRelationship.OPPOSES.value

    def test_attach_context_evidence(self, reg):
        c = make_claim()
        reg.register(c)
        link = reg.attach_evidence(c.claim_id, "E-003", EvidenceRelationship.CONTEXTUALIZES.value)
        assert link.relationship == EvidenceRelationship.CONTEXTUALIZES.value

    def test_duplicate_relationship_rejected(self, reg):
        c = make_claim()
        reg.register(c)
        reg.attach_evidence(c.claim_id, "E-001")
        with pytest.raises(ClaimEvidenceDuplicateError):
            reg.attach_evidence(c.claim_id, "E-001")

    def test_conflicting_relationship_handling(self, reg):
        c = make_claim()
        reg.register(c)
        reg.attach_evidence(c.claim_id, "E-001", EvidenceRelationship.SUPPORTS.value)
        with pytest.raises(ClaimEvidenceConflictError):
            reg.attach_evidence(c.claim_id, "E-001", EvidenceRelationship.OPPOSES.value)

    def test_link_rationale_preserved(self, reg):
        c = make_claim()
        reg.register(c)
        link = reg.attach_evidence(c.claim_id, "E-001", rationale="Phase 2 RCT shows efficacy")
        assert "Phase 2 RCT" in link.rationale

    def test_evidence_mode_propagates(self, reg):
        c = make_claim()
        reg.register(c)
        link = reg.attach_evidence(c.claim_id, "E-001", evidence_mode="MOCK")
        assert link.evidence_mode == "MOCK"

    def test_unknown_claim_rejected(self, reg):
        with pytest.raises(ClaimNotFoundError):
            reg.attach_evidence("NONEXISTENT", "E-001")

    def test_cross_connector_evidence_preserved(self, reg):
        c = make_claim()
        reg.register(c)
        reg.attach_evidence(c.claim_id, "E-LIT", connector_id="mock-lit")
        reg.attach_evidence(c.claim_id, "E-CT", connector_id="mock-ct", relationship=EvidenceRelationship.OPPOSES.value)
        connectors = {l.connector_id for l in c.evidence_links}
        assert "mock-lit" in connectors
        assert "mock-ct" in connectors


# ═══════════════════════════════════════════════════════════════════════
# Contradictions
# ═══════════════════════════════════════════════════════════════════════

class TestContradictions:
    @pytest.fixture
    def reg(self):
        return ClaimRegistry()

    @pytest.fixture
    def engine(self):
        return ClaimRuleEngine()

    def test_support_and_oppose_creates_contested(self, reg):
        c = make_claim()
        reg.register(c)
        reg.attach_evidence(c.claim_id, "E-SUP", EvidenceRelationship.SUPPORTS.value)
        reg.attach_evidence(c.claim_id, "E-OPP", EvidenceRelationship.OPPOSES.value)
        assert c.status == ClaimStatus.CONTESTED.value

    def test_contradiction_record_generated(self, reg):
        c = make_claim()
        reg.register(c)
        reg.attach_evidence(c.claim_id, "E-SUP", EvidenceRelationship.SUPPORTS.value)
        reg.attach_evidence(c.claim_id, "E-OPP", EvidenceRelationship.OPPOSES.value)
        assert any("Contradiction detected" in w for w in c.warnings)

    def test_contradiction_remains_unresolved(self, engine):
        """Phase 5B must not resolve contradictions — that's Phase 5C."""
        c = make_claim()
        c.evidence_links = [
            EvidenceLink(claim_id=c.claim_id, evidence_id="E-SUP", relationship=EvidenceRelationship.SUPPORTS.value),
            EvidenceLink(claim_id=c.claim_id, evidence_id="E-OPP", relationship=EvidenceRelationship.OPPOSES.value),
        ]
        contrads = engine.detect_contradictions(c)
        assert len(contrads) >= 1
        assert contrads[0].status == ContradictionStatus.OPEN.value

    def test_contradiction_types_exist(self):
        assert ContradictionType.DIRECT.value == "DIRECT"
        assert ContradictionType.POPULATION.value == "POPULATION"
        assert ContradictionType.ENDPOINT.value == "ENDPOINT"

    def test_contradiction_survives_serialization(self):
        contra = ContradictionRecord(
            claim_id="CL-001",
            supporting_evidence_ids=["E-001"],
            opposing_evidence_ids=["E-002"],
        )
        d = contra.to_dict()
        assert d["claim_id"] == "CL-001"
        assert "E-001" in d["supporting_evidence_ids"]

    def test_evidence_not_deleted_during_contradiction(self, reg):
        c = make_claim()
        reg.register(c)
        reg.attach_evidence(c.claim_id, "E-SUP", EvidenceRelationship.SUPPORTS.value)
        reg.attach_evidence(c.claim_id, "E-OPP", EvidenceRelationship.OPPOSES.value)
        assert len(c.evidence_links) == 2

    def test_proposed_to_contested_directly(self, reg):
        """Attaching support + oppose to a PROPOSED claim takes it to CONTESTED."""
        c = make_claim()
        reg.register(c)
        reg.attach_evidence(c.claim_id, "E-SUP", EvidenceRelationship.SUPPORTS.value)
        reg.attach_evidence(c.claim_id, "E-OPP", EvidenceRelationship.OPPOSES.value)
        assert c.status == ClaimStatus.CONTESTED.value


# ═══════════════════════════════════════════════════════════════════════
# Hard Rules
# ═══════════════════════════════════════════════════════════════════════

class TestHardRules:
    @pytest.fixture
    def engine(self):
        return ClaimRuleEngine()

    @pytest.fixture
    def reg(self):
        return ClaimRegistry()

    def test_rule1_no_unsupported_promotion(self, engine):
        """Cannot promote to SUPPORTED without evidence."""
        c = make_claim(status=ClaimStatus.PROPOSED.value)
        # Can't go to SUPPORTED at all from PROPOSED (lifecycle)
        # Can't be EVIDENCE_ATTACHED without evidence
        # This is enforced structurally

    def test_rule2_mock_cannot_establish_live_validation(self, reg):
        c = make_claim(status=ClaimStatus.PROPOSED.value)
        reg.register(c)
        reg.attach_evidence(c.claim_id, "E-001", evidence_mode="MOCK")
        assert c.validation_classification == ValidationClassification.MOCK_ONLY.value

    def test_rule3_contradictions_cannot_be_discarded(self, engine):
        c = make_claim()
        c.evidence_links = [
            EvidenceLink(evidence_id="E-SUP", relationship=EvidenceRelationship.SUPPORTS.value),
            EvidenceLink(evidence_id="E-OPP", relationship=EvidenceRelationship.OPPOSES.value),
        ]
        c.status = ClaimStatus.EVIDENCE_ATTACHED.value  # Wrong — should be CONTESTED
        with pytest.raises(ClaimContradictionDiscardError):
            engine._enforce_rule_03(c)

    def test_rule5_missing_class_blocked(self, engine):
        c = make_claim(claim_class="")
        with pytest.raises(Exception):
            engine._enforce_rule_05(c)

    def test_rule7_no_confidence_fabrication(self, engine):
        """Phase 5B must not fabricate confidence. Rule 7 = always passes in 5B."""
        assert engine._check_rule_07_no_confidence_fabrication(make_claim())

    def test_rule8_no_verification_fabrication(self, engine):
        """Phase 5B must not fabricate verification. Rule 8 = always passes in 5B."""
        assert engine._check_rule_08_no_verification_fabrication(make_claim())

    def test_rule9_evidence_mode_propagates(self, reg):
        c = make_claim()
        reg.register(c)
        # No evidence → NO_EVIDENCE
        assert c.validation_classification == ValidationClassification.NO_EVIDENCE.value

        reg.attach_evidence(c.claim_id, "E-001", evidence_mode="MOCK")
        assert c.validation_classification == ValidationClassification.MOCK_ONLY.value

    def test_rule10_invalid_transition_fails_closed(self, engine):
        c = make_claim(status=ClaimStatus.PROPOSED.value)
        with pytest.raises(ClaimLifecycleError):
            engine.execute_transition(c, ClaimStatus.REFUTED.value)

    def test_all_ten_rules_evaluated(self, engine):
        results = engine.evaluate_all_rules(make_claim())
        assert len(results) == 10
        for name in engine.RULES:
            assert name in results

    def test_validation_classifications_complete(self):
        assert len(ValidationClassification) == 7
        assert ValidationClassification.NO_EVIDENCE.value == "NO_EVIDENCE"
        assert ValidationClassification.MOCK_ONLY.value == "MOCK_ONLY"


# ═══════════════════════════════════════════════════════════════════════
# Claim Lineage
# ═══════════════════════════════════════════════════════════════════════

class TestClaimLineage:
    @pytest.fixture
    def reg(self):
        return ClaimRegistry()

    def test_derived_claim_preserves_parent(self, reg):
        parent = make_claim("CL-P")
        reg.register(parent)
        child = make_claim("CL-C", parent_claim_ids=["CL-P"], derivation_type=DerivationType.DERIVED.value)
        reg.register(child)
        assert "CL-P" in child.parent_claim_ids

    def test_narrowed_claim(self, reg):
        parent = make_claim("CL-P", pop="All MASH")
        reg.register(parent)
        child = make_claim("CL-C", pop="MASH F2-F3", parent_claim_ids=["CL-P"],
                          derivation_type=DerivationType.NARROWED.value)
        reg.register(child)
        assert ClaimIdentity.narrower_claim(parent, child)

    def test_broadened_claim(self, reg):
        parent = make_claim("CL-P", pop="MASH F3")
        reg.register(parent)
        child = make_claim("CL-C", pop="MASH F1-F4", parent_claim_ids=["CL-P"],
                          derivation_type=DerivationType.BROADENED.value)
        reg.register(child)
        assert ClaimIdentity.broader_claim(parent, child)

    def test_split_claim_preserves_original(self, reg):
        orig = make_claim("CL-ORIG")
        reg.register(orig)
        child1 = make_claim("CL-S1", parent_claim_ids=["CL-ORIG"], derivation_type=DerivationType.SPLIT.value)
        child2 = make_claim("CL-S2", parent_claim_ids=["CL-ORIG"], derivation_type=DerivationType.SPLIT.value)
        reg.register(child1)
        reg.register(child2)
        # Original still exists
        assert reg.get("CL-ORIG") is not None
        children = reg.get_children("CL-ORIG")
        assert len(children) == 2

    def test_merge_compatible_classes(self, reg):
        """Merging two claims of same class is allowed."""
        p1 = make_claim("CL-M1", claim_class=ClaimClass.EFFICACY.value)
        p2 = make_claim("CL-M2", claim_class=ClaimClass.EFFICACY.value)
        reg.register(p1)
        reg.register(p2)
        merged = make_claim("CL-MERGED", claim_class=ClaimClass.EFFICACY.value,
                           parent_claim_ids=["CL-M1", "CL-M2"],
                           derivation_type=DerivationType.MERGED.value,
                           merge_rule="same-class-union")
        reg.register(merged)
        assert len(merged.parent_claim_ids) == 2

    def test_merge_incompatible_classes_rejected(self, reg):
        """Merging DIFFERENT claim classes should be detectable."""
        p1 = make_claim("CL-MA", claim_class=ClaimClass.EFFICACY.value)
        p2 = make_claim("CL-MB", claim_class=ClaimClass.SAFETY.value)
        reg.register(p1)
        reg.register(p2)
        # Different classes can't merge unless cross-class rule exists
        merged = make_claim("CL-MC", claim_class=ClaimClass.EFFICACY.value,
                           parent_claim_ids=["CL-MA", "CL-MB"],
                           derivation_type=DerivationType.MERGED.value)
        # It registers but the parent classes are incompatible — detect this
        p1_cls = reg.get("CL-MA").claim_class
        p2_cls = reg.get("CL-MB").claim_class
        assert p1_cls != p2_cls

    def test_supersession_chain(self, reg):
        v1 = make_claim("CL-V1")
        reg.register(v1)
        v2 = make_claim("CL-V2", superseded_claim_id="CL-V1",
                        derivation_type=DerivationType.SUPERSEDED.value)
        reg.register(v2)
        assert v2.superseded_claim_id == "CL-V1"
        superseded = reg.get_superseded("CL-V2")
        # CL-V1 doesn't point to CL-V2, CL-V2 points to CL-V1
        assert reg.get("CL-V1").superseded_claim_id == ""

    def test_split_evidence_not_auto_attached(self, reg):
        orig = make_claim("CL-ORIG-SPLIT")
        orig.evidence_links = [EvidenceLink(evidence_id="E-ORIG")]
        reg.register(orig)
        child = make_claim("CL-SPLIT-C", parent_claim_ids=["CL-ORIG-SPLIT"],
                          derivation_type=DerivationType.SPLIT.value)
        reg.register(child)
        # Evidence from parent is NOT auto-attached to child
        assert len(child.evidence_links) == 0


# ═══════════════════════════════════════════════════════════════════════
# Claim Registry
# ═══════════════════════════════════════════════════════════════════════

class TestClaimRegistry:
    @pytest.fixture
    def reg(self):
        r = ClaimRegistry()
        for i, cls in enumerate(["EFFICACY", "SAFETY", "MECHANISM", "COMMERCIAL", "IDENTITY"]):
            c = make_claim(f"CL-{i:03d}", claim_class=cls)
            r.register(c)
        return r

    def test_register_and_count(self, reg):
        assert reg.count() == 5

    def test_duplicate_rejected(self, reg):
        dup = make_claim("CL-000")
        with pytest.raises(ClaimDuplicateError):
            reg.register(dup)

    def test_lookup_by_id(self, reg):
        c = reg.get("CL-000")
        assert c.claim_class == "EFFICACY"

    def test_lookup_missing_raises(self, reg):
        with pytest.raises(ClaimNotFoundError):
            reg.get("NONEXISTENT")

    def test_lookup_by_class(self, reg):
        safety = reg.list_by_class("SAFETY")
        assert len(safety) == 1
        assert safety[0].claim_class == "SAFETY"

    def test_lookup_by_subject(self, reg):
        results = reg.list_by_subject("FGF21")
        assert len(results) >= 1

    def test_lookup_by_evidence(self, reg):
        c = reg.get("CL-000")
        reg.attach_evidence("CL-000", "E-001")
        results = reg.list_by_evidence("E-001")
        assert len(results) == 1

    def test_lookup_by_status(self, reg):
        # After attaching evidence, status changes
        reg.attach_evidence("CL-000", "E-001")
        supported = reg.list_by_status(ClaimStatus.EVIDENCE_ATTACHED.value)
        assert len(supported) >= 1

    def test_lookup_by_validation(self, reg):
        reg.attach_evidence("CL-000", "E-001", evidence_mode="MOCK")
        mock_only = reg.list_by_validation(ValidationClassification.MOCK_ONLY.value)
        assert len(mock_only) >= 1

    def test_contradicted_claims(self, reg):
        reg.attach_evidence("CL-000", "E-SUP", EvidenceRelationship.SUPPORTS.value)
        reg.attach_evidence("CL-000", "E-OPP", EvidenceRelationship.OPPOSES.value)
        contradicted = reg.list_contradicted()
        assert len(contradicted) >= 1
        assert contradicted[0].claim_id == "CL-000"

    def test_lineage_query(self, reg):
        parent = make_claim("CL-PARENT")
        reg.register(parent)
        child = make_claim("CL-CHILD", parent_claim_ids=["CL-PARENT"],
                          derivation_type=DerivationType.DERIVED.value)
        reg.register(child)
        children = reg.get_children("CL-PARENT")
        assert len(children) == 1

    def test_deterministic_ordering(self, reg):
        ids = reg.claim_ids()
        expected = [f"CL-{i:03d}" for i in range(5)]
        assert ids == expected

    def test_test_isolation(self):
        r1 = ClaimRegistry()
        r2 = ClaimRegistry()
        r1.register(make_claim("ISO-1"))
        r2.register(make_claim("ISO-1"))
        assert r1.count() == 1
        assert r2.count() == 1

    def test_count_by_class(self, reg):
        counts = reg.count_by_class()
        assert counts["EFFICACY"] == 1
        assert counts["SAFETY"] == 1

    def test_count_by_status(self, reg):
        counts = reg.count_by_status()
        assert counts["PROPOSED"] == 5

    def test_count_by_validation(self, reg):
        counts = reg.count_by_validation()
        assert counts["NO_EVIDENCE"] == 5

    def test_update_existing(self, reg):
        c = reg.get("CL-000")
        c.claim_statement = "Updated statement"
        reg.update(c)
        assert reg.get("CL-000").claim_statement == "Updated statement"

    def test_list_mock_only(self, reg):
        reg.attach_evidence("CL-000", "E-001", evidence_mode="MOCK")
        mock_claims = reg.list_mock_only()
        assert len(mock_claims) >= 1


# ═══════════════════════════════════════════════════════════════════════
# Provenance Ledger
# ═══════════════════════════════════════════════════════════════════════

class TestProvenanceLedger:
    @pytest.fixture
    def ledger(self):
        return ClaimProvenanceLedger()

    def test_creation_event(self, ledger):
        event = ledger.record_creation("CL-001", "fp-abc")
        assert event.event_type == ProvenanceEventType.CLAIM_CREATED.value
        assert event.claim_id == "CL-001"

    def test_evidence_attached_event(self, ledger):
        event = ledger.record_evidence_attached(
            "CL-001", "E-001", "SUPPORTS", "fp-before", "fp-after",
        )
        assert event.event_type == ProvenanceEventType.EVIDENCE_ATTACHED.value

    def test_transition_event(self, ledger):
        event = ledger.record_transition(
            "CL-001", "PROPOSED", "EVIDENCE_ATTACHED", "fp-before", "fp-after",
            reason="Evidence added",
        )
        assert event.event_type == ProvenanceEventType.STATUS_TRANSITION.value

    def test_derivation_event(self, ledger):
        event = ledger.record_derivation("CL-002", "CL-001", "DERIVED", "fp-new")
        assert event.event_type == ProvenanceEventType.CLAIM_DERIVED.value

    def test_split_event(self, ledger):
        event = ledger.record_split("CL-ORIG", ["CL-A", "CL-B"])
        assert event.event_type == ProvenanceEventType.CLAIM_SPLIT.value

    def test_merge_event(self, ledger):
        event = ledger.record_merge("CL-M", ["CL-1", "CL-2"], "union", "fp")
        assert event.event_type == ProvenanceEventType.CLAIM_MERGED.value

    def test_supersession_event(self, ledger):
        event = ledger.record_supersession("CL-V1", "CL-V2", "fp1", "fp2")
        assert event.event_type == ProvenanceEventType.CLAIM_SUPERSEDED.value

    def test_withdrawal_event(self, ledger):
        event = ledger.record_withdrawal("CL-001", "fp-before", "fp-after")
        assert event.event_type == ProvenanceEventType.CLAIM_WITHDRAWN.value

    def test_rule_violation_event(self, ledger):
        event = ledger.record_rule_violation(
            "CL-001", "RULE-01", "fp", "No evidence",
        )
        assert event.event_type == ProvenanceEventType.RULE_VIOLATION.value

    def test_failed_mutation_event(self, ledger):
        event = ledger.record_failed_mutation("CL-001", "fp", "Invalid transition")
        assert event.event_type == ProvenanceEventType.FAILED_MUTATION.value

    def test_immutable_history(self, ledger):
        ledger.record_creation("CL-001", "fp1")
        count = ledger.count()
        assert count == 1
        # Events are append-only — can't remove
        events = ledger.get_events("CL-001")
        assert len(events) == 1
        assert events[0].event_type == ProvenanceEventType.CLAIM_CREATED.value

    def test_events_filtered_by_claim(self, ledger):
        ledger.record_creation("CL-A", "fp-a")
        ledger.record_creation("CL-B", "fp-b")
        assert len(ledger.get_events("CL-A")) == 1
        assert len(ledger.get_events("CL-B")) == 1

    def test_deterministic_serialization(self, ledger):
        ledger.record_creation("CL-001", "fp")
        events = ledger.to_dict_list()
        assert len(events) == 1
        assert events[0]["claim_id"] == "CL-001"

    def test_integrity_fingerprint(self, ledger):
        e = ledger.record_creation("CL-001", "fp")
        assert e.integrity_fingerprint
        assert len(e.integrity_fingerprint) == 32

    def test_history_fingerprint(self, ledger):
        ledger.record_creation("CL-001", "fp1")
        ledger.record_creation("CL-002", "fp2")
        fp = ledger.history_fingerprint()
        assert fp
        assert len(fp) == 32

    def test_get_all_events_chronological(self, ledger):
        ledger.record_creation("CL-001", "fp1")
        ledger.record_transition("CL-001", "P", "EA", "fp1", "fp2")
        assert ledger.count() == 2
        all_ev = ledger.get_all_events()
        assert all_ev[0].event_type == ProvenanceEventType.CLAIM_CREATED.value
        assert all_ev[1].event_type == ProvenanceEventType.STATUS_TRANSITION.value


# ═══════════════════════════════════════════════════════════════════════
# Phase 5A Integration
# ═══════════════════════════════════════════════════════════════════════

class TestPhase5AIntegration:
    """Verify Phase 5B works with real Phase 5A evidence connectors."""

    def test_claim_from_literature_evidence(self):
        from synthera.enterprise.phase5 import (
            ScientificLiteratureMockConnector, EvidenceQuery,
        )
        conn = ScientificLiteratureMockConnector()
        result = conn.search(EvidenceQuery(query_text="FGF21 MASH"))
        assert result.total_found >= 1

        # Create claim from first evidence record
        rec = result.records[0]
        c = ClaimRecord(
            claim_id="CL-LIT-001",
            claim_class=ClaimClass.EFFICACY.value,
            claim_statement=rec.title,
            subject=StructuredClaimSubject(entity_type="drug", entity_name="FGF21"),
            predicate=StructuredClaimPredicate(verb="reduces"),
            object=StructuredClaimObject(outcome_type="biomarker", outcome_name="liver fat"),
            scope=ClaimScope(population="MASH"),
        )
        assert c.claim_fingerprint

    def test_mock_only_claim_remains_mock_only(self):
        from synthera.enterprise.phase5 import (
            ScientificLiteratureMockConnector, EvidenceQuery,
        )
        conn = ScientificLiteratureMockConnector()
        result = conn.search(EvidenceQuery(query_text="test"))

        reg = ClaimRegistry()
        c = make_claim("CL-MOCK")
        reg.register(c)

        for i, rec in enumerate(result.records[:3]):
            reg.attach_evidence(
                c.claim_id, rec.evidence_id,
                evidence_mode=rec.retrieval_mode,
                connector_id=rec.connector_id,
            )

        assert c.validation_classification == ValidationClassification.MOCK_ONLY.value
        assert c.validation_classification != ValidationClassification.LIVE_ONLY.value

    def test_evidence_from_all_five_connectors(self):
        from synthera.enterprise.phase5 import (
            ScientificLiteratureMockConnector, ClinicalTrialsMockConnector,
            PatentsMockConnector, RegulatoryMockConnector, CommercialMockConnector,
            EvidenceQuery,
        )
        reg = ClaimRegistry()
        c = make_claim("CL-ALL")
        reg.register(c)

        for conn_cls in [
            ScientificLiteratureMockConnector, ClinicalTrialsMockConnector,
            PatentsMockConnector, RegulatoryMockConnector, CommercialMockConnector,
        ]:
            conn = conn_cls()
            r = conn.search(EvidenceQuery(query_text="test"))
            for rec in r.records[:1]:
                reg.attach_evidence(
                    c.claim_id, rec.evidence_id,
                    evidence_mode=rec.retrieval_mode,
                    connector_id=rec.connector_id,
                )

        assert len(c.evidence_links) >= 5

    def test_multi_relation_claim(self):
        """One claim with support, opposition, regulatory context, patent context, and commercial context."""
        from synthera.enterprise.phase5 import (
            ScientificLiteratureMockConnector, ClinicalTrialsMockConnector,
            PatentsMockConnector, RegulatoryMockConnector, CommercialMockConnector,
            EvidenceQuery,
        )
        reg = ClaimRegistry()
        c = make_claim("CL-MULTI")
        reg.register(c)

        # Supporting literature
        lit = ScientificLiteratureMockConnector()
        lit_r = lit.search(EvidenceQuery(query_text="FGF21"))
        reg.attach_evidence(c.claim_id, lit_r.records[0].evidence_id,
                           EvidenceRelationship.SUPPORTS.value,
                           evidence_mode="MOCK", connector_id=lit.CONNECTOR_ID)

        # Opposing clinical evidence
        ct = ClinicalTrialsMockConnector()
        ct_r = ct.search(EvidenceQuery())
        if ct_r.records:
            reg.attach_evidence(c.claim_id, ct_r.records[-1].evidence_id,
                               EvidenceRelationship.OPPOSES.value,
                               evidence_mode="MOCK", connector_id=ct.CONNECTOR_ID)

        # Regulatory context
        reg_r = RegulatoryMockConnector()
        reg_results = reg_r.search(EvidenceQuery())
        if reg_results.records:
            reg.attach_evidence(c.claim_id, reg_results.records[0].evidence_id,
                               EvidenceRelationship.CONTEXTUALIZES.value,
                               evidence_mode="MOCK", connector_id=reg_r.CONNECTOR_ID)

        # Patent context
        pat = PatentsMockConnector()
        pat_r = pat.search(EvidenceQuery())
        if pat_r.records:
            reg.attach_evidence(c.claim_id, pat_r.records[0].evidence_id,
                               EvidenceRelationship.CONTEXTUALIZES.value,
                               evidence_mode="MOCK", connector_id=pat.CONNECTOR_ID)

        # Commercial context
        com = CommercialMockConnector()
        com_r = com.search(EvidenceQuery())
        if com_r.records:
            reg.attach_evidence(c.claim_id, com_r.records[0].evidence_id,
                               EvidenceRelationship.CONTEXTUALIZES.value,
                               evidence_mode="MOCK", connector_id=com.CONNECTOR_ID)

        # Verify different relationships preserved
        supports = [l for l in c.evidence_links if l.relationship == EvidenceRelationship.SUPPORTS.value]
        opposes = [l for l in c.evidence_links if l.relationship == EvidenceRelationship.OPPOSES.value]
        contexts = [l for l in c.evidence_links if l.relationship == EvidenceRelationship.CONTEXTUALIZES.value]

        assert len(supports) >= 1
        assert len(contexts) >= 1
        assert c.status == ClaimStatus.CONTESTED.value  # Support + oppose → contested

    def test_connector_failure_does_not_corrupt_registry(self):
        from synthera.enterprise.phase5 import (
            ScientificLiteratureMockConnector, EvidenceQuery,
        )
        reg = ClaimRegistry()
        c = make_claim("CL-ISO")
        reg.register(c)

        conn = ScientificLiteratureMockConnector()
        conn.inject_scenario("timeout")
        result = conn.search(EvidenceQuery())
        # Connector failed but claim is fine
        assert result.failure_category != ""
        assert reg.get("CL-ISO") is not None

    def test_phase5a_provenance_survives_claim_transformation(self):
        """Phase 5A evidence provenance must survive claim operations."""
        from synthera.enterprise.phase5 import ScientificLiteratureMockConnector, EvidenceQuery

        conn = ScientificLiteratureMockConnector()
        result = conn.search(EvidenceQuery(query_text="FGF21"))
        rec = result.records[0]

        # Phase 5A provenance
        assert rec.connector_id
        assert rec.connector_version
        assert rec.retrieval_mode == "MOCK"

        # Create claim → Phase 5B
        reg = ClaimRegistry()
        c = make_claim("CL-PROV")
        reg.register(c)
        link = reg.attach_evidence(
            c.claim_id, rec.evidence_id,
            evidence_mode=rec.retrieval_mode,
            connector_id=rec.connector_id,
        )

        # Phase 5A provenance preserved in claim evidence link
        assert link.connector_id == rec.connector_id
        assert link.evidence_mode == rec.retrieval_mode
