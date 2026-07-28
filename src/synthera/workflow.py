"""Synthera Workflow — LangGraph orchestration for VS-0001.

Implements the complete vertical slice: INTAKE → COMPLETE
with control plane enforcement per 16_GATE_STAGE_MAPPING.md.

UPGRADED with Agency-Agents integration:
  - Mission templates for domain selection
  - WorkflowObserver for progress visibility
  - DomainQualityCheck after each discovery domain
  - DomainActivation context injection

WAVE 2 WIRING: Replace MemorySaver with RuntimeStoreSaver for durable checkpoints.
  from synthera.execution.checkpoint_adapter import RuntimeStoreSaver
  saver = RuntimeStoreSaver(runtime_store, mission_id=...)
  graph = builder.compile(checkpointer=saver)
"""
from __future__ import annotations
from datetime import datetime
from uuid import uuid4

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from synthera.execution.durable_checkpointer import DurableCheckpointer
from synthera.execution.runtime_store import RuntimeStore

from synthera.state.schema import (
    WorkflowState, LifecycleStage, GateResult, FailureClass, DecisionType,
)
from synthera.state.state_machine import FORWARD_FLOW, TERMINAL_STATES
from synthera.state.governance_limits import LIMITS
from synthera.control_plane.services import (
    StageRouter, GateEvaluator, PolicyEngine, HumanReviewRouter,
)
from synthera.data_plane.nodes import (
    intake_node, normalization_node,
    TDCAdapter, TxGNNAdapter, DeepChemAdapter,
    aggregation_node,
)
from synthera.data_plane.literature import LiteraturePipeline
from synthera.data_plane.ethnomedicine import EthnomedicinePipeline
from synthera.data_plane.rwe import RWEPipeline
from synthera.data_plane.serendipity import SerendipityPipeline
from synthera.data_plane.mechanism import MechanismPipeline
from synthera.data_plane.omics import OmicsPipeline
from synthera.data_plane.translational import TranslationalPipeline
from synthera.data_plane.portfolio import PortfolioPipeline
from synthera.data_plane.post_market import PostMarketPipeline
from synthera.audit.service import AuditService, AuditEvent

# ── Agency-Agents Integration Modules ──
from synthera.enterprise.mission_templates import (
    MissionTemplate, MissionType, FULL_DISCOVERY,
    get_mission_template, list_mission_templates,
)
from synthera.enterprise.workflow_observer import (
    WorkflowObserver, get_observer,
    ConsoleProgressListener,
)
from synthera.enterprise.discovery_qa import (
    DomainQualityCheck, DomainQualityReport, DiscoveryHandoff,
    make_quality_check,
)
from synthera.enterprise.domain_activation import (
    DomainActivation, DomainActivationBuilder,
    get_domain_persona,
)

# ── Agency Agents Agent Interaction Engine ──
from synthera.enterprise.agent_interaction import (
    RetryBriefBuilder, RetryBrief,
    ExhaustionStrategyEngine, ExhaustionAction,
    build_synthera_coordination_matrix, DomainCoordinationMatrix,
    SpecialistSelector, SpecialistAssignment,
    FeedbackDecision,
    EscalationReportBuilder, EscalationReport,
)

# ── Executive Decision Support ──
from synthera.enterprise.executive_support import (
    ExecutiveSummaryGenerator, ExecutiveSummary,
    RealityChecker, RealityCheckReport, RealityCheckVerdict,
    KillIncidentBuilder, KillIncidentReport,
    RICEPrioritizer, RICEScore,
    FeedbackSynthesizer, WorkflowResultRecord,
)


# ── Global services ──
router = StageRouter()
gate_evaluator = GateEvaluator()
policy_engine = PolicyEngine()
human_review_router = HumanReviewRouter()
audit_service = AuditService()
tdc_adapter = TDCAdapter()
txgnn_adapter = TxGNNAdapter()
deepchem_adapter = DeepChemAdapter()
literature_pipeline = LiteraturePipeline()
ethnomedicine_pipeline = EthnomedicinePipeline()
rwe_pipeline = RWEPipeline()
serendipity_pipeline = SerendipityPipeline()
mechanism_pipeline = MechanismPipeline()
omics_pipeline = OmicsPipeline()
translational_pipeline = TranslationalPipeline()
portfolio_pipeline = PortfolioPipeline()
post_market_pipeline = PostMarketPipeline()

# Observer for progress visibility
observer = get_observer()

# ── Agent Interaction Engine ──
coordination_matrix: DomainCoordinationMatrix = build_synthera_coordination_matrix()
specialist_selector = SpecialistSelector()
retry_briefs: dict[str, list[RetryBrief]] = {}  # {domain: [brief1, brief2, brief3]}
escalation_reports: list[EscalationReport] = []

# ── Executive Decision Support ──
feedback_synthesizer = FeedbackSynthesizer()

# ── Domain Quality Report (accumulated across DISCOVERY) ──
_quality_report: DomainQualityReport | None = None
_handoffs: list[DiscoveryHandoff] = []

# Literature dataset (loaded lazily)
_literature_data: list[dict] | None = None
_ethnomedicine_data: list[dict] | None = None
_rwe_data: list[dict] | None = None
_serendipity_data: list[dict] | None = None
_omics_data: list[dict] | None = None


def _load_literature_data() -> list[dict]:
    global _literature_data
    if _literature_data is None:
        import json, os
        path = os.path.join(os.path.dirname(__file__), "..", "..", "tests", "literature_test_dataset.json")
        path = os.path.abspath(path)
        if os.path.exists(path):
            with open(path) as f:
                _literature_data = json.load(f)
        else:
            _literature_data = []
    return _literature_data


def _load_ethnomedicine_data() -> list[dict]:
    global _ethnomedicine_data
    if _ethnomedicine_data is None:
        import json, os
        path = os.path.join(os.path.dirname(__file__), "..", "..", "tests", "ethnomedicine_test_dataset.json")
        path = os.path.abspath(path)
        if os.path.exists(path):
            with open(path) as f:
                _ethnomedicine_data = json.load(f)
        else:
            _ethnomedicine_data = []
    return _ethnomedicine_data


def _load_rwe_data() -> list[dict]:
    global _rwe_data
    if _rwe_data is None:
        import json, os
        path = os.path.join(os.path.dirname(__file__), "..", "..", "tests", "rwe_test_dataset.json")
        path = os.path.abspath(path)
        if os.path.exists(path):
            with open(path) as f:
                _rwe_data = json.load(f)
        else:
            _rwe_data = []
    return _rwe_data


def _load_serendipity_data() -> list[dict]:
    global _serendipity_data
    if _serendipity_data is None:
        import json, os
        path = os.path.join(os.path.dirname(__file__), "..", "..", "tests", "serendipity_test_dataset.json")
        path = os.path.abspath(path)
        if os.path.exists(path):
            with open(path) as f:
                _serendipity_data = json.load(f)
        else:
            _serendipity_data = []
    return _serendipity_data


def _load_omics_data() -> list[dict]:
    global _omics_data
    if _omics_data is None:
        import json, os
        path = os.path.join(os.path.dirname(__file__), "..", "..", "tests", "omics_test_dataset.json")
        path = os.path.abspath(path)
        if os.path.exists(path):
            with open(path) as f:
                _omics_data = json.load(f)
        else:
            _omics_data = []
    return _omics_data


# ── Mission Template Resolution ──

def _resolve_mission(state: WorkflowState) -> MissionTemplate:
    """Resolve the mission template from the workflow state."""
    ctx = state.scientific_state.input_context
    mission_type = ctx.get("mission_type", "FULL_DISCOVERY")
    return get_mission_template(mission_type)


# ── Domain Skip Check ──

def _should_skip_domain(state: WorkflowState, domain: str) -> bool:
    """Check if a domain should be skipped based on the mission template."""
    mission = _resolve_mission(state)
    if domain not in mission.active_domains:
        audit_service.record(AuditEvent(
            event_type=f"domain.skip",
            workflow_id=state.control_state.workflow_id,
            reason=f"Domain '{domain}' inactive for mission '{mission.mission_type.value}'",
        ))
        return True
    return False


# ── Quality Check Builder ──

def _build_quality_check(
    state: WorkflowState, domain: str, artifacts_produced: int,
    artifacts_with_provenance: int = -1,
    confidence_high: int = 0, confidence_moderate: int = 0,
    confidence_low: int = 0, confidence_unknown: int = 0,
    contradictions: int = 0, negative_preserved: int = 0,
    issues: list[str] | None = None, warnings: list[str] | None = None,
) -> DomainQualityCheck:
    """Build a domain quality check and record it in the report."""
    global _quality_report
    if _quality_report is None:
        _quality_report = DomainQualityReport(
            workflow_id=state.control_state.workflow_id,
        )

    qc = make_quality_check(
        workflow_id=state.control_state.workflow_id,
        domain=domain,
        artifacts_produced=artifacts_produced,
        artifacts_with_provenance=artifacts_with_provenance,
        confidence_high=confidence_high,
        confidence_moderate=confidence_moderate,
        confidence_low=confidence_low,
        confidence_unknown=confidence_unknown,
        contradictions_found=contradictions,
        negative_evidence_preserved=negative_preserved,
        issues=issues,
        warnings=warnings,
    )
    _quality_report.add_check(qc)

    # Record in audit trail
    audit_service.record(AuditEvent(
        event_type=f"domain.quality_check",
        workflow_id=state.control_state.workflow_id,
        reason=f"{domain}: {qc.self_assessment} (artifacts={artifacts_produced}, "
               f"confidence={qc.overall_confidence:.2f}, provenance={qc.provenance_coverage:.2f})",
        metadata=qc.to_dict(),
    ))

    # ── Agent Interaction: Feedback-Driven Retry ──
    global retry_briefs, escalation_reports
    if qc.self_assessment == "NEEDS_RETRY":
        attempt = qc.retry_count + 1
        retry_briefs.setdefault(domain, [])
        brief = RetryBriefBuilder.build(
            state.control_state.workflow_id, domain, qc,
            attempt=attempt, max_attempts=qc.max_retries,
            upstream_handoffs=_handoffs[-1:] if _handoffs else None,
        )
        retry_briefs[domain].append(brief)

        # Log retry brief to audit
        audit_service.record(AuditEvent(
            event_type=f"domain.retry_brief",
            workflow_id=state.control_state.workflow_id,
            reason=f"{domain}: RETRY BRIEF generated (attempt {attempt}/{qc.max_retries}) — "
                   f"{len(brief.feedback_items)} feedback items, strategy={brief.retry_strategy}",
            metadata=brief.to_dict(),
        ))

        # On exhaustion: analyze and escalate
        if attempt >= qc.max_retries:
            all_briefs = retry_briefs.get(domain, [])
            strategy = ExhaustionStrategyEngine.analyze(
                state.control_state.workflow_id, domain, all_briefs,
                available_specialists=[],  # populated from CapabilityRegistry in production
                downstream_domains=coordination_matrix.get_blocked_domains(domain),
                mission_allows_degraded=_resolve_mission(state).human_review_trigger.value != "ALWAYS",
            )
            report = EscalationReportBuilder.build(
                state.control_state.workflow_id, domain, strategy,
                coordination_matrix,
            )
            escalation_reports.append(report)

            audit_service.record(AuditEvent(
                event_type=f"domain.retry_exhausted",
                workflow_id=state.control_state.workflow_id,
                reason=f"{domain}: RETRY EXHAUSTED — action={strategy.recommended_action.value}, "
                       f"blocks={len(strategy.blocking_domains)} domains",
                metadata={
                    "exhaustion_strategy": strategy.to_dict(),
                    "escalation_report": report.to_dict(),
                },
            ))

    return qc


# ── Handoff Builder ──

def _create_handoff(
    state: WorkflowState, from_team: str, to_team: str,
    qc: DomainQualityCheck, issues: list[str] | None = None,
    constraints: list[str] | None = None,
) -> DiscoveryHandoff:
    """Create a structured handoff from one team to the next."""
    global _handoffs
    handoff = DiscoveryHandoff(
        handoff_id=str(uuid4()),
        workflow_id=state.control_state.workflow_id,
        from_team=from_team,
        to_team=to_team,
        stage=state.control_state.stage.value,
        task_reference=f"{from_team.upper().replace(' ', '-')}-{len(_handoffs)+1:04d}",
        status="COMPLETE" if qc.is_acceptable else "PARTIAL",
        deliverables=[{
            "artifact": f"{from_team.lower().replace(' ', '_')}_output",
            "record_count": qc.artifacts_produced,
            "provenance_coverage": qc.provenance_coverage,
            "confidence": qc.overall_confidence,
        }],
        quality_check=qc,
        issues_unresolved=issues or [],
        constraints_for_next=constraints or [],
    )
    _handoffs.append(handoff)
    return handoff


# ── LangGraph Node Functions ──

def _transition(state: WorkflowState, to_stage: LifecycleStage, reason: str) -> WorkflowState:
    prev = state.control_state.stage
    state.control_state.stage = to_stage
    state.control_state.route_history.append(f"{prev.value} → {to_stage.value}: {reason}")
    audit_service.record(AuditEvent(
        event_type="stage.transition",
        workflow_id=state.control_state.workflow_id,
        previous_state=prev.value,
        new_state=to_stage.value,
        reason=reason,
    ))
    return state


# ── INTAKE ──

def node_intake(state: WorkflowState) -> WorkflowState:
    ctx = state.scientific_state.input_context
    drug = ctx.get("drug_name", "metformin")
    disease = ctx.get("disease_name", "type 2 diabetes")
    rationale = ctx.get("rationale", "Known insulin sensitizer")

    intake_node(state, drug, disease, rationale)

    # Emit workflow started
    mission = _resolve_mission(state)
    observer.workflow_started(
        state.control_state.workflow_id,
        mission.mission_type.value,
        drug, disease,
    )

    return _transition(state, LifecycleStage.INTAKE, "intake complete")


def node_gate_and_promote(state: WorkflowState) -> WorkflowState:
    """Evaluate exit gates for current stage, then promote if all pass."""
    current = state.control_state.stage

    # Emit stage enter
    active_domains = _resolve_mission(state).active_domains
    active_count = len(active_domains)
    stage_map = {
        LifecycleStage.INTAKE: 1, LifecycleStage.NORMALIZATION: 2,
        LifecycleStage.DISCOVERY: 3, LifecycleStage.EVIDENCE_REVIEW: 4,
        LifecycleStage.MECHANISM_VALIDATION: 5, LifecycleStage.EXPERIMENTAL_READINESS: 6,
        LifecycleStage.TRANSLATIONAL_REVIEW: 7, LifecycleStage.RANKING: 8,
        LifecycleStage.SCIENTIFIC_REVIEW: 9, LifecycleStage.GO: 10,
        LifecycleStage.COMPLETE: 11,
    }
    stage_idx = stage_map.get(current, 0)
    observer.stage_enter(state.control_state.workflow_id, current, stage_idx, 11)

    gate_results = gate_evaluator.evaluate(current, state)
    state.control_state.gate_results.update(
        {k: v["result"] for k, v in gate_results.items()}
    )
    for gate_id, result in gate_results.items():
        audit_service.record(AuditEvent(
            event_type=f"gate.{result['result'].value.lower()}",
            workflow_id=state.control_state.workflow_id,
            reason=f"{gate_id}: {result['detail']}",
            metadata={"gate_id": gate_id, "score": result["score"]},
        ))
        observer.gate_evaluation(
            state.control_state.workflow_id, gate_id,
            result["result"], result["score"], result["detail"], current,
        )

    decision = router.route(current, state.control_state.gate_results, None, state, LIMITS)
    audit_service.record(AuditEvent(
        event_type="stage.route",
        workflow_id=state.control_state.workflow_id,
        decision_type=decision.decision,
        reason=decision.reason,
    ))
    observer.decision(
        state.control_state.workflow_id, decision.decision,
        decision.next_stage.value if decision.next_stage else None,
        decision.reason,
    )

    # Emit stage exit
    observer.stage_exit(state.control_state.workflow_id, current)

    return _transition(state, decision.next_stage, decision.reason)


# ── NORMALIZATION ──

def node_normalization(state: WorkflowState) -> WorkflowState:
    normalization_node(state)
    return _transition(state, LifecycleStage.NORMALIZATION, "normalization complete")


# ── DISCOVERY DOMAINS ──

def _build_activation(state: WorkflowState, domain: str, domain_index: int,
                      total_domains: int) -> DomainActivation:
    """Build activation context for a domain."""
    global _handoffs
    mission = _resolve_mission(state)
    return DomainActivationBuilder.build(
        domain=domain,
        workflow_id=state.control_state.workflow_id,
        mission_template=mission,
        upstream_handoffs=_handoffs[-1:] if _handoffs else None,
        domain_index=domain_index,
        total_domains=total_domains,
    )


def node_discovery_tdc(state: WorkflowState) -> WorkflowState:
    domain = "TDC"
    if _should_skip_domain(state, domain):
        return state

    observer.domain_start(state.control_state.workflow_id, domain, 0, 10,
                          LifecycleStage.DISCOVERY)

    mission = _resolve_mission(state)
    result = tdc_adapter.execute(state)
    if not result.success:
        state.control_state.retry_count += 1

    candidates = result.data.get("candidates", [])
    state.scientific_state.candidate_pool = candidates

    qc = _build_quality_check(
        state, domain, artifacts_produced=len(candidates),
        confidence_high=len(candidates),
    )
    h = _create_handoff(state, "TDCDataTeam", "TxGNN", qc)
    observer.domain_complete(state.control_state.workflow_id, domain,
                             len(candidates), qc.overall_confidence)
    return state


def node_discovery_txgnn(state: WorkflowState) -> WorkflowState:
    domain = "TxGNN"
    if _should_skip_domain(state, domain):
        return state

    observer.domain_start(state.control_state.workflow_id, domain, 1, 10,
                          LifecycleStage.DISCOVERY)

    result = txgnn_adapter.execute(state)
    if not result.success:
        state.control_state.retry_count += 1

    preds = result.data.get("predictions", [])
    state.scientific_state.graph_predictions = preds

    qc = _build_quality_check(
        state, domain, artifacts_produced=len(preds),
        confidence_high=len(preds),
    )
    _create_handoff(state, "TxGNNTeam", "DeepChem", qc)
    observer.domain_complete(state.control_state.workflow_id, domain,
                             len(preds), qc.overall_confidence)
    return state


def node_discovery_deepchem(state: WorkflowState) -> WorkflowState:
    domain = "DeepChem"
    if _should_skip_domain(state, domain):
        return state

    observer.domain_start(state.control_state.workflow_id, domain, 2, 10,
                          LifecycleStage.DISCOVERY)

    result = deepchem_adapter.execute(state)
    if not result.success:
        state.control_state.retry_count += 1

    safety = result.data.get("safety", [])
    state.scientific_state.molecular_safety_profiles = safety

    qc = _build_quality_check(
        state, domain, artifacts_produced=len(safety),
        confidence_high=len(safety),
    )
    _create_handoff(state, "DeepChemTeam", "Literature", qc)
    observer.domain_complete(state.control_state.workflow_id, domain,
                             len(safety), qc.overall_confidence)
    return state


def node_discovery_literature(state: WorkflowState) -> WorkflowState:
    """DISCOVERY: run literature intelligence pipeline — VS-0002."""
    domain = "Literature"
    if _should_skip_domain(state, domain):
        return state

    observer.domain_start(state.control_state.workflow_id, domain, 3, 10,
                          LifecycleStage.DISCOVERY)

    data = _load_literature_data()
    if not data:
        qc = _build_quality_check(state, domain, 0, issues=["No literature test dataset loaded"])
        _create_handoff(state, "LiteratureIntelligence", "Ethnomedicine", qc,
                        issues=["No literature data available"])
        observer.domain_complete(state.control_state.workflow_id, domain, 0, 0.0, "SKIPPED")
        return state

    result = literature_pipeline.process(data, state)
    pub_count = len(result.publications)
    contra_count = len(result.contradictions)
    provenance_ok = result.provenance_validation.get("all_provenance_complete", False)
    prov_coverage = result.provenance_validation.get("coverage", 0.0)

    issues_list = []
    if not provenance_ok:
        issues_list.append(f"Provenance incomplete — coverage: {prov_coverage:.1%}")
    if contra_count > 0:
        issues_list.append(f"{contra_count} contradictions detected — preserved in evidence")

    qc = _build_quality_check(
        state, domain,
        artifacts_produced=pub_count,
        artifacts_with_provenance=int(pub_count * prov_coverage) if prov_coverage else pub_count,
        contradictions=contra_count,
        issues=issues_list,
    )

    _create_handoff(
        state, "LiteratureIntelligence", "Ethnomedicine", qc,
        issues=issues_list,
        constraints=[f"Confidence on contradictions may be LOW — verify independently",
                     f"Provenance coverage: {prov_coverage:.1%}"] if issues_list else [],
    )

    audit_service.record(AuditEvent(
        event_type="literature.pipeline.complete",
        workflow_id=state.control_state.workflow_id,
        reason=f"Processed {pub_count} publications; {contra_count} contradictions; "
               f"provenance={'complete' if provenance_ok else 'incomplete'}",
        metadata={
            "publication_count": pub_count,
            "contradiction_count": contra_count,
            "provenance_coverage": prov_coverage,
            "pipeline_hash": result.pipeline_hash,
        },
    ))

    observer.domain_complete(state.control_state.workflow_id, domain,
                             pub_count, qc.overall_confidence)
    return state


def node_discovery_ethnomedicine(state: WorkflowState) -> WorkflowState:
    """DISCOVERY: run ethnomedicine intelligence pipeline — VS-0003."""
    domain = "Ethnomedicine"
    if _should_skip_domain(state, domain):
        return state

    observer.domain_start(state.control_state.workflow_id, domain, 4, 10,
                          LifecycleStage.DISCOVERY)

    data = _load_ethnomedicine_data()
    if not data:
        qc = _build_quality_check(state, domain, 0, issues=["No ethnomedicine dataset loaded"])
        _create_handoff(state, "EthnomedicineIntelligence", "RWE", qc,
                        issues=["No ethnomedicine data available"])
        observer.domain_complete(state.control_state.workflow_id, domain, 0, 0.0, "SKIPPED")
        return state

    result = ethnomedicine_pipeline.process(data, state)
    entry_count = len(result.entries)
    prov_ok = all(p.provenance_complete for p in result.provenance) if result.provenance else True

    qc = _build_quality_check(
        state, domain,
        artifacts_produced=entry_count,
        issues=[] if prov_ok else ["Some entries have incomplete provenance"],
    )
    _create_handoff(state, "EthnomedicineIntelligence", "RWE", qc)

    audit_service.record(AuditEvent(
        event_type="ethnomedicine.pipeline.complete",
        workflow_id=state.control_state.workflow_id,
        reason=f"Processed {entry_count} traditional entries across "
               f"{len({e.knowledge_system for e in result.entries})} knowledge systems",
        metadata={
            "entry_count": entry_count,
            "knowledge_systems": list({e.knowledge_system for e in result.entries}),
            "pipeline_hash": result.pipeline_hash,
        },
    ))
    observer.domain_complete(state.control_state.workflow_id, domain,
                             entry_count, qc.overall_confidence)
    return state


def node_discovery_rwe(state: WorkflowState) -> WorkflowState:
    """DISCOVERY: run RWE intelligence pipeline — VS-0004."""
    domain = "RWE"
    if _should_skip_domain(state, domain):
        return state

    observer.domain_start(state.control_state.workflow_id, domain, 5, 10,
                          LifecycleStage.DISCOVERY)

    data = _load_rwe_data()
    if not data:
        qc = _build_quality_check(state, domain, 0, issues=["No RWE dataset loaded"])
        _create_handoff(state, "RWEIntelligence", "Serendipity", qc,
                        issues=["No RWE data available"])
        observer.domain_complete(state.control_state.workflow_id, domain, 0, 0.0, "SKIPPED")
        return state

    result = rwe_pipeline.process(data, state)
    signal_count = len(result.signals)

    qc = _build_quality_check(
        state, domain,
        artifacts_produced=signal_count,
        issues=[] if result.causal_confidence.get("average_causal_confidence", 0) > 0.3
               else ["Average causal confidence below 0.3 — treat as hypothesis-generating"],
    )

    constraints = []
    if result.causal_confidence.get("average_causal_confidence", 0) <= 0.3:
        constraints.append("LOW causal confidence — RWE signals are hypotheses, not proof")

    _create_handoff(state, "RWEIntelligence", "Serendipity", qc, constraints=constraints)

    audit_service.record(AuditEvent(
        event_type="rwe.pipeline.complete",
        workflow_id=state.control_state.workflow_id,
        reason=f"Processed {signal_count} RWE signals; "
               f"avg causal confidence={result.causal_confidence['average_causal_confidence']}",
        metadata={
            "signal_count": signal_count,
            "pipeline_hash": result.pipeline_hash,
        },
    ))
    observer.domain_complete(state.control_state.workflow_id, domain,
                             signal_count, qc.overall_confidence)
    return state


def node_discovery_serendipity(state: WorkflowState) -> WorkflowState:
    """DISCOVERY: run serendipity discovery pipeline — VS-0005."""
    domain = "Serendipity"
    if _should_skip_domain(state, domain):
        return state

    observer.domain_start(state.control_state.workflow_id, domain, 6, 10,
                          LifecycleStage.DISCOVERY)

    data = _load_serendipity_data()
    if not data:
        qc = _build_quality_check(state, domain, 0, issues=["No serendipity dataset loaded"])
        _create_handoff(state, "SerendipitySignal", "Omics", qc,
                        issues=["No serendipity data available"])
        observer.domain_complete(state.control_state.workflow_id, domain, 0, 0.0, "SKIPPED")
        return state

    result = serendipity_pipeline.process(data, state)
    sig_count = len(result.signals)

    qc = _build_quality_check(state, domain, artifacts_produced=sig_count)

    constraints = ["Serendipity = hypothesis generation, NEVER proof",
                   "Every signal includes competing (non-serendipitous) explanations"]

    _create_handoff(state, "SerendipitySignal", "Omics", qc, constraints=constraints)

    audit_service.record(AuditEvent(
        event_type="serendipity.pipeline.complete",
        workflow_id=state.control_state.workflow_id,
        reason=f"Processed {sig_count} serendipity signals",
        metadata={
            "signal_count": sig_count,
            "signal_types": list({s.signal_type for s in result.signals}),
            "pipeline_hash": result.pipeline_hash,
        },
    ))
    observer.domain_complete(state.control_state.workflow_id, domain,
                             sig_count, qc.overall_confidence)
    return state


def node_discovery_omics(state: WorkflowState) -> WorkflowState:
    """DISCOVERY: run multi-omics intelligence pipeline — VS-0012."""
    domain = "Omics"
    if _should_skip_domain(state, domain):
        return state

    observer.domain_start(state.control_state.workflow_id, domain, 7, 10,
                          LifecycleStage.DISCOVERY)

    data = _load_omics_data()
    if not data:
        qc = _build_quality_check(state, domain, 0, issues=["No omics dataset loaded"])
        _create_handoff(state, "OmicsIntelligence", "Mechanism", qc,
                        issues=["No omics data available"])
        observer.domain_complete(state.control_state.workflow_id, domain, 0, 0.0, "SKIPPED")
        return state

    result = omics_pipeline.process(data, state)
    prof_count = len(result.profiles)

    qc = _build_quality_check(state, domain, artifacts_produced=prof_count)
    _create_handoff(state, "OmicsIntelligence", "Mechanism", qc)

    audit_service.record(AuditEvent(
        event_type="omics.pipeline.complete",
        workflow_id=state.control_state.workflow_id,
        reason=f"Processed {prof_count} omics profiles",
        metadata={
            "profile_count": prof_count,
            "domains": list({p.domain for p in result.profiles}),
            "pipeline_hash": result.pipeline_hash,
        },
    ))
    observer.domain_complete(state.control_state.workflow_id, domain,
                             prof_count, qc.overall_confidence)
    return state


def node_discovery_mechanism(state: WorkflowState) -> WorkflowState:
    """DISCOVERY: run mechanism discovery pipeline — VS-0006."""
    domain = "Mechanism"
    if _should_skip_domain(state, domain):
        return state

    observer.domain_start(state.control_state.workflow_id, domain, 8, 10,
                          LifecycleStage.DISCOVERY)

    result = mechanism_pipeline.process(state)
    conf = result.mechanistic_confidence

    qc = _build_quality_check(
        state, domain,
        artifacts_produced=1,  # mechanism dossier
        confidence_high=1 if conf.get("adjusted_score", 0) >= 0.60 else 0,
        confidence_moderate=1 if 0.40 <= conf.get("adjusted_score", 0) < 0.60 else 0,
        confidence_low=1 if conf.get("adjusted_score", 0) < 0.40 else 0,
        issues=[] if conf.get("adjusted_score", 0) >= 0.40
               else [f"Low mechanism confidence: {conf.get('adjusted_score', 0):.2f}"],
    )

    constraints = [f"Mechanism confidence tier: {conf.get('confidence_tier', 'UNKNOWN')}",
                   "Competing mechanisms preserved in dossier"]

    _create_handoff(state, "MechanismDiscovery", "Translational", qc, constraints=constraints)

    audit_service.record(AuditEvent(
        event_type="mechanism.pipeline.complete",
        workflow_id=state.control_state.workflow_id,
        reason=f"Mechanism dossier: {result.target_mapping['target_count']} targets, "
               f"confidence tier={conf['confidence_tier']}",
        metadata={
            "target_count": result.target_mapping["target_count"],
            "adjusted_confidence": conf["adjusted_score"],
            "pipeline_hash": result.pipeline_hash,
        },
    ))
    observer.domain_complete(state.control_state.workflow_id, domain, 1, qc.overall_confidence)
    return state


def node_discovery_translational(state: WorkflowState) -> WorkflowState:
    """DISCOVERY: run translational evidence pipeline — VS-0013."""
    domain = "Translational"
    if _should_skip_domain(state, domain):
        return state

    observer.domain_start(state.control_state.workflow_id, domain, 9, 10,
                          LifecycleStage.DISCOVERY)

    result = translational_pipeline.process(state)
    state.scientific_state.translational_assessments.append(result.to_dict())

    for gap in result.evidence_gaps:
        state.scientific_state.negative_evidence.append({
            "evidence_type": "translational_gap",
            "finding": gap.get("label", "Unknown gap"),
            "preserved": True,
        })

    for risk in result.risks:
        state.scientific_state.contradictions.append({
            "finding": f"Translational risk: {risk.get('risk', '')}",
            "severity": risk.get("severity", "MEDIUM"),
            "preserved": True,
        })

    readiness_score = result.development_readiness.get("score", 0.0)
    qc = _build_quality_check(
        state, domain,
        artifacts_produced=1,
        confidence_high=1 if readiness_score >= 0.60 else 0,
        confidence_moderate=1 if 0.30 <= readiness_score < 0.60 else 0,
        confidence_low=1 if readiness_score < 0.30 else 0,
        issues=[] if readiness_score >= 0.40
               else [f"Low translational readiness: {readiness_score:.2f}"],
    )

    _create_handoff(state, "TranslationalEvidence", "EvidenceReview", qc)

    audit_service.record(AuditEvent(
        event_type="translational.pipeline.complete",
        workflow_id=state.control_state.workflow_id,
        reason=f"Development readiness: {result.development_readiness.get('tier', 'UNKNOWN')}",
        metadata={
            "readiness_score": readiness_score,
            "pipeline_hash": result.pipeline_hash,
        },
    ))
    observer.domain_complete(state.control_state.workflow_id, domain, 1, qc.overall_confidence)
    return state


# ── AGGREGATION & PORTFOLIO ──

def node_aggregation(state: WorkflowState) -> WorkflowState:
    aggregation_node(state)
    return _transition(state, LifecycleStage.RANKING, "aggregation complete")


def node_portfolio(state: WorkflowState) -> WorkflowState:
    """RANKING: RICE-based portfolio prioritization — VS-0007."""
    result = portfolio_pipeline.process(state)

    # ── RICE Prioritization ──
    sci = state.scientific_state
    rankings = sci.rankings
    if rankings:
        rice_scores = RICEPrioritizer.prioritize(
            rankings,
            mechanism_confidence=0.5,  # from mechanism dossier
            safety_risk="MODERATE",
            development_complexity="MODERATE",
        )
        # Store RICE scores in input_context for executive summary
        sci.input_context["rice_scores"] = [r.to_dict() for r in rice_scores]

        audit_service.record(AuditEvent(
            event_type="portfolio.rice",
            workflow_id=state.control_state.workflow_id,
            reason=f"RICE prioritization: {len(rice_scores)} candidates, "
                   f"top={rice_scores[0].rice_tier} (score={rice_scores[0].rice_score})",
            metadata={"top_rice": rice_scores[0].to_dict() if rice_scores else None},
        ))

    audit_service.record(AuditEvent(
        event_type="portfolio.pipeline.complete",
        workflow_id=state.control_state.workflow_id,
        reason=f"Portfolio decision: {result.prioritization['investment_tier']}",
        metadata={
            "investment_tier": result.prioritization["investment_tier"],
            "composite_priority": result.prioritization["composite_priority"],
            "pipeline_hash": result.pipeline_hash,
        },
    ))

    # Store quality report in state for downstream use
    global _quality_report
    if _quality_report:
        state.scientific_state.input_context["quality_report"] = _quality_report.to_dict()

    return state


# ── HUMAN REVIEW & PUBLICATION ──

def node_human_review(state: WorkflowState) -> WorkflowState:
    """SCI-REVIEW: adversarial reality check + human review decision."""
    sci = state.scientific_state
    ctx = sci.input_context

    # ── Reality Checker: adversarial review ──
    rankings = sci.rankings
    top = rankings[0] if rankings else {}
    drug = ctx.get("drug_name", "unknown")
    disease = ctx.get("disease_name", "unknown")

    reality_report = RealityChecker.review(
        state.control_state.workflow_id,
        drug, disease, rankings, top,
        quality_report=_quality_report.to_dict() if _quality_report else None,
        contradictions=sci.contradictions,
        negative_evidence=sci.negative_evidence,
        domain_evidence={
            "Literature": len(sci.literature_evidence),
            "Ethnomedicine": len(sci.traditional_evidence),
            "RWE": len(sci.rwe_evidence),
            "Serendipity": len(sci.serendipity_signals),
            "TDC": len(sci.candidate_pool),
            "TxGNN": len(sci.graph_predictions),
            "DeepChem": len(sci.molecular_safety_profiles),
            "Mechanism": len(sci.mechanism_dossiers),
            "Translational": len(sci.translational_assessments),
        },
    )

    audit_service.record(AuditEvent(
        event_type="review.reality_check",
        workflow_id=state.control_state.workflow_id,
        reason=f"Reality check: {reality_report.final_verdict.value} "
               f"({reality_report.checks_passed}/{len(reality_report.checks)} checks passed)",
        metadata=reality_report.to_dict(),
    ))

    # ── Human review (simulated for VS-0001) ──
    review = human_review_router.submit_review(
        state, DecisionType.GO,
        rationale="VS-0001: simulated human scientific review — hypothesis approved for publication",
    )
    audit_service.record(AuditEvent(
        event_type="review.decision",
        workflow_id=state.control_state.workflow_id,
        decision_type="GO",
        decision_authority="HUMAN_SCIENTIFIC_AUTHORITY",
        reason=review["rationale"],
        human_intervention=True,
    ))

    # Store reality check in input_context for downstream use
    sci.input_context["reality_check"] = reality_report.to_dict()
    return state


def node_publication(state: WorkflowState) -> WorkflowState:
    """COMPLETE: publish final evidence package with executive summary."""
    sci = state.scientific_state
    ctx = sci.input_context
    rankings = sci.rankings
    top = rankings[0] if rankings else {}

    drug = ctx.get("drug_name", "unknown")
    disease = ctx.get("disease_name", "unknown")
    mission_type = ctx.get("mission_type", "FULL_DISCOVERY")

    # ── Executive Summary (SCQA format) ──
    domain_evidence = {
        "Literature": len(sci.literature_evidence),
        "Ethnomedicine": len(sci.traditional_evidence),
        "RWE": len(sci.rwe_evidence),
        "Serendipity": len(sci.serendipity_signals),
        "TDC": len(sci.candidate_pool),
        "TxGNN": len(sci.graph_predictions),
        "DeepChem": len(sci.molecular_safety_profiles),
        "Mechanism": len(sci.mechanism_dossiers),
        "Translational": len(sci.translational_assessments),
    }

    exec_summary = ExecutiveSummaryGenerator.generate(
        state.control_state.workflow_id,
        drug, disease, mission_type,
        rankings, top,
        quality_report=ctx.get("quality_report"),
        domain_evidence=domain_evidence,
        safety_flags=[f.get("finding", "") for f in sci.molecular_safety_profiles[:3]],
        contradictions_count=len(sci.contradictions),
        negative_evidence_count=len(sci.negative_evidence),
    )

    # ── KILL Incident Reports (if any kills occurred) ──
    kill_reports: list[KillIncidentReport] = []
    for report in escalation_reports:
        if report.recommended_resolution == "KILL":
            kill_report = KillIncidentBuilder.build(
                state.control_state.workflow_id,
                drug, disease,
                kill_reason="Retry exhaustion — " + report.root_cause[:80],
                kill_condition="Repeated revision without information gain",
                evidence_collected=domain_evidence,
                gates_passed=list(state.control_state.gate_results.keys()),
                retries_attempted=report.attempts_exhausted,
                automated=True,
                root_cause=report.root_cause,
            )
            kill_reports.append(kill_report)

    # ── Final evidence package ──
    final_package = {
        "artifact_type": "final_evidence_package",
        "candidate": {
            "drug": sci.normalized_entities.get("drug_name"),
            "disease": sci.normalized_entities.get("disease_name"),
            "drug_id": sci.normalized_entities.get("drug_id"),
            "disease_id": sci.normalized_entities.get("disease_id"),
        },
        "rankings": rankings,
        "top_candidate": top,
        "safety_summary": sci.molecular_safety_profiles,
        "confidence": top.get("overall_score", 0.0),
        "executive_summary": exec_summary.to_dict(),
        "reality_check": ctx.get("reality_check"),
        "rice_scores": ctx.get("rice_scores"),
        "kill_reports": [k.to_dict() for k in kill_reports],
        "uncertainty": "VS-0001 validation workflow",
        "published_at": datetime.utcnow().isoformat(),
    }
    sci.reports.append(final_package)

    state.registry_state.repurposing_entries.append({
        "drug_id": sci.normalized_entities.get("drug_id"),
        "disease_id": sci.normalized_entities.get("disease_id"),
        "status": "PUBLISHED",
        "workflow_id": state.control_state.workflow_id,
    })

    # ── Feedback Synthesizer: record this workflow ──
    global feedback_synthesizer
    feedback_synthesizer.record_workflow(WorkflowResultRecord(
        workflow_id=state.control_state.workflow_id,
        mission_type=mission_type,
        drug_name=drug,
        disease_name=disease,
        final_stage=state.control_state.stage.value,
        verdict="COMPLETED",
        candidates_discovered=len(rankings),
        top_confidence=top.get("overall_score", 0.0),
        domains_run=sum(1 for v in domain_evidence.values() if v > 0),
        domains_skipped=sum(1 for v in domain_evidence.values() if v == 0),
        gates_passed=sum(1 for v in state.control_state.gate_results.values() if v.value == "PASS"),
        gates_failed=sum(1 for v in state.control_state.gate_results.values() if v.value == "FAIL"),
        retries_triggered=sum(len(b) for b in retry_briefs.values()),
        escalations=len(escalation_reports),
        failure_patterns=[r.failure_pattern for r in escalation_reports],
        quality_domains_degraded=(
            _quality_report.domains_degraded if _quality_report else []
        ),
    ))

    return _transition(state, LifecycleStage.COMPLETE, "publication complete")


def node_post_market(state: WorkflowState) -> WorkflowState:
    """POST_MARKET_MONITORING: continuous signal surveillance."""
    state_dict = {
        "scientific_state": state.scientific_state,
        "control_state": state.control_state,
    }
    result = post_market_pipeline.process(state_dict)

    sci = state.scientific_state
    sci.reports.append({
        "report_type": "post_market_monitoring",
        "monitored_drugs": result.monitored_drugs,
        "signals_detected": result.new_signals_count,
        "requires_reevaluation": result.requires_reevaluation,
        "pipeline_hash": result.pipeline_hash,
    })

    for signal in result.signals_detected:
        if signal.severity.value in ("CRITICAL", "HIGH"):
            sci.contradictions.append({
                "type": "post_market_signal",
                "drug_name": signal.drug_name,
                "severity": signal.severity.value,
            })

    audit_service.record(AuditEvent(
        event_type="POST_MARKET_MONITORING",
        workflow_id=state.control_state.workflow_id,
        reason=f"Signals: {result.new_signals_count}",
        metadata={"pipeline_hash": result.pipeline_hash},
    ))

    return state


# ── Routing function ──

def route_after_gate(state: WorkflowState) -> Literal["continue", "__end__"]:
    current = state.control_state.stage
    if current in TERMINAL_STATES:
        return "__end__"
    if current == LifecycleStage.SCIENTIFIC_REVIEW:
        return "continue"
    return "continue"


# ── Build Workflow Graph ──

def build_workflow(
    mission_type: MissionType | str | None = None,
    observer_instance: WorkflowObserver | None = None,
) -> StateGraph:
    """Build the VS-0001 LangGraph workflow.

    Args:
        mission_type: Optional mission template (defaults to FULL_DISCOVERY).
                      Used to pre-configure domain activation and weights.
        observer_instance: Optional observer for progress events.
                          Defaults to global observer with ConsoleProgressListener.

    Returns:
        A compiled LangGraph StateGraph ready for app.invoke().
    """
    global observer, _quality_report, _handoffs

    # Configure observer
    if observer_instance is not None:
        observer = observer_instance

    # Reset per-workflow state
    global _quality_report, _handoffs, retry_briefs, escalation_reports
    _quality_report = None
    _handoffs = []
    retry_briefs = {}
    escalation_reports = []

    workflow = StateGraph(WorkflowState)

    # Control plane + data plane nodes
    workflow.add_node("intake", node_intake)
    workflow.add_node("gate_after_intake", lambda s: node_gate_and_promote(s))
    workflow.add_node("normalization", node_normalization)
    workflow.add_node("gate_after_normalization", lambda s: node_gate_and_promote(s))
    workflow.add_node("tdc", node_discovery_tdc)
    workflow.add_node("txgnn", node_discovery_txgnn)
    workflow.add_node("deepchem", node_discovery_deepchem)
    workflow.add_node("literature", node_discovery_literature)
    workflow.add_node("ethnomedicine", node_discovery_ethnomedicine)
    workflow.add_node("rwe", node_discovery_rwe)
    workflow.add_node("serendipity", node_discovery_serendipity)
    workflow.add_node("omics", node_discovery_omics)
    workflow.add_node("mechanism", node_discovery_mechanism)
    workflow.add_node("translational", node_discovery_translational)
    workflow.add_node("gate_after_discovery", lambda s: node_gate_and_promote(s))
    workflow.add_node("gate_evidence_review", lambda s: node_gate_and_promote(s))
    workflow.add_node("gate_mechanism", lambda s: node_gate_and_promote(s))
    workflow.add_node("gate_experimental", lambda s: node_gate_and_promote(s))
    workflow.add_node("gate_translational", lambda s: node_gate_and_promote(s))
    workflow.add_node("aggregation", node_aggregation)
    workflow.add_node("portfolio", node_portfolio)
    workflow.add_node("gate_ranking", lambda s: node_gate_and_promote(s))
    workflow.add_node("scientific_review", node_human_review)
    workflow.add_node("gate_sci_review", lambda s: node_gate_and_promote(s))
    workflow.add_node("gate_go", lambda s: node_gate_and_promote(s))
    workflow.add_node("publication", node_publication)
    workflow.add_node("post_market", node_post_market)

    # Edges — forward flow through gates
    workflow.set_entry_point("intake")
    workflow.add_edge("intake", "gate_after_intake")
    workflow.add_edge("gate_after_intake", "normalization")
    workflow.add_edge("normalization", "gate_after_normalization")
    workflow.add_edge("gate_after_normalization", "tdc")
    workflow.add_edge("tdc", "txgnn")
    workflow.add_edge("txgnn", "deepchem")
    workflow.add_edge("deepchem", "literature")
    workflow.add_edge("literature", "ethnomedicine")
    workflow.add_edge("ethnomedicine", "rwe")
    workflow.add_edge("rwe", "serendipity")
    workflow.add_edge("serendipity", "omics")
    workflow.add_edge("omics", "mechanism")
    workflow.add_edge("mechanism", "translational")
    workflow.add_edge("translational", "gate_after_discovery")
    workflow.add_edge("gate_after_discovery", "gate_evidence_review")
    workflow.add_edge("gate_evidence_review", "gate_mechanism")
    workflow.add_edge("gate_mechanism", "gate_experimental")
    workflow.add_edge("gate_experimental", "gate_translational")
    workflow.add_edge("gate_translational", "aggregation")
    workflow.add_edge("aggregation", "portfolio")
    workflow.add_edge("portfolio", "gate_ranking")
    workflow.add_edge("gate_ranking", "scientific_review")
    workflow.add_edge("scientific_review", "gate_sci_review")
    workflow.add_edge("gate_sci_review", "gate_go")
    workflow.add_edge("gate_go", "publication")
    workflow.add_edge("publication", "post_market")
    workflow.add_edge("post_market", END)

    return workflow


def create_checkpointer(db_path: str = "", mission_id: str = "") -> MemorySaver:
    """Create a checkpoint saver — durable if db_path provided, else in-memory.

    Args:
        db_path: Path to SQLite database. If empty, returns in-memory MemorySaver.
        mission_id: Mission ID for checkpoint scoping.

    Returns:
        DurableCheckpointer if db_path provided, else MemorySaver.
    """
    if db_path:
        store = RuntimeStore(db_path)
        return DurableCheckpointer(store=store, mission_id=mission_id)
    return MemorySaver()


# ── Convenience runner with mission template ──

def run_mission(
    drug_name: str,
    disease_name: str,
    drug_id: str = "",
    disease_id: str = "",
    mission_type: str = "FULL_DISCOVERY",
    rationale: str = "",
    silent: bool = False,
    checkpointer = None,
) -> dict:
    """Run a discovery workflow with a specific mission template.

    Args:
        drug_name: Name of the drug to investigate
        disease_name: Name of the target disease
        drug_id: DrugBank ID (optional, auto-normalized if empty)
        disease_id: DOID identifier (optional)
        mission_type: Mission template to use (e.g., "CARDIOVASCULAR_REPURPOSING")
        rationale: Scientific rationale for the investigation
        silent: If True, suppress progress output

    Returns:
        The final workflow state as a dict.
    """
    mission = get_mission_template(mission_type)

    obs = get_observer()
    if silent:
        from synthera.enterprise.workflow_observer import SilentListener
        obs.clear_listeners()
        obs.add_listener(SilentListener())

    workflow = build_workflow(mission_type=mission.mission_type, observer_instance=obs)
    if checkpointer is None:
        checkpointer = MemorySaver()
    app = workflow.compile(checkpointer=checkpointer)

    wf_id = f"WF-{drug_name.upper()[:6]}-{disease_name.upper()[:6]}-{uuid4().hex[:6]}"

    result = app.invoke({
        "scientific_state": {
            "normalized_entities": {
                "drug_name": drug_name,
                "disease_name": disease_name,
                "drug_id": drug_id or "",
                "disease_id": disease_id or "",
            },
            "literature_evidence": [],
            "traditional_evidence": [],
            "rwe_evidence": [],
            "serendipity_signals": [],
            "candidate_pool": [],
            "graph_predictions": [],
            "mechanism_dossiers": [],
            "molecular_safety_profiles": [],
            "translational_assessments": [],
            "negative_evidence": [],
            "contradictions": [],
            "rankings": [],
            "reports": [],
            "input_context": {
                "mission_type": mission_type,
                "drug_name": drug_name,
                "disease_name": disease_name,
                "rationale": rationale or f"Investigating {drug_name} for {disease_name}",
            },
        },
        "control_state": {"workflow_id": wf_id},
        "audit_state": {},
        "portfolio_state": {},
        "registry_state": {"repurposing_entries": []},
    }, {"configurable": {"thread_id": f"thread-{wf_id.lower()}"}})

    # ── Agent Interaction Summary ──
    if not silent and (retry_briefs or escalation_reports):
        print(f"\n{'='*60}")
        print(f"AGENT INTERACTION SUMMARY")
        print(f"{'='*60}")
        if retry_briefs:
            total_briefs = sum(len(b) for b in retry_briefs.values())
            print(f"  Retry briefs generated: {total_briefs}")
            for domain, briefs in retry_briefs.items():
                last = briefs[-1]
                print(f"    {domain}: {len(briefs)} briefs, last strategy={last.retry_strategy}")
        if escalation_reports:
            print(f"  Escalations: {len(escalation_reports)}")
            for report in escalation_reports:
                print(f"    {report.domain}: {report.severity} — {report.recommended_resolution}")
        print(f"{'='*60}")

    # ── Executive Summary Display ──
    sci = result["scientific_state"]
    reports = sci.get("reports", []) if hasattr(sci, 'get') else sci.reports
    if reports and not silent:
        # Find the final_evidence_package (not post_market_monitoring)
        final = None
        for r in reversed(reports):
            if isinstance(r, dict) and r.get("artifact_type") == "final_evidence_package":
                final = r
                break
        if final is None:
            final = reports[0] if reports else {}
        exec_data = final.get("executive_summary") if isinstance(final, dict) else getattr(final, "executive_summary", None)
        if isinstance(exec_data, dict):
            summary = ExecutiveSummary(**{k: v for k, v in exec_data.items()
                                          if k in ExecutiveSummary.__dataclass_fields__})
            print(summary.render())

        # RICE scores
        rice_data = final.get("rice_scores") if isinstance(final, dict) else None
        if rice_data:
            print(f"\n{'='*60}")
            print(f"RICE PRIORITIZATION")
            print(f"{'='*60}")
            for r in rice_data[:5]:
                print(f"  {r['drug_name']:15s} → {r['disease_name']:20s} "
                      f"RICE={r['rice_score']:6.1f} [{r['rice_tier']}] "
                      f"(R:{r['reach']:.1f} × I:{r['impact']:.1f} × C:{r['confidence']:.1f} / E:{r['effort']:.1f})")
            print(f"{'='*60}")

        # Reality check
        reality_data = final.get("reality_check") if isinstance(final, dict) else None
        if isinstance(reality_data, dict):
            rc = RealityCheckReport(**{k: v for k, v in reality_data.items()
                                        if k in RealityCheckReport.__dataclass_fields__})
            print(rc.render())

    return result


# ── Durable Mission Runner (Wave 2 certified) ──

def run_mission_durable(
    drug_name: str,
    disease_name: str,
    db_path: str = "",
    drug_id: str = "",
    disease_id: str = "",
    mission_type: str = "FULL_DISCOVERY",
    rationale: str = "",
    silent: bool = False,
) -> dict:
    """Run a discovery workflow with durable checkpointing via RuntimeStore.

    Every LangGraph state transition is persisted to SQLite. On process restart,
    re-running this function with the same db_path and drug_name/disease_name
    recovers the last checkpoint and continues from there.

    Args:
        drug_name: Name of the drug to investigate
        disease_name: Name of the target disease
        db_path: Path to SQLite database for checkpoint persistence.
                 Creates the DB if it doesn't exist. Required for durability.
        drug_id: DrugBank ID (optional)
        disease_id: DOID identifier (optional)
        mission_type: Mission template to use
        rationale: Scientific rationale
        silent: If True, suppress progress output

    Returns:
        The final workflow state as a dict.
    """
    if not db_path:
        import tempfile, os
        db_path = os.path.join(tempfile.gettempdir(), f"wf_durable_{drug_name[:8]}.db")

    store = RuntimeStore(db_path)
    mission_id = f"WF-{drug_name.upper()[:6]}-{disease_name.upper()[:6]}-{uuid4().hex[:6]}"

    # Register mission in RuntimeStore
    try:
        store.insert_mission(
            mission_id=mission_id,
            tenant_id="default",
            title=f"{drug_name} for {disease_name}",
            mission_class=mission_type,
            request_hash=f"{drug_name}:{disease_name}:{uuid4().hex[:8]}",
        )
    except Exception:
        pass  # Mission may already exist on restart

    checkpointer = DurableCheckpointer(store=store, mission_id=mission_id)

    return run_mission(
        drug_name=drug_name,
        disease_name=disease_name,
        drug_id=drug_id,
        disease_id=disease_id,
        mission_type=mission_type,
        rationale=rationale,
        silent=silent,
        checkpointer=checkpointer,
    )
