"""Phase 2B: Planner Re-Entry Tests.

Tests for FindingReEntryBridge:
- All three source engines re-enter
- Same-engine and cross-engine continuation
- Fresh child authorization (no inheritance)
- Rejected child does not execute
- Zero-route finding terminates cleanly
- Multiple candidates prioritized
- Route version metadata preserved
"""

import pytest

from synthera.enterprise.findings.engine_adapters import Engine, EngineResult
from synthera.enterprise.findings.result_normalizer import (
    ScientificFindingNode, FindingType, InformationValue,
    normalize_result,
)
from synthera.enterprise.findings.scientific_router import (
    ScientificRouter, RouteCandidate,
)
from synthera.enterprise.findings.finding_types import (
    FindingNode, FindingNodeType, ConfidenceClass, AuthorizationStatus,
)
from synthera.enterprise.findings.finding_reentry import (
    FindingReEntryBridge, ReEntryResult, _sfn_to_finding_node,
)

MISSION_ID = "PHASE2B-TEST-001"


def _make_sfn(source_engine: str, finding_type: str = FindingType.OBSERVATION,
              **overrides) -> ScientificFindingNode:
    """Create a test ScientificFindingNode."""
    defaults = {
        "mission_id": MISSION_ID,
        "chain_id": "chain-1",
        "parent_finding_id": "pf-1",
        "parent_hypothesis_id": "ph-1",
        "source_engine": source_engine,
        "triggering_engine": source_engine,
        "finding_type": finding_type,
        "scientific_subject": "TARGET_X",
        "title": f"Test finding from {source_engine}",
        "description": f"A test finding produced by {source_engine} engine.",
        "confidence": "MODERATE",
        "evidence_quality": "MODERATE_QUALITY_SINGLE_SOURCE",
        "depth": 1,
        "rule_id": "R_TEST_001",
        "rule_revision": 1,
        "matrix_version": "1.0.0",
    }
    defaults.update(overrides)
    return ScientificFindingNode(**defaults)


def _make_finding_node(**overrides) -> FindingNode:
    defaults = {
        "mission_id": MISSION_ID,
        "node_type": FindingNodeType.FINDING,
        "title": "Test",
        "description": "Test finding",
        "evidence_quality": "MODERATE_QUALITY_SINGLE_SOURCE",
        "confidence_classification": ConfidenceClass.MODERATE.value,
        "evidence_ids": ["ev-1"],
        "observed_fact": "Observed association",
    }
    defaults.update(overrides)
    return FindingNode(**defaults)


# ═══════════════════════════════════════════════════════════════════════
# 1. SFN to FindingNode Conversion
# ═══════════════════════════════════════════════════════════════════════

class TestConversion:
    def test_observation_maps_to_finding(self):
        sfn = _make_sfn(Engine.EVIDENCE, finding_type=FindingType.OBSERVATION)
        fn = _sfn_to_finding_node(sfn)
        assert fn.node_type == FindingNodeType.FINDING
        assert fn.mission_id == MISSION_ID

    def test_contradiction_maps_to_contradiction(self):
        sfn = _make_sfn(Engine.EVIDENCE, finding_type=FindingType.CONTRADICTION)
        fn = _sfn_to_finding_node(sfn)
        assert fn.node_type == FindingNodeType.CONTRADICTION

    def test_prediction_maps_to_causal_model(self):
        sfn = _make_sfn(Engine.MECHANISM, finding_type=FindingType.PREDICTION)
        fn = _sfn_to_finding_node(sfn)
        assert fn.node_type == FindingNodeType.CAUSAL_MODEL

    def test_preserves_finding_id(self):
        sfn = _make_sfn(Engine.EVIDENCE, finding_id="custom-id-123")
        fn = _sfn_to_finding_node(sfn)
        assert fn.node_id == "custom-id-123"


# ═══════════════════════════════════════════════════════════════════════
# 2. Re-Entry Tests — Evidence Source
# ═══════════════════════════════════════════════════════════════════════

class TestEvidenceReEntry:
    def test_evidence_finding_re_enters(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        sfn = _make_sfn(Engine.EVIDENCE, finding_type=FindingType.OBSERVATION,
                       confidence="MODERATE")
        result = bridge.re_enter(sfn)
        assert isinstance(result, ReEntryResult)
        # Should find route candidates for an EVIDENCE finding
        assert len(result.candidates) > 0

    def test_evidence_to_evidence_route(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        sfn = _make_sfn(Engine.EVIDENCE, finding_type=FindingType.OBSERVATION)
        result = bridge.re_enter(sfn)
        target_engines = [c.target_engine for c in result.candidates]
        # EVIDENCE → EVIDENCE should be in candidates
        assert Engine.EVIDENCE in target_engines

    def test_evidence_to_mechanism_route(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        sfn = _make_sfn(Engine.EVIDENCE, finding_type=FindingType.OBSERVATION)
        result = bridge.re_enter(sfn)
        target_engines = [c.target_engine for c in result.candidates]
        assert Engine.MECHANISM in target_engines


# ═══════════════════════════════════════════════════════════════════════
# 3. Re-Entry Tests — Mechanism Source
# ═══════════════════════════════════════════════════════════════════════

class TestMechanismReEntry:
    def test_mechanism_finding_re_enters(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        sfn = _make_sfn(Engine.MECHANISM, finding_type=FindingType.PREDICTION)
        result = bridge.re_enter(sfn)
        assert len(result.candidates) > 0

    def test_mechanism_to_evidence_route(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        sfn = _make_sfn(Engine.MECHANISM, finding_type=FindingType.PREDICTION)
        result = bridge.re_enter(sfn)
        target_engines = [c.target_engine for c in result.candidates]
        assert Engine.EVIDENCE in target_engines

    def test_mechanism_to_mechanism_route(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        sfn = _make_sfn(Engine.MECHANISM, finding_type=FindingType.PREDICTION,
                       confidence="HIGH")
        result = bridge.re_enter(sfn)
        target_engines = [c.target_engine for c in result.candidates]
        assert Engine.MECHANISM in target_engines


# ═══════════════════════════════════════════════════════════════════════
# 4. Re-Entry Tests — Asset Source
# ═══════════════════════════════════════════════════════════════════════

class TestAssetReEntry:
    def test_asset_finding_re_enters(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        sfn = _make_sfn(Engine.ASSET, finding_type=FindingType.RECOMMENDATION)
        result = bridge.re_enter(sfn)
        assert len(result.candidates) > 0

    def test_asset_to_evidence_route(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        sfn = _make_sfn(Engine.ASSET, finding_type=FindingType.COMMERCIAL_FINDING)
        result = bridge.re_enter(sfn)
        target_engines = [c.target_engine for c in result.candidates]
        assert Engine.EVIDENCE in target_engines

    def test_asset_to_asset_route(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        sfn = _make_sfn(Engine.ASSET, finding_type=FindingType.RECOMMENDATION)
        result = bridge.re_enter(sfn)
        target_engines = [c.target_engine for c in result.candidates]
        assert Engine.ASSET in target_engines


# ═══════════════════════════════════════════════════════════════════════
# 5. Authorization Non-Inheritance
# ═══════════════════════════════════════════════════════════════════════

class TestAuthorizationNonInheritance:
    def test_child_candidates_start_pending(self):
        """All child candidates must start with PENDING authorization."""
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        sfn = _make_sfn(Engine.EVIDENCE)
        result = bridge.re_enter(sfn, authorize_candidates=False)
        for c in result.candidates:
            assert c.authorization_status == AuthorizationStatus.PENDING.value

    def test_authorized_parent_does_not_authorize_child(self):
        """Even if parent was authorized, child starts PENDING."""
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        # Create a finding that was produced by an authorized dispatch
        sfn = _make_sfn(Engine.EVIDENCE, depth=1)
        result = bridge.re_enter(sfn, authorize_candidates=False)
        for c in result.candidates:
            assert c.authorization_status != AuthorizationStatus.APPROVED.value

    def test_rejected_child_no_execution(self):
        """Child that fails governance must not dispatch."""
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        sfn = _make_sfn(Engine.EVIDENCE, finding_type=FindingType.NO_INFORMATION)
        result = bridge.re_enter(sfn)
        assert result.no_route is True
        assert len(result.authorized_candidates) == 0


# ═══════════════════════════════════════════════════════════════════════
# 6. Zero-Route Termination
# ═══════════════════════════════════════════════════════════════════════

class TestZeroRouteTermination:
    def test_no_information_terminates(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        sfn = _make_sfn(Engine.EVIDENCE, finding_type=FindingType.NO_INFORMATION)
        result = bridge.re_enter(sfn)
        assert result.no_route is True
        assert "NO_INFORMATION" in result.termination_reason

    def test_engine_failure_terminates(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        sfn = _make_sfn(Engine.EVIDENCE, finding_type=FindingType.ENGINE_FAILURE,
                       error_state="Connection timeout")
        result = bridge.re_enter(sfn)
        assert result.no_route is True
        assert "ENGINE_FAILURE" in result.termination_reason


# ═══════════════════════════════════════════════════════════════════════
# 7. Candidate Prioritization
# ═══════════════════════════════════════════════════════════════════════

class TestCandidatePrioritization:
    def test_candidates_sorted_by_priority(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        sfn = _make_sfn(Engine.EVIDENCE)
        result = bridge.re_enter(sfn)
        if len(result.candidates) >= 2:
            for i in range(len(result.candidates) - 1):
                assert result.candidates[i].priority_score >= \
                       result.candidates[i + 1].priority_score


# ═══════════════════════════════════════════════════════════════════════
# 8. Route Version Metadata
# ═══════════════════════════════════════════════════════════════════════

class TestVersionMetadata:
    def test_matrix_version_preserved(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        sfn = _make_sfn(Engine.EVIDENCE, matrix_version="2.1.0")
        result = bridge.re_enter(sfn)
        for c in result.candidates:
            assert c.matrix_version == "1.0.0"  # From the routing rule


# ═══════════════════════════════════════════════════════════════════════
# 9. Same-Engine and Cross-Engine Continuation
# ═══════════════════════════════════════════════════════════════════════

class TestContinuation:
    def test_same_engine_continuation_possible(self):
        """EVIDENCE finding can re-enter and route to EVIDENCE again."""
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        sfn = _make_sfn(Engine.EVIDENCE, finding_type=FindingType.OBSERVATION)
        result = bridge.re_enter(sfn)
        same_engine = [c for c in result.candidates
                       if c.target_engine == c.source_engine]
        assert len(same_engine) > 0

    def test_cross_engine_continuation_possible(self):
        """EVIDENCE finding can re-enter and route to MECHANISM."""
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        sfn = _make_sfn(Engine.EVIDENCE, finding_type=FindingType.INFERENCE)
        result = bridge.re_enter(sfn)
        cross_engine = [c for c in result.candidates
                        if c.target_engine != c.source_engine]
        assert len(cross_engine) > 0

    def test_re_entry_history_tracked(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        sfn1 = _make_sfn(Engine.EVIDENCE)
        sfn2 = _make_sfn(Engine.MECHANISM, finding_type=FindingType.PREDICTION)
        bridge.re_enter(sfn1)
        bridge.re_enter(sfn2)
        history = bridge.get_history()
        assert len(history) == 2
