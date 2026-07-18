"""Phase 3a: Routing Matrix Hardening Tests — Track A.

Tests cover:
- All 27 rules matched (at least one test per direction)
- Missing required attributes → rejected
- Prohibited conditions → rejected
- Low confidence → rejected
- Exact duplicate detection
- Semantic duplicate detection
- Distinct refinement (same target, different action)
- Competing hypotheses preserved (not collapsed)
- Rule revision persistence
- Deterministic matching (same input → same output)
- Coverage map returns correct counts
- Diagnostics return rejection reasons
"""

from __future__ import annotations

import pytest

from synthera.enterprise.findings.finding_types import (
    FindingNode, FindingNodeType, ConfidenceClass, ScientificStatus,
    AuthorizationStatus,
)
from synthera.enterprise.findings.engine_adapters import (
    Engine,
)
from synthera.enterprise.findings.scientific_router import (
    ScientificRouter, RouteCandidate, RoutingRule, RouteDiagnostic,
    DEFAULT_ROUTING_RULES,
)
from synthera.enterprise.findings.duplicate_detector import (
    DuplicateDetector, SimilarityClass, SimilarityResult,
)

MISSION_ID = "PHASE3A-TEST-001"


# ═══════════════════════════════════════════════════════════════════════
# Helpers
# ═══════════════════════════════════════════════════════════════════════

def _make_finding(
    node_type: FindingNodeType = FindingNodeType.FINDING,
    confidence: str = ConfidenceClass.MODERATE.value,
    **overrides,
) -> FindingNode:
    """Create a test finding with defaults that allow matching."""
    defaults: dict = {
        "mission_id": MISSION_ID,
        "node_type": node_type,
        "title": "Test Finding",
        "description": "A test finding for Phase 3a qualification.",
        "source_team": "BIOLOGY",
        "evidence_quality": "MODERATE_QUALITY_SINGLE_SOURCE",
        "confidence_classification": confidence,
        "scientific_status": ScientificStatus.OBSERVED.value,
    }
    defaults.update(overrides)
    return FindingNode(**defaults)


# ═══════════════════════════════════════════════════════════════════════
# 1. Rule Coverage Map Tests (A4)
# ═══════════════════════════════════════════════════════════════════════

class TestRuleCoverageMap:
    """Verify all 27 rules and 9-direction coverage."""

    def test_all_27_rules_loaded(self):
        """Verify exactly 27 rules are loaded by default."""
        router = ScientificRouter(mission_id=MISSION_ID)
        assert len(router.rules) == 27, f"Expected 27 rules, got {len(router.rules)}"

    def test_coverage_map_has_9_directions(self):
        """Coverage map must contain all 9 engine→engine directions."""
        router = ScientificRouter(mission_id=MISSION_ID)
        cov = router.get_rule_coverage_map()
        expected_directions = {
            "EVIDENCE→MECHANISM", "EVIDENCE→ASSET", "EVIDENCE→EVIDENCE",
            "MECHANISM→EVIDENCE", "MECHANISM→ASSET", "MECHANISM→MECHANISM",
            "ASSET→EVIDENCE", "ASSET→MECHANISM", "ASSET→ASSET",
        }
        assert set(cov.keys()) == expected_directions, (
            f"Expected 9 directions, got {set(cov.keys())}"
        )

    def test_each_direction_has_at_least_3_rules(self):
        """Each of the 9 directions must have at least 3 rules."""
        router = ScientificRouter(mission_id=MISSION_ID)
        cov = router.get_rule_coverage_map()
        for direction, rules in cov.items():
            assert len(rules) >= 3, (
                f"Direction '{direction}' has only {len(rules)} rule(s), need >= 3"
            )

    def test_coverage_map_is_deterministic(self):
        """Same router config → same coverage map."""
        r1 = ScientificRouter(mission_id=MISSION_ID)
        r2 = ScientificRouter(mission_id=MISSION_ID)
        assert r1.get_rule_coverage_map() == r2.get_rule_coverage_map()

    def test_all_action_types_match_target_engine(self):
        """Every rule's action_type must be supported by its target engine adapter."""
        from synthera.enterprise.findings.engine_adapters import get_adapter
        for rule in DEFAULT_ROUTING_RULES:
            adapter = get_adapter(rule.target_engine)
            assert adapter.supports_action(rule.action_type), (
                f"Rule {rule.rule_id}: action '{rule.action_type}' not supported "
                f"by '{rule.target_engine}' adapter"
            )


# ═══════════════════════════════════════════════════════════════════════
# 2. All 27 Rules Matched (at least one test per direction) (A1)
# ═══════════════════════════════════════════════════════════════════════

class TestEvidenceToEvidence:
    """EVIDENCE → EVIDENCE: 3 rules."""

    def test_r_e2e_001_matches_finding(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(node_type=FindingNodeType.FINDING)
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        matched = [c for c in candidates if c.rule_id == "R_E2E_001"]
        assert len(matched) >= 1

    def test_r_e2e_002_matches_published_evidence(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(node_type=FindingNodeType.PUBLISHED_EVIDENCE)
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        matched = [c for c in candidates if c.rule_id == "R_E2E_002"]
        assert len(matched) >= 1

    def test_r_e2e_003_matches_contradiction(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.CONTRADICTION,
            confidence=ConfidenceClass.LOW.value,
        )
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        matched = [c for c in candidates if c.rule_id == "R_E2E_003"]
        assert len(matched) >= 1


class TestEvidenceToMechanism:
    """EVIDENCE → MECHANISM: 3 rules."""

    def test_r_e2m_001_matches_finding(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(node_type=FindingNodeType.FINDING)
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        matched = [c for c in candidates if c.rule_id == "R_E2M_001"]
        assert len(matched) >= 1

    def test_r_e2m_002_matches_with_populations(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.PUBLISHED_EVIDENCE,
            affected_populations=["CYP2D6_poor_metabolizers"],
        )
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        matched = [c for c in candidates if c.rule_id == "R_E2M_002"]
        assert len(matched) >= 1

    def test_r_e2m_003_matches_contradiction(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.CONTRADICTION,
            confidence=ConfidenceClass.LOW.value,
            contradiction_ids=["C001", "C002"],
        )
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        matched = [c for c in candidates if c.rule_id == "R_E2M_003"]
        assert len(matched) >= 1


class TestEvidenceToAsset:
    """EVIDENCE → ASSET: 3 rules."""

    def test_r_e2a_001_matches_causal_model(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.CAUSAL_MODEL,
            confidence=ConfidenceClass.HIGH.value,
            scientific_status=ScientificStatus.VALIDATED.value,
        )
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        matched = [c for c in candidates if c.rule_id == "R_E2A_001"]
        assert len(matched) >= 1

    def test_r_e2a_002_matches_published_evidence(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(node_type=FindingNodeType.PUBLISHED_EVIDENCE)
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        matched = [c for c in candidates if c.rule_id == "R_E2A_002"]
        assert len(matched) >= 1

    def test_r_e2a_003_matches_ip_condition(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(node_type=FindingNodeType.IP_CONDITION)
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        matched = [c for c in candidates if c.rule_id == "R_E2A_003"]
        assert len(matched) >= 1


class TestMechanismToEvidence:
    """MECHANISM → EVIDENCE: 3 rules."""

    def test_r_m2e_001_matches_hypothesis(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.HYPOTHESIS,
            confidence=ConfidenceClass.LOW.value,
        )
        candidates = router.match_routes(finding, Engine.MECHANISM)
        matched = [c for c in candidates if c.rule_id == "R_M2E_001"]
        assert len(matched) >= 1

    def test_r_m2e_002_matches_causal_model(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(node_type=FindingNodeType.CAUSAL_MODEL)
        candidates = router.match_routes(finding, Engine.MECHANISM)
        matched = [c for c in candidates if c.rule_id == "R_M2E_002"]
        assert len(matched) >= 1

    def test_r_m2e_003_matches_finding(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(node_type=FindingNodeType.FINDING)
        candidates = router.match_routes(finding, Engine.MECHANISM)
        matched = [c for c in candidates if c.rule_id == "R_M2E_003"]
        assert len(matched) >= 1


class TestMechanismToMechanism:
    """MECHANISM → MECHANISM: 3 rules."""

    def test_r_m2m_001_matches_validated_causal_model(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.CAUSAL_MODEL,
            confidence=ConfidenceClass.HIGH.value,
            scientific_status=ScientificStatus.VALIDATED.value,
        )
        candidates = router.match_routes(finding, Engine.MECHANISM)
        matched = [c for c in candidates if c.rule_id == "R_M2M_001"]
        assert len(matched) >= 1

    def test_r_m2m_002_matches_finding(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(node_type=FindingNodeType.FINDING)
        candidates = router.match_routes(finding, Engine.MECHANISM)
        matched = [c for c in candidates if c.rule_id == "R_M2M_002"]
        assert len(matched) >= 1

    def test_r_m2m_003_matches_causal_model(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.CAUSAL_MODEL,
            confidence=ConfidenceClass.LOW.value,
        )
        candidates = router.match_routes(finding, Engine.MECHANISM)
        matched = [c for c in candidates if c.rule_id == "R_M2M_003"]
        assert len(matched) >= 1


class TestMechanismToAsset:
    """MECHANISM → ASSET: 3 rules."""

    def test_r_m2a_001_matches_validated_causal_model(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.CAUSAL_MODEL,
            confidence=ConfidenceClass.HIGH.value,
            scientific_status=ScientificStatus.VALIDATED.value,
        )
        candidates = router.match_routes(finding, Engine.MECHANISM)
        matched = [c for c in candidates if c.rule_id == "R_M2A_001"]
        assert len(matched) >= 1

    def test_r_m2a_002_matches_treatment_escape(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(node_type=FindingNodeType.TREATMENT_ESCAPE)
        candidates = router.match_routes(finding, Engine.MECHANISM)
        matched = [c for c in candidates if c.rule_id == "R_M2A_002"]
        assert len(matched) >= 1

    def test_r_m2a_003_matches_partially_validated(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.CAUSAL_MODEL,
            confidence=ConfidenceClass.HIGH.value,
            scientific_status=ScientificStatus.PARTIALLY_VALIDATED.value,
        )
        candidates = router.match_routes(finding, Engine.MECHANISM)
        matched = [c for c in candidates if c.rule_id == "R_M2A_003"]
        assert len(matched) >= 1


class TestAssetToEvidence:
    """ASSET → EVIDENCE: 3 rules."""

    def test_r_a2e_001_matches_asset_formation(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(node_type=FindingNodeType.ASSET_FORMATION_OPPORTUNITY)
        candidates = router.match_routes(finding, Engine.ASSET)
        matched = [c for c in candidates if c.rule_id == "R_A2E_001"]
        assert len(matched) >= 1

    def test_r_a2e_002_matches_owned_asset(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(node_type=FindingNodeType.OWNED_ASSET)
        candidates = router.match_routes(finding, Engine.ASSET)
        matched = [c for c in candidates if c.rule_id == "R_A2E_002"]
        assert len(matched) >= 1

    def test_r_a2e_003_matches_commercial_hypothesis(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(node_type=FindingNodeType.COMMERCIAL_HYPOTHESIS)
        candidates = router.match_routes(finding, Engine.ASSET)
        matched = [c for c in candidates if c.rule_id == "R_A2E_003"]
        assert len(matched) >= 1


class TestAssetToMechanism:
    """ASSET → MECHANISM: 3 rules."""

    def test_r_a2m_001_matches_owned_asset(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.OWNED_ASSET,
            confidence=ConfidenceClass.LOW.value,
        )
        candidates = router.match_routes(finding, Engine.ASSET)
        matched = [c for c in candidates if c.rule_id == "R_A2M_001"]
        assert len(matched) >= 1

    def test_r_a2m_002_matches_intervention_concept(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(node_type=FindingNodeType.INTERVENTION_CONCEPT)
        candidates = router.match_routes(finding, Engine.ASSET)
        matched = [c for c in candidates if c.rule_id == "R_A2M_002"]
        assert len(matched) >= 1

    def test_r_a2m_003_matches_asset_formation(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(node_type=FindingNodeType.ASSET_FORMATION_OPPORTUNITY)
        candidates = router.match_routes(finding, Engine.ASSET)
        matched = [c for c in candidates if c.rule_id == "R_A2M_003"]
        assert len(matched) >= 1


class TestAssetToAsset:
    """ASSET → ASSET: 3 rules."""

    def test_r_a2a_001_matches_intervention_concept(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(node_type=FindingNodeType.INTERVENTION_CONCEPT)
        candidates = router.match_routes(finding, Engine.ASSET)
        matched = [c for c in candidates if c.rule_id == "R_A2A_001"]
        assert len(matched) >= 1

    def test_r_a2a_002_matches_asset_formation(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(node_type=FindingNodeType.ASSET_FORMATION_OPPORTUNITY)
        candidates = router.match_routes(finding, Engine.ASSET)
        matched = [c for c in candidates if c.rule_id == "R_A2A_002"]
        assert len(matched) >= 1

    def test_r_a2a_003_matches_commercial_hypothesis(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(node_type=FindingNodeType.COMMERCIAL_HYPOTHESIS)
        candidates = router.match_routes(finding, Engine.ASSET)
        matched = [c for c in candidates if c.rule_id == "R_A2A_003"]
        assert len(matched) >= 1


# ═══════════════════════════════════════════════════════════════════════
# 3. Rejection Tests (A1)
# ═══════════════════════════════════════════════════════════════════════

class TestRejectionReasons:
    """Verify findings are rejected for the right reasons."""

    def test_missing_required_attribute_rejected(self):
        """R_E2M_002 requires affected_populations; missing → rejected."""
        router = ScientificRouter(mission_id=MISSION_ID)
        # Published evidence WITHOUT affected_populations
        finding = _make_finding(
            node_type=FindingNodeType.PUBLISHED_EVIDENCE,
            affected_populations=[],  # empty, so __not_empty__ check fails
        )
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        matched = [c for c in candidates if c.rule_id == "R_E2M_002"]
        assert len(matched) == 0, "R_E2M_002 should NOT match without affected_populations"

    def test_prohibited_condition_rejected(self):
        """Test that prohibited conditions cause rejection."""
        router = ScientificRouter(mission_id=MISSION_ID)
        # Add a rule with prohibited conditions to test
        router.rules.append(RoutingRule(
            rule_id="R_TEST_PROHIBITED",
            source_engine=Engine.EVIDENCE,
            target_engine=Engine.EVIDENCE,
            canonical_finding_types=["FINDING"],
            prohibited_conditions={"scientific_status": "FALSIFIED"},
            action_type="TARGET_VALIDATION_SEARCH",
        ))
        finding = _make_finding(
            node_type=FindingNodeType.FINDING,
            scientific_status=ScientificStatus.FALSIFIED.value,
        )
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        matched = [c for c in candidates if c.rule_id == "R_TEST_PROHIBITED"]
        assert len(matched) == 0, "Should be rejected due to prohibited FALSIFIED status"

    def test_low_confidence_rejected(self):
        """R_E2A_001 requires HIGH confidence; LOW → rejected."""
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.CAUSAL_MODEL,
            confidence=ConfidenceClass.LOW.value,
            scientific_status=ScientificStatus.VALIDATED.value,
        )
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        matched = [c for c in candidates if c.rule_id == "R_E2A_001"]
        assert len(matched) == 0, "R_E2A_001 should NOT match with LOW confidence"

    def test_insufficient_evidence_rejected(self):
        """Confidence below minimum → rejected."""
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.CAUSAL_MODEL,
            confidence=ConfidenceClass.INSUFFICIENT_EVIDENCE.value,
            scientific_status=ScientificStatus.VALIDATED.value,
        )
        candidates = router.match_routes(finding, Engine.MECHANISM)
        matched = [c for c in candidates if c.rule_id == "R_M2A_001"]
        assert len(matched) == 0, "R_M2A_001 should NOT match with INSUFFICIENT_EVIDENCE"

    def test_wrong_source_engine_rejected(self):
        """Rules for MECHANISM should not match EVIDENCE source."""
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.CAUSAL_MODEL,
            confidence=ConfidenceClass.HIGH.value,
            scientific_status=ScientificStatus.VALIDATED.value,
        )
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        matched = [c for c in candidates if c.rule_id == "R_M2A_001"]
        assert len(matched) == 0, "MECHANISM→ASSET rule should NOT match EVIDENCE source"


# ═══════════════════════════════════════════════════════════════════════
# 4. Duplicate Detection Tests (A2)
# ═══════════════════════════════════════════════════════════════════════

class TestDuplicateDetection:
    """Exact and approximate duplicate detection."""

    def test_exact_duplicate_rejected(self):
        """Same fingerprint twice → rejected."""
        dd = DuplicateDetector()
        ok1, k1, fp1 = dd.check_and_record(
            target_engine=Engine.MECHANISM,
            normalized_subject="target X",
            action_type="CAUSAL_DIRECTION_TEST",
            structured_parameters={"p": 1},
            evidence_references=["E1"],
        )
        assert ok1 is True

        ok2, k2, fp2 = dd.check_and_record(
            target_engine=Engine.MECHANISM,
            normalized_subject="target X",
            action_type="CAUSAL_DIRECTION_TEST",
            structured_parameters={"p": 1},
            evidence_references=["E1"],
        )
        assert ok2 is False, "Exact duplicate should be rejected"
        assert fp1 == fp2

    def test_distinct_actions_allowed(self):
        """Same subject, different action → allowed (not collapsed)."""
        dd = DuplicateDetector(
            max_exact_operation_repeats=1,
            max_distinct_operations_per_subject=10,
        )
        ok1, _, _ = dd.check_and_record(
            target_engine=Engine.MECHANISM,
            normalized_subject="target X",
            action_type="CAUSAL_DIRECTION_TEST",
            structured_parameters={"p": 1},
            evidence_references=["E1"],
        )
        assert ok1 is True

        ok2, _, _ = dd.check_and_record(
            target_engine=Engine.MECHANISM,
            normalized_subject="target X",
            action_type="PATHWAY_DEPENDENCY_MAP",  # different action
            structured_parameters={"p": 2},
            evidence_references=["E2"],
        )
        assert ok2 is True, "Different action on same subject should be allowed"


# ═══════════════════════════════════════════════════════════════════════
# 5. Semantic Similarity Classification Tests (A2, A3)
# ═══════════════════════════════════════════════════════════════════════

class TestSemanticClassification:
    """Semantic-equivalence classification via classify_similarity()."""

    def test_exact_duplicate_detection(self):
        """Two identical hypotheses → EXACT_DUPLICATE."""
        dd = DuplicateDetector()
        h1 = {
            "hypothesis_id": "H1",
            "target_engine": Engine.MECHANISM,
            "normalized_subject": "target X",
            "action_type": "CAUSAL_DIRECTION_TEST",
            "structured_parameters": {"p": 1},
            "evidence_references": ["E1"],
            "title": "Test hypothesis",
        }
        h2 = {
            "hypothesis_id": "H2",
            "target_engine": Engine.MECHANISM,
            "normalized_subject": "target X",
            "action_type": "CAUSAL_DIRECTION_TEST",
            "structured_parameters": {"p": 1},
            "evidence_references": ["E1"],
            "title": "Test hypothesis",
        }
        result = dd.classify_similarity(h1, h2)
        assert result.classification == SimilarityClass.EXACT_DUPLICATE, (
            f"Expected EXACT_DUPLICATE, got {result.classification}"
        )
        assert result.confidence == 1.0
        assert result.reason != ""
        assert len(result.compared_ids) == 2

    def test_semantic_duplicate_detection(self):
        """Same target/action with high overlap → SEMANTIC_DUPLICATE."""
        dd = DuplicateDetector()
        h1 = {
            "hypothesis_id": "H1",
            "target_engine": Engine.MECHANISM,
            "normalized_subject": "target X",
            "action_type": "CAUSAL_DIRECTION_TEST",
            "structured_parameters": {"p": 1, "q": 2},
            "evidence_references": ["E1", "E2"],
            "title": "Test A",
        }
        h2 = {
            "hypothesis_id": "H2",
            "target_engine": Engine.MECHANISM,
            "normalized_subject": "target X",
            "action_type": "CAUSAL_DIRECTION_TEST",
            "structured_parameters": {"p": 1, "q": 2, "r": 3},  # extra param
            "evidence_references": ["E1", "E2", "E3"],  # extra evidence
            "title": "Test B",
        }
        result = dd.classify_similarity(h1, h2)
        assert result.classification == SimilarityClass.SEMANTIC_DUPLICATE, (
            f"Expected SEMANTIC_DUPLICATE, got {result.classification}"
        )
        assert result.confidence > 0.5

    def test_distinct_refinement(self):
        """Same target, different action → DISTINCT_REFINEMENT."""
        dd = DuplicateDetector()
        h1 = {
            "hypothesis_id": "H1",
            "target_engine": Engine.MECHANISM,
            "normalized_subject": "target X",
            "action_type": "CAUSAL_DIRECTION_TEST",
            "structured_parameters": {"p": 1},
            "evidence_references": ["E1"],
            "title": "Test A",
        }
        h2 = {
            "hypothesis_id": "H2",
            "target_engine": Engine.MECHANISM,
            "normalized_subject": "target X",
            "action_type": "PATHWAY_DEPENDENCY_MAP",  # different action
            "structured_parameters": {"p": 2},
            "evidence_references": ["E2"],
            "title": "Test B",
        }
        result = dd.classify_similarity(h1, h2)
        assert result.classification == SimilarityClass.DISTINCT_REFINEMENT, (
            f"Expected DISTINCT_REFINEMENT, got {result.classification}"
        )
        assert result.confidence >= 0.8

    def test_competing_hypothesis(self):
        """Same target + action but low overlap → COMPETING_HYPOTHESIS."""
        dd = DuplicateDetector()
        h1 = {
            "hypothesis_id": "H1",
            "target_engine": Engine.MECHANISM,
            "normalized_subject": "target X",
            "action_type": "CAUSAL_DIRECTION_TEST",
            "structured_parameters": {"method": "knockout"},
            "evidence_references": ["E1"],
            "title": "Compete A",
        }
        h2 = {
            "hypothesis_id": "H2",
            "target_engine": Engine.MECHANISM,
            "normalized_subject": "target X",
            "action_type": "CAUSAL_DIRECTION_TEST",
            "structured_parameters": {"method": "overexpression"},
            "evidence_references": ["E99"],
            "title": "Compete B",
        }
        result = dd.classify_similarity(h1, h2)
        assert result.classification == SimilarityClass.COMPETING_HYPOTHESIS, (
            f"Expected COMPETING_HYPOTHESIS, got {result.classification}"
        )

    def test_contradictory_hypothesis_detection(self):
        """Opposing status fields → CONTRADICTORY_HYPOTHESIS."""
        dd = DuplicateDetector()
        h1 = {
            "hypothesis_id": "H1",
            "target_engine": Engine.MECHANISM,
            "normalized_subject": "target X",
            "action_type": "CAUSAL_DIRECTION_TEST",
            "structured_parameters": {"method": "GWAS"},
            "evidence_references": ["E1"],
            "title": "not supported by data",
            "scientific_status": "VALIDATED",
        }
        h2 = {
            "hypothesis_id": "H2",
            "target_engine": Engine.MECHANISM,
            "normalized_subject": "target X",
            "action_type": "CAUSAL_DIRECTION_TEST",
            "structured_parameters": {"method": "CRISPR_KO"},
            "evidence_references": ["E99"],
            "title": "refuting the hypothesis",
            "scientific_status": "FALSIFIED",
        }
        result = dd.classify_similarity(h1, h2)
        # With different params, not exact duplicate; same target/action + low overlap → COMPETING
        # But contradictory indicators (title + opposing status) should override to CONTRADICTORY
        assert result.classification == SimilarityClass.CONTRADICTORY_HYPOTHESIS, (
            f"Expected CONTRADICTORY_HYPOTHESIS, got {result.classification}"
        )

    def test_independent_hypothesis(self):
        """Different targets → INDEPENDENT_HYPOTHESIS."""
        dd = DuplicateDetector()
        h1 = {
            "hypothesis_id": "H1",
            "target_engine": Engine.MECHANISM,
            "normalized_subject": "target X",
            "action_type": "CAUSAL_DIRECTION_TEST",
            "structured_parameters": {},
            "evidence_references": [],
            "title": "Independent A",
        }
        h2 = {
            "hypothesis_id": "H2",
            "target_engine": Engine.EVIDENCE,
            "normalized_subject": "target Y",
            "action_type": "TARGET_VALIDATION_SEARCH",
            "structured_parameters": {},
            "evidence_references": [],
            "title": "Independent B",
        }
        result = dd.classify_similarity(h1, h2)
        assert result.classification == SimilarityClass.INDEPENDENT_HYPOTHESIS, (
            f"Expected INDEPENDENT_HYPOTHESIS, got {result.classification}"
        )
        assert result.confidence == 1.0

    def test_similarity_history_tracks_classifications(self):
        """Each classification is recorded in similarity history."""
        dd = DuplicateDetector()
        h1 = {"hypothesis_id": "H1", "normalized_subject": "X", "action_type": "A"}
        h2 = {"hypothesis_id": "H2", "normalized_subject": "Y", "action_type": "B"}
        dd.classify_similarity(h1, h2)
        history = dd.get_similarity_history()
        assert len(history) == 1
        assert history[0]["classification"] == SimilarityClass.INDEPENDENT_HYPOTHESIS

    def test_similarity_result_has_required_fields(self):
        """Each SimilarityResult must include reason, compared_ids, compared_fields, confidence, classifier_version."""
        dd = DuplicateDetector()
        result = dd.classify_similarity(
            {"hypothesis_id": "A", "normalized_subject": "X", "action_type": "ACT1"},
            {"hypothesis_id": "B", "normalized_subject": "X", "action_type": "ACT1"},
        )
        d = result.to_dict()
        for field in ["classification", "reason", "compared_ids", "compared_fields",
                       "confidence", "classifier_version"]:
            assert field in d, f"Missing field '{field}' in SimilarityResult"
        assert len(d["compared_ids"]) == 2
        assert len(d["compared_fields"]) > 0
        assert 0.0 <= d["confidence"] <= 1.0

    def test_classify_similarity_findings_alias(self):
        """classify_similarity_findings should work identically to classify_similarity."""
        dd = DuplicateDetector()
        h1 = {"node_id": "N1", "normalized_subject": "X", "action_type": "A"}
        h2 = {"node_id": "N2", "normalized_subject": "Y", "action_type": "B"}
        r1 = dd.classify_similarity(h1, h2)
        r2 = dd.classify_similarity_findings(h1, h2)
        assert r1.classification == r2.classification


# ═══════════════════════════════════════════════════════════════════════
# 6. Rule Versioning Tests (A6)
# ═══════════════════════════════════════════════════════════════════════

class TestRuleVersioning:
    """Rule revision persistence and version lookup."""

    def test_rule_revision_persisted_on_candidate(self):
        """Every RouteCandidate includes matrix_version and rule_revision."""
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(node_type=FindingNodeType.FINDING)
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        for c in candidates:
            assert c.matrix_version != "", f"Candidate {c.rule_id} missing matrix_version"
            assert c.rule_revision >= 1, f"Candidate {c.rule_id} missing rule_revision"

    def test_get_rule_version_returns_correct_info(self):
        """get_rule_version returns version, matrix_version, etc."""
        router = ScientificRouter(mission_id=MISSION_ID)
        info = router.get_rule_version("R_E2E_001")
        assert info is not None
        assert info["rule_id"] == "R_E2E_001"
        assert info["version"] == 1
        assert info["matrix_version"] == "1.0.0"
        assert info["source_engine"] == Engine.EVIDENCE
        assert info["target_engine"] == Engine.EVIDENCE

    def test_get_rule_version_nonexistent(self):
        """Nonexistent rule_id → None."""
        router = ScientificRouter(mission_id=MISSION_ID)
        assert router.get_rule_version("NONEXISTENT") is None

    def test_all_rules_have_version_1(self):
        """All 27 default rules should have version=1."""
        for rule in DEFAULT_ROUTING_RULES:
            assert rule.version == 1, f"Rule {rule.rule_id} has version {rule.version}"
            assert rule.matrix_version == "1.0.0", f"Rule {rule.rule_id} has matrix_version {rule.matrix_version}"


# ═══════════════════════════════════════════════════════════════════════
# 7. Deterministic Matching Tests
# ═══════════════════════════════════════════════════════════════════════

class TestDeterministicMatching:
    """Same input → same output, always."""

    def test_same_finding_produces_same_candidates(self):
        """Running match_routes twice on same input → identical output."""
        r1 = ScientificRouter(mission_id=MISSION_ID)
        r2 = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.CAUSAL_MODEL,
            confidence=ConfidenceClass.HIGH.value,
            scientific_status=ScientificStatus.VALIDATED.value,
        )
        c1 = r1.match_routes(finding, Engine.MECHANISM)
        c2 = r2.match_routes(finding, Engine.MECHANISM)
        assert len(c1) == len(c2)
        for a, b in zip(c1, c2):
            assert a.rule_id == b.rule_id
            assert a.target_engine == b.target_engine
            assert a.action_type == b.action_type
            assert a.matrix_version == b.matrix_version
            assert a.rule_revision == b.rule_revision

    def test_deterministic_priority_ordering(self):
        """Candidates should be ordered by priority (descending), deterministically."""
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.FINDING,
            title="Safety concern with toxicity signal",
            description="Adverse event report with toxicity",
            confidence=ConfidenceClass.HIGH.value,
        )
        c1 = router.match_routes(finding, Engine.EVIDENCE)
        c2 = router.match_routes(finding, Engine.EVIDENCE)
        assert [c.rule_id for c in c1] == [c.rule_id for c in c2]


# ═══════════════════════════════════════════════════════════════════════
# 8. Diagnostics Tests (A5)
# ═══════════════════════════════════════════════════════════════════════

class TestRouteDiagnostics:
    """match_routes_with_diagnostics returns reason codes for each rule."""

    def test_diagnostics_returns_matched_for_matched_rules(self):
        """Diagnostics should show MATCHED for matched rules."""
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.FINDING,
            confidence=ConfidenceClass.HIGH.value,
        )
        candidates, diags = router.match_routes_with_diagnostics(finding, Engine.EVIDENCE)
        matched_rules = {c.rule_id for c in candidates}
        for rule_id, diag in diags.items():
            if rule_id in matched_rules:
                assert diag["reason"] == RouteDiagnostic.MATCHED, (
                    f"Rule {rule_id} should show MATCHED, got {diag['reason']}"
                )

    def test_diagnostics_shows_rejected_source_engine(self):
        """Rules with wrong source_engine → REJECTED_SOURCE_ENGINE."""
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(node_type=FindingNodeType.FINDING)
        _, diags = router.match_routes_with_diagnostics(finding, Engine.EVIDENCE)
        # All MECHANISM→* and ASSET→* rules should be REJECTED_SOURCE_ENGINE
        for rule_id, diag in diags.items():
            if diag["source_engine"] != Engine.EVIDENCE:
                assert diag["reason"] == RouteDiagnostic.REJECTED_SOURCE_ENGINE, (
                    f"Rule {rule_id} with source '{diag['source_engine']}' "
                    f"should be REJECTED_SOURCE_ENGINE, got {diag['reason']}"
                )

    def test_diagnostics_shows_rejected_finding_type(self):
        """Rules with wrong finding_type → REJECTED_FINDING_TYPE."""
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(node_type=FindingNodeType.OWNED_ASSET)
        _, diags = router.match_routes_with_diagnostics(finding, Engine.EVIDENCE)
        # EVIDENCE→EVIDENCE rules that don't accept OWNED_ASSET
        e2e_rules = ["R_E2E_001", "R_E2E_002", "R_E2E_003"]
        for rid in e2e_rules:
            assert rid in diags, f"Missing diagnostic for {rid}"
            assert diags[rid]["reason"] != RouteDiagnostic.MATCHED, (
                f"Rule {rid} should NOT match OWNED_ASSET"
            )

    def test_diagnostics_shows_rejected_low_confidence(self):
        """Low confidence findings → REJECTED_LOW_CONFIDENCE for HIGH-min rules."""
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.CAUSAL_MODEL,
            confidence=ConfidenceClass.LOW.value,
            scientific_status=ScientificStatus.VALIDATED.value,
        )
        _, diags = router.match_routes_with_diagnostics(finding, Engine.EVIDENCE)
        # R_E2A_001 requires HIGH → should be REJECTED_LOW_CONFIDENCE
        if "R_E2A_001" in diags:
            assert diags["R_E2A_001"]["reason"] == RouteDiagnostic.REJECTED_LOW_CONFIDENCE, (
                f"Expected REJECTED_LOW_CONFIDENCE, got {diags['R_E2A_001']['reason']}"
            )

    def test_diagnostics_returns_all_27_rules(self):
        """Diagnostics dict should have an entry for all 27 rules."""
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(node_type=FindingNodeType.FINDING)
        _, diags = router.match_routes_with_diagnostics(finding, Engine.EVIDENCE)
        assert len(diags) == 27, (
            f"Expected diagnostics for all 27 rules, got {len(diags)}"
        )

    def test_diagnostics_include_detail_field(self):
        """Every diagnostic entry should have a human-readable detail."""
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(node_type=FindingNodeType.FINDING)
        _, diags = router.match_routes_with_diagnostics(finding, Engine.EVIDENCE)
        for rule_id, diag in diags.items():
            assert diag["detail"] != "", (
                f"Rule {rule_id} missing 'detail' in diagnostics"
            )

    def test_match_routes_backward_compatible(self):
        """match_routes() still returns just a list (no diagnostics tuple)."""
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(node_type=FindingNodeType.FINDING)
        result = router.match_routes(finding, Engine.EVIDENCE)
        assert isinstance(result, list)
        assert all(isinstance(c, RouteCandidate) for c in result)


# ═══════════════════════════════════════════════════════════════════════
# 9. Competing Hypotheses Not Collapsed
# ═══════════════════════════════════════════════════════════════════════

class TestCompetingHypothesesPreserved:
    """Distinct justified actions on same subject remain allowed."""

    def test_multiple_actions_on_same_subject_not_collapsed(self):
        """Three different actions on same subject → all allowed."""
        dd = DuplicateDetector(
            max_exact_operation_repeats=1,
            max_distinct_operations_per_subject=10,
        )
        actions = ["CAUSAL_DIRECTION_TEST", "PATHWAY_DEPENDENCY_MAP", "TISSUE_SPECIFICITY_MODEL"]
        for action in actions:
            ok, _, _ = dd.check_and_record(
                target_engine=Engine.MECHANISM,
                normalized_subject="target X",
                action_type=action,
                structured_parameters={"action": action},
                evidence_references=[f"E_{action}"],
            )
            assert ok is True, f"Action '{action}' should be allowed"


# ═══════════════════════════════════════════════════════════════════════
# 10. DuplicateDetector Reset Tests
# ═══════════════════════════════════════════════════════════════════════

class TestDuplicateDetectorReset:
    """Reset clears all state including similarity history."""

    def test_reset_clears_similarity_history(self):
        dd = DuplicateDetector()
        dd.classify_similarity(
            {"hypothesis_id": "A", "normalized_subject": "X", "action_type": "ACT1"},
            {"hypothesis_id": "B", "normalized_subject": "Y", "action_type": "ACT2"},
        )
        assert len(dd.get_similarity_history()) == 1
        dd.reset()
        assert len(dd.get_similarity_history()) == 0

    def test_reset_clears_fingerprints(self):
        dd = DuplicateDetector()
        dd.check_and_record("E", "S", "A", {}, [])
        assert len(dd._fingerprints) > 0
        dd.reset()
        assert len(dd._fingerprints) == 0
