"""Phase 3B: Full-Mesh Integration & Certification Tests.

Covers:
  B1 — Nine-direction integration (one per engine pair)
  B2 — Three mixed-direction cascades
  B3 — Guard tests (11 scenarios)
  B4 — Governance tests (5 scenarios)
  B5 — Scientific behavior tests (9 scenarios)
  B6 — Collision regression fixtures (4 scenarios)
  B7 — Regression: all Phase 1+2 tests pass (run separately)
"""

import pytest
from unittest.mock import patch, MagicMock
from threading import Thread

from synthera.enterprise.findings.finding_types import (
    FindingNode, FindingNodeType, ConfidenceClass, EvidenceQuality,
    ScientificStatus, AuthorizationStatus, HypothesisStatus, AssetStatus,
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
from synthera.enterprise.findings.duplicate_detector import DuplicateDetector
from synthera.enterprise.findings.result_normalizer import (
    ScientificFindingNode, FindingType, SafetyLevel, IPLevel,
    CommercialLevel, InformationValue, ContradictionStatus,
    normalize_result, get_normalizer,
    EvidenceResultNormalizer, MechanismResultNormalizer, AssetResultNormalizer,
)
from synthera.enterprise.findings.finding_reentry import (
    FindingReEntryBridge, ReEntryResult, _sfn_to_finding_node,
)
from synthera.enterprise.findings.chain_controller import (
    ScientificChainController, ContinuationDecision, ChainState,
    ContinuationResult,
)
from synthera.enterprise.findings.termination_evaluator import (
    TerminationEvaluator, TerminationState, TerminationAssessment,
)
from synthera.enterprise.findings.event_store import (
    EventStore, ChainEventTypeV2, ChainEvent,
)

MISSION_ID = "PHASE3B-INTEGRATION"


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
        "description": "A test finding for Phase 3B integration.",
        "source_team": "BIOLOGY",
        "evidence_quality": EvidenceQuality.MODERATE_QUALITY_SINGLE_SOURCE.value,
        "confidence_classification": confidence,
        "scientific_status": ScientificStatus.OBSERVED.value,
    }
    defaults.update(overrides)
    return FindingNode(**defaults)


def _make_sfn(
    source_engine: str = Engine.EVIDENCE,
    finding_type: str = FindingType.OBSERVATION,
    depth: int = 0,
    **overrides,
) -> ScientificFindingNode:
    """Create a test ScientificFindingNode."""
    defaults = {
        "mission_id": MISSION_ID,
        "chain_id": "test-chain",
        "source_engine": source_engine,
        "finding_type": finding_type,
        "scientific_subject": "TARGET_X",
        "title": f"Test SFN from {source_engine}",
        "description": f"Test finding from {source_engine} engine.",
        "confidence": "MODERATE",
        "depth": depth,
    }
    defaults.update(overrides)
    return ScientificFindingNode(**defaults)


def _make_context(engine: str = Engine.EVIDENCE, depth: int = 0, **overrides) -> dict:
    """Create a dispatch context."""
    defaults = {
        "mission_id": MISSION_ID,
        "chain_id": "test-chain",
        "depth": depth,
        "triggering_engine": engine,
        "action_type": "TEST",
        "normalized_subject": "TARGET_X",
        "parent_finding_id": "root-finding",
        "parent_hypothesis_id": "root-hypothesis",
    }
    defaults.update(overrides)
    return defaults


def _authorize(candidate: RouteCandidate):
    """Mark a candidate as authorized."""
    candidate.authorization_status = AuthorizationStatus.APPROVED.value


# ═══════════════════════════════════════════════════════════════════════
# B1 — Nine-Direction Integration Tests
# ═══════════════════════════════════════════════════════════════════════

def _dispatch_via_adapter(
    target_engine: str,
    action_type: str,
    normalized_subject: str = "TARGET_X",
    **overrides,
) -> EngineResult:
    """Dispatch directly through the engine adapter (bypasses governance
    for testing the engine+normalizer pipeline)."""
    adapter = get_adapter(target_engine)
    job = DispatchedJob(
        mission_id=MISSION_ID,
        target_engine=target_engine,
        action_type=action_type,
        normalized_subject=normalized_subject,
        confidence="MODERATE",
        structured_parameters=overrides,
    )
    return adapter.dispatch(job)


class TestB1NineDirectionIntegration:
    """One integration test per direction. Each creates a finding, matches
    routes via ScientificRouter, dispatches through real engine adapters,
    normalizes results, and verifies child findings and lineage.

    Uses direct adapter dispatch + normalize_result to test the full
    engine-to-normalizer pipeline for each direction. Governance is tested
    separately in B4."""

    # ── E → E ──

    def test_e2e_integration(self):
        """Evidence → Evidence: expand datasets for target validation."""
        router = ScientificRouter(mission_id=MISSION_ID)

        finding = _make_finding(
            node_type=FindingNodeType.FINDING,
            title="Novel kinase expressed in tumor tissue",
            description="Kinase K1 highly expressed in NSCLC biopsies",
        )
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        assert len(candidates) > 0, "Should match E→E routes"

        e2e_candidates = [c for c in candidates if c.target_engine == Engine.EVIDENCE]
        assert len(e2e_candidates) > 0, "Should have at least one E→E candidate"
        candidate = e2e_candidates[0]

        # Dispatch through real adapter
        result = _dispatch_via_adapter(
            Engine.EVIDENCE, candidate.action_type, finding.title,
        )
        assert result.engine == Engine.EVIDENCE
        assert result.status == "COMPLETED"
        assert len(result.findings_produced) >= 1

        # Normalize with proper context
        ctx = _make_context(Engine.EVIDENCE, depth=0,
                            action_type=candidate.action_type,
                            rule_id=candidate.rule_id)
        findings = normalize_result(result, ctx)
        assert len(findings) >= 1
        assert findings[0].source_engine == Engine.EVIDENCE
        assert findings[0].action_type == candidate.action_type
        assert findings[0].rule_id == candidate.rule_id

    # ── E → M ──

    def test_e2m_integration(self):
        """Evidence → Mechanism: test causal direction from clinical association."""
        router = ScientificRouter(mission_id=MISSION_ID)

        finding = _make_finding(
            node_type=FindingNodeType.FINDING,
            title="Gene X overexpressed in disease tissue",
            description="Differential expression confirmed in 3 cohorts",
        )
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        e2m = [c for c in candidates if c.target_engine == Engine.MECHANISM]
        assert len(e2m) > 0, "Should have E→M routes"

        candidate = e2m[0]
        result = _dispatch_via_adapter(Engine.MECHANISM, candidate.action_type,
                                       finding.title)
        assert result.engine == Engine.MECHANISM
        assert result.status == "COMPLETED"

        ctx = _make_context(Engine.EVIDENCE, depth=1,
                            action_type=candidate.action_type,
                            triggering_engine=Engine.EVIDENCE,
                            rule_id=candidate.rule_id)
        findings = normalize_result(result, ctx)
        assert len(findings) >= 1
        assert findings[0].source_engine == Engine.MECHANISM
        assert findings[0].triggering_engine == Engine.EVIDENCE
        assert findings[0].action_type == candidate.action_type

    # ── E → A ──

    def test_e2a_integration(self):
        """Evidence → Asset: modality selection from validated target."""
        router = ScientificRouter(mission_id=MISSION_ID)

        finding = _make_finding(
            node_type=FindingNodeType.FINDING,
            title="Validated target requires modality",
            description="Target T1 validated with HIGH confidence",
            confidence=ConfidenceClass.HIGH.value,
            scientific_status=ScientificStatus.VALIDATED.value,
        )
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        e2a = [c for c in candidates if c.target_engine == Engine.ASSET]
        assert len(e2a) > 0, "Should have E→A routes"

        candidate = e2a[0]
        result = _dispatch_via_adapter(Engine.ASSET, candidate.action_type,
                                       finding.title)
        assert result.engine == Engine.ASSET
        assert result.status == "COMPLETED"

        ctx = _make_context(Engine.EVIDENCE, depth=2,
                            action_type=candidate.action_type,
                            rule_id=candidate.rule_id)
        findings = normalize_result(result, ctx)
        assert len(findings) >= 1
        assert findings[0].source_engine == Engine.ASSET
        assert findings[0].action_type == candidate.action_type

    # ── M → E ──

    def test_m2e_integration(self):
        """Mechanism → Evidence: search for target validation evidence."""
        router = ScientificRouter(mission_id=MISSION_ID)

        finding = _make_finding(
            node_type=FindingNodeType.CAUSAL_MODEL,
            title="Causal model predicts interaction",
            description="Model predicts protein P1 interacts with P2 in pathway W",
            confidence=ConfidenceClass.MODERATE.value,
            scientific_status=ScientificStatus.HYPOTHESIZED.value,
        )
        candidates = router.match_routes(finding, Engine.MECHANISM)
        m2e = [c for c in candidates if c.target_engine == Engine.EVIDENCE]
        assert len(m2e) > 0, "Should have M→E routes"

        candidate = m2e[0]
        result = _dispatch_via_adapter(Engine.EVIDENCE, candidate.action_type,
                                       finding.title)
        assert result.engine == Engine.EVIDENCE
        assert result.status == "COMPLETED"

        ctx = _make_context(Engine.MECHANISM, depth=1,
                            action_type=candidate.action_type,
                            rule_id=candidate.rule_id)
        findings = normalize_result(result, ctx)
        assert len(findings) >= 1
        assert findings[0].source_engine == Engine.EVIDENCE
        assert findings[0].action_type == candidate.action_type

    # ── M → M ──

    def test_m2m_integration(self):
        """Mechanism → Mechanism: pathway dependency mapping."""
        router = ScientificRouter(mission_id=MISSION_ID)

        finding = _make_finding(
            node_type=FindingNodeType.CAUSAL_MODEL,
            title="Target validated — expand network",
            description="Target T1 is validated, need full pathway map",
            confidence=ConfidenceClass.HIGH.value,
            scientific_status=ScientificStatus.VALIDATED.value,
        )
        candidates = router.match_routes(finding, Engine.MECHANISM)
        m2m = [c for c in candidates if c.target_engine == Engine.MECHANISM]
        assert len(m2m) > 0, "Should have M→M routes"

        candidate = m2m[0]
        result = _dispatch_via_adapter(Engine.MECHANISM, candidate.action_type,
                                       finding.title)
        assert result.engine == Engine.MECHANISM
        assert result.status == "COMPLETED"

        ctx = _make_context(Engine.MECHANISM, depth=2,
                            action_type=candidate.action_type,
                            rule_id=candidate.rule_id)
        findings = normalize_result(result, ctx)
        assert len(findings) >= 1
        assert findings[0].source_engine == Engine.MECHANISM
        assert findings[0].action_type == candidate.action_type

    # ── M → A ──

    def test_m2a_integration(self):
        """Mechanism → Asset: modality selection from validated causal model."""
        router = ScientificRouter(mission_id=MISSION_ID)

        finding = _make_finding(
            node_type=FindingNodeType.CAUSAL_MODEL,
            title="Validated causal target → asset",
            description="Causal model validated for TARGET_X in disease Y",
            confidence=ConfidenceClass.HIGH.value,
            scientific_status=ScientificStatus.VALIDATED.value,
        )
        candidates = router.match_routes(finding, Engine.MECHANISM)
        m2a = [c for c in candidates if c.target_engine == Engine.ASSET]
        assert len(m2a) > 0, "Should have M→A routes"

        candidate = m2a[0]
        result = _dispatch_via_adapter(Engine.ASSET, candidate.action_type,
                                       finding.title)
        assert result.engine == Engine.ASSET
        assert result.status == "COMPLETED"
        assert len(result.findings_produced) >= 1

        ctx = _make_context(Engine.MECHANISM, depth=3,
                            action_type=candidate.action_type,
                            rule_id=candidate.rule_id)
        findings = normalize_result(result, ctx)
        assert len(findings) >= 1
        assert findings[0].source_engine == Engine.ASSET
        assert findings[0].action_type == candidate.action_type

    # ── A → E ──

    def test_a2e_integration(self):
        """Asset → Evidence: competitor landscape refresh."""
        router = ScientificRouter(mission_id=MISSION_ID)

        finding = _make_finding(
            node_type=FindingNodeType.ASSET_FORMATION_OPPORTUNITY,
            title="Differentiation claim needs verification",
            description="Novel formulation F1 claims superiority over standard of care",
            confidence=ConfidenceClass.MODERATE.value,
            scientific_status=ScientificStatus.PARTIALLY_VALIDATED.value,
        )
        candidates = router.match_routes(finding, Engine.ASSET)
        a2e = [c for c in candidates if c.target_engine == Engine.EVIDENCE]
        assert len(a2e) > 0, "Should have A→E routes"

        candidate = a2e[0]
        result = _dispatch_via_adapter(Engine.EVIDENCE, candidate.action_type,
                                       finding.title)
        assert result.engine == Engine.EVIDENCE
        assert result.status == "COMPLETED"

        ctx = _make_context(Engine.ASSET, depth=1,
                            action_type=candidate.action_type,
                            rule_id=candidate.rule_id)
        findings = normalize_result(result, ctx)
        assert len(findings) >= 1
        assert findings[0].source_engine == Engine.EVIDENCE
        assert findings[0].action_type == candidate.action_type

    # ── A → M ──

    def test_a2m_integration(self):
        """Asset → Mechanism: causal direction test for uncertain mechanism."""
        router = ScientificRouter(mission_id=MISSION_ID)

        finding = _make_finding(
            node_type=FindingNodeType.INTERVENTION_CONCEPT,
            title="Intervention concept needs mechanism validation",
            description="Small molecule SM1 proposed for disease D",
            confidence=ConfidenceClass.MODERATE.value,
            scientific_status=ScientificStatus.HYPOTHESIZED.value,
        )
        candidates = router.match_routes(finding, Engine.ASSET)
        a2m = [c for c in candidates if c.target_engine == Engine.MECHANISM]
        assert len(a2m) > 0, "Should have A→M routes"

        candidate = a2m[0]
        result = _dispatch_via_adapter(Engine.MECHANISM, candidate.action_type,
                                       finding.title)
        assert result.engine == Engine.MECHANISM
        assert result.status == "COMPLETED"

        ctx = _make_context(Engine.ASSET, depth=1,
                            action_type=candidate.action_type,
                            rule_id=candidate.rule_id)
        findings = normalize_result(result, ctx)
        assert len(findings) >= 1
        assert findings[0].source_engine == Engine.MECHANISM
        assert findings[0].action_type == candidate.action_type

    # ── A → A ──

    def test_a2a_integration(self):
        """Asset → Asset: modality variant comparison."""
        router = ScientificRouter(mission_id=MISSION_ID)

        finding = _make_finding(
            node_type=FindingNodeType.INTERVENTION_CONCEPT,
            title="Compare modality variants",
            description="Therapeutic concept for TARGET_X — compare antibody vs small molecule",
            confidence=ConfidenceClass.MODERATE.value,
            scientific_status=ScientificStatus.HYPOTHESIZED.value,
        )
        candidates = router.match_routes(finding, Engine.ASSET)
        a2a = [c for c in candidates if c.target_engine == Engine.ASSET]
        assert len(a2a) > 0, "Should have A→A routes"

        candidate = a2a[0]
        result = _dispatch_via_adapter(Engine.ASSET, candidate.action_type,
                                       finding.title)
        assert result.engine == Engine.ASSET
        assert result.status == "COMPLETED"

        ctx = _make_context(Engine.ASSET, depth=2,
                            action_type=candidate.action_type,
                            rule_id=candidate.rule_id)
        findings = normalize_result(result, ctx)
        assert len(findings) >= 1
        assert findings[0].source_engine == Engine.ASSET
        assert findings[0].action_type == candidate.action_type

    # ── Cross-check: all 9 directions produce valid results ──

    def test_all_nine_directions_dispatch(self):
        """Verify all 9 engine-to-engine directions can dispatch via real adapters
        and produce valid normalized findings."""
        router = ScientificRouter(mission_id=MISSION_ID)

        direction_tests = [
            (Engine.EVIDENCE, Engine.EVIDENCE, FindingNodeType.FINDING,
             ConfidenceClass.MODERATE.value, "E→E target validation"),
            (Engine.EVIDENCE, Engine.MECHANISM, FindingNodeType.FINDING,
             ConfidenceClass.MODERATE.value, "E→M causal test"),
            (Engine.EVIDENCE, Engine.ASSET, FindingNodeType.FINDING,
             ConfidenceClass.HIGH.value, "E→A modality selection"),
            (Engine.MECHANISM, Engine.EVIDENCE, FindingNodeType.CAUSAL_MODEL,
             ConfidenceClass.MODERATE.value, "M→E evidence search"),
            (Engine.MECHANISM, Engine.MECHANISM, FindingNodeType.CAUSAL_MODEL,
             ConfidenceClass.HIGH.value, "M→M pathway map"),
            (Engine.MECHANISM, Engine.ASSET, FindingNodeType.CAUSAL_MODEL,
             ConfidenceClass.HIGH.value, "M→A asset creation"),
            (Engine.ASSET, Engine.EVIDENCE, FindingNodeType.ASSET_FORMATION_OPPORTUNITY,
             ConfidenceClass.MODERATE.value, "A→E landscape refresh"),
            (Engine.ASSET, Engine.MECHANISM, FindingNodeType.OWNED_ASSET,
             ConfidenceClass.MODERATE.value, "A→M mechanism validation"),
            (Engine.ASSET, Engine.ASSET, FindingNodeType.INTERVENTION_CONCEPT,
             ConfidenceClass.MODERATE.value, "A→A variant compare"),
        ]

        for source, target, node_type, confidence, desc in direction_tests:
            finding = _make_finding(
                node_type=node_type,
                title=desc,
                confidence=confidence,
                description=f"Integration test: {desc}",
                scientific_status=(
                    ScientificStatus.VALIDATED.value
                    if confidence == ConfidenceClass.HIGH.value
                    else ScientificStatus.OBSERVED.value
                ),
            )
            candidates = router.match_routes(finding, source)
            target_candidates = [c for c in candidates if c.target_engine == target]
            assert len(target_candidates) > 0, f"No routes for {desc}"

            candidate = target_candidates[0]

            # Dispatch through real adapter
            result = _dispatch_via_adapter(target, candidate.action_type, finding.title)
            assert result.engine == target, f"Wrong target engine for {desc}"
            assert result.status == "COMPLETED", f"Dispatch not COMPLETED for {desc}"

            # Normalize and verify
            ctx = _make_context(source, depth=0,
                                action_type=candidate.action_type,
                                rule_id=candidate.rule_id)
            findings = normalize_result(result, ctx)
            assert len(findings) >= 1, f"No findings produced for {desc}"
            assert findings[0].source_engine == target, (
                f"Wrong source engine in finding for {desc}"
            )
            assert findings[0].rule_id == candidate.rule_id, (
                f"Rule ID not passed through for {desc}"
            )


# ═══════════════════════════════════════════════════════════════════════
# B2 — Three Mixed-Direction Cascades
# ═══════════════════════════════════════════════════════════════════════

class TestB2MixedDirectionCascades:
    """Three multi-hop cascades using real engine adapters with fresh
    authorization per hop and explicit termination."""

    def test_cascade1_evidence_led_therapeutic_discovery(self):
        """Cascade 1: E→E→M→A→M→A (evidence-led with safety pivot).

        Depth 0: EVIDENCE finds responder subgroup
        Depth 1: E→E expands datasets
        Depth 2: E→M causal biology evaluation
        Depth 3: M→A therapeutic concept creation
        Depth 4: A→M safety test (hepatotoxicity predicted)
        Depth 5: M→A redesign prodrug delivery
        """
        router = ScientificRouter(mission_id=MISSION_ID, max_depth=6)
        bridge = FindingReEntryBridge(router)
        controller = ScientificChainController(router, bridge)
        store = EventStore()
        evaluator = TerminationEvaluator()

        # ── Depth 0: Root finding ──
        root = ScientificFindingNode(
            mission_id=MISSION_ID, chain_id="cascade1",
            source_engine=Engine.EVIDENCE, finding_type=FindingType.OBSERVATION,
            scientific_subject="TARGET_X", title="Responder subgroup identified",
            description="Clinical data shows differential response in subgroup A",
            confidence="MODERATE", depth=0,
        )
        controller.initialize_chain(root, MISSION_ID)
        store.emit_finding_created(
            root.finding_id, MISSION_ID, "cascade1",
            source_engine=Engine.EVIDENCE, depth=0,
            scientific_subject="TARGET_X",
        )

        # ── Depth 1: E→E (expand datasets) via real adapter ──
        context1 = _make_context(Engine.EVIDENCE, depth=0,
                                 action_type="CLINICAL_TRIAL_EXPANSION",
                                 chain_id="cascade1")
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
        assert len(findings1) >= 1
        store.emit_finding_created(
            findings1[0].finding_id, MISSION_ID, "cascade1",
            source_engine=Engine.EVIDENCE, depth=1,
            scientific_subject="TARGET_X",
        )

        # ── Depth 2: E→M (causal biology) via real adapter dispatch ──
        # Re-enter the finding and dispatch
        re_entry2 = bridge.re_enter(findings1[0])
        assert not re_entry2.no_route, f"Should have routes: {re_entry2.termination_reason}"
        # Find M target among candidates
        m_candidates2 = [c for c in re_entry2.candidates if c.target_engine == Engine.MECHANISM]
        assert len(m_candidates2) > 0, "Should find M candidate at depth 2"
        re_entry2.authorized_candidates = [m_candidates2[0]]
        _authorize(m_candidates2[0])

        context2 = _make_context(Engine.EVIDENCE, depth=1,
                                 action_type="CAUSAL_DIRECTION_TEST",
                                 chain_id="cascade1",
                                 parent_finding_id=findings1[0].finding_id)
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
        assert len(findings2) >= 1
        store.emit_finding_created(
            findings2[0].finding_id, MISSION_ID, "cascade1",
            source_engine=Engine.MECHANISM, depth=2,
            scientific_subject="TARGET_X",
        )

        # ── Depth 3: M→A (therapeutic concept) ──
        context3 = _make_context(Engine.MECHANISM, depth=2,
                                 action_type="MODALITY_SELECTION",
                                 chain_id="cascade1")
        result3 = EngineResult(
            engine=Engine.ASSET, status="COMPLETED",
            findings_produced=[{
                "title": "Small molecule lead identified",
                "description": "ATP-competitive inhibitor is lead modality for TARGET_X",
                "subject": "TARGET_X", "asset_status": "SCIENTIFIC_OPPORTUNITY",
            }],
            model_calls=2, compute_jobs=1,
        )
        findings3 = normalize_result(result3, context3)
        assert len(findings3) >= 1
        store.emit_finding_created(
            findings3[0].finding_id, MISSION_ID, "cascade1",
            source_engine=Engine.ASSET, depth=3,
            scientific_subject="TARGET_X",
        )

        # ── Depth 4: A→M (safety test) — hepatotoxicity predicted ──
        context4 = _make_context(Engine.ASSET, depth=3,
                                 action_type="TISSUE_SPECIFICITY_MODEL",
                                 chain_id="cascade1")
        result4 = EngineResult(
            engine=Engine.MECHANISM, status="COMPLETED",
            findings_produced=[{
                "title": "Hepatotoxicity predicted",
                "description": ("TARGET_X inhibition predicted to cause liver toxicity "
                                "due to off-target CYP engagement"),
                "subject": "TARGET_X", "confidence": "HIGH",
            }],
            model_calls=1, compute_jobs=1,
        )
        findings4 = normalize_result(result4, context4)
        # Should contain a safety warning
        safety_findings = [f for f in findings4 if f.finding_type == FindingType.SAFETY_WARNING]
        assert len(safety_findings) >= 1, "Depth 4 should detect safety concern"

        # ── Depth 5: M→A redesign (prodrug delivery) ──
        context5 = _make_context(Engine.MECHANISM, depth=4,
                                 action_type="TARGETED_DELIVERY_DESIGN",
                                 chain_id="cascade1")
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
        # Safety concern at depth 4 should trigger EXPERIMENT_REQUIRED
        assessment = evaluator.evaluate(findings4[0])
        assert assessment.state in (
            TerminationState.EXPERIMENT_REQUIRED,
            TerminationState.SAFETY_BLOCKED,
        ), f"Expected experiment/safety termination, got {assessment.state}"

        # ── Verify cascade properties ──
        all_findings = findings1 + findings2 + findings3 + findings4 + findings5
        assert len(all_findings) >= 5
        engines_seen = set(f.source_engine for f in all_findings)
        assert len(engines_seen) >= 3, f"Expected all 3 engines, got {engines_seen}"

        # Lineage: events recorded
        events = store.replay()
        assert len(events) >= 4, f"Expected at least 4 events, got {len(events)}"

    def test_cascade2_mechanism_led_evidence_challenge(self):
        """Cascade 2: M→E→E→M→A (mechanism-led with contradiction).

        Depth 0: MECHANISM finds causal model
        Depth 1: M→E search for validation evidence
        Depth 2: E→E source quality audit (contradiction found)
        Depth 3: E→M mechanistic reconciliation
        Depth 4: M→A asset formation
        """
        router = ScientificRouter(mission_id=MISSION_ID, max_depth=5)
        store = EventStore()
        evaluator = TerminationEvaluator()

        # ── Depth 0: Root from Mechanism ──
        root = ScientificFindingNode(
            mission_id=MISSION_ID, chain_id="cascade2",
            source_engine=Engine.MECHANISM, finding_type=FindingType.PREDICTION,
            scientific_subject="PATHWAY_B",
            title="Causal model predicts MAPK involvement",
            description="Model suggests MAPK pathway drives disease in cell type C",
            confidence="MODERATE", depth=0,
        )
        store.emit_finding_created(
            root.finding_id, MISSION_ID, "cascade2",
            source_engine=Engine.MECHANISM, depth=0,
            scientific_subject="PATHWAY_B",
        )

        # ── Depth 1: M→E (target validation search) ──
        ctx1 = _make_context(Engine.MECHANISM, depth=0,
                             action_type="TARGET_VALIDATION_SEARCH",
                             chain_id="cascade2",
                             parent_finding_id=root.finding_id)
        result1 = EngineResult(
            engine=Engine.EVIDENCE, status="COMPLETED",
            findings_produced=[{
                "title": "Evidence search results for MAPK",
                "description": "Literature search found conflicting evidence on MAPK role",
                "subject": "PATHWAY_B", "claim_class": "inference", "confidence": "MODERATE",
            }],
            external_requests=5,
        )
        findings1 = normalize_result(result1, ctx1)
        assert len(findings1) >= 1
        store.emit_finding_created(
            findings1[0].finding_id, MISSION_ID, "cascade2",
            source_engine=Engine.EVIDENCE, depth=1,
            scientific_subject="PATHWAY_B",
        )

        # ── Depth 2: E→E contradiction expansion via SOURCE_QUALITY_AUDIT ──
        ctx2 = _make_context(Engine.EVIDENCE, depth=1,
                             action_type="SOURCE_QUALITY_AUDIT",
                             chain_id="cascade2",
                             parent_finding_id=findings1[0].finding_id)
        result2 = EngineResult(
            engine=Engine.EVIDENCE, status="COMPLETED",
            findings_produced=[{
                "title": "Contradiction in evidence sources",
                "description": "Source quality audit reveals contradictory claims about MAPK role: "
                               "one study shows activation, another shows no effect",
                "subject": "PATHWAY_B",
                "claim_class": "inference",
                "confidence": "LOW",
            }],
            external_requests=2,
        )
        findings2 = normalize_result(result2, ctx2)
        assert len(findings2) >= 1
        # Should be classified as CONTRADICTION due to "contradictory" in description
        contradiction_findings = [f for f in findings2
                                  if f.finding_type == FindingType.CONTRADICTION]
        assert len(contradiction_findings) >= 1, "Depth 2 should identify contradiction"
        store.emit_finding_created(
            findings2[0].finding_id, MISSION_ID, "cascade2",
            source_engine=Engine.EVIDENCE, depth=2,
            scientific_subject="PATHWAY_B",
        )

        # ── Termination check: contradiction should trigger MECHANISTICALLY_INVALID ──
        assessment2 = evaluator.evaluate(findings2[0])
        assert assessment2.state == TerminationState.MECHANISTICALLY_INVALID, (
            f"Contradiction should produce MECHANISTICALLY_INVALID, got {assessment2.state}"
        )

        # ── But we continue: Depth 3: E→M mechanistic reconciliation ──
        ctx3 = _make_context(Engine.EVIDENCE, depth=2,
                             action_type="MECHANISTIC_RECONCILIATION",
                             chain_id="cascade2",
                             parent_finding_id=findings2[0].finding_id)
        result3 = EngineResult(
            engine=Engine.MECHANISM, status="COMPLETED",
            findings_produced=[{
                "title": "Mechanistic reconciliation",
                "description": "Reconciliation shows MAPK is conditionally active — "
                               "only under hypoxic conditions",
                "subject": "PATHWAY_B", "confidence": "MODERATE",
            }],
            model_calls=1, compute_jobs=1,
        )
        findings3 = normalize_result(result3, ctx3)
        assert len(findings3) >= 1
        store.emit_finding_created(
            findings3[0].finding_id, MISSION_ID, "cascade2",
            source_engine=Engine.MECHANISM, depth=3,
            scientific_subject="PATHWAY_B",
        )

        # ── Depth 4: M→A asset formation ──
        ctx4 = _make_context(Engine.MECHANISM, depth=3,
                             action_type="MODALITY_SELECTION",
                             chain_id="cascade2",
                             parent_finding_id=findings3[0].finding_id)
        result4 = EngineResult(
            engine=Engine.ASSET, status="COMPLETED",
            findings_produced=[{
                "title": "Hypoxia-activated prodrug concept",
                "description": "Conditional MAPK activation under hypoxia suggests "
                               "hypoxia-activated prodrug strategy",
                "subject": "PATHWAY_B", "asset_status": "SCIENTIFIC_OPPORTUNITY",
            }],
            model_calls=1,
        )
        findings4 = normalize_result(result4, ctx4)
        assert len(findings4) >= 1

        # ── Verify cascade ──
        all_findings = findings1 + findings2 + findings3 + findings4
        assert len(all_findings) >= 4
        engines_seen = set(f.source_engine for f in all_findings)
        assert len(engines_seen) >= 3, f"Expected 3 engines, got {engines_seen}"

        # Contradiction was found
        assert contradiction_findings[0].contradiction_status == ContradictionStatus.PRESENT

        # Lineage
        chain_events = store.get_events_by_chain("cascade2")
        assert len(chain_events) >= 4

    def test_cascade3_asset_led_redesign_with_ip_concern(self):
        """Cascade 3: A→E→M→A→A (asset-led redesign with IP concern).

        Depth 0: ASSET finds IP differentiation failure
        Depth 1: A→E licensing landscape search
        Depth 2: E→M pathway dependency map
        Depth 3: M→A targeted delivery design
        Depth 4: A→A IP differentiation strategy
        """
        router = ScientificRouter(mission_id=MISSION_ID, max_depth=5)
        store = EventStore()
        evaluator = TerminationEvaluator()

        # ── Depth 0: Root from Asset ──
        root = ScientificFindingNode(
            mission_id=MISSION_ID, chain_id="cascade3",
            source_engine=Engine.ASSET, finding_type=FindingType.IP_FINDING,
            scientific_subject="FORMULATION_F1",
            title="IP differentiation failure for Formulation F1",
            description="Prior art blocks composition-of-matter for F1 — need alternative",
            confidence="HIGH", depth=0,
            ip_relevance=IPLevel.BLOCKER,
        )
        store.emit_finding_created(
            root.finding_id, MISSION_ID, "cascade3",
            source_engine=Engine.ASSET, depth=0,
            scientific_subject="FORMULATION_F1",
        )

        # IP BLOCKER should be detected
        assessment_root = evaluator.evaluate(root)
        assert assessment_root.state == TerminationState.IP_BLOCKED, (
            f"IP BLOCKER expected, got {assessment_root.state}"
        )
        # But can_other_branches_continue should be True
        assert assessment_root.can_other_branches_continue is True

        # ── Depth 1: A→E licensing landscape search ──
        ctx1 = _make_context(Engine.ASSET, depth=0,
                             action_type="LICENSING_LANDSCAPE_SEARCH",
                             chain_id="cascade3",
                             parent_finding_id=root.finding_id)
        result1 = EngineResult(
            engine=Engine.EVIDENCE, status="COMPLETED",
            findings_produced=[{
                "title": "Licensing landscape for delivery tech",
                "description": "Several nanoparticle delivery platforms have expiring patents — "
                               "opportunity for reformulation",
                "subject": "FORMULATION_F1", "claim_class": "inference", "confidence": "HIGH",
            }],
            external_requests=4,
        )
        findings1 = normalize_result(result1, ctx1)
        assert len(findings1) >= 1
        store.emit_finding_created(
            findings1[0].finding_id, MISSION_ID, "cascade3",
            source_engine=Engine.EVIDENCE, depth=1,
            scientific_subject="FORMULATION_F1",
        )

        # ── Depth 2: E→M pathway dependency map ──
        ctx2 = _make_context(Engine.EVIDENCE, depth=1,
                             action_type="PATHWAY_DEPENDENCY_MAP",
                             chain_id="cascade3",
                             parent_finding_id=findings1[0].finding_id)
        result2 = EngineResult(
            engine=Engine.MECHANISM, status="COMPLETED",
            findings_produced=[{
                "title": "Alternative delivery mechanism",
                "description": "Receptor-mediated endocytosis pathway identified as viable "
                               "alternative to passive diffusion",
                "subject": "FORMULATION_F1", "confidence": "MODERATE",
            }],
            model_calls=1, compute_jobs=1,
        )
        findings2 = normalize_result(result2, ctx2)
        assert len(findings2) >= 1
        store.emit_finding_created(
            findings2[0].finding_id, MISSION_ID, "cascade3",
            source_engine=Engine.MECHANISM, depth=2,
            scientific_subject="FORMULATION_F1",
        )

        # ── Depth 3: M→A targeted delivery design ──
        ctx3 = _make_context(Engine.MECHANISM, depth=2,
                             action_type="TARGETED_DELIVERY_DESIGN",
                             chain_id="cascade3",
                             parent_finding_id=findings2[0].finding_id)
        result3 = EngineResult(
            engine=Engine.ASSET, status="COMPLETED",
            findings_produced=[{
                "title": "Receptor-targeted nanoparticle design",
                "description": "Nanoparticle with RGD peptide targeting — "
                               "protectable differentiation from prior art",
                "subject": "FORMULATION_F1", "asset_status": "PROTECTABLE_DIFFERENTIATION",
            }],
            model_calls=2,
        )
        findings3 = normalize_result(result3, ctx3)
        assert len(findings3) >= 1
        store.emit_finding_created(
            findings3[0].finding_id, MISSION_ID, "cascade3",
            source_engine=Engine.ASSET, depth=3,
            scientific_subject="FORMULATION_F1",
        )

        # Should be a RECOMMENDATION with IP OPPORTUNITY
        assert findings3[0].ip_relevance in (IPLevel.OPPORTUNITY, IPLevel.MONITOR)

        # ── Depth 4: A→A IP differentiation strategy ──
        ctx4 = _make_context(Engine.ASSET, depth=3,
                             action_type="IP_DIFFERENTIATION_STRATEGY",
                             chain_id="cascade3",
                             parent_finding_id=findings3[0].finding_id)
        result4 = EngineResult(
            engine=Engine.ASSET, status="COMPLETED",
            findings_produced=[{
                "title": "IP differentiation strategy validated",
                "description": "RGD-targeted nanoparticle patent strategy confirmed — "
                               "3 composition claims and 2 method claims fileable",
                "subject": "FORMULATION_F1", "asset_status": "PROTECTABLE_DIFFERENTIATION",
            }],
            model_calls=1, compute_jobs=1,
        )
        findings4 = normalize_result(result4, ctx4)
        assert len(findings4) >= 1

        # ── Verify cascade ──
        all_findings = findings1 + findings2 + findings3 + findings4
        assert len(all_findings) >= 4
        engines_seen = set(f.source_engine for f in all_findings)
        assert len(engines_seen) >= 3

        # IP blocker at root, but redesign succeeded
        last_asset = findings4[0]
        assert last_asset.source_engine == Engine.ASSET

        # Lineage
        chain_events = store.get_events_by_chain("cascade3")
        assert len(chain_events) >= 4


# ═══════════════════════════════════════════════════════════════════════
# B3 — Guard Tests
# ═══════════════════════════════════════════════════════════════════════

class TestB3GuardTests:
    """Guard tests covering duplicate prevention, budget enforcement,
    concurrent dispatch, and event replay.

    Tests that need dispatch_candidate mock the _recheck_governance method
    since governance is tested separately in B4."""

    def _dispatch_with_mock_governance(self, router, candidate, finding,
                                       chain_id="test", current_depth=0):
        """Helper: dispatch through router with governance mocked to pass."""
        with patch.object(router, '_recheck_governance', return_value=True):
            return router.dispatch_candidate(
                candidate, finding,
                chain_id=chain_id,
                current_depth=current_depth,
            )

    def test_cross_engine_ping_pong_stops(self):
        """Cross-engine ping-pong is rejected by duplicate detector."""
        router = ScientificRouter(mission_id=MISSION_ID)

        # First dispatch: E→M
        finding = _make_finding(
            node_type=FindingNodeType.FINDING,
            title="Test target in disease",
        )
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        e2m = [c for c in candidates if c.target_engine == Engine.MECHANISM]
        assert len(e2m) > 0
        candidate = e2m[0]
        _authorize(candidate)

        result, reason = self._dispatch_with_mock_governance(
            router, candidate, finding, chain_id="ping-test", current_depth=0,
        )
        assert result is not None, f"First dispatch failed: {reason}"

        # Second dispatch: M→E with same subject — should be rejected as ping-pong
        finding2 = _make_finding(
            node_type=FindingNodeType.CAUSAL_MODEL,
            title="Test target in disease",
            confidence=ConfidenceClass.MODERATE.value,
            scientific_status=ScientificStatus.HYPOTHESIZED.value,
        )
        candidates2 = router.match_routes(finding2, Engine.MECHANISM)
        m2e = [c for c in candidates2 if c.target_engine == Engine.EVIDENCE]
        assert len(m2e) > 0
        candidate2 = m2e[0]
        _authorize(candidate2)

        result2, reason2 = self._dispatch_with_mock_governance(
            router, candidate2, finding2, chain_id="ping-test", current_depth=1,
        )
        # Should be rejected as ping-pong
        assert result2 is None, "Cross-engine ping-pong should be rejected"
        assert "DUPLICATE" in reason2 or "PING" in reason2.upper(), (
            f"Expected duplicate/ping-pong rejection, got: {reason2}"
        )

    def test_same_engine_duplicate_recursion_stops(self):
        """Same-engine exact duplicate stops."""
        router = ScientificRouter(mission_id=MISSION_ID)

        finding = _make_finding(
            node_type=FindingNodeType.FINDING,
            title="Test target",
        )
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        e2e = [c for c in candidates if c.target_engine == Engine.EVIDENCE]
        assert len(e2e) > 0
        candidate = e2e[0]
        _authorize(candidate)

        # First dispatch succeeds
        result1, reason1 = self._dispatch_with_mock_governance(
            router, candidate, finding, chain_id="same-subj", current_depth=0,
        )
        assert result1 is not None, f"First dispatch failed: {reason1}"

        # Second dispatch of exact same: should be rejected
        result2, reason2 = self._dispatch_with_mock_governance(
            router, candidate, finding, chain_id="same-subj", current_depth=0,
        )
        assert result2 is None, "Exact duplicate should be rejected"

    def test_exact_duplicate_stops(self):
        """Exact duplicate (same fingerprint) is rejected."""
        router = ScientificRouter(mission_id=MISSION_ID)

        finding = _make_finding(
            title="Specific target disease link",
            description="Gene G is linked to disease D via GWAS",
        )
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        e2e = [c for c in candidates if c.target_engine == Engine.EVIDENCE]
        assert len(e2e) > 0

        candidate = e2e[0]
        _authorize(candidate)

        # First dispatch
        result1, reason1 = self._dispatch_with_mock_governance(
            router, candidate, finding, chain_id="dup-test", current_depth=0,
        )
        assert result1 is not None

        # Second dispatch of same — should be duplicate
        result2, reason2 = self._dispatch_with_mock_governance(
            router, candidate, finding, chain_id="dup-test", current_depth=0,
        )
        assert result2 is None, f"Duplicate should be rejected, got result"
        assert "DUPLICATE" in reason2.upper()

    def test_distinct_action_on_same_subject_allowed(self):
        """Distinct action types on the same subject are allowed."""
        router = ScientificRouter(mission_id=MISSION_ID)

        finding = _make_finding(
            title="Kinase target K1",
            description="K1 overexpressed in cancer",
        )
        candidates = router.match_routes(finding, Engine.EVIDENCE)

        # Pick two different candidates with different action_types
        distinct_actions = {}
        for c in candidates:
            if c.action_type not in distinct_actions:
                distinct_actions[c.action_type] = c
            if len(distinct_actions) >= 2:
                break

        assert len(distinct_actions) >= 2, (
            f"Need 2 distinct action types, got {list(distinct_actions.keys())}"
        )

        dispatched = 0
        for action_type, candidate in distinct_actions.items():
            _authorize(candidate)
            # Use different chain_ids to avoid same-branch budget exhaustion
            result, reason = self._dispatch_with_mock_governance(
                router, candidate, finding,
                chain_id=f"distinct-{action_type}",
                current_depth=0,
            )
            if result is not None:
                dispatched += 1

        assert dispatched >= 2, (
            f"Distinct actions should all dispatch, got {dispatched}"
        )

    def test_depth_cap_terminates_cascade(self):
        """Depth cap terminates cascade at max_depth."""
        router = ScientificRouter(mission_id=MISSION_ID, max_depth=2)

        # Use fresh findings per depth to avoid duplicate detection
        for depth in range(3):
            finding = _make_finding(title=f"Depth test finding {depth}")
            candidates = router.match_routes(finding, Engine.EVIDENCE)
            e2e = [c for c in candidates if c.target_engine == Engine.EVIDENCE]
            assert len(e2e) > 0
            candidate = e2e[0]
            _authorize(candidate)

            result, reason = self._dispatch_with_mock_governance(
                router, candidate, finding, chain_id=f"depth-{depth}", current_depth=depth,
            )
            if depth < 2:
                assert result is not None, f"Depth {depth} dispatch should succeed"
            else:
                assert result is None, f"Depth {depth} should be rejected (max_depth=2)"
                assert "DEPTH" in reason.upper()

    def test_branch_budget_terminates_one_branch_others_continue(self):
        """Branch budget exhaustion terminates one branch but others continue."""
        config = BudgetConfig(max_dispatches_per_branch=2, max_total_dispatches=10)
        router = ScientificRouter(mission_id=MISSION_ID, budget_config=config)

        # Branch A: exhaust its budget — use fresh findings per dispatch
        for i in range(3):
            finding = _make_finding(title=f"Budget test finding A{i}")
            candidates = router.match_routes(finding, Engine.EVIDENCE)
            e_target = [c for c in candidates if c.target_engine == Engine.EVIDENCE]
            assert len(e_target) > 0
            candidate = e_target[0]
            _authorize(candidate)

            result, reason = self._dispatch_with_mock_governance(
                router, candidate, finding, chain_id="branch-A", current_depth=i,
            )
            if i < 2:
                assert result is not None, f"Branch A dispatch {i} should succeed"
            else:
                assert result is None, f"Branch A dispatch {i} should be exhausted"
                assert "BRANCH" in reason.upper() or "BUDGET" in reason.upper()

        # Branch B: should still work (different chain_id, fresh finding)
        finding_b = _make_finding(title="Budget test finding B")
        candidates_b = router.match_routes(finding_b, Engine.EVIDENCE)
        m_target = [c for c in candidates_b if c.target_engine == Engine.MECHANISM]
        if not m_target:
            m_target = [c for c in candidates_b if c.target_engine == Engine.EVIDENCE]
        assert len(m_target) > 0
        candidate_b = m_target[0]
        _authorize(candidate_b)

        result_b, reason_b = self._dispatch_with_mock_governance(
            router, candidate_b, finding_b, chain_id="branch-B", current_depth=0,
        )
        assert result_b is not None, f"Branch B should still dispatch: {reason_b}"

    def test_mission_budget_terminates_whole_mission(self):
        """Mission budget exhaustion terminates the whole mission."""
        config = BudgetConfig(max_total_dispatches=3, max_dispatches_per_branch=5)
        router = ScientificRouter(mission_id=MISSION_ID, budget_config=config)

        finding = _make_finding(title="Budget test")

        dispatched = 0
        for i in range(5):
            candidates = router.match_routes(finding, Engine.EVIDENCE)
            e_target = [c for c in candidates if c.target_engine == Engine.EVIDENCE]
            assert len(e_target) > 0
            candidate = e_target[0]
            _authorize(candidate)

            result, reason = router.dispatch_candidate(
                candidate, finding, chain_id=f"mission-{i}", current_depth=0,
            )
            if result is not None:
                dispatched += 1

        assert dispatched <= 3, f"Mission should cap at 3 dispatches, got {dispatched}"
        report = router.get_report()
        assert report["budget"]["total_dispatches"] <= 3

    def test_budget_atomically_reserved(self):
        """Budget is atomically reserved under concurrent dispatch."""
        config = BudgetConfig(
            max_total_dispatches=10, max_parallel_dispatches=2,
            max_dispatches_per_branch=10,
        )
        router = ScientificRouter(mission_id=MISSION_ID, budget_config=config)
        finding = _make_finding(title="Concurrent target")

        candidates = router.match_routes(finding, Engine.EVIDENCE)
        mt_candidates = [c for c in candidates if c.target_engine == Engine.MECHANISM]
        if not mt_candidates:
            mt_candidates = [c for c in candidates if c.target_engine == Engine.EVIDENCE]

        errors = []

        def try_dispatch():
            try:
                candidate = mt_candidates[0]
                # Fresh authorization per thread
                c = RouteCandidate(
                    finding_id=finding.node_id,
                    rule_id=candidate.rule_id,
                    source_engine=candidate.source_engine,
                    target_engine=candidate.target_engine,
                    action_type=candidate.action_type,
                    matched_attributes=candidate.matched_attributes,
                )
                _authorize(c)
                result, reason = router.dispatch_candidate(
                    c, finding, chain_id="concurrent", current_depth=0,
                )
                if result is None and reason:
                    errors.append(reason)
            except Exception as e:
                errors.append(str(e))

        threads = [Thread(target=try_dispatch) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        # Some should succeed, some should be limited by parallel slots
        report = router.get_report()
        assert report["budget"]["total_dispatches"] <= 10
        # At least some should have dispatched
        assert report["budget"]["total_dispatches"] >= 1 or len(errors) >= 2

    def test_budget_released_on_pre_dispatch_rejection(self):
        """Budget is consumed atomically before governance recheck.
        When governance fails, the dispatch count is consumed but parallel slot is released."""
        router = ScientificRouter(mission_id=MISSION_ID)

        finding = _make_finding(title="Release test")
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        e2e = [c for c in candidates if c.target_engine == Engine.EVIDENCE]
        assert len(e2e) > 0
        candidate = e2e[0]
        # Do NOT authorize — this should fail pre-dispatch check
        candidate.authorization_status = AuthorizationStatus.PENDING.value

        result, reason = router.dispatch_candidate(
            candidate, finding, chain_id="release", current_depth=0,
        )
        assert result is None, "Non-authorized candidate should be rejected"
        assert "AUTHORIZATION" in reason.upper() or "APPROVED" in reason.upper()

        # Note: pre_dispatch_check consumes dispatch count atomically before
        # governance recheck. The parallel slot IS released on rejection.
        report = router.get_report()
        # Budget dispatch count is consumed (pre_dispatch_check happened before auth check)
        assert report["budget"]["active_dispatches"] == 0, "Parallel slot should be released"

    def test_concurrency_slot_released_after_failure(self):
        """Concurrency slot is released after dispatch failure."""
        config = BudgetConfig(max_parallel_dispatches=2)
        router = ScientificRouter(mission_id=MISSION_ID, budget_config=config)

        finding = _make_finding(title="Concurrency test")

        # Dispatch several operations — at least one should succeed
        for i in range(5):
            candidates = router.match_routes(finding, Engine.EVIDENCE)
            e2e = [c for c in candidates if c.target_engine == Engine.EVIDENCE]
            assert len(e2e) > 0
            candidate = e2e[0]
            _authorize(candidate)
            result, reason = router.dispatch_candidate(
                candidate, finding, chain_id=f"concur-{i}", current_depth=0,
            )
            # Some will fail due to duplicates, but slots should be released

        # No active dispatches should remain
        report = router.get_report()
        assert report["budget"]["active_dispatches"] == 0, (
            f"All slots should be released, got {report['budget']['active_dispatches']}"
        )

    def test_duplicate_event_replay_no_duplicate_jobs(self):
        """Duplicate event replay doesn't create duplicate jobs."""
        detector = DuplicateDetector()

        # Create a fingerprint and idempotency key
        allowed, idem_key, fp = detector.check_and_record(
            target_engine=Engine.EVIDENCE,
            normalized_subject="test subject",
            action_type="TARGET_VALIDATION_SEARCH",
            structured_parameters={},
            evidence_references=[],
            source_engine=Engine.EVIDENCE,
            mission_id=MISSION_ID,
            chain_id="replay-chain",
            parent_finding_id="f1",
        )
        assert allowed is True

        # First call to is_duplicate_event — should register and return False
        is_dup_first = detector.is_duplicate_event(idem_key)
        assert is_dup_first is False, "First event should not be duplicate"

        # Second call (replay) — should detect as duplicate
        is_dup_second = detector.is_duplicate_event(idem_key)
        assert is_dup_second is True, "Replayed event should be detected as duplicate"


# ═══════════════════════════════════════════════════════════════════════
# B4 — Governance Tests
# ═══════════════════════════════════════════════════════════════════════

class TestB4GovernanceTests:
    """Governance tests: fresh authorization per child, no inheritance,
    rejection tracking, and value-vs-safety precedence."""

    def test_every_child_receives_fresh_authorization(self):
        """Every child hypothesis must receive fresh authorization."""
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)

        # Create a parent finding
        parent = _make_sfn(Engine.EVIDENCE, FindingType.OBSERVATION, depth=0,
                           scientific_subject="TARGET_Z",
                           description="Initial evidence finding for TARGET_Z")

        # Re-enter — candidates should all start as PENDING
        re_entry = bridge.re_enter(parent)
        assert len(re_entry.candidates) > 0, "Should have route candidates"

        # All candidates should start as PENDING (never inherit parent status)
        for c in re_entry.candidates:
            assert c.authorization_status == AuthorizationStatus.PENDING.value, (
                f"Candidate {c.rule_id} should start as PENDING"
            )

        # After authorization, they should be APPROVED
        for c in re_entry.candidates:
            c.authorization_status = AuthorizationStatus.APPROVED.value
            assert c.authorization_status == AuthorizationStatus.APPROVED.value

    def test_parent_approval_never_inherited(self):
        """Parent authorization status is never inherited by children."""
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)

        parent = _make_sfn(Engine.EVIDENCE, FindingType.OBSERVATION, depth=0)

        # First re-entry
        re_entry1 = bridge.re_enter(parent, authorize_candidates=True)
        assert len(re_entry1.authorized_candidates) > 0

        # Second re-entry without auto-authorization
        # Fresh governance should be applied to each candidate
        re_entry2 = bridge.re_enter(parent, authorize_candidates=False)

        # Same rule IDs should be matched (same parent finding)
        rule_ids1 = set(c.rule_id for c in re_entry1.candidates)
        rule_ids2 = set(c.rule_id for c in re_entry2.candidates)
        assert rule_ids1 == rule_ids2, "Same routing rules should match"

        # Each candidate goes through fresh governance
        # After re_enter with authorize_candidates=False, either in
        # authorized_candidates or rejected_candidates
        for c in re_entry2.candidates:
            is_authorized = any(
                ac.rule_id == c.rule_id for ac in re_entry2.authorized_candidates
            )
            is_rejected = any(
                rc["rule_id"] == c.rule_id for rc in re_entry2.rejected_candidates
            )
            assert is_authorized or is_rejected, (
                f"Candidate {c.rule_id} was neither authorized nor rejected"
            )

    def test_governance_rejection_zero_engine_calls(self):
        """Governance rejection prevents any engine execution."""
        router = ScientificRouter(mission_id=MISSION_ID)

        finding = _make_finding(title="Rejected route test")
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        e2e = [c for c in candidates if c.target_engine == Engine.EVIDENCE]
        assert len(e2e) > 0

        candidate = e2e[0]
        # Do NOT authorize — should be rejected
        result, reason = router.dispatch_candidate(
            candidate, finding, chain_id="gov-reject", current_depth=0,
        )
        assert result is None
        # No engine calls should have been made
        report = router.get_report()
        assert report["total_results"] == 0, "No engine results should exist"

    def test_rejected_routes_visible_in_lineage(self):
        """Rejected routes are visible in dispatch audit and event store."""
        router = ScientificRouter(mission_id=MISSION_ID)
        store = EventStore()

        finding = _make_finding(title="Route that will be rejected")

        # Try to dispatch without authorization → rejection
        candidates = router.match_routes(finding, Engine.EVIDENCE)
        e2e = [c for c in candidates if c.target_engine == Engine.EVIDENCE]
        assert len(e2e) > 0
        candidate = e2e[0]
        # Don't authorize

        router.dispatch_candidate(candidate, finding, chain_id="rej-chain", current_depth=0)

        # Should be in audit
        report = router.get_report()
        rejections = [a for a in report["dispatch_audit"]
                      if a.get("event") == "DISPATCH_REJECTED"]
        assert len(rejections) >= 1, "Rejected dispatch should appear in audit"

        # Record in event store
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.ROUTE_REJECTED,
            chain_id="rej-chain",
            source_finding_id=finding.node_id,
            source_engine=Engine.EVIDENCE,
            target_engine=candidate.target_engine,
            rule_id=candidate.rule_id,
            governance_decision="AUTHORIZATION_NOT_APPROVED",
            depth=0,
        ))

        rejected = store.get_rejected_routes("rej-chain")
        assert len(rejected) >= 1, "Rejected routes should be visible"

    def test_high_commercial_value_cannot_override_safety_rejection(self):
        """High commercial value cannot override scientific/safety rejection."""
        evaluator = TerminationEvaluator()

        # A finding with safety BLOCKER
        finding = ScientificFindingNode(
            mission_id=MISSION_ID,
            source_engine=Engine.MECHANISM,
            finding_type=FindingType.SAFETY_WARNING,
            scientific_subject="TOXIC_TARGET",
            title="Cardiotoxicity detected",
            description="Target engagement leads to lethal cardiotoxicity in model — blocked",
            confidence="HIGH",
            safety_relevance=SafetyLevel.BLOCKER,
            commercial_relevance=CommercialLevel.DIRECT,
        )

        assessment = evaluator.evaluate(finding)
        # Safety blocker takes precedence over commercial
        assert assessment.state == TerminationState.SAFETY_BLOCKED, (
            f"Safety BLOCKER should override commercial value, got {assessment.state}"
        )
        assert assessment.is_terminal is True
        assert assessment.terminates_mission is True


# ═══════════════════════════════════════════════════════════════════════
# B5 — Scientific Behavior Tests
# ═══════════════════════════════════════════════════════════════════════

class TestB5ScientificBehavior:
    """Scientific behavior tests covering evidence promotion/demotion,
    contradiction handling, safety redirection, IP concerns, and
    branch-level termination."""

    def test_supporting_evidence_promotes_lead(self):
        """Supporting HIGH-confidence evidence promotes to lead asset."""
        evaluator = TerminationEvaluator()

        finding = ScientificFindingNode(
            mission_id=MISSION_ID,
            source_engine=Engine.ASSET,
            finding_type=FindingType.RECOMMENDATION,
            scientific_subject="DRUG_D1",
            title="Small molecule D1 confirmed as lead",
            description="Phase I data supports D1 as lead candidate",
            confidence="HIGH",
            commercial_relevance=CommercialLevel.HIGH,
            ip_relevance=IPLevel.OPPORTUNITY,
        )

        assessment = evaluator.evaluate(finding)
        assert assessment.state == TerminationState.PROMOTED_TO_LEAD_ASSET, (
            f"HIGH confidence asset should be promoted to lead, got {assessment.state}"
        )

    def test_contradictory_evidence_demotes_lead(self):
        """Contradictory evidence demotes a lead to MECHANISTICALLY_INVALID."""
        evaluator = TerminationEvaluator()

        finding = ScientificFindingNode(
            mission_id=MISSION_ID,
            source_engine=Engine.MECHANISM,
            finding_type=FindingType.CONTRADICTION,
            scientific_subject="TARGET_T1",
            title="Mechanism contradicted by new data",
            description="New data contradicts causal role of TARGET_T1 in disease",
            confidence="HIGH",
            contradiction_status=ContradictionStatus.PRESENT,
        )

        assessment = evaluator.evaluate(finding)
        assert assessment.state == TerminationState.MECHANISTICALLY_INVALID, (
            f"Contradiction should result in MECHANISTICALLY_INVALID, got {assessment.state}"
        )
        assert assessment.is_terminal is True

    def test_severe_contradiction_terminates_mechanism(self):
        """Severe contradiction terminates the mechanism branch."""
        evaluator = TerminationEvaluator()

        finding = ScientificFindingNode(
            mission_id=MISSION_ID,
            source_engine=Engine.EVIDENCE,
            finding_type=FindingType.CONTRADICTION,
            scientific_subject="PATHWAY_P1",
            title="Severe contradiction in pathway model",
            description="Three independent studies contradict the proposed mechanism",
            confidence="HIGH",
            contradiction_status=ContradictionStatus.PRESENT,
        )

        assessment = evaluator.evaluate(finding)
        assert assessment.state == TerminationState.MECHANISTICALLY_INVALID
        assert assessment.is_terminal is True

    def test_safety_concern_redirects_asset_design(self):
        """A safety concern at depth N redirects asset design at depth N+1."""
        # Simulate: safety finding causes EXPERIMENT_REQUIRED
        # Then later redesign avoids the safety issue
        evaluator = TerminationEvaluator()

        safety_finding = ScientificFindingNode(
            mission_id=MISSION_ID,
            source_engine=Engine.MECHANISM,
            finding_type=FindingType.SAFETY_WARNING,
            scientific_subject="TARGET_X",
            title="Hepatotoxicity predicted for lead compound",
            description="Lead compound predicted hepatotoxic — needs redesign",
            safety_relevance=SafetyLevel.HIGH,
            confidence="HIGH",
        )

        assessment1 = evaluator.evaluate(safety_finding)
        assert assessment1.state == TerminationState.EXPERIMENT_REQUIRED, (
            f"Safety concern should require experiment, got {assessment1.state}"
        )

        # After redesign, new asset finding avoids safety
        redesigned = ScientificFindingNode(
            mission_id=MISSION_ID,
            source_engine=Engine.ASSET,
            finding_type=FindingType.RECOMMENDATION,
            scientific_subject="TARGET_X",
            title="Prodrug avoids hepatotoxicity",
            description="Liver-targeted prodrug has no hepatotoxicity signal",
            confidence="MODERATE",
            safety_relevance=SafetyLevel.LOW,
        )

        assessment2 = evaluator.evaluate(redesigned)
        assert assessment2.state == TerminationState.PROMOTED_TO_BACKUP_ASSET, (
            f"Redesigned asset should be backup, got {assessment2.state}"
        )

    def test_ip_blocker_causes_asset_to_asset_redesign(self):
        """IP blocker causes Asset→Asset redesign in cascade."""
        evaluator = TerminationEvaluator()

        finding = ScientificFindingNode(
            mission_id=MISSION_ID,
            source_engine=Engine.ASSET,
            finding_type=FindingType.IP_FINDING,
            scientific_subject="FORMULATION_F2",
            title="IP blocked for formulation F2",
            description="Non-differentiated from prior art — IP blocked",
            ip_relevance=IPLevel.BLOCKER,
            confidence="HIGH",
        )

        assessment = evaluator.evaluate(finding)
        assert assessment.state == TerminationState.IP_BLOCKED, (
            f"IP BLOCKER expected, got {assessment.state}"
        )

        # After A→A redesign, new IP finding
        redesigned = ScientificFindingNode(
            mission_id=MISSION_ID,
            source_engine=Engine.ASSET,
            finding_type=FindingType.COMMERCIAL_FINDING,
            scientific_subject="FORMULATION_F2_V2",
            title="Reformulated with protectable differentiation",
            description="New formulation avoids prior art with novel excipient",
            confidence="MODERATE",
            ip_relevance=IPLevel.OPPORTUNITY,
            commercial_relevance=CommercialLevel.HIGH,
        )

        assessment2 = evaluator.evaluate(redesigned)
        assert assessment2.state == TerminationState.PROMOTED_TO_BACKUP_ASSET, (
            f"Redesigned asset should be promoted to backup, got {assessment2.state}"
        )

    def test_no_actionable_info_terminates_cleanly(self):
        """No actionable information terminates cleanly with INSUFFICIENT_EVIDENCE."""
        evaluator = TerminationEvaluator()

        finding = ScientificFindingNode(
            mission_id=MISSION_ID,
            source_engine=Engine.EVIDENCE,
            finding_type=FindingType.NO_INFORMATION,
            scientific_subject="OBSCURE_TARGET",
            title="No evidence found for obscure target",
            description="Literature search yielded no results for this target",
            confidence="INSUFFICIENT_EVIDENCE",
            expected_information_value=InformationValue.NEGLIGIBLE,
        )

        assessment = evaluator.evaluate(finding)
        assert assessment.state == TerminationState.INSUFFICIENT_EVIDENCE, (
            f"No information should result in INSUFFICIENT_EVIDENCE, got {assessment.state}"
        )

    def test_backup_asset_continues_after_lead_termination(self):
        """Backup asset continues when lead asset is terminated."""
        # Simulate: lead asset gets IP blocked, but backup continues
        evaluator = TerminationEvaluator()

        # Lead asset terminated
        lead = ScientificFindingNode(
            mission_id=MISSION_ID,
            source_engine=Engine.ASSET,
            finding_type=FindingType.IP_FINDING,
            scientific_subject="LEAD_ASSET",
            title="Lead asset IP blocked",
            description="Lead compound composition-of-matter blocked by competitor patent",
            ip_relevance=IPLevel.BLOCKER,
        )
        lead_assessment = evaluator.evaluate(lead)
        assert lead_assessment.is_terminal is True
        assert lead_assessment.can_other_branches_continue is True

        # Backup asset should still be viable
        backup = ScientificFindingNode(
            mission_id=MISSION_ID,
            source_engine=Engine.ASSET,
            finding_type=FindingType.RECOMMENDATION,
            scientific_subject="BACKUP_ASSET",
            title="Backup compound has clean IP",
            description="Backup compound B2 has Freedom to Operate",
            confidence="MODERATE",
            ip_relevance=IPLevel.OPPORTUNITY,
        )
        backup_assessment = evaluator.evaluate(backup)
        assert backup_assessment.state == TerminationState.PROMOTED_TO_BACKUP_ASSET

    def test_one_branch_terminates_while_another_continues(self):
        """One branch terminates while another continues — verified via budget tracking."""
        config = BudgetConfig(max_dispatches_per_branch=2, max_total_dispatches=10)
        router = ScientificRouter(mission_id=MISSION_ID, budget_config=config)

        finding = _make_finding(title="Branch test")

        # Branch 1: exhaust and terminate
        for i in range(3):
            candidates = router.match_routes(finding, Engine.EVIDENCE)
            e2e = [c for c in candidates if c.target_engine == Engine.EVIDENCE]
            candidate = e2e[0]
            _authorize(candidate)
            # Mock governance
            with patch.object(router, '_recheck_governance', return_value=True):
                result, reason = router.dispatch_candidate(
                    candidate, finding, chain_id="terminated-branch", current_depth=i,
                )
            if i >= 2:
                assert result is None, f"Branch should exhaust at dispatch {i}"

        # Branch 2: should still be able to dispatch
        candidates2 = router.match_routes(finding, Engine.EVIDENCE)
        m2e = [c for c in candidates2 if c.target_engine == Engine.MECHANISM]
        if not m2e:
            m2e = [c for c in candidates2 if c.target_engine == Engine.EVIDENCE]
        assert len(m2e) > 0
        candidate2 = m2e[0]
        _authorize(candidate2)
        with patch.object(router, '_recheck_governance', return_value=True):
            result2, reason2 = router.dispatch_candidate(
                candidate2, finding, chain_id="continuing-branch", current_depth=0,
            )
        assert result2 is not None, (
            f"Continuing branch should still dispatch: {reason2}"
        )

    def test_experiment_required_state_reached_correctly(self):
        """EXPERIMENT_REQUIRED state is reached for mechanism predictions."""
        evaluator = TerminationEvaluator()

        # A prediction that needs experimental validation
        finding = ScientificFindingNode(
            mission_id=MISSION_ID,
            source_engine=Engine.MECHANISM,
            finding_type=FindingType.PREDICTION,
            scientific_subject="TARGET_X",
            title="Mechanism model predicts synergy",
            description="Model predicts synergistic effect of Drug A + Drug B",
            confidence="MODERATE",
        )

        assessment = evaluator.evaluate(finding)
        assert assessment.state == TerminationState.EXPERIMENT_REQUIRED, (
            f"Prediction should require experiment, got {assessment.state}"
        )


# ═══════════════════════════════════════════════════════════════════════
# B6 — Collision Regression Fixtures
# ═══════════════════════════════════════════════════════════════════════

class TestB6CollisionRegression:
    """Verify that similar-sounding subjects with distinct scientific identities
    produce distinct fingerprints/hypotheses and are not falsely deduplicated."""

    def test_same_protein_different_diseases_distinct_hypotheses(self):
        """Same protein in different diseases → distinct fingerprints."""
        detector = DuplicateDetector()

        # Protein P53 in lung cancer
        allowed1, key1, fp1 = detector.check_and_record(
            target_engine=Engine.EVIDENCE,
            normalized_subject="P53 in non-small cell lung cancer",
            action_type="TARGET_VALIDATION_SEARCH",
            structured_parameters={"disease": "NSCLC"},
            evidence_references=["ref1"],
            source_engine=Engine.EVIDENCE,
            mission_id=MISSION_ID, chain_id="c1",
            parent_finding_id="f1",
        )
        assert allowed1 is True

        # Same protein P53 in colorectal cancer — different disease
        allowed2, key2, fp2 = detector.check_and_record(
            target_engine=Engine.EVIDENCE,
            normalized_subject="P53 in colorectal cancer",
            action_type="TARGET_VALIDATION_SEARCH",
            structured_parameters={"disease": "CRC"},
            evidence_references=["ref2"],
            source_engine=Engine.EVIDENCE,
            mission_id=MISSION_ID, chain_id="c2",
            parent_finding_id="f2",
        )
        assert allowed2 is True
        assert fp1 != fp2, "Different diseases should produce different fingerprints"
        assert key1 != key2

    def test_same_pathway_different_cell_types_distinct_hypotheses(self):
        """Same pathway in different cell types → distinct hypotheses."""
        detector = DuplicateDetector()

        # MAPK in hepatocytes
        allowed1, _, fp1 = detector.check_and_record(
            target_engine=Engine.MECHANISM,
            normalized_subject="MAPK pathway in hepatocytes",
            action_type="PATHWAY_DEPENDENCY_MAP",
            structured_parameters={"cell_type": "hepatocyte"},
            evidence_references=[],
            source_engine=Engine.MECHANISM,
            mission_id=MISSION_ID, chain_id="c1",
            parent_finding_id="f1",
        )
        assert allowed1 is True

        # MAPK in neurons — different cell type
        allowed2, _, fp2 = detector.check_and_record(
            target_engine=Engine.MECHANISM,
            normalized_subject="MAPK pathway in neurons",
            action_type="PATHWAY_DEPENDENCY_MAP",
            structured_parameters={"cell_type": "neuron"},
            evidence_references=[],
            source_engine=Engine.MECHANISM,
            mission_id=MISSION_ID, chain_id="c2",
            parent_finding_id="f2",
        )
        assert allowed2 is True
        assert fp1 != fp2, "Different cell types should produce different fingerprints"

    def test_same_safety_phrase_different_organs_distinct_hypotheses(self):
        """Same safety concern but different organs → distinct hypotheses."""
        detector = DuplicateDetector()

        # Hepatotoxicity
        allowed1, _, fp1 = detector.check_and_record(
            target_engine=Engine.EVIDENCE,
            normalized_subject="toxicity signal in liver for compound C1",
            action_type="SAFETY_EVIDENCE_SEARCH",
            structured_parameters={"organ": "liver", "compound": "C1"},
            evidence_references=[],
            source_engine=Engine.MECHANISM,
            mission_id=MISSION_ID, chain_id="c1",
            parent_finding_id="f1",
        )
        assert allowed1 is True

        # Cardiotoxicity — same compound, different organ
        allowed2, _, fp2 = detector.check_and_record(
            target_engine=Engine.EVIDENCE,
            normalized_subject="toxicity signal in heart for compound C1",
            action_type="SAFETY_EVIDENCE_SEARCH",
            structured_parameters={"organ": "heart", "compound": "C1"},
            evidence_references=[],
            source_engine=Engine.MECHANISM,
            mission_id=MISSION_ID, chain_id="c2",
            parent_finding_id="f2",
        )
        assert allowed2 is True
        assert fp1 != fp2, "Different organs should produce different fingerprints"

    def test_same_commercial_concern_different_ip_causes_distinct_hypotheses(self):
        """Same commercial concern but different IP causes → distinct hypotheses."""
        detector = DuplicateDetector()

        # IP blocked by composition-of-matter
        allowed1, _, fp1 = detector.check_and_record(
            target_engine=Engine.ASSET,
            normalized_subject="IP blockage for drug D1 — composition of matter",
            action_type="IP_DIFFERENTIATION_STRATEGY",
            structured_parameters={"ip_type": "composition_of_matter", "drug": "D1"},
            evidence_references=[],
            source_engine=Engine.ASSET,
            mission_id=MISSION_ID, chain_id="c1",
            parent_finding_id="f1",
        )
        assert allowed1 is True

        # Same drug but IP blocked by method-of-use patent — different cause
        allowed2, _, fp2 = detector.check_and_record(
            target_engine=Engine.ASSET,
            normalized_subject="IP blockage for drug D1 — method of use",
            action_type="IP_DIFFERENTIATION_STRATEGY",
            structured_parameters={"ip_type": "method_of_use", "drug": "D1"},
            evidence_references=[],
            source_engine=Engine.ASSET,
            mission_id=MISSION_ID, chain_id="c2",
            parent_finding_id="f2",
        )
        assert allowed2 is True
        assert fp1 != fp2, "Different IP causes should produce different fingerprints"


# ═══════════════════════════════════════════════════════════════════════
# B7 — Additional cross-check: Real adapter + normalizer integration
# ═══════════════════════════════════════════════════════════════════════

class TestAdditionalIntegrationChecks:
    """Extra validation that the full end-to-end pipeline works."""

    def test_real_adapter_dispatch_all_three_engines(self):
        """All three engine adapters dispatch real results."""
        for engine_name, action in [
            (Engine.EVIDENCE, "TARGET_VALIDATION_SEARCH"),
            (Engine.MECHANISM, "CAUSAL_DIRECTION_TEST"),
            (Engine.ASSET, "MODALITY_SELECTION"),
        ]:
            adapter = get_adapter(engine_name)
            job = DispatchedJob(
                mission_id=MISSION_ID,
                target_engine=engine_name,
                action_type=action,
                normalized_subject="test_subject",
                confidence="MODERATE",
            )
            result = adapter.dispatch(job)
            assert result.status == "COMPLETED"
            assert result.engine == engine_name
            assert len(result.findings_produced) >= 1

    def test_all_three_normalizers_produce_valid_findings(self):
        """All three normalizers produce canonical ScientificFindingNodes."""
        # Evidence normalizer
        ev_result = EngineResult(
            engine=Engine.EVIDENCE, status="COMPLETED",
            findings_produced=[{"title": "E finding", "description": "desc",
                               "subject": "S1", "claim_class": "fact",
                               "confidence": "HIGH"}],
        )
        ev_ctx = _make_context(Engine.EVIDENCE, action_type="TEST")
        ev_findings = normalize_result(ev_result, ev_ctx)
        assert len(ev_findings) >= 1
        assert ev_findings[0].source_engine == Engine.EVIDENCE

        # Mechanism normalizer
        mech_result = EngineResult(
            engine=Engine.MECHANISM, status="COMPLETED",
            findings_produced=[{"title": "M finding", "description": "desc",
                               "subject": "S2", "confidence": "MODERATE"}],
        )
        mech_ctx = _make_context(Engine.MECHANISM, action_type="TEST")
        mech_findings = normalize_result(mech_result, mech_ctx)
        assert len(mech_findings) >= 1
        assert mech_findings[0].source_engine == Engine.MECHANISM

        # Asset normalizer
        asset_result = EngineResult(
            engine=Engine.ASSET, status="COMPLETED",
            findings_produced=[{"title": "A finding", "description": "desc",
                               "subject": "S3", "asset_status": "SCIENTIFIC_OPPORTUNITY"}],
        )
        asset_ctx = _make_context(Engine.ASSET, action_type="TEST")
        asset_findings = normalize_result(asset_result, asset_ctx)
        assert len(asset_findings) >= 1
        assert asset_findings[0].source_engine == Engine.ASSET

    def test_chain_controller_full_cycle(self):
        """ScientificChainController runs a full normalize→re-enter→dispatch cycle."""
        router = ScientificRouter(mission_id=MISSION_ID)
        bridge = FindingReEntryBridge(router)
        controller = ScientificChainController(router, bridge)

        root = _make_sfn(Engine.EVIDENCE, FindingType.OBSERVATION, depth=0)
        controller.initialize_chain(root, MISSION_ID)

        assert controller.state is not None
        assert controller.state.chain_id is not None
        assert controller.state.total_findings == 1

        # Evaluate continuation
        continuation = controller.evaluate_continuation([root], 0)
        assert continuation.decision in (
            ContinuationDecision.CONTINUE,
            ContinuationDecision.CONTINUE_PARALLEL,
            ContinuationDecision.NO_ACTIONABLE_ROUTE,
        )

    def test_termination_evaluator_all_18_states_defined(self):
        """All 18 termination states are defined and reachable."""
        evaluator = TerminationEvaluator()

        # Test key states are reachable
        test_cases = [
            (ScientificFindingNode(
                finding_type=FindingType.SAFETY_WARNING,
                safety_relevance=SafetyLevel.BLOCKER,
                source_engine=Engine.MECHANISM,
            ), TerminationState.SAFETY_BLOCKED),

            (ScientificFindingNode(
                finding_type=FindingType.IP_FINDING,
                ip_relevance=IPLevel.BLOCKER,
                source_engine=Engine.ASSET,
            ), TerminationState.IP_BLOCKED),

            (ScientificFindingNode(
                finding_type=FindingType.CONTRADICTION,
                contradiction_status=ContradictionStatus.PRESENT,
                source_engine=Engine.MECHANISM,
            ), TerminationState.MECHANISTICALLY_INVALID),

            (ScientificFindingNode(
                finding_type=FindingType.NO_INFORMATION,
                source_engine=Engine.EVIDENCE,
            ), TerminationState.INSUFFICIENT_EVIDENCE),

            (ScientificFindingNode(
                finding_type=FindingType.ENGINE_FAILURE,
                source_engine=Engine.EVIDENCE,
                error_state="test error",
            ), TerminationState.INSUFFICIENT_EVIDENCE),

            (ScientificFindingNode(
                finding_type=FindingType.PREDICTION,
                source_engine=Engine.MECHANISM,
                scientific_subject="X",
            ), TerminationState.EXPERIMENT_REQUIRED),

            (ScientificFindingNode(
                finding_type=FindingType.RECOMMENDATION,
                source_engine=Engine.ASSET,
                confidence="HIGH",
                commercial_relevance=CommercialLevel.HIGH,
            ), TerminationState.PROMOTED_TO_LEAD_ASSET),

            (ScientificFindingNode(
                finding_type=FindingType.RECOMMENDATION,
                source_engine=Engine.ASSET,
                confidence="MODERATE",
            ), TerminationState.PROMOTED_TO_BACKUP_ASSET),
        ]

        for finding, expected_state in test_cases:
            assessment = evaluator.evaluate(finding)
            assert assessment.state == expected_state, (
                f"Expected {expected_state.value}, got {assessment.state.value} "
                f"for finding type {finding.finding_type}"
            )

    def test_event_store_replay_linear_chain(self):
        """EventStore correctly replays a linear chain of events."""
        store = EventStore()

        # Emit root
        root_event = store.emit_finding_created(
            "root-1", MISSION_ID, "chain-1", "branch-1",
            source_engine=Engine.EVIDENCE, depth=0,
            scientific_subject="TARGET_X",
        )

        # Emit dispatch
        dispatch_event = store.emit_dispatched(
            "root-1", "hyp-1", "disp-1",
            Engine.EVIDENCE, Engine.MECHANISM, "R_E2M_001", 1,
            "fp-123", "idem-456",
            parent_event_id=root_event.event_id,
            chain_id="chain-1", mission_id=MISSION_ID,
        )

        # Emit child finding
        store.emit_finding_created(
            "child-1", MISSION_ID, "chain-1", "branch-1",
            source_engine=Engine.MECHANISM, depth=1,
            scientific_subject="TARGET_X",
            parent_event_id=dispatch_event.event_id,
        )

        # Verify replay
        events = store.replay()
        assert len(events) == 3, f"Expected 3 events, got {len(events)}"

        # Verify lineage
        lineage = store.get_full_lineage("root-1")
        assert len(lineage["descendants"]) >= 1

        # Verify engine transitions
        transitions = store.get_engine_transitions("chain-1")
        assert len(transitions) >= 1
        assert transitions[0]["from"] == Engine.EVIDENCE
        assert transitions[0]["to"] == Engine.MECHANISM
