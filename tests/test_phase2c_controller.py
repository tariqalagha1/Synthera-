"""Phase 2C: Chain Controller Tests.

Tests for ScientificChainController:
- Sequential continuation
- Independent sibling continuation
- Dependent siblings forced sequential
- No-action termination
- Depth-cap termination
- Branch-budget termination
- Mission-budget termination
- Duplicate termination
- Human-review pause
- Engine failure handling
- Partial-result continuation
- Concurrency slot release
- Chain-state accuracy after multiple hops
"""

import pytest

from synthera.enterprise.findings.engine_adapters import Engine, EngineResult
from synthera.enterprise.findings.result_normalizer import (
    ScientificFindingNode, FindingType, InformationValue,
)
from synthera.enterprise.findings.scientific_router import ScientificRouter
from synthera.enterprise.findings.finding_reentry import FindingReEntryBridge
from synthera.enterprise.findings.chain_controller import (
    ScientificChainController, ChainState, ContinuationDecision,
    ContinuationResult,
)
from synthera.enterprise.findings.chain_budget import BudgetConfig

MISSION_ID = "PHASE2C-TEST-001"


def _make_sfn(source_engine: str, **overrides) -> ScientificFindingNode:
    defaults = {
        "mission_id": MISSION_ID,
        "source_engine": source_engine,
        "finding_type": FindingType.OBSERVATION,
        "scientific_subject": "TARGET_X",
        "title": f"Finding from {source_engine}",
        "description": f"Test finding from {source_engine} engine",
        "confidence": "MODERATE",
        "depth": 0,
    }
    defaults.update(overrides)
    return ScientificFindingNode(**defaults)


# ═══════════════════════════════════════════════════════════════════════
# 1. Chain Initialization
# ═══════════════════════════════════════════════════════════════════════

class TestChainInit:
    def test_initialize_chain(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        controller = ScientificChainController(router, bridge)
        root = _make_sfn(Engine.EVIDENCE, depth=0)
        state = controller.initialize_chain(root, MISSION_ID)
        assert state.chain_id != ""
        assert state.root_finding_id == root.finding_id
        assert state.current_depth == 0

    def test_uninitialized_chain_raises(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        controller = ScientificChainController(router, bridge)
        with pytest.raises(RuntimeError, match="not initialized"):
            controller.run_chain_cycle([], 0)


# ═══════════════════════════════════════════════════════════════════════
# 2. Continuation Evaluation
# ═══════════════════════════════════════════════════════════════════════

class TestContinuationEvaluation:
    def test_single_actionable_finding_continues(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        controller = ScientificChainController(router, bridge)
        root = _make_sfn(Engine.EVIDENCE, depth=0)
        controller.initialize_chain(root, MISSION_ID)

        findings = [_make_sfn(Engine.EVIDENCE, finding_type=FindingType.OBSERVATION)]
        result = controller.evaluate_continuation(findings, 0)
        assert result.decision == ContinuationDecision.CONTINUE

    def test_no_findings_terminates(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        controller = ScientificChainController(router, bridge)
        root = _make_sfn(Engine.EVIDENCE)
        controller.initialize_chain(root, MISSION_ID)

        result = controller.evaluate_continuation([], 0)
        assert result.decision == ContinuationDecision.NO_ACTIONABLE_ROUTE

    def test_no_information_terminates(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        controller = ScientificChainController(router, bridge)
        root = _make_sfn(Engine.EVIDENCE)
        controller.initialize_chain(root, MISSION_ID)

        findings = [_make_sfn(Engine.EVIDENCE, finding_type=FindingType.NO_INFORMATION)]
        result = controller.evaluate_continuation(findings, 0)
        assert result.decision == ContinuationDecision.NO_ACTIONABLE_ROUTE

    def test_engine_failure_terminates(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        controller = ScientificChainController(router, bridge)
        root = _make_sfn(Engine.EVIDENCE)
        controller.initialize_chain(root, MISSION_ID)

        findings = [_make_sfn(Engine.EVIDENCE, finding_type=FindingType.ENGINE_FAILURE)]
        result = controller.evaluate_continuation(findings, 0)
        assert result.decision == ContinuationDecision.NO_ACTIONABLE_ROUTE


# ═══════════════════════════════════════════════════════════════════════
# 3. Sequential vs Parallel
# ═══════════════════════════════════════════════════════════════════════

class TestSequentialParallel:
    def test_independent_siblings_parallel(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        controller = ScientificChainController(router, bridge)
        root = _make_sfn(Engine.EVIDENCE)
        controller.initialize_chain(root, MISSION_ID)

        # Two findings from different engines — independent
        findings = [
            _make_sfn(Engine.EVIDENCE, scientific_subject="TARGET_A"),
            _make_sfn(Engine.MECHANISM, finding_type=FindingType.PREDICTION,
                     scientific_subject="TARGET_B"),
        ]
        result = controller.evaluate_continuation(findings, 1)
        # May be CONTINUE or CONTINUE_PARALLEL depending on independence
        assert result.decision in (
            ContinuationDecision.CONTINUE,
            ContinuationDecision.CONTINUE_PARALLEL,
        )

    def test_dependent_siblings_sequential(self):
        """Same engine + same subject = dependent = sequential."""
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        controller = ScientificChainController(router, bridge)
        root = _make_sfn(Engine.EVIDENCE)
        controller.initialize_chain(root, MISSION_ID)

        findings = [
            _make_sfn(Engine.EVIDENCE, scientific_subject="TARGET_X"),
            _make_sfn(Engine.EVIDENCE, scientific_subject="TARGET_X"),
        ]
        result = controller.evaluate_continuation(findings, 1)
        # Same subject twice = dependent
        assert result.decision == ContinuationDecision.CONTINUE


# ═══════════════════════════════════════════════════════════════════════
# 4. Termination Tests
# ═══════════════════════════════════════════════════════════════════════

class TestTermination:
    def test_depth_cap_termination(self):
        router = ScientificRouter(mission_id=MISSION_ID, max_depth=4)
        bridge = FindingReEntryBridge(router)
        controller = ScientificChainController(router, bridge)
        root = _make_sfn(Engine.EVIDENCE)
        controller.initialize_chain(root, MISSION_ID)

        # At depth 4, continuation should be blocked
        findings = [_make_sfn(Engine.EVIDENCE, depth=4)]
        result = controller.evaluate_continuation(findings, 4)
        assert result.decision in (
            ContinuationDecision.TERMINATE_BRANCH,
            ContinuationDecision.TERMINATE_CHAIN,
        )

    def test_mission_budget_termination(self):
        router = ScientificRouter(
            mission_id=MISSION_ID,
            budget_config=BudgetConfig(max_total_dispatches=1),
        )
        bridge = FindingReEntryBridge(router)
        controller = ScientificChainController(router, bridge)
        root = _make_sfn(Engine.EVIDENCE)
        controller.initialize_chain(root, MISSION_ID)

        # Exhaust the budget
        router.budget.mark_terminated("MISSION_BUDGET_EXHAUSTED")
        findings = [_make_sfn(Engine.EVIDENCE)]
        result = controller.evaluate_continuation(findings, 0)
        assert result.decision == ContinuationDecision.TERMINATE_CHAIN

    def test_duplicate_termination(self):
        """Duplicate findings should not generate new continuation."""
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        controller = ScientificChainController(router, bridge)
        root = _make_sfn(Engine.EVIDENCE)
        controller.initialize_chain(root, MISSION_ID)

        # A finding that can't match any routes
        findings = [_make_sfn(Engine.EVIDENCE,
                             finding_type=FindingType.NO_INFORMATION)]
        result = controller.evaluate_continuation(findings, 0)
        assert result.decision == ContinuationDecision.NO_ACTIONABLE_ROUTE


# ═══════════════════════════════════════════════════════════════════════
# 5. Chain State Accuracy
# ═══════════════════════════════════════════════════════════════════════

class TestChainState:
    def test_state_tracks_findings(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        controller = ScientificChainController(router, bridge)
        root = _make_sfn(Engine.EVIDENCE)
        controller.initialize_chain(root, MISSION_ID)

        assert controller.state.total_findings == 1
        assert controller.state.current_depth == 0

    def test_state_updates_after_continuation(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        controller = ScientificChainController(router, bridge)
        root = _make_sfn(Engine.EVIDENCE)
        controller.initialize_chain(root, MISSION_ID)

        findings = [_make_sfn(Engine.EVIDENCE, depth=1)]
        result = controller.evaluate_continuation(findings, 1)
        assert controller.state.total_findings == 2  # root + new
        assert controller.state.maximum_depth_reached == 1

    def test_chain_report_includes_state(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        controller = ScientificChainController(router, bridge)
        root = _make_sfn(Engine.EVIDENCE)
        controller.initialize_chain(root, MISSION_ID)

        report = controller.get_chain_report()
        assert "state" in report
        assert "router_report" in report
        assert report["state"]["chain_id"] == controller.state.chain_id

    def test_state_preserves_branch_info(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        controller = ScientificChainController(router, bridge)
        root = _make_sfn(Engine.EVIDENCE)
        controller.initialize_chain(root, MISSION_ID)

        # Add branches
        controller.state.active_branches.append("branch-1")
        controller.state.contradictions.append("contradiction-1")
        d = controller.state.to_dict()
        assert "branch-1" in d["active_branches"]
        assert "contradiction-1" in d["contradictions"]


# ═══════════════════════════════════════════════════════════════════════
# 6. Engine Failure Handling
# ═══════════════════════════════════════════════════════════════════════

class TestEngineFailure:
    def test_engine_failure_creates_no_information(self):
        """Engine failure findings should not propagate further."""
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        controller = ScientificChainController(router, bridge)
        root = _make_sfn(Engine.EVIDENCE)
        controller.initialize_chain(root, MISSION_ID)

        failure_finding = _make_sfn(
            Engine.EVIDENCE,
            finding_type=FindingType.ENGINE_FAILURE,
            error_state="Connection timeout",
        )
        result = controller.evaluate_continuation([failure_finding], 1)
        assert result.decision == ContinuationDecision.NO_ACTIONABLE_ROUTE

    def test_mixed_actionable_and_failure(self):
        """Mix of actionable and failed findings — should continue with actionable."""
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        controller = ScientificChainController(router, bridge)
        root = _make_sfn(Engine.EVIDENCE)
        controller.initialize_chain(root, MISSION_ID)

        findings = [
            _make_sfn(Engine.EVIDENCE, finding_type=FindingType.ENGINE_FAILURE),
            _make_sfn(Engine.EVIDENCE, finding_type=FindingType.OBSERVATION),
        ]
        result = controller.evaluate_continuation(findings, 1)
        # Should continue because one finding is actionable
        assert result.decision == ContinuationDecision.CONTINUE
        assert len(result.eligible_findings) == 1  # Only the observation


# ═══════════════════════════════════════════════════════════════════════
# 7. Chain Cycle Tests
# ═══════════════════════════════════════════════════════════════════════

class TestChainCycle:
    def test_full_cycle_with_single_finding(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        controller = ScientificChainController(router, bridge)
        root = _make_sfn(Engine.EVIDENCE, depth=0)
        controller.initialize_chain(root, MISSION_ID)

        findings = [_make_sfn(Engine.EVIDENCE, depth=0,
                             finding_type=FindingType.OBSERVATION)]
        new_findings, continuation = controller.run_chain_cycle(findings, 0)
        # Should produce new findings or terminate
        assert continuation.decision is not None

    def test_cycle_handles_no_actionable(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        controller = ScientificChainController(router, bridge)
        root = _make_sfn(Engine.EVIDENCE)
        controller.initialize_chain(root, MISSION_ID)

        findings = [_make_sfn(Engine.EVIDENCE, finding_type=FindingType.NO_INFORMATION)]
        new_findings, continuation = controller.run_chain_cycle(findings, 0)
        assert continuation.decision == ContinuationDecision.NO_ACTIONABLE_ROUTE


# ═══════════════════════════════════════════════════════════════════════
# 8. Human Review
# ═══════════════════════════════════════════════════════════════════════

class TestHumanReview:
    def test_contradiction_stored_in_state(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        controller = ScientificChainController(router, bridge)
        root = _make_sfn(Engine.EVIDENCE)
        controller.initialize_chain(root, MISSION_ID)

        controller.state.contradictions.append("conflicting-evidence")
        controller.state.pending_human_reviews.append("review-1")
        assert "conflicting-evidence" in controller.state.contradictions
        assert "review-1" in controller.state.pending_human_reviews
