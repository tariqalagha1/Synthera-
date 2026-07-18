"""Track C: Scientific Lineage, Audit, and Observability — Tests.

Covers:
  - 4-hop and 5-hop chain projection via chain_path_view()
  - Same-engine and cross-engine route display
  - Rejected-route display
  - Finding ancestor/descendant query
  - Asset evolution reconstruction
  - Branch and mission termination display
  - Budget and authorization audit
  - Duplicate replay handling
  - Projection rebuild from events
  - Executive summary links to evidence
"""

import pytest

from synthera.enterprise.findings.event_store import (
    ChainEvent,
    ChainEventTypeV2,
    EventStore,
)
from synthera.enterprise.findings.engine_adapters import Engine
from synthera.enterprise.findings.observability import (
    chain_path_view,
    get_finding_lineage,
    hypothesis_view,
    get_asset_evolution,
    route_decision_view,
    build_audit_log,
    mission_dashboard,
    executive_view,
    rebuild_from_events,
)

MISSION_ID = "PHASE3C-TEST-001"
CHAIN_ID = "chain-obs-001"


# ═══════════════════════════════════════════════════════════════════════
# Helper: build a 4-hop chain
# ═══════════════════════════════════════════════════════════════════════

def _build_four_hop_chain(store: EventStore) -> tuple[str, str, str, str, str]:
    """Build a 4-hop Evidence→Mechanism→Asset→Asset chain.

    Returns (event_ids tuple: e0, e1, e2, e3, e4)
    """
    # Hop 0: Root finding (Evidence)
    e0 = store.emit_finding_created(
        "f0", mission_id=MISSION_ID, chain_id=CHAIN_ID, branch_id="b0",
        source_engine=Engine.EVIDENCE, depth=0,
        scientific_subject="PD-L1 expression in tumor microenvironment",
    )

    # Hop 1: Evidence → Mechanism
    e1 = store.emit_dispatched(
        "f0", "h1", "d1",
        Engine.EVIDENCE, Engine.MECHANISM,
        "R_E2M_001", 0, "fp1", "key1",
        parent_event_id=e0.event_id,
        chain_id=CHAIN_ID, mission_id=MISSION_ID,
        action_type="mechanism_inference",
    )
    e1b = store.emit_finding_created(
        "f1", mission_id=MISSION_ID, chain_id=CHAIN_ID, branch_id="b0",
        source_engine=Engine.MECHANISM, depth=1,
        scientific_subject="PD-L1/PD-1 axis immune evasion",
        parent_event_id=e1.event_id,
    )

    # Hop 2: Mechanism → Asset
    e2 = store.emit_dispatched(
        "f1", "h2", "d2",
        Engine.MECHANISM, Engine.ASSET,
        "R_M2A_001", 1, "fp2", "key2",
        parent_event_id=e1b.event_id,
        chain_id=CHAIN_ID, mission_id=MISSION_ID,
        action_type="asset_formation",
    )
    e2b = store.emit_finding_created(
        "f2", mission_id=MISSION_ID, chain_id=CHAIN_ID, branch_id="b0",
        source_engine=Engine.ASSET, depth=2,
        scientific_subject="Anti-PD-L1 monoclonal antibody candidate",
        parent_event_id=e2.event_id,
    )

    # Hop 3: Asset → Asset (refinement)
    e3 = store.emit_dispatched(
        "f2", "h3", "d3",
        Engine.ASSET, Engine.ASSET,
        "R_A2A_001", 2, "fp3", "key3",
        parent_event_id=e2b.event_id,
        chain_id=CHAIN_ID, mission_id=MISSION_ID,
        action_type="asset_refinement",
    )
    e3b = store.emit_finding_created(
        "f3", mission_id=MISSION_ID, chain_id=CHAIN_ID, branch_id="b0",
        source_engine=Engine.ASSET, depth=3,
        scientific_subject="Humanized anti-PD-L1 with enhanced Fc silencing",
        parent_event_id=e3.event_id,
    )

    return (e0.event_id, e1.event_id, e2.event_id, e3.event_id, e3b.event_id)


# ═══════════════════════════════════════════════════════════════════════
# C1 — Chain Path View Tests
# ═══════════════════════════════════════════════════════════════════════

class TestChainPathView:
    """Tests for chain_path_view()."""

    def test_four_hop_chain_projection(self):
        """4-hop chain: Evidence → Mechanism → Asset → Asset."""
        store = EventStore()
        _build_four_hop_chain(store)

        events = store.replay()
        view = chain_path_view(events)

        assert "SCIENTIFIC CHAIN PATH VIEW" in view
        assert "HOP 1" in view
        assert "HOP 2" in view
        assert "HOP 3" in view
        assert "EVIDENCE" in view
        assert "MECHANISM" in view
        assert "ASSET" in view
        assert "PD-L1" in view

    def test_five_hop_chain_projection(self):
        """5-hop chain: Evidence→Evidence→Mechanism→Asset→Asset."""
        store = EventStore()

        e0 = store.emit_finding_created(
            "f0", mission_id=MISSION_ID, chain_id=CHAIN_ID,
            source_engine=Engine.EVIDENCE, depth=0,
            scientific_subject="KRAS G12C mutation",
        )
        e1 = store.emit_dispatched(
            "f0", "h1", "d1",
            Engine.EVIDENCE, Engine.EVIDENCE,
            "R_E2E_001", 0, "fp1", "k1",
            parent_event_id=e0.event_id,
            chain_id=CHAIN_ID, mission_id=MISSION_ID,
            action_type="evidence_deepening",
        )
        e1b = store.emit_finding_created(
            "f1", mission_id=MISSION_ID, chain_id=CHAIN_ID,
            source_engine=Engine.EVIDENCE, depth=1,
            scientific_subject="KRAS G12C covalent inhibitor binding kinetics",
            parent_event_id=e1.event_id,
        )
        e2 = store.emit_dispatched(
            "f1", "h2", "d2",
            Engine.EVIDENCE, Engine.MECHANISM,
            "R_E2M_001", 1, "fp2", "k2",
            parent_event_id=e1b.event_id,
            chain_id=CHAIN_ID, mission_id=MISSION_ID,
            action_type="mechanism_inference",
        )
        e2b = store.emit_finding_created(
            "f2", mission_id=MISSION_ID, chain_id=CHAIN_ID,
            source_engine=Engine.MECHANISM, depth=2,
            scientific_subject="KRAS switch-II pocket occupancy",
            parent_event_id=e2.event_id,
        )
        e3 = store.emit_dispatched(
            "f2", "h3", "d3",
            Engine.MECHANISM, Engine.ASSET,
            "R_M2A_001", 2, "fp3", "k3",
            parent_event_id=e2b.event_id,
            chain_id=CHAIN_ID, mission_id=MISSION_ID,
            action_type="asset_formation",
        )
        e3b = store.emit_finding_created(
            "f3", mission_id=MISSION_ID, chain_id=CHAIN_ID,
            source_engine=Engine.ASSET, depth=3,
            scientific_subject="KRAS G12C inhibitor lead series",
            parent_event_id=e3.event_id,
        )
        e4 = store.emit_dispatched(
            "f3", "h4", "d4",
            Engine.ASSET, Engine.ASSET,
            "R_A2A_001", 3, "fp4", "k4",
            parent_event_id=e3b.event_id,
            chain_id=CHAIN_ID, mission_id=MISSION_ID,
            action_type="asset_refinement",
        )
        store.emit_finding_created(
            "f4", mission_id=MISSION_ID, chain_id=CHAIN_ID,
            source_engine=Engine.ASSET, depth=4,
            scientific_subject="Optimized KRAS G12C inhibitor candidate",
            parent_event_id=e4.event_id,
        )

        events = store.replay()
        view = chain_path_view(events)

        assert "HOP 1" in view
        assert "HOP 2" in view
        assert "HOP 3" in view
        assert "HOP 4" in view
        assert "KRAS G12C" in view
        assert "HOP 5" not in view  # exactly 4 hops

    def test_same_engine_route_display(self):
        """Same-engine route (E→E) appears in path view."""
        store = EventStore()
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.ROUTE_MATCHED,
            mission_id=MISSION_ID,
            chain_id=CHAIN_ID,
            rule_id="R_E2E_001",
            target_engine=Engine.EVIDENCE,
            depth=0,
        ))
        store.emit_dispatched(
            "f0", "h1", "d1",
            Engine.EVIDENCE, Engine.EVIDENCE,
            "R_E2E_001", 0, "fp1", "k1",
            chain_id=CHAIN_ID, mission_id=MISSION_ID,
            action_type="evidence_deepening",
        )

        view = chain_path_view(store.replay())
        assert "EVIDENCE" in view
        assert "ROUTE MATCHED" in view

    def test_cross_engine_route_display(self):
        """Cross-engine route (E→M→A) appears in path view."""
        store = EventStore()
        store.emit_dispatched(
            "f0", "h1", "d1",
            Engine.EVIDENCE, Engine.MECHANISM,
            "R_E2M_001", 0, "fp1", "k1",
            chain_id=CHAIN_ID, mission_id=MISSION_ID,
            action_type="mechanism_inference",
        )
        store.emit_dispatched(
            "f1", "h2", "d2",
            Engine.MECHANISM, Engine.ASSET,
            "R_M2A_001", 1, "fp2", "k2",
            chain_id=CHAIN_ID, mission_id=MISSION_ID,
            action_type="asset_formation",
        )

        view = chain_path_view(store.replay())
        assert "HOP 1" in view
        assert "HOP 2" in view
        assert "EVIDENCE" in view
        assert "MECHANISM" in view
        assert "ASSET" in view

    def test_rejected_route_display(self):
        """Rejected routes show with reason in path view."""
        store = EventStore()
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.ROUTE_REJECTED,
            mission_id=MISSION_ID,
            chain_id=CHAIN_ID,
            rule_id="R_E2A_001",
            governance_decision="GOVERNANCE_RECHECK_FAILED",
            depth=0,
        ))

        view = chain_path_view(store.replay())
        assert "ROUTE REJECTED" in view
        assert "R_E2A_001" in view
        assert "GOVERNANCE_RECHECK_FAILED" in view

    def test_empty_events(self):
        """Empty event list produces valid (but mostly empty) view."""
        view = chain_path_view([])
        assert "SCIENTIFIC CHAIN PATH VIEW" in view
        # Should not crash

    def test_branch_termination_display(self):
        """Branch termination appears in path view."""
        store = EventStore()
        store.emit_terminated(
            event_type=ChainEventTypeV2.BRANCH_TERMINATED,
            chain_id=CHAIN_ID,
            branch_id="b1",
            reason="DEPTH_LIMIT_REACHED",
        )

        view = chain_path_view(store.replay())
        assert "BRANCH TERMINATED" in view
        assert "DEPTH_LIMIT_REACHED" in view

    def test_mission_termination_display(self):
        """Mission/chain termination appears in path view."""
        store = EventStore()
        store.emit_terminated(
            event_type=ChainEventTypeV2.CHAIN_TERMINATED,
            chain_id=CHAIN_ID,
            branch_id="",
            reason="BUDGET_EXHAUSTED",
        )

        view = chain_path_view(store.replay())
        assert "CHAIN TERMINATED" in view
        assert "BUDGET_EXHAUSTED" in view


# ═══════════════════════════════════════════════════════════════════════
# C2 — Finding Lineage Tests
# ═══════════════════════════════════════════════════════════════════════

class TestFindingLineage:
    """Tests for get_finding_lineage()."""

    def test_finding_ancestor_query(self):
        """Find ancestors of a deep finding in a 4-hop chain."""
        store = EventStore()
        _build_four_hop_chain(store)

        lineage = get_finding_lineage(store, "f3")
        assert lineage["finding_id"] == "f3"
        assert len(lineage["ancestors"]) > 0
        assert lineage["total_events"] > 0

    def test_finding_descendant_query(self):
        """Find descendants of the root finding."""
        store = EventStore()
        _build_four_hop_chain(store)

        lineage = get_finding_lineage(store, "f0")
        assert lineage["finding_id"] == "f0"
        assert len(lineage["descendants"]) > 0

    def test_nonexistent_finding(self):
        """Querying a nonexistent finding returns safe defaults."""
        store = EventStore()
        lineage = get_finding_lineage(store, "nonexistent")
        assert lineage["finding_id"] == "nonexistent"
        assert lineage["ancestors"] == []
        assert lineage["descendants"] == []
        assert lineage["total_events"] == 0

    def test_sibling_branches(self):
        """Multiple branches in same chain show as siblings."""
        store = EventStore()
        store.emit_finding_created(
            "f0", mission_id=MISSION_ID, chain_id=CHAIN_ID,
            branch_id="branch_a", source_engine=Engine.EVIDENCE, depth=0,
        )
        store.emit_finding_created(
            "f1", mission_id=MISSION_ID, chain_id=CHAIN_ID,
            branch_id="branch_b", source_engine=Engine.EVIDENCE, depth=0,
        )
        store.emit_finding_created(
            "f2", mission_id=MISSION_ID, chain_id=CHAIN_ID,
            branch_id="branch_c", source_engine=Engine.EVIDENCE, depth=0,
        )

        lineage = get_finding_lineage(store, "f0")
        # branch_a should see branch_b and branch_c as siblings
        assert "branch_b" in lineage["sibling_branches"]
        assert "branch_c" in lineage["sibling_branches"]


# ═══════════════════════════════════════════════════════════════════════
# C3 — Hypothesis View Tests
# ═══════════════════════════════════════════════════════════════════════

class TestHypothesisView:
    """Tests for hypothesis_view()."""

    def test_hypothesis_with_source_and_rule(self):
        """Hypothesis view captures source finding and rule."""
        store = EventStore()
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.HYPOTHESIS_GENERATED,
            mission_id=MISSION_ID,
            chain_id=CHAIN_ID,
            source_finding_id="f0",
            source_hypothesis_id="h1",
            depth=0,
            rule_id="R_E2M_001",
        ))
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.HYPOTHESIS_AUTHORIZED,
            mission_id=MISSION_ID,
            chain_id=CHAIN_ID,
            source_hypothesis_id="h1",
            authorization_status="APPROVED",
            rule_id="R_E2M_001",
        ))

        view = hypothesis_view(store, "h1")
        assert view["hypothesis_id"] == "h1"
        assert view["source_finding_id"] == "f0"
        assert view["rule_id"] == "R_E2M_001"
        assert view["authorization_result"] is not None
        assert view["authorization_result"]["status"] == "APPROVED"

    def test_hypothesis_with_dispatch(self):
        """Hypothesis view captures dispatch result."""
        store = EventStore()
        store.emit_dispatched(
            "f0", "h1", "d1",
            Engine.EVIDENCE, Engine.MECHANISM,
            "R_E2M_001", 0, "fp1", "k1",
            chain_id=CHAIN_ID, mission_id=MISSION_ID,
            action_type="mechanism_inference",
        )

        view = hypothesis_view(store, "h1")
        assert view["dispatch_result"] is not None
        assert view["dispatch_result"]["dispatch_id"] == "d1"
        assert view["dispatch_result"]["source_engine"] == Engine.EVIDENCE
        assert view["dispatch_result"]["target_engine"] == Engine.MECHANISM

    def test_hypothesis_rejected(self):
        """Rejected hypothesis shows rejection reason."""
        store = EventStore()
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.HYPOTHESIS_REJECTED,
            mission_id=MISSION_ID,
            chain_id=CHAIN_ID,
            source_hypothesis_id="h1",
            governance_decision="SAFETY_BLOCKED",
        ))

        view = hypothesis_view(store, "h1")
        assert view["authorization_result"] is not None
        assert view["authorization_result"]["status"] == "REJECTED"
        assert view["authorization_result"]["reason"] == "SAFETY_BLOCKED"

    def test_nonexistent_hypothesis(self):
        """Nonexistent hypothesis returns safe defaults."""
        store = EventStore()
        view = hypothesis_view(store, "nonexistent")
        assert view["hypothesis_id"] == "nonexistent"
        assert view["source_finding_id"] is None
        assert view["dispatch_result"] is None


# ═══════════════════════════════════════════════════════════════════════
# C4 — Asset Evolution Tests
# ═══════════════════════════════════════════════════════════════════════

class TestAssetEvolution:
    """Tests for get_asset_evolution()."""

    def test_asset_evolution_reconstruction(self):
        """Asset promoted → demoted → terminated evolution."""
        store = EventStore()
        store.emit_finding_created(
            "asset_x", mission_id=MISSION_ID, chain_id=CHAIN_ID,
            branch_id="asset_x", source_engine=Engine.ASSET, depth=0,
            scientific_subject="Novel kinase inhibitor",
        )
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.ASSET_PROMOTED,
            mission_id=MISSION_ID,
            chain_id=CHAIN_ID,
            branch_id="asset_x",
            source_finding_id="asset_x",
            depth=0,
            payload={"previous_status": "CANDIDATE", "new_status": "LEAD"},
        ))
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.ASSET_DEMOTED,
            mission_id=MISSION_ID,
            chain_id=CHAIN_ID,
            branch_id="asset_x",
            source_finding_id="asset_x",
            depth=0,
            payload={"reason": "Toxicity signal in safety panel"},
        ))
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.ASSET_TERMINATED,
            mission_id=MISSION_ID,
            chain_id=CHAIN_ID,
            source_finding_id="asset_x",
            branch_id="asset_x",
            depth=0,
            payload={"reason": "Hepatotoxicity confirmed"},
        ))

        evolution = get_asset_evolution(store, "asset_x")
        assert len(evolution) >= 4  # created + promoted + demoted + terminated

        phases = [t["phase"] for t in evolution]
        assert "generated" in phases
        assert "promoted" in phases
        assert "demoted" in phases
        assert "terminated" in phases

    def test_no_asset_events(self):
        """Asset with no events returns empty list."""
        store = EventStore()
        evolution = get_asset_evolution(store, "nonexistent")
        assert evolution == []

    def test_asset_by_finding_id(self):
        """Asset evolution found by finding_id reference."""
        store = EventStore()
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.ASSET_PROMOTED,
            mission_id=MISSION_ID,
            chain_id=CHAIN_ID,
            source_finding_id="asset_y",
            depth=0,
        ))

        evolution = get_asset_evolution(store, "asset_y")
        assert len(evolution) == 1
        assert evolution[0]["phase"] == "promoted"


# ═══════════════════════════════════════════════════════════════════════
# C5 — Route Decision View Tests
# ═══════════════════════════════════════════════════════════════════════

class TestRouteDecisionView:
    """Tests for route_decision_view()."""

    def test_route_matched_authorized_dispatched(self):
        """Full route lifecycle: matched → authorized → dispatched."""
        store = EventStore()
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.ROUTE_MATCHED,
            mission_id=MISSION_ID,
            chain_id=CHAIN_ID,
            rule_id="R_E2M_001",
            source_engine=Engine.EVIDENCE,
            target_engine=Engine.MECHANISM,
            depth=0,
        ))
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.HYPOTHESIS_AUTHORIZED,
            mission_id=MISSION_ID,
            chain_id=CHAIN_ID,
            source_hypothesis_id="h1",
            authorization_status="APPROVED",
        ))
        store.emit_dispatched(
            "f0", "h1", "d1",
            Engine.EVIDENCE, Engine.MECHANISM,
            "R_E2M_001", 0, "fp1", "k1",
            chain_id=CHAIN_ID, mission_id=MISSION_ID,
        )

        outcomes = route_decision_view(store, CHAIN_ID)
        assert len(outcomes) == 3

        statuses = [o["status"] for o in outcomes]
        assert "matched" in statuses
        assert "authorized" in statuses
        assert "dispatched" in statuses  # default when no result_status

    def test_route_rejected(self):
        """Rejected route appears with reason."""
        store = EventStore()
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.ROUTE_REJECTED,
            mission_id=MISSION_ID,
            chain_id=CHAIN_ID,
            rule_id="R_E2A_001",
            governance_decision="OUT_OF_SCOPE",
            depth=0,
        ))

        outcomes = route_decision_view(store, CHAIN_ID)
        assert len(outcomes) == 1
        assert outcomes[0]["status"] == "rejected"
        assert outcomes[0]["reason"] == "OUT_OF_SCOPE"

    def test_dispatched_with_result_status(self):
        """Dispatch with COMPLETED result → 'succeeded' status."""
        store = EventStore()
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.HYPOTHESIS_EXECUTED,
            mission_id=MISSION_ID,
            chain_id=CHAIN_ID,
            dispatch_id="d1",
            source_engine=Engine.EVIDENCE,
            target_engine=Engine.MECHANISM,
            rule_id="R_E2M_001",
            payload={"result_status": "COMPLETED"},
        ))

        outcomes = route_decision_view(store, CHAIN_ID)
        assert len(outcomes) == 1
        assert outcomes[0]["status"] == "succeeded"

    def test_dispatched_with_failed(self):
        """Dispatch with FAILED result → 'failed' status."""
        store = EventStore()
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.HYPOTHESIS_EXECUTED,
            mission_id=MISSION_ID,
            chain_id=CHAIN_ID,
            dispatch_id="d1",
            source_engine=Engine.EVIDENCE,
            target_engine=Engine.MECHANISM,
            rule_id="R_E2M_001",
            payload={"result_status": "FAILED"},
        ))

        outcomes = route_decision_view(store, CHAIN_ID)
        assert outcomes[0]["status"] == "failed"

    def test_empty_chain(self):
        """Chain with no route events returns empty list."""
        store = EventStore()
        outcomes = route_decision_view(store, "empty-chain")
        assert outcomes == []


# ═══════════════════════════════════════════════════════════════════════
# C6 — Audit Log Tests
# ═══════════════════════════════════════════════════════════════════════

class TestAuditLog:
    """Tests for build_audit_log()."""

    def test_budget_audit(self):
        """Audit log captures budget snapshots from dispatch events."""
        store = EventStore()
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.HYPOTHESIS_EXECUTED,
            mission_id=MISSION_ID,
            chain_id=CHAIN_ID,
            dispatch_id="d1",
            source_engine=Engine.EVIDENCE,
            target_engine=Engine.MECHANISM,
            rule_id="R_E2M_001",
            budget_snapshot={"cost_usd": 42.50, "tokens": 1500},
            depth=1,
            scientific_subject="PD-L1 binding affinity",
            action_type="mechanism_inference",
            operation_fingerprint="fp-budget-001",
            idempotency_key="ik-budget-001",
        ))

        records = build_audit_log(store, MISSION_ID)
        assert len(records) == 1
        r = records[0]
        assert r["dispatch_id"] == "d1"
        assert r["budget"] == {"cost_usd": 42.50, "tokens": 1500}
        assert r["subject"] == "PD-L1 binding affinity"
        assert r["fingerprint"] == "fp-budget-001"
        assert r["idempotency_key"] == "ik-budget-001"

    def test_authorization_audit(self):
        """Audit log captures authorization decisions."""
        store = EventStore()
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.HYPOTHESIS_AUTHORIZED,
            mission_id=MISSION_ID,
            chain_id=CHAIN_ID,
            source_hypothesis_id="h1",
            authorization_status="APPROVED_CONDITIONALLY",
            rule_id="R_E2M_001",
        ))
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.HYPOTHESIS_REJECTED,
            mission_id=MISSION_ID,
            chain_id=CHAIN_ID,
            source_hypothesis_id="h2",
            governance_decision="SAFETY_BLOCKED",
            rule_id="R_M2A_001",
        ))

        records = build_audit_log(store, MISSION_ID)
        assert len(records) == 2

        auths = [r["authorization"] for r in records]
        assert "APPROVED_CONDITIONALLY" in auths
        assert "SAFETY_BLOCKED" in auths

    def test_different_mission_not_included(self):
        """Events from other missions are excluded from audit."""
        store = EventStore()
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.HYPOTHESIS_AUTHORIZED,
            mission_id="OTHER-MISSION",
            chain_id=CHAIN_ID,
            source_hypothesis_id="h1",
        ))
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.HYPOTHESIS_AUTHORIZED,
            mission_id=MISSION_ID,
            chain_id=CHAIN_ID,
            source_hypothesis_id="h2",
        ))

        records = build_audit_log(store, MISSION_ID)
        assert len(records) == 1
        assert records[0]["hypothesis_id"] == "h2"

    def test_empty_mission(self):
        """Mission with no events returns empty audit."""
        store = EventStore()
        records = build_audit_log(store, "NO-SUCH-MISSION")
        assert records == []


# ═══════════════════════════════════════════════════════════════════════
# C7 — Mission Dashboard Tests
# ═══════════════════════════════════════════════════════════════════════

class TestMissionDashboard:
    """Tests for mission_dashboard()."""

    def test_dashboard_counts(self):
        """Dashboard correctly counts findings, hypotheses, etc."""
        store = EventStore()
        _build_four_hop_chain(store)

        # Add authorizations
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.HYPOTHESIS_AUTHORIZED,
            mission_id=MISSION_ID, chain_id=CHAIN_ID,
            source_hypothesis_id="h1",
        ))
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.HYPOTHESIS_AUTHORIZED,
            mission_id=MISSION_ID, chain_id=CHAIN_ID,
            source_hypothesis_id="h2",
        ))
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.HYPOTHESIS_REJECTED,
            mission_id=MISSION_ID, chain_id=CHAIN_ID,
            source_hypothesis_id="h3",
        ))

        dash = mission_dashboard(store, MISSION_ID)
        assert dash["mission_id"] == MISSION_ID
        assert dash["total_findings"] >= 4  # f0, f1, f2, f3
        assert dash["total_authorized"] == 2
        assert dash["total_rejected"] == 1
        assert dash["total_executed"] == 3
        assert dash["maximum_depth"] >= 3

    def test_dashboard_safety_ip_blockers(self):
        """Dashboard detects safety and IP blockers from payloads."""
        store = EventStore()
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.FINDING_CREATED,
            mission_id=MISSION_ID,
            chain_id=CHAIN_ID,
            source_finding_id="f1",
            payload={"safety_relevance": "BLOCKER"},
        ))
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.FINDING_CREATED,
            mission_id=MISSION_ID,
            chain_id=CHAIN_ID,
            source_finding_id="f2",
            payload={"ip_relevance": "BLOCKER"},
        ))
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.FINDING_CREATED,
            mission_id=MISSION_ID,
            chain_id=CHAIN_ID,
            source_finding_id="f3",
            payload={"contradiction_status": "PRESENT"},
        ))

        dash = mission_dashboard(store, MISSION_ID)
        assert dash["safety_blockers"] == 1
        assert dash["ip_blockers"] == 1
        assert dash["contradictions"] == 1

    def test_dashboard_terminated_branches(self):
        """Dashboard tracks active vs terminated branches."""
        store = EventStore()
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.BRANCH_CONTINUED,
            mission_id=MISSION_ID, chain_id=CHAIN_ID,
            branch_id="b-active",
        ))
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.BRANCH_TERMINATED,
            mission_id=MISSION_ID, chain_id=CHAIN_ID,
            branch_id="b-dead",
            payload={"reason": "DEPTH_LIMIT_REACHED"},
        ))

        dash = mission_dashboard(store, MISSION_ID)
        assert "b-active" in dash["active_branches"]
        assert "b-dead" in dash["terminated_branches"]

    def test_dashboard_empty_mission(self):
        """Empty mission returns zeros."""
        store = EventStore()
        dash = mission_dashboard(store, "NO-MISSION")
        assert dash["total_findings"] == 0
        assert dash["maximum_depth"] == 0


# ═══════════════════════════════════════════════════════════════════════
# C8 — Executive View Tests
# ═══════════════════════════════════════════════════════════════════════

class TestExecutiveView:
    """Tests for executive_view()."""

    def test_executive_summary_lead_asset(self):
        """Executive view identifies lead asset from promotions."""
        store = EventStore()
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.ASSET_PROMOTED,
            mission_id=MISSION_ID, chain_id=CHAIN_ID,
            branch_id="asset_alpha",
            source_finding_id="f_alpha",
            depth=1,
            payload={"rationale": "Best binding affinity and selectivity profile"},
        ))
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.ASSET_PROMOTED,
            mission_id=MISSION_ID, chain_id=CHAIN_ID,
            branch_id="asset_beta",
            source_finding_id="f_beta",
            depth=0,
            payload={"rationale": "Novel scaffold"},
        ))

        view = executive_view(store, MISSION_ID)
        assert view["lead_asset"] == "asset_alpha"  # higher depth
        assert "asset_beta" in view["backup_assets"]
        assert "Best binding affinity" in view["why_lead_preferred"]

    def test_executive_terminated_concepts(self):
        """Executive view tracks terminated concepts."""
        store = EventStore()
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.ASSET_TERMINATED,
            mission_id=MISSION_ID, chain_id=CHAIN_ID,
            source_finding_id="toxic_asset",
            payload={"reason": "Hepatotoxicity"},
        ))

        view = executive_view(store, MISSION_ID)
        assert len(view["terminated_concepts"]) == 1
        assert view["terminated_concepts"][0]["event"] == "terminated"
        assert "Hepatotoxicity" in view["terminated_concepts"][0]["reason"]

    def test_executive_commercial_route(self):
        """Executive view captures commercial route info."""
        store = EventStore()
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.COMMERCIAL_ROUTE_CREATED,
            mission_id=MISSION_ID, chain_id=CHAIN_ID,
            payload={"route_description": "Licensing to large pharma"},
        ))

        view = executive_view(store, MISSION_ID)
        assert "Licensing to large pharma" in view["revenue_route"]

    def test_executive_summary_links_to_evidence(self):
        """Executive view recommendation derives from available evidence."""
        store = EventStore()
        # No assets promoted → should recommend further investigation
        view = executive_view(store, MISSION_ID)
        assert view["lead_asset"] is None
        assert "REQUIRES_FURTHER_INVESTIGATION" in view["recommendation"]

        # With lead asset → CONTINUE
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.ASSET_PROMOTED,
            mission_id=MISSION_ID, chain_id=CHAIN_ID,
            branch_id="asset_good",
            depth=2,
        ))
        view2 = executive_view(store, MISSION_ID)
        assert view2["lead_asset"] is not None

    def test_executive_empty_mission(self):
        """Empty mission returns safe executive view."""
        store = EventStore()
        view = executive_view(store, "NO-MISSION")
        assert view["mission_id"] == "NO-MISSION"
        assert view["lead_asset"] is None
        assert view["backup_assets"] == []


# ═══════════════════════════════════════════════════════════════════════
# C9 — Projection Rebuild Tests
# ═══════════════════════════════════════════════════════════════════════

class TestProjectionRebuild:
    """Tests for rebuild_from_events()."""

    def test_projection_rebuild_from_events(self):
        """Prove complete state reconstruction from events."""
        store = EventStore()
        _build_four_hop_chain(store)

        # Add some authorization events
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.HYPOTHESIS_AUTHORIZED,
            mission_id=MISSION_ID, chain_id=CHAIN_ID,
            source_hypothesis_id="h1",
        ))
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.HYPOTHESIS_AUTHORIZED,
            mission_id=MISSION_ID, chain_id=CHAIN_ID,
            source_hypothesis_id="h2",
        ))

        # Add a branch termination
        store.emit_terminated(
            event_type=ChainEventTypeV2.BRANCH_TERMINATED,
            chain_id=CHAIN_ID,
            branch_id="b0",
            reason="MISSION_COMPLETE",
        )

        # Add an asset promotion
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.ASSET_PROMOTED,
            mission_id=MISSION_ID, chain_id=CHAIN_ID,
            branch_id="b0",
            source_finding_id="f3",
            depth=3,
        ))

        rebuilt = rebuild_from_events(store)

        # Verify structure
        assert "rebuilt_from" in rebuilt
        assert "findings" in rebuilt
        assert "hypotheses" in rebuilt
        assert "chains" in rebuilt
        assert "branches" in rebuilt
        assert "assets" in rebuilt
        assert "missions" in rebuilt
        assert "total_events" in rebuilt
        assert "counts_by_type" in rebuilt
        assert "finding_ids" in rebuilt
        assert "chain_ids" in rebuilt
        assert "branch_ids" in rebuilt

        # Verify content
        assert MISSION_ID in rebuilt["missions"]
        assert rebuilt["total_events"] > 0

        # Findings should be present
        assert "f0" in rebuilt["findings"]
        assert "f1" in rebuilt["findings"]
        assert "f2" in rebuilt["findings"]
        assert "f3" in rebuilt["findings"]

        # Chain
        assert len(rebuilt["chains"]) > 0
        chain = rebuilt["chains"][0]
        assert chain["chain_id"] == CHAIN_ID
        assert "b0" in chain["branches"]

        # Branch termination should be reflected
        assert "b0" in rebuilt["branches"]
        assert rebuilt["branches"]["b0"]["status"] == "terminated"

        # Asset promotion
        assert "b0" in rebuilt["assets"]

        # Counts by type
        counts = rebuilt["counts_by_type"]
        assert "SYNTHERA_FINDING_CREATED" in counts
        assert "SYNTHERA_HYPOTHESIS_EXECUTED" in counts

    def test_rebuild_empty_store(self):
        """Rebuild from empty store produces empty (valid) structure."""
        store = EventStore()
        rebuilt = rebuild_from_events(store)
        assert rebuilt["total_events"] == 0
        assert rebuilt["findings"] == {}
        assert rebuilt["chains"] == []

    def test_duplicate_replay_handling(self):
        """Events with same idempotency key are both preserved in replay."""
        store = EventStore()
        e1 = store.emit(ChainEvent(
            event_type=ChainEventTypeV2.FINDING_CREATED,
            mission_id=MISSION_ID,
            source_finding_id="dup_f",
            idempotency_key="replay-key-42",
        ))
        e2 = store.emit(ChainEvent(
            event_type=ChainEventTypeV2.FINDING_CREATED,
            mission_id=MISSION_ID,
            source_finding_id="dup_f",
            idempotency_key="replay-key-42",
        ))

        rebuilt = rebuild_from_events(store)
        assert rebuilt["total_events"] == 2

        # Both events preserved in replay
        replay = store.replay()
        assert len(replay) == 2
        assert replay[0].idempotency_key == "replay-key-42"
        assert replay[1].idempotency_key == "replay-key-42"

    def test_finding_ids_list(self):
        """Finding IDs are correctly collected."""
        store = EventStore()
        _build_four_hop_chain(store)

        rebuilt = rebuild_from_events(store)
        finding_ids = rebuilt["finding_ids"]
        assert "f0" in finding_ids
        assert "f1" in finding_ids
        assert "f2" in finding_ids
        assert "f3" in finding_ids


# ═══════════════════════════════════════════════════════════════════════
# New EventStore methods tests
# ═══════════════════════════════════════════════════════════════════════

class TestNewEventStoreMethods:
    """Tests for the new methods added to EventStore."""

    def test_get_event_count_by_type(self):
        store = EventStore()
        store.emit_finding_created("f0", mission_id=MISSION_ID)
        store.emit_finding_created("f1", mission_id=MISSION_ID)
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.ROUTE_REJECTED,
            mission_id=MISSION_ID,
        ))

        counts = store.get_event_count_by_type()
        assert counts["SYNTHERA_FINDING_CREATED"] == 2
        assert counts["SYNTHERA_ROUTE_REJECTED"] == 1

    def test_get_finding_ids(self):
        store = EventStore()
        store.emit_finding_created("f_a", mission_id=MISSION_ID)
        store.emit_finding_created("f_b", mission_id=MISSION_ID)
        store.emit_finding_created("f_c", mission_id=MISSION_ID)

        ids = store.get_finding_ids()
        assert len(ids) == 3
        assert "f_a" in ids
        assert "f_b" in ids
        assert "f_c" in ids

    def test_get_chain_ids(self):
        store = EventStore()
        store.emit_finding_created("f0", mission_id=MISSION_ID, chain_id="chain-x")
        store.emit_finding_created("f1", mission_id=MISSION_ID, chain_id="chain-y")

        ids = store.get_chain_ids()
        assert "chain-x" in ids
        assert "chain-y" in ids

    def test_get_branch_ids(self):
        store = EventStore()
        store.emit_finding_created("f0", mission_id=MISSION_ID, branch_id="b1")
        store.emit_finding_created("f1", mission_id=MISSION_ID, branch_id="b2")
        store.emit_finding_created("f2", mission_id=MISSION_ID, branch_id="b1")  # duplicate

        ids = store.get_branch_ids()
        assert ids == ["b1", "b2"]  # sorted, unique

    def test_empty_store_queries(self):
        store = EventStore()
        assert store.get_event_count_by_type() == {}
        assert store.get_finding_ids() == []
        assert store.get_chain_ids() == []
        assert store.get_branch_ids() == []
