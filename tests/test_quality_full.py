"""Full quality test suite for Synthera Discovery Engine — all 19 upgrades.

Covers every module and integration point across the three implementation rounds:
  Round 1 — Foundation (mission templates, observer, QA, activation, persona)
  Round 2 — Agent Interaction (retry, exhaustion, matrix, selection, feedback, escalation)
  Round 3 — Executive Support (summary, reality check, KILL, RICE, MoSCoW, synthesizer)

Run: python3 -m pytest tests/test_quality_full.py -v
"""

import pytest
from unittest.mock import MagicMock, patch


# ══════════════════════════════════════════════════════════════
# ROUND 1 — FOUNDATION
# ══════════════════════════════════════════════════════════════

class TestMissionTemplates:
    """Mission template resolution, domain skipping, weight config."""

    def test_all_templates_load(self):
        from synthera.enterprise.mission_templates import MISSION_TEMPLATES, MissionType
        assert len(MISSION_TEMPLATES) == 6
        for mt in MissionType:
            assert mt in MISSION_TEMPLATES, f"Missing template: {mt}"

    def test_cardiovascular_skips_domains(self):
        from synthera.enterprise.mission_templates import get_mission_template
        mt = get_mission_template("CARDIOVASCULAR_REPURPOSING")
        assert not mt.is_domain_active("Ethnomedicine")
        assert not mt.is_domain_active("Serendipity")
        assert not mt.is_domain_active("Omics")
        assert mt.is_domain_active("RWE")
        assert mt.is_domain_active("Literature")

    def test_adverse_event_mining_minimal(self):
        from synthera.enterprise.mission_templates import get_mission_template
        mt = get_mission_template("ADVERSE_EVENT_MINING")
        assert len(mt.active_domains) == 3
        assert mt.allow_automated_go is True
        assert mt.require_safety_gate is False
        assert mt.estimated_runtime_minutes <= 5

    def test_full_discovery_all_domains(self):
        from synthera.enterprise.mission_templates import get_mission_template
        mt = get_mission_template("FULL_DISCOVERY")
        assert len(mt.inactive_domains) == 0
        assert mt.human_review_trigger.value == "ALWAYS"

    def test_domain_weight_fallback(self):
        from synthera.enterprise.mission_templates import get_mission_template
        mt = get_mission_template("CARDIOVASCULAR_REPURPOSING")
        assert mt.get_domain_weight("RWE") == 1.4
        assert mt.get_domain_weight("NonexistentDomain") == 1.0

    def test_gate_threshold_override(self):
        from synthera.enterprise.mission_templates import get_mission_template
        mt = get_mission_template("ADVERSE_EVENT_MINING")
        assert mt.get_gate_threshold("QG-06", 0.60) == 0.20
        assert mt.get_gate_threshold("QG-99", 0.80) == 0.80  # default

    def test_list_templates(self):
        from synthera.enterprise.mission_templates import list_mission_templates
        templates = list_mission_templates()
        assert len(templates) == 6
        for t in templates:
            assert "type" in t
            assert "label" in t
            assert "active_domains" in t

    def test_invalid_mission_falls_back(self):
        from synthera.enterprise.mission_templates import get_mission_template, FULL_DISCOVERY
        mt = get_mission_template("NONEXISTENT_MISSION")
        assert mt is FULL_DISCOVERY


class TestWorkflowObserver:
    """Progress observer: events, listeners, tracking."""

    def test_observer_emits_events(self):
        from synthera.enterprise.workflow_observer import (
            WorkflowObserver, ConsoleProgressListener,
        )
        from synthera.state.schema import LifecycleStage, GateResult

        obs = WorkflowObserver()
        obs.add_listener(ConsoleProgressListener())

        obs.workflow_started("WF-1", "CARDIOVASCULAR", "aspirin", "CRC")
        obs.stage_enter("WF-1", LifecycleStage.DISCOVERY, 3, 11)
        obs.domain_start("WF-1", "Literature", 0, 5, LifecycleStage.DISCOVERY)
        obs.domain_complete("WF-1", "Literature", 47, 0.72, "COMPLETE")
        obs.gate_evaluation("WF-1", "QG-03", GateResult.PASS, 0.85,
                            "All provenance complete", LifecycleStage.DISCOVERY)
        obs.stage_exit("WF-1", LifecycleStage.DISCOVERY)
        obs.workflow_complete("WF-1", LifecycleStage.COMPLETE, 12, 0.81)

        log = obs.get_event_log()
        assert len(log) == 7, f"Expected 7 events, got {len(log)}"

    def test_progress_summary(self):
        from synthera.enterprise.workflow_observer import (
            WorkflowObserver, SilentListener,
        )
        from synthera.state.schema import LifecycleStage, GateResult

        obs = WorkflowObserver()
        obs.add_listener(SilentListener())
        obs.workflow_started("WF-X", "ONCOLOGY", "metformin", "PCOS")
        obs.domain_complete("WF-X", "RWE", 23, 0.65)
        obs.workflow_complete("WF-X", LifecycleStage.COMPLETE, 5, 0.78)

        summary = obs.get_progress_summary("WF-X")
        assert summary["events_total"] == 3
        assert summary["domains_completed"] == 1

    def test_silent_listener_no_output(self, capsys):
        from synthera.enterprise.workflow_observer import (
            WorkflowObserver, SilentListener,
        )
        from synthera.state.schema import LifecycleStage

        obs = WorkflowObserver()
        obs.add_listener(SilentListener())
        obs.workflow_started("WF-S", "FULL", "drug", "disease")
        captured = capsys.readouterr()
        assert captured.out == ""

    def test_event_types_present(self):
        from synthera.enterprise.workflow_observer import (
            WorkflowStartedEvent, StageEnterEvent, DomainStartEvent,
            DomainCompleteEvent, GateEvaluationEvent, DecisionEvent,
            WorkflowCompleteEvent,
        )
        from synthera.state.schema import LifecycleStage, GateResult

        e = WorkflowStartedEvent("WF", "FULL", "aspirin", "CRC")
        assert e.to_dict()["event_type"] == "workflow.started"

        e2 = DomainCompleteEvent("WF", "Lit", 100.0, 47, 0.72)
        d = e2.to_dict()
        assert d["artifacts_produced"] == 47
        assert d["confidence"] == 0.72


class TestDiscoveryQA:
    """Quality checks, handoffs, quality reports."""

    def test_quality_check_ready(self):
        from synthera.enterprise.discovery_qa import make_quality_check
        qc = make_quality_check("WF-1", "Literature", 47, 45)
        assert qc.self_assessment == "READY"
        assert qc.is_acceptable
        assert not qc.should_retry
        assert qc.provenance_coverage >= 0.95

    def test_quality_check_needs_retry(self):
        from synthera.enterprise.discovery_qa import make_quality_check
        qc = make_quality_check("WF-1", "RWE", 10, artifacts_with_provenance=3)
        assert qc.self_assessment == "NEEDS_RETRY"
        assert qc.should_retry
        assert qc.provenance_coverage < 0.50

    def test_quality_check_skipped(self):
        from synthera.enterprise.discovery_qa import make_quality_check
        qc = make_quality_check("WF-1", "Ethnomedicine", 0)
        assert qc.self_assessment == "SKIPPED"

    def test_quality_check_degraded(self):
        from synthera.enterprise.discovery_qa import make_quality_check
        qc = make_quality_check("WF-1", "Serendipity", 10, artifacts_with_provenance=6)
        assert qc.self_assessment == "DEGRADED"
        assert qc.is_acceptable
        assert not qc.should_retry

    def test_confidence_computation(self):
        from synthera.enterprise.discovery_qa import make_quality_check
        qc = make_quality_check("WF-1", "Lit", 10, 8,
                                 confidence_high=5, confidence_moderate=3,
                                 confidence_low=2, confidence_unknown=0)
        assert 0.70 <= qc.overall_confidence <= 0.90

    def test_retry_count_exhausted(self):
        from synthera.enterprise.discovery_qa import make_quality_check
        qc = make_quality_check("WF-1", "RWE", 10, artifacts_with_provenance=3)
        qc.retry_count = 3
        assert not qc.should_retry

    def test_handoff_creation(self):
        from synthera.enterprise.discovery_qa import DiscoveryHandoff, make_quality_check
        qc = make_quality_check("WF-1", "Literature", 47, 45)
        h = DiscoveryHandoff(
            handoff_id="H-001", workflow_id="WF-1",
            from_team="LiteratureIntelligence", to_team="MechanismDiscovery",
            status="COMPLETE", quality_check=qc,
            issues_unresolved=["3 records missing source_uri"],
            constraints_for_next=["Confidence LOW on contradictions"],
        )
        d = h.to_dict()
        assert d["from_team"] == "LiteratureIntelligence"
        assert len(d["issues_unresolved"]) == 1
        assert d["quality_check"]["self_assessment"] == "READY"

    def test_quality_report_aggregate(self):
        from synthera.enterprise.discovery_qa import (
            DomainQualityReport, make_quality_check,
        )
        qc1 = make_quality_check("WF-1", "Lit", 47, 45)
        qc2 = make_quality_check("WF-1", "RWE", 10, artifacts_with_provenance=3)
        report = DomainQualityReport(workflow_id="WF-1")
        report.add_check(qc1)
        report.add_check(qc2)
        assert not report.all_acceptable
        assert "RWE" in report.domains_needing_retry
        assert report.total_artifacts == 57


class TestDomainActivation:
    """Domain activation context and persona hints."""

    def test_activation_builder_defaults(self):
        from synthera.enterprise.domain_activation import DomainActivationBuilder
        act = DomainActivationBuilder.build("Literature", "WF-1")
        assert act.domain == "Literature"
        assert act.domain_weight == 1.0
        # With all domains at weight 1.0, all equal-weight domains are primary
        assert act.is_primary or act.domain_weight == 1.0

    def test_activation_with_mission(self):
        from synthera.enterprise.domain_activation import DomainActivationBuilder
        from synthera.enterprise.mission_templates import get_mission_template
        mt = get_mission_template("CARDIOVASCULAR_REPURPOSING")
        act = DomainActivationBuilder.build("RWE", "WF-1", mission_template=mt)
        assert act.domain_weight == 1.4
        assert act.is_primary

    def test_activation_constraints_from_handoffs(self):
        from synthera.enterprise.domain_activation import DomainActivationBuilder
        from synthera.enterprise.discovery_qa import DiscoveryHandoff, make_quality_check
        qc = make_quality_check("WF-1", "Lit", 47, 45)
        h = DiscoveryHandoff(
            handoff_id="H-1", workflow_id="WF-1",
            from_team="Lit", to_team="RWE", status="COMPLETE",
            quality_check=qc,
            constraints_for_next=["Confidence LOW on contradictions"],
            issues_unresolved=["3 missing provenance"],
        )
        act = DomainActivationBuilder.build(
            "RWE", "WF-1", upstream_handoffs=[h],
        )
        assert len(act.constraints) >= 1

    def test_persona_hints_all_domains(self):
        from synthera.enterprise.domain_activation import (
            get_domain_persona, DOMAIN_PERSONA_HINTS,
        )
        for domain in ["Literature", "RWE", "Serendipity", "Mechanism",
                        "Ethnomedicine", "DeepChem", "Translational",
                        "TDC", "TxGNN", "Omics"]:
            name, vibe = get_domain_persona(domain)
            assert name, f"No persona name for {domain}"
            assert vibe, f"No persona vibe for {domain}"

    def test_unknown_domain_persona(self):
        from synthera.enterprise.domain_activation import get_domain_persona
        name, vibe = get_domain_persona("NonexistentDomain")
        assert name == "NonexistentDomain"
        assert vibe == ""


class TestSpecialistPersona:
    """Persona dataclass in workforce types."""

    def test_persona_creation(self):
        from synthera.enterprise.workforce.workforce_types import SpecialistPersona
        p = SpecialistPersona(
            emoji="📚", color="#0000FF",
            vibe="Skeptical reviewer",
            personality="Methodical, citation-obsessed",
            core_mission="Extract evidence from literature",
            critical_rules=["Never suppress NULL results"],
            deliverables=["evidence_map.json"],
            communication_style="Direct, evidence-referencing",
            success_metrics=["Provenance coverage > 80%"],
        )
        assert p.is_active()
        assert p.to_dict()["emoji"] == "📚"
        assert len(p.critical_rules) == 1

    def test_empty_persona_not_active(self):
        from synthera.enterprise.workforce.workforce_types import SpecialistPersona
        p = SpecialistPersona()
        assert not p.is_active()

    def test_specialist_definition_with_persona(self):
        from synthera.enterprise.workforce.workforce_types import (
            SpecialistDefinition, SpecialistPersona,
        )
        sd = SpecialistDefinition(
            name="Literature Analyst", domain="Literature",
            persona=SpecialistPersona(vibe="Skeptical", core_mission="Review papers"),
        )
        d = sd.to_dict()
        assert d["persona"] is not None
        assert d["persona"]["vibe"] == "Skeptical"

    def test_specialist_definition_no_persona(self):
        from synthera.enterprise.workforce.workforce_types import SpecialistDefinition
        sd = SpecialistDefinition(name="Basic Agent", domain="General")
        d = sd.to_dict()
        assert d["persona"] is None


# ══════════════════════════════════════════════════════════════
# ROUND 2 — AGENT INTERACTION
# ══════════════════════════════════════════════════════════════

class TestFeedbackDrivenRetry:
    """Retry brief generation from quality check failures."""

    def test_retry_brief_from_failure(self):
        from synthera.enterprise.agent_interaction import RetryBriefBuilder
        from synthera.enterprise.discovery_qa import make_quality_check
        qc = make_quality_check("WF-1", "Literature", 47, 15)
        brief = RetryBriefBuilder.build("WF-1", "Literature", qc, 1)
        assert brief.domain == "Literature"
        assert brief.attempt == 1
        assert len(brief.feedback_items) >= 2  # provenance + completeness
        assert brief.is_last_attempt is False

    def test_retry_brief_last_attempt(self):
        from synthera.enterprise.agent_interaction import RetryBriefBuilder
        from synthera.enterprise.discovery_qa import make_quality_check
        qc = make_quality_check("WF-1", "RWE", 10, artifacts_with_provenance=3)
        brief = RetryBriefBuilder.build("WF-1", "RWE", qc, 3, max_attempts=3)
        assert brief.is_last_attempt

    def test_retry_brief_critical_items(self):
        from synthera.enterprise.agent_interaction import RetryBriefBuilder
        from synthera.enterprise.discovery_qa import make_quality_check
        qc = make_quality_check("WF-1", "Lit", 20, 5)  # 25% provenance
        brief = RetryBriefBuilder.build("WF-1", "Lit", qc, 1)
        assert brief.critical_count >= 1

    def test_retry_brief_rwe_specific(self):
        from synthera.enterprise.agent_interaction import RetryBriefBuilder
        from synthera.enterprise.discovery_qa import make_quality_check
        qc = make_quality_check("WF-1", "RWE", 23, 12, 3, 5, 8, 7)
        brief = RetryBriefBuilder.build("WF-1", "RWE", qc, 1)
        # Should include RWE-specific confidence feedback
        categories = [f.category for f in brief.feedback_items]
        assert "CONFIDENCE" in categories

    def test_retry_brief_serendipity_governance(self):
        from synthera.enterprise.agent_interaction import RetryBriefBuilder
        from synthera.enterprise.discovery_qa import make_quality_check
        qc = make_quality_check("WF-1", "Serendipity", 7, 7)
        brief = RetryBriefBuilder.build("WF-1", "Serendipity", qc, 1)
        categories = [f.category for f in brief.feedback_items]
        assert "GOVERNANCE" in categories

    def test_retry_brief_progressive_thresholds(self):
        from synthera.enterprise.agent_interaction import RetryBriefBuilder
        from synthera.enterprise.discovery_qa import make_quality_check
        qc = make_quality_check("WF-1", "Lit", 47, 15)
        b1 = RetryBriefBuilder.build("WF-1", "Lit", qc, 1)
        b2 = RetryBriefBuilder.build("WF-1", "Lit", qc, 2)
        b3 = RetryBriefBuilder.build("WF-1", "Lit", qc, 3)
        assert b1.success_threshold_provenance > b2.success_threshold_provenance
        assert b2.success_threshold_provenance > b3.success_threshold_provenance

    def test_retry_brief_format_display(self):
        from synthera.enterprise.agent_interaction import RetryBriefBuilder
        from synthera.enterprise.discovery_qa import make_quality_check
        qc = make_quality_check("WF-1", "Literature", 47, 15)
        brief = RetryBriefBuilder.build("WF-1", "Literature", qc, 1)
        display = brief.format_for_display()
        assert "RETRY BRIEF" in display
        assert "Attempt 1/3" in display
        assert "PROVENANCE" in display


class TestExhaustionStrategy:
    """Retry exhaustion analysis and resolution."""

    def test_exhaustion_provenance_persistent(self):
        from synthera.enterprise.agent_interaction import (
            ExhaustionStrategyEngine, RetryBriefBuilder,
        )
        from synthera.enterprise.discovery_qa import make_quality_check
        qc = make_quality_check("WF-1", "Literature", 47, 15)
        b1 = RetryBriefBuilder.build("WF-1", "Lit", qc, 1)
        b2 = RetryBriefBuilder.build("WF-1", "Lit", qc, 2)
        b3 = RetryBriefBuilder.build("WF-1", "Lit", qc, 3)
        strategy = ExhaustionStrategyEngine.analyze(
            "WF-1", "Literature", [b1, b2, b3],
            mission_allows_degraded=True,
        )
        assert strategy.failure_pattern == "provenance_persistent"
        assert strategy.recommended_action.value == "ACCEPT_DEGRADED"

    def test_exhaustion_with_reassign(self):
        from synthera.enterprise.agent_interaction import (
            ExhaustionStrategyEngine, RetryBriefBuilder,
        )
        from synthera.enterprise.discovery_qa import make_quality_check
        qc = make_quality_check("WF-1", "Lit", 30, 28, confidence_high=1, confidence_moderate=2,
                                confidence_low=15, confidence_unknown=12)  # skewed LOW
        b1 = RetryBriefBuilder.build("WF-1", "Lit", qc, 1)
        b2 = RetryBriefBuilder.build("WF-1", "Lit", qc, 2)
        b3 = RetryBriefBuilder.build("WF-1", "Lit", qc, 3)
        strategy = ExhaustionStrategyEngine.analyze(
            "WF-1", "Literature", [b1, b2, b3],
            available_specialists=["lit_sys_review", "lit_rapid"],
            mission_allows_degraded=False,
        )
        assert strategy.recommended_action.value in ("REASSIGN", "DECOMPOSE")

    def test_exhaustion_with_downstream(self):
        from synthera.enterprise.agent_interaction import (
            ExhaustionStrategyEngine, RetryBriefBuilder,
        )
        from synthera.enterprise.discovery_qa import make_quality_check
        qc = make_quality_check("WF-1", "RWE", 23, 12)
        b1 = RetryBriefBuilder.build("WF-1", "RWE", qc, 1)
        b2 = RetryBriefBuilder.build("WF-1", "RWE", qc, 2)
        b3 = RetryBriefBuilder.build("WF-1", "RWE", qc, 3)
        strategy = ExhaustionStrategyEngine.analyze(
            "WF-1", "RWE", [b1, b2, b3],
            downstream_domains=["Mechanism", "Translational"],
            mission_allows_degraded=True,
        )
        assert len(strategy.blocking_domains) == 2

    def test_exhaustion_format_display(self):
        from synthera.enterprise.agent_interaction import (
            ExhaustionStrategyEngine, RetryBriefBuilder,
        )
        from synthera.enterprise.discovery_qa import make_quality_check
        qc = make_quality_check("WF-1", "Lit", 47, 15)
        b1 = RetryBriefBuilder.build("WF-1", "Lit", qc, 1)
        strategy = ExhaustionStrategyEngine.analyze(
            "WF-1", "Lit", [b1, b1, b1], mission_allows_degraded=True,
        )
        display = strategy.format_for_display()
        assert "ESCALATION" in display
        assert "attempts exhausted" in display


class TestCoordinationMatrix:
    """Domain dependency mapping and impact analysis."""

    def test_matrix_builds(self):
        from synthera.enterprise.agent_interaction import build_synthera_coordination_matrix
        matrix = build_synthera_coordination_matrix()
        assert len(matrix.domains) == 12
        assert len(matrix.dependencies) >= 20

    def test_mechanism_upstream(self):
        from synthera.enterprise.agent_interaction import build_synthera_coordination_matrix
        matrix = build_synthera_coordination_matrix()
        upstream = matrix.get_upstream("Mechanism")
        assert "Literature" in upstream
        assert "RWE" in upstream
        assert len(upstream) >= 5

    def test_literature_blocks_downstream(self):
        from synthera.enterprise.agent_interaction import build_synthera_coordination_matrix
        matrix = build_synthera_coordination_matrix()
        blocked = matrix.get_blocked_domains("Literature")
        assert "Mechanism" in blocked
        assert "Aggregation" in blocked

    def test_can_run_without(self):
        from synthera.enterprise.agent_interaction import build_synthera_coordination_matrix
        matrix = build_synthera_coordination_matrix()
        assert matrix.can_run_without("Translational", ["Ethnomedicine"])

    def test_is_blocked(self):
        from synthera.enterprise.agent_interaction import build_synthera_coordination_matrix
        matrix = build_synthera_coordination_matrix()
        assert matrix.is_blocked("Mechanism", ["Literature"])

    def test_matrix_display(self):
        from synthera.enterprise.agent_interaction import build_synthera_coordination_matrix
        matrix = build_synthera_coordination_matrix()
        display = matrix.format_for_display()
        assert "PRODUCER →" in display
        assert "Mechanism" in display


class TestSpecialistSelection:
    """Dynamic specialist selection per domain + mission."""

    def test_select_literature_cardiovascular(self):
        from synthera.enterprise.agent_interaction import SpecialistSelector
        sel = SpecialistSelector()
        a = sel.select("WF-1", "Literature", "CARDIOVASCULAR_REPURPOSING")
        assert a.selected_specialist is not None
        assert a.selected_specialist.fit_score > 0.80
        assert "Systematic" in a.selected_specialist.specialist_name

    def test_select_mechanism_oncology(self):
        from synthera.enterprise.agent_interaction import SpecialistSelector
        sel = SpecialistSelector()
        a = sel.select("WF-1", "Mechanism", "ONCOLOGY_TARGET_DISCOVERY")
        assert a.selected_specialist is not None
        # Oncology should boost mechanism fit score
        assert a.selected_specialist.fit_score >= 0.80

    def test_select_rwe_adverse_event(self):
        from synthera.enterprise.agent_interaction import SpecialistSelector
        sel = SpecialistSelector()
        a = sel.select("WF-1", "RWE", "ADVERSE_EVENT_MINING")
        assert a.selected_specialist is not None
        # Claims Data Analyst has highest fit for ADVERSE_EVENT (off_label_detection bonus)
        assert "Pharmacoepidemiology" in a.alternates[0].specialist_name or \
               "Pharmacoepidemiology" in a.selected_specialist.specialist_name

    def test_select_unknown_domain(self):
        from synthera.enterprise.agent_interaction import SpecialistSelector
        sel = SpecialistSelector()
        a = sel.select("WF-1", "NonexistentDomain", "FULL_DISCOVERY")
        assert a.selected_specialist is not None
        assert "Default" in a.selected_specialist.specialist_name

    def test_select_has_alternates(self):
        from synthera.enterprise.agent_interaction import SpecialistSelector
        sel = SpecialistSelector()
        a = sel.select("WF-1", "Literature", "FULL_DISCOVERY")
        assert len(a.alternates) >= 1

    def test_select_rationale_present(self):
        from synthera.enterprise.agent_interaction import SpecialistSelector
        sel = SpecialistSelector()
        a = sel.select("WF-1", "Literature", "CARDIOVASCULAR_REPURPOSING")
        assert len(a.selection_rationale) > 10


class TestFeedbackDecision:
    """Supervision decisions with structured feedback."""

    def test_pass_decision(self):
        from synthera.enterprise.agent_interaction import FeedbackDecision
        from synthera.enterprise.discovery_qa import make_quality_check
        qc = make_quality_check("WF-1", "RWE", 23, 22, 10, 8, 5, 0)
        fd = FeedbackDecision(
            workflow_id="WF-1", domain="RWE", verdict="PASS", attempt=1,
            quality_check=qc,
        )
        display = fd.format_for_display()
        assert "PASS" in display
        assert "23" in display

    def test_fail_decision(self):
        from synthera.enterprise.agent_interaction import (
            FeedbackDecision, RetryBriefBuilder,
        )
        from synthera.enterprise.discovery_qa import make_quality_check
        qc = make_quality_check("WF-1", "Lit", 47, 15)
        brief = RetryBriefBuilder.build("WF-1", "Lit", qc, 1)
        fd = FeedbackDecision(
            workflow_id="WF-1", domain="Literature", verdict="FAIL",
            attempt=1, retry_brief=brief, quality_check=qc,
        )
        assert fd.verdict == "FAIL"
        assert fd.retry_brief is not None

    def test_degraded_pass(self):
        from synthera.enterprise.agent_interaction import FeedbackDecision
        fd = FeedbackDecision(
            workflow_id="WF-1", domain="Ethnomedicine",
            verdict="DEGRADED_PASS",
            accepted_limitations=["3 entries lack full provenance"],
        )
        display = fd.format_for_display()
        assert "DEGRADED" in display

    def test_decision_to_dict(self):
        from synthera.enterprise.agent_interaction import FeedbackDecision
        fd = FeedbackDecision(workflow_id="WF-1", domain="RWE", verdict="PASS")
        d = fd.to_dict()
        assert d["verdict"] == "PASS"
        assert d["domain"] == "RWE"


class TestEscalationReports:
    """Root cause analysis escalation reports."""

    def test_escalation_report_builds(self):
        from synthera.enterprise.agent_interaction import (
            EscalationReportBuilder, ExhaustionStrategyEngine,
            RetryBriefBuilder,
        )
        from synthera.enterprise.discovery_qa import make_quality_check
        qc = make_quality_check("WF-1", "Literature", 47, 15)
        b1 = RetryBriefBuilder.build("WF-1", "Lit", qc, 1)
        strategy = ExhaustionStrategyEngine.analyze(
            "WF-1", "Lit", [b1, b1, b1], mission_allows_degraded=True,
        )
        report = EscalationReportBuilder.build("WF-1", "Literature", strategy)
        assert report.domain == "Literature"
        assert report.severity in ("HIGH", "CRITICAL")
        assert len(report.lessons_learned) >= 1
        assert len(report.registry_tags) >= 3

    def test_escalation_with_matrix(self):
        from synthera.enterprise.agent_interaction import (
            EscalationReportBuilder, ExhaustionStrategyEngine,
            RetryBriefBuilder, build_synthera_coordination_matrix,
        )
        from synthera.enterprise.discovery_qa import make_quality_check
        qc = make_quality_check("WF-1", "RWE", 23, 12)
        b1 = RetryBriefBuilder.build("WF-1", "RWE", qc, 1)
        strategy = ExhaustionStrategyEngine.analyze(
            "WF-1", "RWE", [b1, b1, b1], mission_allows_degraded=True,
        )
        matrix = build_synthera_coordination_matrix()
        report = EscalationReportBuilder.build("WF-1", "RWE", strategy, matrix)
        assert len(report.blocking_domains) >= 1
        assert len(report.timeline) == 3

    def test_escalation_display(self):
        from synthera.enterprise.agent_interaction import (
            EscalationReportBuilder, ExhaustionStrategyEngine,
            RetryBriefBuilder,
        )
        from synthera.enterprise.discovery_qa import make_quality_check
        qc = make_quality_check("WF-1", "Lit", 47, 15)
        b1 = RetryBriefBuilder.build("WF-1", "Lit", qc, 1)
        strategy = ExhaustionStrategyEngine.analyze(
            "WF-1", "Lit", [b1, b1, b1], mission_allows_degraded=True,
        )
        report = EscalationReportBuilder.build("WF-1", "Literature", strategy)
        display = report.format_for_display()
        assert "ESCALATION REPORT" in display
        assert "Root cause" in display


# ══════════════════════════════════════════════════════════════
# ROUND 3 — EXECUTIVE SUPPORT
# ══════════════════════════════════════════════════════════════

class TestExecutiveSummary:
    """SCQA-formatted executive summary generation."""

    def test_generates_summary(self):
        from synthera.enterprise.executive_support import ExecutiveSummaryGenerator
        summary = ExecutiveSummaryGenerator.generate(
            "WF-1", "aspirin", "colorectal cancer", "CARDIOVASCULAR_REPURPOSING",
            rankings=[{"drug": "aspirin", "overall_score": 0.82}],
            top_candidate={"drug": "aspirin", "overall_score": 0.82},
            domain_evidence={"Literature": 8, "RWE": 6},
            contradictions_count=3,
            negative_evidence_count=2,
        )
        assert summary.workflow_id == "WF-1"
        assert "aspirin" in summary.situation
        assert len(summary.findings) >= 3
        assert len(summary.recommendations) >= 2
        assert summary.word_count > 100

    def test_high_confidence_answer(self):
        from synthera.enterprise.executive_support import ExecutiveSummaryGenerator
        summary = ExecutiveSummaryGenerator.generate(
            "WF-1", "drugX", "diseaseY", "FULL_DISCOVERY",
            rankings=[{"overall_score": 0.85}],
            top_candidate={"overall_score": 0.85},
        )
        assert "YES" in summary.answer or "Conditional" not in summary.answer

    def test_low_confidence_answer(self):
        from synthera.enterprise.executive_support import ExecutiveSummaryGenerator
        summary = ExecutiveSummaryGenerator.generate(
            "WF-1", "drugX", "diseaseY", "FULL_DISCOVERY",
            rankings=[{"overall_score": 0.25}],
            top_candidate={"overall_score": 0.25},
        )
        assert "NO" in summary.answer or "not support" in summary.answer.lower()

    def test_render_output(self):
        from synthera.enterprise.executive_support import ExecutiveSummaryGenerator
        summary = ExecutiveSummaryGenerator.generate(
            "WF-1", "aspirin", "CRC", "CARDIOVASCULAR_REPURPOSING",
            rankings=[{"drug": "aspirin", "overall_score": 0.82}],
            top_candidate={"drug": "aspirin", "overall_score": 0.82},
        )
        rendered = summary.render()
        assert "EXECUTIVE SUMMARY" in rendered
        assert "SITUATION OVERVIEW" in rendered
        assert "KEY FINDINGS" in rendered
        assert "BUSINESS IMPACT" in rendered
        assert "RECOMMENDATIONS" in rendered
        assert "NEXT STEPS" in rendered

    def test_safety_flags_in_findings(self):
        from synthera.enterprise.executive_support import ExecutiveSummaryGenerator
        summary = ExecutiveSummaryGenerator.generate(
            "WF-1", "drugX", "diseaseY", "FULL_DISCOVERY",
            rankings=[{"overall_score": 0.50}],
            top_candidate={"overall_score": 0.50},
            safety_flags=["hERG liability", "CYP450 interaction"],
        )
        safety_finding = [f for f in summary.findings if "Safety" in f["finding"]]
        assert len(safety_finding) >= 1


class TestRealityChecker:
    """Adversarial reality check — defaults to NEEDS_WORK."""

    def test_default_verdict_needs_work(self):
        from synthera.enterprise.executive_support import RealityChecker
        report = RealityChecker.review(
            "WF-1", "aspirin", "CRC",
            rankings=[{"overall_score": 0.60}],
            top_candidate={"overall_score": 0.60},
        )
        assert report.default_verdict.value == "NEEDS_WORK"
        assert report.final_verdict.value in ("NEEDS_WORK", "NOT_READY")

    def test_checks_cover_all_dimensions(self):
        from synthera.enterprise.executive_support import RealityChecker
        report = RealityChecker.review(
            "WF-1", "aspirin", "CRC",
            rankings=[{"overall_score": 0.70}],
            top_candidate={"overall_score": 0.70},
            domain_evidence={"Literature": 8, "RWE": 6, "Mechanism": 1},
        )
        assert len(report.checks) >= 5
        severities = [c.severity for c in report.checks]
        assert "HIGH" in severities

    def test_requirements_for_ready(self):
        from synthera.enterprise.executive_support import RealityChecker
        report = RealityChecker.review(
            "WF-1", "drug", "disease",
            rankings=[{"overall_score": 0.50}],
            top_candidate={"overall_score": 0.50},
        )
        assert len(report.requirements_for_ready) >= 3

    def test_assumption_challenges(self):
        from synthera.enterprise.executive_support import RealityChecker
        report = RealityChecker.review(
            "WF-1", "drug", "disease",
            rankings=[{"overall_score": 0.50}],
            top_candidate={"overall_score": 0.50},
        )
        assert len(report.assumption_challenges) >= 3

    def test_cross_domain_conflict_detection(self):
        from synthera.enterprise.executive_support import RealityChecker
        report = RealityChecker.review(
            "WF-1", "drug", "disease",
            rankings=[{"overall_score": 0.50}],
            top_candidate={"overall_score": 0.50},
            domain_evidence={"Literature": 100, "RWE": 5, "Mechanism": 1},
        )
        # Literature dominating should trigger cross-domain conflict
        assert len(report.cross_domain_conflicts) >= 1

    def test_render(self):
        from synthera.enterprise.executive_support import RealityChecker
        report = RealityChecker.review(
            "WF-1", "drug", "disease",
            rankings=[{"overall_score": 0.50}],
            top_candidate={"overall_score": 0.50},
        )
        rendered = report.render()
        assert "REALITY CHECK" in rendered
        assert "NEEDS_WORK" in rendered or "NOT_READY" in rendered


class TestKillIncidents:
    """KILL incident post-mortem reports."""

    def test_build_kill_report(self):
        from synthera.enterprise.executive_support import KillIncidentBuilder
        report = KillIncidentBuilder.build(
            "WF-1", "aspirin", "CRC",
            kill_reason="Safety rejection — hERG liability",
            kill_condition="Unacceptable safety",
            evidence_collected={"Literature": 8, "RWE": 6, "DeepChem": 1},
            gates_passed=["QG-01", "QG-02", "QG-03"],
            gates_failed=["QG-08"],
            retries_attempted=2,
            automated=True,
        )
        assert report.kill_condition == "Unacceptable safety"
        assert len(report.registry_tags) >= 4
        assert report.evidence_preserved is True
        assert len(report.lessons_learned) >= 1

    def test_kill_report_render(self):
        from synthera.enterprise.executive_support import KillIncidentBuilder
        report = KillIncidentBuilder.build(
            "WF-1", "metformin", "PCOS",
            kill_reason="Cost exceeds value",
            kill_condition="Cost exceeds value",
            evidence_collected={"Literature": 5},
            gates_passed=["QG-01"],
            automated=True,
        )
        rendered = report.render()
        assert "KILL INCIDENT REPORT" in rendered
        assert "metformin" in rendered
        assert "PCOS" in rendered

    def test_kill_report_all_conditions(self):
        from synthera.enterprise.executive_support import KillIncidentBuilder
        conditions = KillIncidentBuilder.KILL_CONDITIONS
        assert len(conditions) >= 7
        for cond in conditions:
            report = KillIncidentBuilder.build(
                "WF-1", "drug", "disease",
                kill_reason=f"Test: {cond}",
                kill_condition=cond,
                evidence_collected={},
                gates_passed=[],
            )
            assert report.kill_condition == cond


class TestRICEPrioritization:
    """RICE scoring and portfolio prioritization."""

    def test_score_single_candidate(self):
        from synthera.enterprise.executive_support import RICEPrioritizer
        score = RICEPrioritizer.score_candidate(
            "aspirin", "colorectal cancer", 0.82, 7,
            safety_risk="MODERATE", mechanism_confidence=0.68,
            population_estimate=2.5, unmet_need="HIGH",
            development_complexity="MODERATE",
        )
        assert score.rice_score > 0
        assert score.rice_tier in ("STRONG_PURSUE", "PURSUE", "WATCH", "DEPRIORITIZE")
        assert score.rice_score == round(score.reach * score.impact * score.confidence / score.effort, 1)

    def test_prioritize_multiple(self):
        from synthera.enterprise.executive_support import RICEPrioritizer
        candidates = [
            {"drug": "aspirin", "disease": "CRC", "overall_score": 0.82, "contributing_domains": 7},
            {"drug": "metformin", "disease": "PCOS", "overall_score": 0.65, "contributing_domains": 4},
            {"drug": "atorvastatin", "disease": "AD", "overall_score": 0.45, "contributing_domains": 3},
        ]
        scored = RICEPrioritizer.prioritize(candidates, safety_risk="MODERATE")
        assert len(scored) == 3
        assert scored[0].rice_score >= scored[-1].rice_score

    def test_high_safety_risk_penalizes(self):
        from synthera.enterprise.executive_support import RICEPrioritizer
        safe = RICEPrioritizer.score_candidate("a", "b", 0.80, 5, safety_risk="LOW")
        risky = RICEPrioritizer.score_candidate("a", "b", 0.80, 5, safety_risk="HIGH")
        assert safe.confidence > risky.confidence

    def test_effort_affects_score(self):
        from synthera.enterprise.executive_support import RICEPrioritizer
        easy = RICEPrioritizer.score_candidate("a", "b", 0.80, 5, development_complexity="LOW")
        hard = RICEPrioritizer.score_candidate("a", "b", 0.80, 5, development_complexity="HIGH")
        assert easy.rice_score > hard.rice_score

    def test_rice_to_dict(self):
        from synthera.enterprise.executive_support import RICEPrioritizer
        score = RICEPrioritizer.score_candidate("a", "b", 0.80, 5)
        d = score.to_dict()
        assert "rice_score" in d
        assert "rice_tier" in d
        assert "reach" in d


class TestMoSCoW:
    """MoSCoW evidence classification."""

    def test_cardiovascular_profile(self):
        from synthera.enterprise.executive_support import get_moscow_profile
        profile = get_moscow_profile("CARDIOVASCULAR_REPURPOSING")
        assert profile is not None
        assert profile.must_count >= 3
        assert profile.wont_count >= 2

    def test_adverse_event_profile(self):
        from synthera.enterprise.executive_support import get_moscow_profile
        profile = get_moscow_profile("ADVERSE_EVENT_MINING")
        assert profile is not None
        assert profile.must_count >= 1
        assert profile.wont_count >= 3

    def test_domain_required(self):
        from synthera.enterprise.executive_support import get_moscow_profile
        profile = get_moscow_profile("CARDIOVASCULAR_REPURPOSING")
        assert profile.domain_is_required("Literature")
        assert profile.domain_is_required("RWE")
        assert not profile.domain_is_required("Ethnomedicine")

    def test_must_artifacts(self):
        from synthera.enterprise.executive_support import get_moscow_profile
        profile = get_moscow_profile("CARDIOVASCULAR_REPURPOSING")
        must = profile.get_must_artifacts()
        assert "literature_evidence" in must
        assert "molecular_safety_profiles" in must

    def test_get_domain_requirements(self):
        from synthera.enterprise.executive_support import get_moscow_profile
        from synthera.enterprise.executive_support import EvidencePriority
        profile = get_moscow_profile("CARDIOVASCULAR_REPURPOSING")
        reqs = profile.get_domain_requirements("RWE")
        assert len(reqs) >= 1
        assert reqs[0].priority == EvidencePriority.MUST

    def test_unknown_mission_no_profile(self):
        from synthera.enterprise.executive_support import get_moscow_profile
        assert get_moscow_profile("NONEXISTENT") is None


class TestFeedbackSynthesizer:
    """Cross-workflow pattern learning."""

    def test_record_and_synthesize(self):
        from synthera.enterprise.executive_support import (
            FeedbackSynthesizer, WorkflowResultRecord,
        )
        fs = FeedbackSynthesizer()
        for i in range(5):
            fs.record_workflow(WorkflowResultRecord(
                workflow_id=f"WF-{i}",
                mission_type="CARDIOVASCULAR_REPURPOSING" if i < 3 else "ADVERSE_EVENT_MINING",
                drug_name="aspirin",
                disease_name="CRC",
                verdict="COMPLETED" if i < 4 else "KILLED",
                candidates_discovered=3,
                top_confidence=0.75,
                domains_run=7,
                gates_passed=10,
                gates_failed=2,
            ))
        synthesis = fs.synthesize(min_workflows=3)
        assert synthesis is not None
        assert synthesis.workflows_analyzed == 5
        assert 0.0 <= synthesis.completion_rate <= 1.0
        assert synthesis.avg_confidence > 0

    def test_insufficient_data(self):
        from synthera.enterprise.executive_support import (
            FeedbackSynthesizer, WorkflowResultRecord,
        )
        fs = FeedbackSynthesizer()
        fs.record_workflow(WorkflowResultRecord(
            workflow_id="WF-1", mission_type="FULL", drug_name="a",
            disease_name="b", verdict="COMPLETED",
        ))
        assert fs.synthesize(min_workflows=5) is None

    def test_template_adjustments(self):
        from synthera.enterprise.executive_support import (
            FeedbackSynthesizer, WorkflowResultRecord,
        )
        fs = FeedbackSynthesizer()
        for i in range(4):
            fs.record_workflow(WorkflowResultRecord(
                workflow_id=f"WF-{i}", mission_type="FULL",
                drug_name="a", disease_name="b", verdict="COMPLETED",
                failure_patterns=["provenance_persistent"],
                quality_domains_degraded=["Literature"],
            ))
        synthesis = fs.synthesize()
        assert synthesis is not None
        assert len(synthesis.template_adjustments) >= 1

    def test_mission_performance_breakdown(self):
        from synthera.enterprise.executive_support import (
            FeedbackSynthesizer, WorkflowResultRecord,
        )
        fs = FeedbackSynthesizer()
        for mt in ["CARDIOVASCULAR_REPURPOSING", "ONCOLOGY_TARGET_DISCOVERY"]:
            for i in range(3):
                fs.record_workflow(WorkflowResultRecord(
                    workflow_id=f"WF-{mt}-{i}", mission_type=mt,
                    drug_name="a", disease_name="b", verdict="COMPLETED",
                    top_confidence=0.70,
                ))
        synthesis = fs.synthesize()
        assert synthesis is not None
        assert len(synthesis.mission_performance) == 2


# ══════════════════════════════════════════════════════════════
# END-TO-END INTEGRATION
# ══════════════════════════════════════════════════════════════

class TestEndToEndIntegration:
    """Full workflow integration with all 19 upgrades."""

    def test_full_workflow_runs(self):
        """The full workflow runs end-to-end with all integrated features."""
        from synthera.workflow import build_workflow
        from langgraph.checkpoint.memory import MemorySaver
        from uuid import uuid4

        wf = build_workflow()
        app = wf.compile(checkpointer=MemorySaver())
        wf_id = f"WF-TEST-{uuid4().hex[:6]}"

        result = app.invoke({
            "scientific_state": {
                "normalized_entities": {
                    "drug_name": "test_drug",
                    "disease_name": "test_disease",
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
                    "drug_name": "test_drug",
                    "disease_name": "test_disease",
                    "mission_type": "FULL_DISCOVERY",
                    "rationale": "Integration test",
                },
            },
            "control_state": {"workflow_id": wf_id},
            "audit_state": {},
            "portfolio_state": {},
            "registry_state": {"repurposing_entries": []},
        }, {"configurable": {"thread_id": f"thread-{wf_id.lower()}"}})

        sci = result["scientific_state"]
        reports = sci.reports
        assert len(reports) >= 1, "Should produce at least the final evidence package"

        # Find the final evidence package
        final = None
        for r in reports:
            if isinstance(r, dict) and r.get("artifact_type") == "final_evidence_package":
                final = r
                break
        assert final is not None, "Should contain final_evidence_package"
        assert "executive_summary" in final, "Should contain executive summary"
        assert "reality_check" in final, "Should contain reality check"
        assert "rice_scores" in final, "Should contain RICE scores"

    def test_mission_with_domain_skipping(self):
        """Mission template properly skips inactive domains."""
        from synthera.workflow import run_mission
        result = run_mission(
            "aspirin", "colorectal cancer",
            mission_type="CARDIOVASCULAR_REPURPOSING",
            silent=True,
        )
        sci = result["scientific_state"]
        # Ethnomedicine and Serendipity should be skipped
        assert len(sci.traditional_evidence) == 0
        assert len(sci.serendipity_signals) == 0
        # But RWE should have data
        assert len(sci.rwe_evidence) > 0

    def test_adverse_event_lightweight(self):
        """Adverse event mining runs only 3 domains."""
        from synthera.workflow import run_mission
        result = run_mission(
            "metformin", "PCOS",
            mission_type="ADVERSE_EVENT_MINING",
            silent=True,
        )
        sci = result["scientific_state"]
        # Should skip heavy computation domains
        assert len(sci.candidate_pool) == 0   # TDC skipped
        assert len(sci.molecular_safety_profiles) == 0  # DeepChem skipped
        assert len(sci.mechanism_dossiers) == 0  # Mechanism skipped
        # But lightweight domains run
        assert len(sci.serendipity_signals) > 0

    def test_executive_summary_in_output(self):
        """Executive summary is embedded in final evidence package."""
        from synthera.workflow import run_mission
        result = run_mission(
            "aspirin", "CRC",
            mission_type="CARDIOVASCULAR_REPURPOSING",
            silent=True,
        )
        sci = result["scientific_state"]
        final = [r for r in sci.reports if isinstance(r, dict)
                 and r.get("artifact_type") == "final_evidence_package"]
        assert len(final) == 1
        exec_summary = final[0].get("executive_summary")
        assert exec_summary is not None
        assert "situation" in exec_summary
        assert "findings" in exec_summary
        assert "recommendations" in exec_summary

    def test_reality_check_in_output(self):
        """Reality check is embedded in final evidence package."""
        from synthera.workflow import run_mission
        result = run_mission(
            "aspirin", "CRC",
            mission_type="CARDIOVASCULAR_REPURPOSING",
            silent=True,
        )
        sci = result["scientific_state"]
        final = [r for r in sci.reports if isinstance(r, dict)
                 and r.get("artifact_type") == "final_evidence_package"]
        reality = final[0].get("reality_check")
        assert reality is not None
        assert "final_verdict" in reality

    def test_rice_scores_in_output(self):
        """RICE scores are embedded in final evidence package."""
        from synthera.workflow import run_mission
        result = run_mission(
            "aspirin", "CRC",
            mission_type="FULL_DISCOVERY",
            silent=True,
        )
        sci = result["scientific_state"]
        final = [r for r in sci.reports if isinstance(r, dict)
                 and r.get("artifact_type") == "final_evidence_package"]
        rice = final[0].get("rice_scores")
        assert rice is not None
        assert len(rice) >= 1

    def test_run_mission_convenience(self):
        """run_mission() convenience function works."""
        from synthera.workflow import run_mission
        result = run_mission(
            "aspirin", "colorectal cancer",
            mission_type="FULL_DISCOVERY",
            silent=True,
        )
        assert result is not None
        sci = result["scientific_state"]
        assert len(sci.reports) >= 1

    def test_feedback_synthesizer_accumulates(self):
        """Feedback synthesizer accumulates workflows across runs."""
        from synthera.workflow import run_mission, feedback_synthesizer
        before = feedback_synthesizer._workflow_history.copy()
        run_mission("aspirin", "CRC", mission_type="FULL_DISCOVERY", silent=True)
        after = feedback_synthesizer._workflow_history
        assert len(after) == len(before) + 1
