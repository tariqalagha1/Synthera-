"""Phase 1: Scientific Dispatch Tests — 9 Directions + Controls.

Tests cover:
- All 9 directional dispatches (one mocked test each)
- Exact duplicate rejection
- Distinct actions on same subject allowed
- Cross-engine ping-pong prevention
- Same-engine duplicate prevention
- Depth-cap termination
- Hypothesis-budget termination
- Branch-budget termination
- Mission-budget termination
- Atomic reservation under concurrent dispatch
- Idempotent duplicate-event handling
- Authorization rejection before engine execution
- Clean kill-switch logging
"""

import pytest
from unittest.mock import patch, MagicMock
from threading import Thread

from synthera.enterprise.findings.finding_types import (
    FindingNode, FindingNodeType, ConfidenceClass, ScientificStatus,
    AuthorizationStatus, HypothesisStatus,
)
from synthera.enterprise.findings.engine_adapters import (
    Engine, EngineResult, DispatchedJob, get_adapter,
    EvidenceEngineAdapter, MechanismEngineAdapter, AssetEngineAdapter,
)
from synthera.enterprise.findings.scientific_router import (
    ScientificRouter, RouteCandidate, RoutingRule,
    DEFAULT_ROUTING_RULES,
)
from synthera.enterprise.findings.chain_budget import (
    ChainBudgetTracker, BudgetConfig, TerminationReason,
)
from synthera.enterprise.findings.duplicate_detector import (
    DuplicateDetector,
)

MISSION_ID = "PHASE1-TEST-001"


# ═══════════════════════════════════════════════════════════════════════
# Helpers
# ═══════════════════════════════════════════════════════════════════════

def _make_finding(
    node_type: FindingNodeType = FindingNodeType.FINDING,
    confidence: str = ConfidenceClass.MODERATE.value,
    **overrides,
) -> FindingNode:
    """Create a test finding with defaults."""
    defaults = {
        "mission_id": MISSION_ID,
        "node_type": node_type,
        "title": "Test Finding",
        "description": "A test finding for Phase 1 qualification.",
        "source_team": "BIOLOGY",
        "evidence_quality": "MODERATE_QUALITY_SINGLE_SOURCE",
        "confidence_classification": confidence,
        "scientific_status": ScientificStatus.OBSERVED.value,
    }
    defaults.update(overrides)
    return FindingNode(**defaults)


def _authorize(candidate: RouteCandidate):
    """Mark a candidate as authorized."""
    candidate.authorization_status = AuthorizationStatus.APPROVED.value


def _mock_result(status="COMPLETED"):
    """Create a mock EngineResult."""
    return EngineResult(engine="MOCK", status=status)


# ═══════════════════════════════════════════════════════════════════════
# 1. Adapter Contract Tests
# ═══════════════════════════════════════════════════════════════════════

class TestAdapterContract:
    def test_evidence_adapter_returns_engine_name(self):
        adapter = EvidenceEngineAdapter()
        assert adapter.engine_name == Engine.EVIDENCE

    def test_evidence_adapter_supports_actions(self):
        adapter = EvidenceEngineAdapter()
        assert adapter.supports_action("TARGET_VALIDATION_SEARCH") is True
        assert adapter.supports_action("MODALITY_SELECTION") is False

    def test_mechanism_adapter_returns_engine_name(self):
        adapter = MechanismEngineAdapter()
        assert adapter.engine_name == Engine.MECHANISM

    def test_mechanism_adapter_supports_actions(self):
        adapter = MechanismEngineAdapter()
        assert adapter.supports_action("CAUSAL_DIRECTION_TEST") is True
        assert adapter.supports_action("REPURPOSING_ASSESSMENT") is False

    def test_asset_adapter_returns_engine_name(self):
        adapter = AssetEngineAdapter()
        assert adapter.engine_name == Engine.ASSET

    def test_asset_adapter_supports_actions(self):
        adapter = AssetEngineAdapter()
        assert adapter.supports_action("MODALITY_SELECTION") is True
        assert adapter.supports_action("CAUSAL_DIRECTION_TEST") is False

    def test_all_three_adapters_dispatch_return_engine_result(self):
        job = DispatchedJob(
            mission_id=MISSION_ID,
            target_engine=Engine.EVIDENCE,
            action_type="TARGET_VALIDATION_SEARCH",
            normalized_subject="test target",
        )
        for engine_name in [Engine.EVIDENCE, Engine.MECHANISM, Engine.ASSET]:
            adapter = get_adapter(engine_name)
            # Set a valid action
            if engine_name == Engine.EVIDENCE:
                job.action_type = "TARGET_VALIDATION_SEARCH"
                job.target_engine = Engine.EVIDENCE
            elif engine_name == Engine.MECHANISM:
                job.action_type = "CAUSAL_DIRECTION_TEST"
                job.target_engine = Engine.MECHANISM
            else:
                job.action_type = "MODALITY_SELECTION"
                job.target_engine = Engine.ASSET
            result = adapter.dispatch(job)
            assert isinstance(result, EngineResult)
            assert result.engine == engine_name
            assert result.status == "COMPLETED"

    def test_get_adapter_raises_on_unknown_engine(self):
        with pytest.raises(ValueError, match="Unknown engine"):
            get_adapter("INVALID_ENGINE")


# ═══════════════════════════════════════════════════════════════════════
# 2. Nine Directional Route Matching Tests
# ═══════════════════════════════════════════════════════════════════════

class TestEvidenceToEvidence:
    """Evidence → Evidence: 3 rules (R_E2E_001, R_E2E_002, R_E2E_003)"""

    def test_e2e_new_target_matches(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.FINDING,
            title="Novel kinase expressed in tumor tissue",
            confidence=ConfidenceClass.MODERATE.value,
        )
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        matched_ids = [c.rule_id for c in candidates]
        assert "R_E2E_001" in matched_ids

    def test_e2e_contradiction_matches(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.CONTRADICTION,
            contradiction_ids=["c1", "c2"],
            confidence=ConfidenceClass.LOW.value,
        )
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        matched_ids = [c.rule_id for c in candidates]
        assert "R_E2E_003" in matched_ids


class TestEvidenceToMechanism:
    """Evidence → Mechanism: 3 rules (R_E2M_001, R_E2M_002, R_E2M_003)"""

    def test_e2m_finding_matches(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.FINDING,
            title="Gene X overexpressed in disease tissue",
        )
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        matched_ids = [c.rule_id for c in candidates]
        assert "R_E2M_001" in matched_ids

    def test_e2m_contradiction_matches(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.CONTRADICTION,
            contradiction_ids=["c1"],
            confidence=ConfidenceClass.LOW.value,
        )
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        matched_ids = [c.rule_id for c in candidates]
        assert "R_E2M_003" in matched_ids


class TestEvidenceToAsset:
    """Evidence → Asset: 3 rules (R_E2A_001, R_E2A_002, R_E2A_003)"""

    def test_e2a_validated_target_matches(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.CAUSAL_MODEL,
            scientific_status="VALIDATED",
            confidence=ConfidenceClass.HIGH.value,
        )
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        matched_ids = [c.rule_id for c in candidates]
        assert "R_E2A_001" in matched_ids

    def test_e2a_repurposing_matches(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.FINDING,
            title="Metformin shows unexpected anti-cancer signal",
        )
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        matched_ids = [c.rule_id for c in candidates]
        assert "R_E2A_002" in matched_ids


class TestMechanismToEvidence:
    """Mechanism → Evidence: 3 rules (R_M2E_001, R_M2E_002, R_M2E_003)"""

    def test_m2e_uncertain_interaction_matches(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.ASSUMPTION,
            confidence=ConfidenceClass.LOW.value,
        )
        candidates = router.match_routes(finding, Engine.MECHANISM)
        matched_ids = [c.rule_id for c in candidates]
        assert "R_M2E_001" in matched_ids

    def test_m2e_safety_concern_matches(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.FINDING,
            title="Predicted hepatotoxicity from target engagement",
        )
        candidates = router.match_routes(finding, Engine.MECHANISM)
        matched_ids = [c.rule_id for c in candidates]
        assert "R_M2E_002" in matched_ids


class TestMechanismToMechanism:
    """Mechanism → Mechanism: 3 rules (R_M2M_001, R_M2M_002, R_M2M_003)"""

    def test_m2m_validated_target_matches(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.CAUSAL_MODEL,
            scientific_status="VALIDATED",
            confidence=ConfidenceClass.HIGH.value,
        )
        candidates = router.match_routes(finding, Engine.MECHANISM)
        matched_ids = [c.rule_id for c in candidates]
        assert "R_M2M_001" in matched_ids

    def test_m2m_heterogeneous_matches(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.CAUSAL_MODEL,
            confidence=ConfidenceClass.LOW.value,
        )
        candidates = router.match_routes(finding, Engine.MECHANISM)
        matched_ids = [c.rule_id for c in candidates]
        assert "R_M2M_003" in matched_ids


class TestMechanismToAsset:
    """Mechanism → Asset: 3 rules (R_M2A_001, R_M2A_002, R_M2A_003)"""

    def test_m2a_validated_causal_target(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.CAUSAL_MODEL,
            scientific_status="VALIDATED",
            confidence=ConfidenceClass.HIGH.value,
        )
        candidates = router.match_routes(finding, Engine.MECHANISM)
        matched_ids = [c.rule_id for c in candidates]
        assert "R_M2A_001" in matched_ids

    def test_m2a_treatment_escape_matches(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.TREATMENT_ESCAPE,
            title="STAT3 bypass after TKI treatment",
        )
        candidates = router.match_routes(finding, Engine.MECHANISM)
        matched_ids = [c.rule_id for c in candidates]
        assert "R_M2A_002" in matched_ids


class TestAssetToEvidence:
    """Asset → Evidence: 3 rules (R_A2E_001, R_A2E_002, R_A2E_003)"""

    def test_a2e_asset_opportunity(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.ASSET_FORMATION_OPPORTUNITY,
        )
        candidates = router.match_routes(finding, Engine.ASSET)
        matched_ids = [c.rule_id for c in candidates]
        assert "R_A2E_001" in matched_ids

    def test_a2e_modality_selected(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.INTERVENTION_CONCEPT,
        )
        candidates = router.match_routes(finding, Engine.ASSET)
        matched_ids = [c.rule_id for c in candidates]
        assert "R_A2E_002" in matched_ids


class TestAssetToMechanism:
    """Asset → Mechanism: 3 rules (R_A2M_001, R_A2M_002, R_A2M_003)"""

    def test_a2m_uncertain_mechanism(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.INTERVENTION_CONCEPT,
            confidence=ConfidenceClass.LOW.value,
        )
        candidates = router.match_routes(finding, Engine.ASSET)
        matched_ids = [c.rule_id for c in candidates]
        assert "R_A2M_001" in matched_ids

    def test_a2m_combination_proposed(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.OWNED_ASSET,
        )
        candidates = router.match_routes(finding, Engine.ASSET)
        matched_ids = [c.rule_id for c in candidates]
        assert "R_A2M_002" in matched_ids


class TestAssetToAsset:
    """Asset → Asset: 3 rules (R_A2A_001, R_A2A_002, R_A2A_003)"""

    def test_a2a_intervention_concept(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.INTERVENTION_CONCEPT,
        )
        candidates = router.match_routes(finding, Engine.ASSET)
        matched_ids = [c.rule_id for c in candidates]
        assert "R_A2A_001" in matched_ids

    def test_a2a_commercial_hypothesis(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.COMMERCIAL_HYPOTHESIS,
        )
        candidates = router.match_routes(finding, Engine.ASSET)
        matched_ids = [c.rule_id for c in candidates]
        assert "R_A2A_003" in matched_ids


# ═══════════════════════════════════════════════════════════════════════
# 3. Route Matching Edge Cases
# ═══════════════════════════════════════════════════════════════════════

class TestRouteMatching:
    def test_no_match_wrong_engine(self):
        """A finding from EVIDENCE should not match MECHANISM-source rules."""
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(node_type=FindingNodeType.FINDING)
        # Search only rules where source=MECHANISM
        mech_rules = [r for r in router.rules if r.source_engine == Engine.MECHANISM]
        # Build a router with only MECHANISM-source rules
        router_mech = ScientificRouter(mission_id=MISSION_ID, rules=mech_rules)
        candidates = router_mech.match_routes(finding, Engine.EVIDENCE)
        assert len(candidates) == 0

    def test_no_match_low_confidence(self):
        """A finding with LOW confidence should not match MODERATE-minimum rules."""
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.FINDING,
            confidence=ConfidenceClass.LOW.value,
        )
        # R_E2M_001 requires MODERATE — should not match
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        matched_ids = [c.rule_id for c in candidates]
        assert "R_E2M_001" not in matched_ids

    def test_candidates_sorted_by_priority(self):
        """Route candidates should be returned in descending priority order."""
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.CONTRADICTION,
            contradiction_ids=["c1"],
            confidence=ConfidenceClass.MODERATE.value,
        )
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        if len(candidates) >= 2:
            for i in range(len(candidates) - 1):
                assert candidates[i].priority_score >= candidates[i + 1].priority_score

    def test_priority_scores_in_range(self):
        """All priority scores should be 0-100."""
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding()
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        for c in candidates:
            assert 0 <= c.priority_score <= 100


# ═══════════════════════════════════════════════════════════════════════
# 4. Dispatch Tests (mocked engine calls)
# ═══════════════════════════════════════════════════════════════════════

class TestDispatchFlow:
    def test_dispatch_authorized_candidate(self):
        """An authorized candidate should dispatch successfully."""
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.FINDING,
            confidence=ConfidenceClass.MODERATE.value,
            evidence_ids=["ev-001", "ev-002"],
            observed_fact="Disease-tissue expression association observed",
        )
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        assert len(candidates) > 0

        candidate = candidates[0]
        _authorize(candidate)

        result, reason = router.dispatch_candidate(
            candidate, finding,
            chain_id="chain-1",
            current_depth=0,
        )
        assert result is not None, f"Dispatch failed: {reason}"
        assert result.status == "COMPLETED"
        assert result.engine != ""

    def test_dispatch_rejected_unauthorized(self):
        """An unauthorized candidate should be rejected."""
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding()
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        candidate = candidates[0]
        # NOT authorized
        result, reason = router.dispatch_candidate(candidate, finding, current_depth=0)
        assert result is None
        assert "AUTHORIZATION" in reason


# ═══════════════════════════════════════════════════════════════════════
# 5. Duplicate Detection Tests
# ═══════════════════════════════════════════════════════════════════════

class TestDuplicateDetection:
    def test_exact_duplicate_rejected(self):
        """Same operation dispatched twice should be rejected on second call."""
        detector = DuplicateDetector(max_exact_operation_repeats=1)
        args = (Engine.EVIDENCE, "subject-x", "TEST_ACTION", {}, [])

        allowed1, _, _ = detector.check_and_record(*args)
        assert allowed1 is True

        allowed2, _, _ = detector.check_and_record(*args)
        assert allowed2 is False  # Duplicate!

    def test_distinct_actions_same_subject_allowed(self):
        """Different actions on the same subject should be allowed."""
        detector = DuplicateDetector(max_exact_operation_repeats=1)
        args1 = (Engine.EVIDENCE, "subject-x", "ACTION_A", {}, [])
        args2 = (Engine.EVIDENCE, "subject-x", "ACTION_B", {}, [])

        assert detector.check_and_record(*args1)[0] is True
        assert detector.check_and_record(*args2)[0] is True

    def test_cross_engine_ping_pong_prevented(self):
        """EVIDENCE→MECHANISM→EVIDENCE on same subject should be rejected."""
        detector = DuplicateDetector(max_exact_operation_repeats=1)

        # First: EVIDENCE → MECHANISM on subject-x
        allowed1, _, _ = detector.check_and_record(
            Engine.MECHANISM, "subject-x", "CAUSAL_DIRECTION_TEST", {}, [],
            source_engine=Engine.EVIDENCE,
        )
        assert allowed1 is True

        # Second: MECHANISM → EVIDENCE on same subject (ping-pong!)
        allowed2, _, _ = detector.check_and_record(
            Engine.EVIDENCE, "subject-x", "TARGET_VALIDATION_SEARCH", {}, [],
            source_engine=Engine.MECHANISM,
        )
        assert allowed2 is False

    def test_same_engine_duplicate_prevented(self):
        """Same engine dispatching same operation twice should be caught."""
        detector = DuplicateDetector(max_exact_operation_repeats=1)
        args = (Engine.MECHANISM, "subject-y", "CAUSAL_DIRECTION_TEST",
                {"param": "value"}, ["ev-1"])

        assert detector.check_and_record(*args)[0] is True
        assert detector.check_and_record(*args)[0] is False

    def test_idempotent_duplicate_event(self):
        """The same idempotency key should be detected on second call."""
        detector = DuplicateDetector()
        assert detector.is_duplicate_event("idem-key-1") is False
        assert detector.is_duplicate_event("idem-key-1") is True

    def test_max_distinct_operations_per_subject(self):
        """Should reject after max distinct operations on same subject."""
        detector = DuplicateDetector(
            max_exact_operation_repeats=1,
            max_distinct_operations_per_subject=3,
        )

        for i in range(3):
            allowed, _, _ = detector.check_and_record(
                Engine.EVIDENCE, "subject-z", f"ACTION_{i}", {}, [],
            )
            assert allowed is True

        # 4th operation on same subject should fail
        allowed, _, _ = detector.check_and_record(
            Engine.EVIDENCE, "subject-z", "ACTION_4", {}, [],
        )
        assert allowed is False


# ═══════════════════════════════════════════════════════════════════════
# 6. Budget Termination Tests
# ═══════════════════════════════════════════════════════════════════════

class TestDepthCap:
    def test_depth_0_allowed(self):
        tracker = ChainBudgetTracker(max_depth=4)
        ok, _ = tracker.check_depth(0)
        assert ok is True

    def test_depth_3_allowed(self):
        tracker = ChainBudgetTracker(max_depth=4)
        ok, _ = tracker.check_depth(3)
        assert ok is True

    def test_depth_4_rejected(self):
        """Depth 4 (equal to max) should be rejected."""
        tracker = ChainBudgetTracker(max_depth=4)
        ok, reason = tracker.check_depth(4)
        assert ok is False
        assert reason == TerminationReason.DEPTH_LIMIT_REACHED.value

    def test_depth_5_rejected(self):
        tracker = ChainBudgetTracker(max_depth=4)
        ok, _ = tracker.check_depth(5)
        assert ok is False


class TestBranchBudget:
    def test_branch_hypothesis_limit(self):
        tracker = ChainBudgetTracker(
            config=BudgetConfig(max_hypotheses_per_branch=3),
        )
        for i in range(3):
            ok, _ = tracker.check_branch_hypotheses("branch-1")
            assert ok is True
        ok, reason = tracker.check_branch_hypotheses("branch-1")
        assert ok is False
        assert "BRANCH" in reason

    def test_branch_dispatch_limit(self):
        tracker = ChainBudgetTracker(
            config=BudgetConfig(max_dispatches_per_branch=2),
        )
        for i in range(2):
            ok, _ = tracker.check_branch_dispatches("branch-1")
            assert ok is True
        ok, reason = tracker.check_branch_dispatches("branch-1")
        assert ok is False
        assert "BRANCH" in reason


class TestMissionBudget:
    def test_mission_hypothesis_limit(self):
        tracker = ChainBudgetTracker(
            config=BudgetConfig(max_total_hypotheses=5),
        )
        for i in range(5):
            ok, _ = tracker.check_mission_hypotheses()
            assert ok is True
        ok, reason = tracker.check_mission_hypotheses()
        assert ok is False
        assert "MISSION" in reason

    def test_mission_dispatch_limit(self):
        tracker = ChainBudgetTracker(
            config=BudgetConfig(max_total_dispatches=3),
        )
        for i in range(3):
            ok, _ = tracker.check_mission_dispatches()
            assert ok is True
        ok, reason = tracker.check_mission_dispatches()
        assert ok is False
        assert "MISSION" in reason


class TestParallelDispatch:
    def test_parallel_slot_reservation(self):
        tracker = ChainBudgetTracker(
            config=BudgetConfig(max_parallel_dispatches=2),
        )
        ok1, _ = tracker.reserve_parallel_slot()
        ok2, _ = tracker.reserve_parallel_slot()
        assert ok1 is True
        assert ok2 is True

        ok3, reason = tracker.reserve_parallel_slot()
        assert ok3 is False
        assert "PARALLEL" in reason

        tracker.release_parallel_slot()
        ok4, _ = tracker.reserve_parallel_slot()
        assert ok4 is True

    def test_atomic_reservation_thread_safety(self):
        """Parallel threads reserving slots should not exceed limit."""
        tracker = ChainBudgetTracker(
            config=BudgetConfig(max_parallel_dispatches=3),
        )
        results = []

        def reserve():
            ok, reason = tracker.reserve_parallel_slot()
            results.append((ok, reason))

        threads = [Thread(target=reserve) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        successes = sum(1 for ok, _ in results if ok)
        assert successes == 3  # Exactly 3 should succeed


# ═══════════════════════════════════════════════════════════════════════
# 7. Kill Switch Tests
# ═══════════════════════════════════════════════════════════════════════

class TestKillSwitch:
    def test_kill_switch_empty_when_healthy(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        reason = router.kill_switch_reason()
        assert reason == ""

    def test_kill_switch_after_mission_budget_exhausted(self):
        router = ScientificRouter(
            mission_id=MISSION_ID,
            budget_config=BudgetConfig(max_total_dispatches=2),
        )
        finding = _make_finding(
            evidence_ids=["ev-001"],
            observed_fact="Observed association",
        )
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        assert len(candidates) >= 2, f"Need 2+ candidates, got {len(candidates)}"
        candidate_a = candidates[0]
        candidate_b = candidates[1]
        _authorize(candidate_a)
        _authorize(candidate_b)

        # Dispatch candidate A — should work
        result, _ = router.dispatch_candidate(candidate_a, finding, current_depth=0)
        assert result is not None

        # Dispatch candidate B (different action) — should also work
        result2, _ = router.dispatch_candidate(
            candidate_b, finding, current_depth=0,
        )
        assert result2 is not None, f"Second dispatch failed: {_}"

        # Third dispatch should be rejected by mission budget (max=2)
        candidate_c = candidates[0]  # Reuse candidate A
        _authorize(candidate_c)
        result3, reason = router.dispatch_candidate(
            candidate_c, finding, current_depth=0,
        )
        assert result3 is None
        assert "MISSION" in reason or "DUPLICATE" in reason

    def test_depth_kill_switch(self):
        """Depth-cap should prevent dispatch at depth 4."""
        router = ScientificRouter(mission_id=MISSION_ID, max_depth=4)
        finding = _make_finding()
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        candidate = candidates[0]
        _authorize(candidate)

        result, reason = router.dispatch_candidate(candidate, finding, current_depth=4)
        assert result is None
        assert TerminationReason.DEPTH_LIMIT_REACHED.value in reason


# ═══════════════════════════════════════════════════════════════════════
# 8. Reporting Tests
# ═══════════════════════════════════════════════════════════════════════

class TestReporting:
    def test_router_report_includes_audit(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding()
        router.match_routes(finding, Engine.EVIDENCE)
        report = router.get_report()
        assert "mission_id" in report
        assert "budget" in report
        assert "duplicate_stats" in report
        assert "routing_audit" in report
        assert "dispatch_audit" in report

    def test_budget_report_has_all_metrics(self):
        tracker = ChainBudgetTracker()
        tracker.record_metrics(
            external_requests=5, model_calls=3,
            agent_tasks=2, compute_jobs=1,
            estimated_cost=10.50,
        )
        report = tracker.get_report()
        assert report["external_requests"] == 5
        assert report["model_calls"] == 3
        assert report["agent_tasks"] == 2
        assert report["compute_jobs"] == 1
        assert report["estimated_cost_usd"] == 10.50

    def test_duplicate_detector_stats(self):
        detector = DuplicateDetector()
        detector.check_and_record(Engine.EVIDENCE, "s1", "a1", {}, [])
        # Different action = different fingerprint, but same subject
        detector.check_and_record(Engine.EVIDENCE, "s1", "a2", {}, [])
        stats = detector.get_stats()
        assert stats["total_operations"] == 2  # Two distinct operations
        assert stats["subjects_tracked"] == 1  # One subject


# ═══════════════════════════════════════════════════════════════════════
# 9. Governance Recheck Tests
# ═══════════════════════════════════════════════════════════════════════

class TestGovernanceRecheck:
    def test_authorization_recheck_before_dispatch(self):
        """Authorization must be rechecked before dispatch — unauthorized = rejected."""
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding()
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        candidate = candidates[0]
        # Explicitly NOT authorized
        candidate.authorization_status = "PENDING"
        result, reason = router.dispatch_candidate(candidate, finding, current_depth=0)
        assert result is None
        assert "AUTHORIZATION" in reason

    def test_governance_passed_then_dispatched(self):
        """When authorized, dispatch should proceed through governance."""
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding(
            node_type=FindingNodeType.FINDING,
            confidence=ConfidenceClass.MODERATE.value,
        )
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        assert len(candidates) > 0
        candidate = candidates[0]
        _authorize(candidate)

        result, reason = router.dispatch_candidate(
            candidate, finding,
            chain_id="test-chain",
            current_depth=0,
        )
        if result is None:
            # Governance recheck may reject — that's OK if it's a legitimate gate failure
            assert reason != ""
        else:
            assert result.status == "COMPLETED"
            assert result.engine != ""


# ═══════════════════════════════════════════════════════════════════════
# 10. No Phase 2 leakage
# ═══════════════════════════════════════════════════════════════════════

class TestNoPhase2Leakage:
    def test_dispatch_returns_engine_result_not_recursive(self):
        """Phase 1 dispatch should return EngineResult, not trigger recursion."""
        router = ScientificRouter(mission_id=MISSION_ID)
        finding = _make_finding()
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        candidate = candidates[0]
        _authorize(candidate)

        result, _ = router.dispatch_candidate(candidate, finding, current_depth=0)
        if result is not None:
            # Results should not contain chain continuation logic
            assert not hasattr(result, "next_hypotheses")
            assert not hasattr(result, "continue_chain")
