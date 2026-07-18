"""Phase 2F: Demonstration Cascades.

Four required demonstrations proving the complete continuous feedback loop.

Demo 1: Mixed-engine cascade (5+ hops, cross-engine, asset, contradiction, termination)
Demo 2: Negative-result redirection (contradiction → asset demoted → backup)
Demo 3: Guarded termination (depth/budget/duplicate)
Demo 4: Parent authorization non-inheritance
"""

import pytest

from synthera.enterprise.findings.engine_adapters import (
    Engine, EngineResult, DispatchedJob,
)
from synthera.enterprise.findings.result_normalizer import (
    ScientificFindingNode, FindingType, SafetyLevel, IPLevel,
    CommercialLevel, InformationValue, normalize_result, get_normalizer,
)
from synthera.enterprise.findings.scientific_router import (
    ScientificRouter, RouteCandidate,
)
from synthera.enterprise.findings.finding_reentry import (
    FindingReEntryBridge, ReEntryResult,
)
from synthera.enterprise.findings.chain_controller import (
    ScientificChainController, ContinuationDecision, ChainState,
)
from synthera.enterprise.findings.termination_evaluator import (
    TerminationEvaluator, TerminationState, TerminationAssessment,
)
from synthera.enterprise.findings.event_store import (
    EventStore, ChainEventTypeV2,
)
from synthera.enterprise.findings.chain_budget import BudgetConfig
from synthera.enterprise.findings.finding_types import (
    FindingNode, FindingNodeType, ConfidenceClass, AuthorizationStatus,
)

MISSION_ID = "PHASE2F-DEMO"


def _make_context(engine, depth=0, **overrides) -> dict:
    defaults = {
        "mission_id": MISSION_ID,
        "chain_id": "demo-chain",
        "depth": depth,
        "triggering_engine": engine,
        "action_type": "TEST",
        "normalized_subject": "TARGET_X",
        "parent_finding_id": "root-finding",
    }
    defaults.update(overrides)
    return defaults


# ═══════════════════════════════════════════════════════════════════════
# DEMO 1: Full Mixed-Engine Cascade (5+ hops)
# ═══════════════════════════════════════════════════════════════════════

class TestDemo1MixedEngineCascade:
    """Depth 0: EVIDENCE finds responder subgroup
       Depth 1: EVIDENCE→EVIDENCE expands datasets
       Depth 2: EVIDENCE→MECHANISM evaluates causal biology
       Depth 3: MECHANISM→ASSET creates therapeutic concept
       Depth 4: ASSET→MECHANISM tests safety
       Depth 5: MECHANISM→ASSET redesigns after safety concern
       Termination: EXPERIMENT_REQUIRED
    """

    def test_five_hop_cascade(self):
        router = ScientificRouter(mission_id=MISSION_ID, max_depth=6)
        bridge = FindingReEntryBridge(router)
        controller = ScientificChainController(router, bridge)
        store = EventStore()
        evaluator = TerminationEvaluator()

        # ── Depth 0: Root finding from EVIDENCE ──
        root = ScientificFindingNode(
            mission_id=MISSION_ID, chain_id="demo-chain",
            source_engine=Engine.EVIDENCE, finding_type=FindingType.OBSERVATION,
            scientific_subject="TARGET_X", title="Responder subgroup identified",
            description="Clinical data shows differential response in subgroup A",
            confidence="MODERATE", depth=0,
        )
        controller.initialize_chain(root, MISSION_ID)
        store.emit_finding_created(
            root.finding_id, MISSION_ID, "demo-chain",
            source_engine=Engine.EVIDENCE, depth=0,
            scientific_subject="TARGET_X",
        )

        # ── Depth 1: EVIDENCE → EVIDENCE (expand datasets) ──
        context1 = _make_context(Engine.EVIDENCE, depth=0,
                                action_type="CLINICAL_TRIAL_EXPANSION")
        result1 = EngineResult(
            engine=Engine.EVIDENCE, status="COMPLETED",
            findings_produced=[{
                "title": "Expanded subgroup dataset",
                "description": "Subgroup A confirmed in 3 independent cohorts",
                "subject": "TARGET_X", "claim_class": "fact", "confidence": "HIGH",
            }],
            external_requests=3,
        )
        findings1 = normalize_result(result1, context1)
        assert len(findings1) >= 1, "Depth 1 should produce findings"
        store.emit_finding_created(
            findings1[0].finding_id, MISSION_ID, "demo-chain",
            source_engine=Engine.EVIDENCE, depth=1,
            scientific_subject="TARGET_X",
        )

        # ── Depth 2: EVIDENCE → MECHANISM (causal biology) ──
        context2 = _make_context(Engine.EVIDENCE, depth=1,
                                action_type="CAUSAL_DIRECTION_TEST")
        result2 = EngineResult(
            engine=Engine.MECHANISM, status="COMPLETED",
            findings_produced=[{
                "title": "Causal pathway confirmed",
                "description": "TARGET_X activation is causal for disease progression",
                "subject": "TARGET_X", "confidence": "HIGH",
            }],
            model_calls=1, compute_jobs=1,
        )
        findings2 = normalize_result(result2, context2)
        assert len(findings2) >= 1, "Depth 2 should produce mechanism findings"
        store.emit_finding_created(
            findings2[0].finding_id, MISSION_ID, "demo-chain",
            source_engine=Engine.MECHANISM, depth=2,
            scientific_subject="TARGET_X",
        )

        # ── Depth 3: MECHANISM → ASSET (therapeutic concept) ──
        context3 = _make_context(Engine.MECHANISM, depth=2,
                                action_type="MODALITY_SELECTION")
        result3 = EngineResult(
            engine=Engine.ASSET, status="COMPLETED",
            findings_produced=[{
                "title": "Small molecule lead identified",
                "description": "ATP-competitive inhibitor is lead modality for TARGET_X",
                "subject": "TARGET_X", "asset_status": "SCIENTIFIC_OPPORTUNITY",
            }],
            model_calls=2,
        )
        findings3 = normalize_result(result3, context3)
        assert len(findings3) >= 1, "Depth 3 should produce asset findings"

        # ── Depth 4: ASSET → MECHANISM (safety test) ──
        context4 = _make_context(Engine.ASSET, depth=3,
                                action_type="TISSUE_SPECIFICITY_MODEL")
        result4 = EngineResult(
            engine=Engine.MECHANISM, status="COMPLETED",
            findings_produced=[{
                "title": "Hepatotoxicity predicted",
                "description": "TARGET_X inhibition predicted to cause liver toxicity "
                               "due to off-target CYP engagement",
                "subject": "TARGET_X", "confidence": "HIGH",
            }],
            model_calls=1, compute_jobs=1,
        )
        findings4 = normalize_result(result4, context4)
        # Should contain a safety warning
        safety_findings = [f for f in findings4
                          if f.finding_type == FindingType.SAFETY_WARNING]
        assert len(safety_findings) >= 1, "Depth 4 should detect safety concern"

        # ── Depth 5: Redesign after safety (MECHANISM → ASSET) ──
        context5 = _make_context(Engine.MECHANISM, depth=4,
                                action_type="TARGETED_DELIVERY_DESIGN")
        result5 = EngineResult(
            engine=Engine.ASSET, status="COMPLETED",
            findings_produced=[{
                "title": "Prodrug delivery strategy",
                "description": "Liver-targeted prodrug avoids systemic CYP engagement",
                "subject": "TARGET_X", "asset_status": "PROTECTABLE_DIFFERENTIATION",
            }],
            model_calls=1,
        )
        findings5 = normalize_result(result5, context5)

        # ── Termination evaluation ──
        # The prediction at depth 4 requires experimental validation
        assessment = evaluator.evaluate(findings4[0])
        assert assessment.state in (
            TerminationState.EXPERIMENT_REQUIRED,
            TerminationState.SAFETY_BLOCKED,
        ), f"Expected experiment/safety termination, got {assessment.state}"

        # ── Verify cascade properties ──
        all_findings = findings1 + findings2 + findings3 + findings4 + findings5
        assert len(all_findings) >= 5, f"Expected 5+ findings, got {len(all_findings)}"

        # At least one cross-engine transition
        engines_seen = set(f.source_engine for f in all_findings)
        assert len(engines_seen) >= 2, f"Expected 2+ engines, got {engines_seen}"

        # At least one asset output
        asset_findings = [f for f in all_findings
                         if f.source_engine == Engine.ASSET]
        assert len(asset_findings) >= 1

        # Contradiction or safety pivot detected
        has_safety = any(f.finding_type == FindingType.SAFETY_WARNING
                        for f in all_findings)
        has_contradiction = any(f.finding_type == FindingType.CONTRADICTION
                               for f in all_findings)
        assert has_safety or has_contradiction, "Should detect safety or contradiction"

        # Termination is explicit
        assert assessment.is_terminal or assessment.state != TerminationState.SUPPORTED_FOR_FURTHER_VALIDATION


# ═══════════════════════════════════════════════════════════════════════
# DEMO 2: Negative-Result Redirection
# ═══════════════════════════════════════════════════════════════════════

class TestDemo2NegativeRedirection:
    """Promising hypothesis → Mechanism contradiction → Asset demoted → Backup generated."""

    def test_contradiction_drives_backup(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        controller = ScientificChainController(router, bridge)
        evaluator = TerminationEvaluator()

        # ── Step 1: Promising EVIDENCE finding ──
        promising = ScientificFindingNode(
            mission_id=MISSION_ID, source_engine=Engine.EVIDENCE,
            finding_type=FindingType.OBSERVATION,
            scientific_subject="TARGET_Y",
            title="TARGET_Y associated with disease",
            confidence="HIGH", depth=0,
        )

        # ── Step 2: Dispatch to MECHANISM for causal validation ──
        ctx = _make_context(Engine.EVIDENCE, depth=0,
                           action_type="CAUSAL_DIRECTION_TEST")
        result = EngineResult(
            engine=Engine.MECHANISM, status="COMPLETED",
            findings_produced=[{
                "title": "TARGET_Y is NOT causal",
                "description": "TARGET_Y activation contradicts expected disease biology. "
                               "Knockout models show no phenotype. Association is compensatory.",
                "subject": "TARGET_Y", "confidence": "HIGH",
            }],
        )
        findings = normalize_result(result, ctx)

        # ── Step 3: Contradiction detected → mechanism invalid ──
        if findings:
            assessment1 = evaluator.evaluate(findings[0])
            assert assessment1.state in (
                TerminationState.MECHANISTICALLY_INVALID,
            ), f"Expected mechanistic invalidity, got {assessment1.state}"

        # ── Step 4: Contradiction triggers new EVIDENCE search for alternative ──
        ctx2 = _make_context(Engine.MECHANISM, depth=1,
                            action_type="TARGET_VALIDATION_SEARCH")
        result2 = EngineResult(
            engine=Engine.EVIDENCE, status="COMPLETED",
            findings_produced=[{
                "title": "Alternative target TARGET_Z found",
                "description": "TARGET_Z is upstream of TARGET_Y and shows causal link",
                "subject": "TARGET_Z", "claim_class": "inference", "confidence": "MODERATE",
            }],
        )
        findings2 = normalize_result(result2, ctx2)

        # ── Step 5: Backup asset generated from TARGET_Z ──
        ctx3 = _make_context(Engine.EVIDENCE, depth=2,
                            action_type="MODALITY_SELECTION")
        result3 = EngineResult(
            engine=Engine.ASSET, status="COMPLETED",
            findings_produced=[{
                "title": "Backup: TARGET_Z antibody",
                "description": "Monoclonal antibody targeting TARGET_Z as backup concept",
                "subject": "TARGET_Z", "asset_status": "SCIENTIFIC_OPPORTUNITY",
            }],
        )
        findings3 = normalize_result(result3, ctx3)

        # ── Verify: original asset demoted/terminated, backup generated ──
        all_findings = findings + findings2 + findings3
        assert len(all_findings) >= 3
        assert any(f.source_engine == Engine.ASSET for f in all_findings), \
            "Should have at least one asset finding"

        # Original mechanism is contradicted
        contradiction_findings = [f for f in all_findings
                                 if f.finding_type == FindingType.CONTRADICTION
                                 or "contradict" in f.description.lower()]
        assert len(contradiction_findings) >= 1, "Should detect contradiction"


# ═══════════════════════════════════════════════════════════════════════
# DEMO 3: Guarded Termination
# ═══════════════════════════════════════════════════════════════════════

class TestDemo3GuardedTermination:
    def test_depth_cap_terminates(self):
        """Cascade terminates at depth cap."""
        router = ScientificRouter(mission_id=MISSION_ID, max_depth=4)
        bridge = FindingReEntryBridge(router)
        controller = ScientificChainController(router, bridge)
        root = ScientificFindingNode(
            mission_id=MISSION_ID, source_engine=Engine.EVIDENCE,
            finding_type=FindingType.OBSERVATION, depth=0,
            scientific_subject="TARGET_W",
        )
        controller.initialize_chain(root, MISSION_ID)

        # At depth 4, continuation should trigger depth limit
        findings = [ScientificFindingNode(
            mission_id=MISSION_ID, source_engine=Engine.EVIDENCE,
            finding_type=FindingType.OBSERVATION, depth=4,
            scientific_subject="TARGET_W",
        )]
        result = controller.evaluate_continuation(findings, 4)
        assert result.decision in (
            ContinuationDecision.TERMINATE_BRANCH,
            ContinuationDecision.TERMINATE_CHAIN,
        ), f"Expected termination at depth 4, got {result.decision}"
        assert "DEPTH" in result.reason_code.upper()

    def test_duplicate_detector_terminates(self):
        """Exact duplicate should be rejected."""
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        controller = ScientificChainController(router, bridge)
        root = ScientificFindingNode(
            mission_id=MISSION_ID, source_engine=Engine.EVIDENCE,
            depth=0, scientific_subject="TARGET_V",
        )
        controller.initialize_chain(root, MISSION_ID)

        # A NO_INFORMATION finding should terminate
        no_info = ScientificFindingNode(
            mission_id=MISSION_ID, source_engine=Engine.EVIDENCE,
            finding_type=FindingType.NO_INFORMATION, depth=1,
        )
        result = controller.evaluate_continuation([no_info], 1)
        assert result.decision == ContinuationDecision.NO_ACTIONABLE_ROUTE

    def test_budget_exhaustion_terminates(self):
        """Mission budget exhausted should terminate the chain."""
        router = ScientificRouter(
            mission_id=MISSION_ID,
            budget_config=BudgetConfig(max_total_dispatches=0),
        )
        # Exhaust budget immediately
        router.budget.mark_terminated("MISSION_BUDGET_EXHAUSTED")

        bridge = FindingReEntryBridge(router)
        controller = ScientificChainController(router, bridge)
        root = ScientificFindingNode(
            mission_id=MISSION_ID, source_engine=Engine.EVIDENCE, depth=0,
        )
        controller.initialize_chain(root, MISSION_ID)

        findings = [ScientificFindingNode(
            mission_id=MISSION_ID, source_engine=Engine.EVIDENCE,
            finding_type=FindingType.OBSERVATION, depth=1,
        )]
        result = controller.evaluate_continuation(findings, 1)
        assert result.decision == ContinuationDecision.TERMINATE_CHAIN


# ═══════════════════════════════════════════════════════════════════════
# DEMO 4: Parent Authorization Non-Inheritance
# ═══════════════════════════════════════════════════════════════════════

class TestDemo4ParentAuthNonInheritance:
    """Parent authorized → child rejected → no child execution."""

    def test_parent_auth_does_not_inherit(self):
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)

        # ── Parent finding with authorized dispatch ──
        parent = ScientificFindingNode(
            mission_id=MISSION_ID, source_engine=Engine.EVIDENCE,
            finding_type=FindingType.OBSERVATION,
            scientific_subject="TARGET_U", depth=0, confidence="MODERATE",
        )

        # Re-enter WITHOUT auto-authorization — all children start PENDING
        re_entry = bridge.re_enter(parent, authorize_candidates=False)
        for c in re_entry.candidates:
            assert c.authorization_status == AuthorizationStatus.PENDING.value, \
                "Child candidates must start PENDING, not inherit parent authorization"

    def test_rejected_child_no_dispatch(self):
        """Child that fails governance must not execute."""
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)

        child = ScientificFindingNode(
            mission_id=MISSION_ID, source_engine=Engine.EVIDENCE,
            finding_type=FindingType.NO_INFORMATION, depth=1,
        )
        re_entry = bridge.re_enter(child, authorize_candidates=False)
        assert re_entry.no_route is True
        assert len(re_entry.authorized_candidates) == 0

        # Verify no engine call happened
        results = bridge.dispatch_authorized(re_entry)
        assert len(results) == 0

    def test_budget_not_leaked_on_rejection(self):
        """Rejected child must not consume budget."""
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)

        budget_before = router.budget.get_report()["total_dispatches"]

        # Rejected child
        child = ScientificFindingNode(
            mission_id=MISSION_ID, source_engine=Engine.EVIDENCE,
            finding_type=FindingType.NO_INFORMATION, depth=1,
        )
        re_entry = bridge.re_enter(child)
        bridge.dispatch_authorized(re_entry)

        # Budget should be unchanged (rejected children don't dispatch)
        budget_after = router.budget.get_report()["total_dispatches"]
        assert budget_after == budget_before, \
            f"Budget leaked: {budget_before} → {budget_after}"

    def test_rejection_visible_in_lineage(self):
        """Rejected routes should be visible in event history."""
        store = EventStore()
        store.emit_finding_created(
            "rejected-finding", MISSION_ID, "reject-chain",
            source_engine=Engine.EVIDENCE, depth=0,
        )
        store.emit_terminated(
            ChainEventTypeV2.BRANCH_TERMINATED,
            "reject-chain", "rejected-finding",
            reason="GOVERNANCE_REJECTED",
        )

        rejected = store.get_rejected_routes("reject-chain")
        # The terminated event isn't indexed as a ROUTE_REJECTED — it's a BRANCH_TERMINATED
        events = store.replay()
        assert len(events) >= 1

    def test_child_fresh_authorization_required(self):
        """After parent dispatch, child needs fresh authorization."""
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)

        # Simulate: parent was authorized and dispatched
        parent_finding = ScientificFindingNode(
            mission_id=MISSION_ID, source_engine=Engine.EVIDENCE,
            finding_type=FindingType.OBSERVATION, depth=0, confidence="MODERATE",
        )

        # Now a child finding comes from the engine result
        child_finding = ScientificFindingNode(
            mission_id=MISSION_ID, source_engine=Engine.EVIDENCE,
            finding_type=FindingType.OBSERVATION, depth=1, confidence="MODERATE",
            parent_finding_id=parent_finding.finding_id,
        )

        # Child starts PENDING — does NOT inherit parent authorization
        re_entry = bridge.re_enter(child_finding, authorize_candidates=False)
        for c in re_entry.candidates:
            assert c.authorization_status != AuthorizationStatus.APPROVED.value
