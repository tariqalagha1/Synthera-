"""Phase 2E: Event Model & Lineage Tests."""

import pytest

from synthera.enterprise.findings.event_store import (
    ChainEvent, ChainEventTypeV2, EventStore,
)
from synthera.enterprise.findings.engine_adapters import Engine

MISSION_ID = "PHASE2E-TEST-001"


# ═══════════════════════════════════════════════════════════════════════
# 1. Event Creation
# ═══════════════════════════════════════════════════════════════════════

class TestEventCreation:
    def test_event_has_default_id(self):
        event = ChainEvent()
        assert event.event_id != ""

    def test_event_to_dict(self):
        event = ChainEvent(
            event_type=ChainEventTypeV2.FINDING_CREATED,
            mission_id=MISSION_ID,
            source_finding_id="f-1",
            source_engine=Engine.EVIDENCE,
            depth=2,
        )
        d = event.to_dict()
        assert d["event_type"] == "SYNTHERA_FINDING_CREATED"
        assert d["source_finding_id"] == "f-1"
        assert d["depth"] == 2

    def test_event_schema_version(self):
        event = ChainEvent()
        assert event.event_schema_version == "2.0.0"

    def test_all_event_types_exist(self):
        """Verify all 18 event types are defined."""
        types = list(ChainEventTypeV2)
        assert len(types) == 18


# ═══════════════════════════════════════════════════════════════════════
# 2. Event Store
# ═══════════════════════════════════════════════════════════════════════

class TestEventStore:
    def test_emit_and_count(self):
        store = EventStore()
        store.emit(ChainEvent(event_type=ChainEventTypeV2.FINDING_CREATED))
        store.emit(ChainEvent(event_type=ChainEventTypeV2.ROUTE_MATCHED))
        assert store.get_event_count() == 2

    def test_finding_created_convenience(self):
        store = EventStore()
        event = store.emit_finding_created(
            finding_id="f-1",
            mission_id=MISSION_ID,
            source_engine=Engine.EVIDENCE,
            depth=1,
        )
        assert event.event_type == ChainEventTypeV2.FINDING_CREATED
        assert event.source_finding_id == "f-1"

    def test_dispatched_convenience(self):
        store = EventStore()
        event = store.emit_dispatched(
            finding_id="f-1",
            hypothesis_id="h-1",
            dispatch_id="d-1",
            source_engine=Engine.EVIDENCE,
            target_engine=Engine.MECHANISM,
            rule_id="R_E2M_001",
            depth=1,
            operation_fingerprint="abc123",
            idempotency_key="key-1",
        )
        assert event.event_type == ChainEventTypeV2.HYPOTHESIS_EXECUTED
        assert event.target_engine == Engine.MECHANISM

    def test_terminated_convenience(self):
        store = EventStore()
        event = store.emit_terminated(
            event_type=ChainEventTypeV2.BRANCH_TERMINATED,
            chain_id="chain-1",
            branch_id="branch-1",
            reason="DEPTH_LIMIT_REACHED",
        )
        assert event.event_type == ChainEventTypeV2.BRANCH_TERMINATED
        assert event.payload["reason"] == "DEPTH_LIMIT_REACHED"


# ═══════════════════════════════════════════════════════════════════════
# 3. Lineage Reconstruction
# ═══════════════════════════════════════════════════════════════════════

class TestLineage:
    def test_four_hop_lineage(self):
        """Build a 4-hop chain and reconstruct ancestor/descendant paths."""
        store = EventStore()

        # Hop 0: Root finding
        e0 = store.emit_finding_created("f0", mission_id=MISSION_ID,
                                        source_engine=Engine.EVIDENCE, depth=0)

        # Hop 1: Dispatch E→E
        e1 = store.emit_dispatched("f0", "h1", "d1",
                                   Engine.EVIDENCE, Engine.EVIDENCE,
                                   "R_E2E_001", 0, "fp1", "key1",
                                   parent_event_id=e0.event_id)
        e1b = store.emit_finding_created("f1", mission_id=MISSION_ID,
                                         source_engine=Engine.EVIDENCE, depth=1,
                                         parent_event_id=e1.event_id)

        # Hop 2: Dispatch E→M
        e2 = store.emit_dispatched("f1", "h2", "d2",
                                   Engine.EVIDENCE, Engine.MECHANISM,
                                   "R_E2M_001", 1, "fp2", "key2",
                                   parent_event_id=e1b.event_id)
        e2b = store.emit_finding_created("f2", mission_id=MISSION_ID,
                                         source_engine=Engine.MECHANISM, depth=2,
                                         parent_event_id=e2.event_id)

        # Hop 3: Dispatch M→A
        e3 = store.emit_dispatched("f2", "h3", "d3",
                                   Engine.MECHANISM, Engine.ASSET,
                                   "R_M2A_001", 2, "fp3", "key3",
                                   parent_event_id=e2b.event_id)
        e3b = store.emit_finding_created("f3", mission_id=MISSION_ID,
                                         source_engine=Engine.ASSET, depth=3,
                                         parent_event_id=e3.event_id)

        # Hop 4: Dispatch A→A
        e4 = store.emit_dispatched("f3", "h4", "d4",
                                   Engine.ASSET, Engine.ASSET,
                                   "R_A2A_001", 3, "fp4", "key4",
                                   parent_event_id=e3b.event_id)

        # Reconstruct from the last finding
        lineage = store.get_full_lineage("f3")
        assert len(lineage["ancestors"]) > 0
        assert len(lineage["descendants"]) == 1  # The A→A dispatch

        # Events by finding
        f0_events = store.get_events_by_finding("f0")
        assert len(f0_events) == 2  # created + dispatched from

    def test_ancestor_chain(self):
        store = EventStore()
        e0 = store.emit_finding_created("f0", mission_id=MISSION_ID,
                                        source_engine=Engine.EVIDENCE, depth=0)
        e1 = store.emit_dispatched("f0", "h1", "d1",
                                   Engine.EVIDENCE, Engine.MECHANISM,
                                   "R_E2M_001", 0, "fp1", "key1",
                                   parent_event_id=e0.event_id)
        e2 = store.emit_finding_created("f1", mission_id=MISSION_ID,
                                        source_engine=Engine.MECHANISM, depth=1,
                                        parent_event_id=e1.event_id)

        ancestors = store.get_ancestor_chain(e2.event_id)
        assert len(ancestors) >= 2  # e0 → e1
        assert ancestors[0].event_id == e0.event_id

    def test_descendant_chain(self):
        store = EventStore()
        e0 = store.emit_finding_created("f0", mission_id=MISSION_ID,
                                        source_engine=Engine.EVIDENCE, depth=0)
        e1 = store.emit_dispatched("f0", "h1", "d1",
                                   Engine.EVIDENCE, Engine.MECHANISM,
                                   "R_E2M_001", 0, "fp1", "key1",
                                   parent_event_id=e0.event_id)

        descendants = store.get_descendant_chain(e0.event_id)
        assert len(descendants) == 1
        assert descendants[0].event_id == e1.event_id

    def test_same_engine_lineage(self):
        store = EventStore()
        e0 = store.emit_finding_created("f0", mission_id=MISSION_ID,
                                        source_engine=Engine.EVIDENCE, depth=0)
        e1 = store.emit_dispatched("f0", "h1", "d1",
                                   Engine.EVIDENCE, Engine.EVIDENCE,
                                   "R_E2E_001", 0, "fp1", "key1",
                                   parent_event_id=e0.event_id)

        transitions = store.get_engine_transitions("")
        # Events indexed by chain_id=""
        events = store.replay()
        assert len(events) == 2

    def test_cross_engine_lineage(self):
        store = EventStore()
        e0 = store.emit_finding_created("f0", mission_id=MISSION_ID,
                                        chain_id="chain-x",
                                        source_engine=Engine.EVIDENCE, depth=0)
        e1 = store.emit_dispatched("f0", "h1", "d1",
                                   Engine.EVIDENCE, Engine.MECHANISM,
                                   "R_E2M_001", 0, "fp1", "key1",
                                   parent_event_id=e0.event_id,
                                   chain_id="chain-x")
        e2 = store.emit_dispatched("f0", "h2", "d2",
                                   Engine.MECHANISM, Engine.ASSET,
                                   "R_M2A_001", 1, "fp2", "key2",
                                   parent_event_id=e1.event_id,
                                   chain_id="chain-x")

        transitions = store.get_engine_transitions("chain-x")
        assert len(transitions) == 2
        assert transitions[0]["from"] == Engine.EVIDENCE
        assert transitions[0]["to"] == Engine.MECHANISM
        assert transitions[1]["from"] == Engine.MECHANISM
        assert transitions[1]["to"] == Engine.ASSET

    def test_rejected_route_visibility(self):
        store = EventStore()
        store.emit(ChainEvent(
            event_type=ChainEventTypeV2.ROUTE_REJECTED,
            chain_id="chain-x",
            rule_id="R_E2A_001",
            governance_decision="GOVERNANCE_RECHECK_FAILED",
        ))
        rejected = store.get_rejected_routes("chain-x")
        assert len(rejected) == 1
        assert rejected[0]["rule_id"] == "R_E2A_001"

    def test_duplicate_event_replay(self):
        store = EventStore()
        e1 = store.emit(ChainEvent(
            event_type=ChainEventTypeV2.FINDING_CREATED,
            idempotency_key="replay-key-1",
        ))
        e2 = store.emit(ChainEvent(
            event_type=ChainEventTypeV2.FINDING_CREATED,
            idempotency_key="replay-key-1",
        ))
        replay = store.replay()
        assert len(replay) == 2
        assert replay[0].idempotency_key == "replay-key-1"
        assert replay[1].idempotency_key == "replay-key-1"

    def test_event_schema_version_persisted(self):
        store = EventStore()
        event = store.emit(ChainEvent(event_schema_version="2.1.0"))
        replay = store.replay()
        assert replay[0].event_schema_version == "2.1.0"

    def test_parent_child_linkage(self):
        store = EventStore()
        parent = store.emit_finding_created("f0", mission_id=MISSION_ID, depth=0,
                                           chain_id="chain-pc")
        child = store.emit_finding_created("f1", mission_id=MISSION_ID, depth=1,
                                           chain_id="chain-pc",
                                           parent_event_id=parent.event_id)

        descendants = store.get_descendant_chain(parent.event_id)
        assert len(descendants) == 1
        assert descendants[0].source_finding_id == "f1"

    def test_deterministic_reconstruction(self):
        """Same events → same lineage."""
        store1 = EventStore()
        e0 = store1.emit_finding_created("f0", mission_id=MISSION_ID, depth=0)
        e1 = store1.emit_dispatched("f0", "h1", "d1",
                                    Engine.EVIDENCE, Engine.MECHANISM,
                                    "R_E2M_001", 0, "fp", "key",
                                    parent_event_id=e0.event_id)

        lineage1 = store1.get_full_lineage("f0")
        lineage2 = store1.get_full_lineage("f0")
        assert len(lineage1["descendants"]) == len(lineage2["descendants"])
