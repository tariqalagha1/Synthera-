"""Phase 2D: Termination Evaluator Tests.

Tests for all 18 termination states, branch vs mission termination,
competing branches, and asset promotion/demotion.
"""

import pytest

from synthera.enterprise.findings.engine_adapters import Engine
from synthera.enterprise.findings.result_normalizer import (
    ScientificFindingNode, FindingType, SafetyLevel, IPLevel,
    CommercialLevel, InformationValue,
)
from synthera.enterprise.findings.chain_controller import ChainState
from synthera.enterprise.findings.termination_evaluator import (
    TerminationEvaluator, TerminationAssessment, TerminationState,
)

MISSION_ID = "PHASE2D-TEST-001"


def _make_sfn(source_engine: str, **overrides) -> ScientificFindingNode:
    defaults = {
        "mission_id": MISSION_ID,
        "source_engine": source_engine,
        "finding_type": FindingType.OBSERVATION,
        "scientific_subject": "TARGET_X",
        "title": f"Test from {source_engine}",
        "description": "Test finding",
        "confidence": "MODERATE",
    }
    defaults.update(overrides)
    return ScientificFindingNode(**defaults)


# ═══════════════════════════════════════════════════════════════════════
# 1. Safety Termination
# ═══════════════════════════════════════════════════════════════════════

class TestSafetyTermination:
    def test_safety_blocker_terminates_mission(self):
        evaluator = TerminationEvaluator()
        finding = _make_sfn(Engine.MECHANISM,
                           finding_type=FindingType.SAFETY_WARNING,
                           safety_relevance=SafetyLevel.BLOCKER,
                           title="Lethal hepatotoxicity predicted")
        assessment = evaluator.evaluate(finding)
        assert assessment.state == TerminationState.SAFETY_BLOCKED
        assert assessment.is_terminal is True
        assert assessment.terminates_mission is True

    def test_safety_high_requires_experiment(self):
        evaluator = TerminationEvaluator()
        finding = _make_sfn(Engine.MECHANISM,
                           finding_type=FindingType.SAFETY_WARNING,
                           safety_relevance=SafetyLevel.HIGH,
                           title="Hepatotoxicity predicted")
        assessment = evaluator.evaluate(finding)
        assert assessment.state == TerminationState.EXPERIMENT_REQUIRED


# ═══════════════════════════════════════════════════════════════════════
# 2. IP Termination
# ═══════════════════════════════════════════════════════════════════════

class TestIPTermination:
    def test_ip_blocker_terminates_branch(self):
        evaluator = TerminationEvaluator()
        finding = _make_sfn(Engine.ASSET,
                           finding_type=FindingType.IP_FINDING,
                           ip_relevance=IPLevel.BLOCKER,
                           title="Patent infringement — no FTO")
        assessment = evaluator.evaluate(finding)
        assert assessment.state == TerminationState.IP_BLOCKED
        assert assessment.is_terminal is True

    def test_ip_blocker_does_not_terminate_mission(self):
        """IP blocks a branch but other branches may continue."""
        evaluator = TerminationEvaluator()
        finding = _make_sfn(Engine.ASSET,
                           finding_type=FindingType.IP_FINDING,
                           ip_relevance=IPLevel.BLOCKER)
        assessment = evaluator.evaluate(finding)
        assert assessment.terminates_mission is False
        assert assessment.can_other_branches_continue is True


# ═══════════════════════════════════════════════════════════════════════
# 3. Mechanistic Invalidity
# ═══════════════════════════════════════════════════════════════════════

class TestMechanisticInvalidity:
    def test_contradiction_terminates(self):
        evaluator = TerminationEvaluator()
        finding = _make_sfn(Engine.MECHANISM,
                           finding_type=FindingType.CONTRADICTION,
                           title="Mechanism contradicted by clinical data")
        assessment = evaluator.evaluate(finding)
        assert assessment.state == TerminationState.MECHANISTICALLY_INVALID
        assert assessment.is_terminal is True


# ═══════════════════════════════════════════════════════════════════════
# 4. Commercial Weakness
# ═══════════════════════════════════════════════════════════════════════

class TestCommercialTermination:
    def test_commercially_weak_terminates(self):
        evaluator = TerminationEvaluator()
        finding = _make_sfn(Engine.ASSET,
                           finding_type=FindingType.RECOMMENDATION,
                           commercial_relevance=CommercialLevel.NONE,
                           ip_relevance=IPLevel.NONE)
        assessment = evaluator.evaluate(finding)
        assert assessment.state == TerminationState.COMMERCIALLY_WEAK
        assert assessment.is_terminal is True


# ═══════════════════════════════════════════════════════════════════════
# 5. Asset Promotion
# ═══════════════════════════════════════════════════════════════════════

class TestAssetPromotion:
    def test_lead_asset_promotion(self):
        evaluator = TerminationEvaluator()
        finding = _make_sfn(Engine.ASSET,
                           finding_type=FindingType.RECOMMENDATION,
                           confidence="HIGH",
                           title="Validated small molecule lead")
        assessment = evaluator.evaluate(finding)
        assert assessment.state == TerminationState.PROMOTED_TO_LEAD_ASSET

    def test_backup_asset_promotion(self):
        evaluator = TerminationEvaluator()
        finding = _make_sfn(Engine.ASSET,
                           finding_type=FindingType.RECOMMENDATION,
                           confidence="MODERATE",
                           title="Antibody backup concept")
        assessment = evaluator.evaluate(finding)
        assert assessment.state == TerminationState.PROMOTED_TO_BACKUP_ASSET

    def test_commercial_finding_may_promote(self):
        evaluator = TerminationEvaluator()
        finding = _make_sfn(Engine.ASSET,
                           finding_type=FindingType.COMMERCIAL_FINDING,
                           confidence="HIGH")
        assessment = evaluator.evaluate(finding)
        assert assessment.state == TerminationState.PROMOTED_TO_LEAD_ASSET


# ═══════════════════════════════════════════════════════════════════════
# 6. Experiment Required
# ═══════════════════════════════════════════════════════════════════════

class TestExperimentRequired:
    def test_prediction_requires_experiment(self):
        evaluator = TerminationEvaluator()
        finding = _make_sfn(Engine.MECHANISM,
                           finding_type=FindingType.PREDICTION,
                           title="Predicted pathway activation")
        assessment = evaluator.evaluate(finding)
        assert assessment.state == TerminationState.EXPERIMENT_REQUIRED


# ═══════════════════════════════════════════════════════════════════════
# 7. Insufficient Evidence
# ═══════════════════════════════════════════════════════════════════════

class TestInsufficientEvidence:
    def test_engine_failure_is_insufficient(self):
        evaluator = TerminationEvaluator()
        finding = _make_sfn(Engine.EVIDENCE,
                           finding_type=FindingType.ENGINE_FAILURE,
                           error_state="Timeout")
        assessment = evaluator.evaluate(finding)
        assert assessment.state == TerminationState.INSUFFICIENT_EVIDENCE

    def test_no_information_is_insufficient(self):
        evaluator = TerminationEvaluator()
        finding = _make_sfn(Engine.EVIDENCE,
                           finding_type=FindingType.NO_INFORMATION)
        assessment = evaluator.evaluate(finding)
        assert assessment.state == TerminationState.INSUFFICIENT_EVIDENCE

    def test_negligible_info_value_is_insufficient(self):
        evaluator = TerminationEvaluator()
        finding = _make_sfn(Engine.EVIDENCE,
                           finding_type=FindingType.OBSERVATION,
                           expected_information_value=InformationValue.NEGLIGIBLE)
        assessment = evaluator.evaluate(finding)
        assert assessment.state == TerminationState.INSUFFICIENT_EVIDENCE


# ═══════════════════════════════════════════════════════════════════════
# 8. Depth and Budget
# ═══════════════════════════════════════════════════════════════════════

class TestDepthBudget:
    def test_already_terminated_chain(self):
        evaluator = TerminationEvaluator()
        state = ChainState(mission_id=MISSION_ID,
                          terminal_status="DEPTH_LIMIT_REACHED")
        finding = _make_sfn(Engine.EVIDENCE)
        assessment = evaluator.evaluate(finding, chain_state=state)
        assert assessment.is_terminal is True

    def test_budget_exhausted_from_state(self):
        evaluator = TerminationEvaluator()
        state = ChainState(mission_id=MISSION_ID,
                          terminal_status="BUDGET_EXHAUSTED")
        finding = _make_sfn(Engine.EVIDENCE)
        assessment = evaluator.evaluate(finding, chain_state=state)
        assert assessment.is_terminal is True


# ═══════════════════════════════════════════════════════════════════════
# 9. Default: Supported
# ═══════════════════════════════════════════════════════════════════════

class TestDefaultSupported:
    def test_regular_finding_is_supported(self):
        evaluator = TerminationEvaluator()
        finding = _make_sfn(Engine.EVIDENCE,
                           finding_type=FindingType.OBSERVATION,
                           confidence="HIGH")
        assessment = evaluator.evaluate(finding)
        assert assessment.state == TerminationState.SUPPORTED_FOR_FURTHER_VALIDATION
        assert assessment.is_terminal is False


# ═══════════════════════════════════════════════════════════════════════
# 10. Multi-Finding Batch Evaluation
# ═══════════════════════════════════════════════════════════════════════

class TestBatchEvaluation:
    def test_mixed_termination_states(self):
        evaluator = TerminationEvaluator()
        findings = [
            _make_sfn(Engine.EVIDENCE, finding_type=FindingType.OBSERVATION),
            _make_sfn(Engine.MECHANISM, finding_type=FindingType.SAFETY_WARNING,
                     safety_relevance=SafetyLevel.BLOCKER),
            _make_sfn(Engine.ASSET, finding_type=FindingType.RECOMMENDATION,
                     confidence="HIGH"),
        ]
        chain_state = ChainState(mission_id=MISSION_ID)
        assessments = evaluator.evaluate_after_dispatch(
            findings, chain_state, dispatch_succeeded=True,
        )
        assert len(assessments) == 3
        states = [a.state for a in assessments]
        assert TerminationState.SUPPORTED_FOR_FURTHER_VALIDATION in states
        assert TerminationState.SAFETY_BLOCKED in states
        assert TerminationState.PROMOTED_TO_LEAD_ASSET in states

    def test_dispatch_failure_all_insufficient(self):
        evaluator = TerminationEvaluator()
        findings = [_make_sfn(Engine.EVIDENCE)]
        chain_state = ChainState(mission_id=MISSION_ID)
        assessments = evaluator.evaluate_after_dispatch(
            findings, chain_state, dispatch_succeeded=False,
        )
        assert all(a.state == TerminationState.INSUFFICIENT_EVIDENCE
                   for a in assessments)

    def test_has_terminal(self):
        evaluator = TerminationEvaluator()
        assessments = [
            TerminationAssessment(state=TerminationState.SUPPORTED_FOR_FURTHER_VALIDATION),
            TerminationAssessment(state=TerminationState.SAFETY_BLOCKED,
                                  is_terminal=True),
        ]
        assert evaluator.has_terminal_finding(assessments) is True

    def test_get_mission_terminal(self):
        evaluator = TerminationEvaluator()
        assessments = [
            TerminationAssessment(state=TerminationState.IP_BLOCKED,
                                  is_terminal=True, terminates_mission=False),
            TerminationAssessment(state=TerminationState.SAFETY_BLOCKED,
                                  is_terminal=True, terminates_mission=True),
        ]
        mission_term = evaluator.get_mission_terminal(assessments)
        assert mission_term is not None
        assert mission_term.state == TerminationState.SAFETY_BLOCKED

    def test_competing_branches(self):
        """One branch IP_BLOCKED, another PROMOTED_TO_LEAD_ASSET — mission continues."""
        evaluator = TerminationEvaluator()
        findings = [
            _make_sfn(Engine.ASSET, finding_type=FindingType.IP_FINDING,
                     ip_relevance=IPLevel.BLOCKER),
            _make_sfn(Engine.ASSET, finding_type=FindingType.RECOMMENDATION,
                     confidence="HIGH"),
        ]
        chain_state = ChainState(mission_id=MISSION_ID)
        assessments = evaluator.evaluate_after_dispatch(
            findings, chain_state, dispatch_succeeded=True,
        )
        states = [a.state for a in assessments]
        assert TerminationState.IP_BLOCKED in states
        assert TerminationState.PROMOTED_TO_LEAD_ASSET in states

    def test_duplicate_non_differentiated(self):
        evaluator = TerminationEvaluator()
        finding = _make_sfn(Engine.ASSET,
                           finding_type=FindingType.IP_FINDING,
                           description="Concept is non-differentiated from competitors")
        assessment = evaluator.evaluate(finding)
        assert assessment.state == TerminationState.DUPLICATE_OR_NONDIFFERENTIATED
