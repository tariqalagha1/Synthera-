"""Phase 2E: Event Model & Lineage Tracking.

Full scientific cascade reconstructable from events.
Every event has complete metadata for lineage reconstruction.

17 event types as specified. From any finding/hypothesis/dispatch/asset ID,
reconstruct full ancestor and descendant paths.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4


# ═══════════════════════════════════════════════════════════════════════
# Event Types
# ═══════════════════════════════════════════════════════════════════════

class ChainEventTypeV2(str, Enum):
    """Phase 2 event types for the continuous feedback loop."""
    FINDING_CREATED = "SYNTHERA_FINDING_CREATED"
    ROUTE_MATCHED = "SYNTHERA_ROUTE_MATCHED"
    ROUTE_REJECTED = "SYNTHERA_ROUTE_REJECTED"
    HYPOTHESIS_GENERATED = "SYNTHERA_HYPOTHESIS_GENERATED"
    HYPOTHESIS_AUTHORIZED = "SYNTHERA_HYPOTHESIS_AUTHORIZED"
    HYPOTHESIS_REJECTED = "SYNTHERA_HYPOTHESIS_REJECTED"
    HYPOTHESIS_EXECUTED = "SYNTHERA_HYPOTHESIS_EXECUTED"
    ENGINE_RESULT_RECEIVED = "SYNTHERA_ENGINE_RESULT_RECEIVED"
    FINDINGS_NORMALIZED = "SYNTHERA_FINDINGS_NORMALIZED"
    CASCADE_DEPTH_CHANGED = "SYNTHERA_CASCADE_DEPTH_CHANGED"
    BRANCH_CONTINUED = "SYNTHERA_BRANCH_CONTINUED"
    BRANCH_TERMINATED = "SYNTHERA_BRANCH_TERMINATED"
    CHAIN_TERMINATED = "SYNTHERA_CHAIN_TERMINATED"
    ASSET_PROMOTED = "SYNTHERA_ASSET_PROMOTED"
    ASSET_DEMOTED = "SYNTHERA_ASSET_DEMOTED"
    ASSET_TERMINATED = "SYNTHERA_ASSET_TERMINATED"
    COMMERCIAL_ROUTE_CREATED = "SYNTHERA_COMMERCIAL_ROUTE_CREATED"
    HUMAN_REVIEW_REQUIRED = "SYNTHERA_HUMAN_REVIEW_REQUIRED"


# ═══════════════════════════════════════════════════════════════════════
# Chain Event
# ═══════════════════════════════════════════════════════════════════════

@dataclass
class ChainEvent:
    """A single event in the scientific cascade with full metadata."""
    event_id: str = field(default_factory=lambda: str(uuid4()))
    event_type: ChainEventTypeV2 = ChainEventTypeV2.FINDING_CREATED

    # ── Identity ──
    mission_id: str = ""
    chain_id: str = ""
    branch_id: str = ""

    # ── Lineage ──
    parent_event_id: str = ""
    source_finding_id: str = ""
    source_hypothesis_id: str = ""
    dispatch_id: str = ""

    # ── Engine ──
    source_engine: str = ""
    target_engine: str = ""

    # ── Routing ──
    rule_id: str = ""
    rule_revision: int = 1
    routing_matrix_version: str = "1.0.0"

    # ── Context ──
    depth: int = 0
    scientific_subject: str = ""
    action_type: str = ""

    # ── Governance ──
    governance_decision: str = ""
    authorization_status: str = ""

    # ── Budget ──
    budget_snapshot: dict[str, Any] = field(default_factory=dict)

    # ── Security ──
    operation_fingerprint: str = ""
    idempotency_key: str = ""

    # ── Metadata ──
    event_schema_version: str = "2.0.0"
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    payload: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "event_id": self.event_id,
            "event_type": self.event_type.value,
            "mission_id": self.mission_id,
            "chain_id": self.chain_id,
            "branch_id": self.branch_id,
            "parent_event_id": self.parent_event_id,
            "source_finding_id": self.source_finding_id,
            "source_hypothesis_id": self.source_hypothesis_id,
            "dispatch_id": self.dispatch_id,
            "source_engine": self.source_engine,
            "target_engine": self.target_engine,
            "rule_id": self.rule_id,
            "rule_revision": self.rule_revision,
            "routing_matrix_version": self.routing_matrix_version,
            "depth": self.depth,
            "scientific_subject": self.scientific_subject,
            "action_type": self.action_type,
            "governance_decision": self.governance_decision,
            "authorization_status": self.authorization_status,
            "budget_snapshot": self.budget_snapshot,
            "operation_fingerprint": self.operation_fingerprint,
            "idempotency_key": self.idempotency_key,
            "event_schema_version": self.event_schema_version,
            "timestamp": self.timestamp,
            "payload": self.payload,
        }


# ═══════════════════════════════════════════════════════════════════════
# Event Store
# ═══════════════════════════════════════════════════════════════════════

class EventStore:
    """Append-only event store with lineage reconstruction.

    Stores events indexed by finding_id, hypothesis_id, dispatch_id,
    and asset_id for fast ancestor/descendant queries.
    """

    def __init__(self):
        self._events: list[ChainEvent] = []
        self._by_finding: dict[str, list[int]] = {}     # finding_id → event indices
        self._by_hypothesis: dict[str, list[int]] = {}
        self._by_dispatch: dict[str, list[int]] = {}
        self._by_asset: dict[str, list[int]] = {}
        self._by_chain: dict[str, list[int]] = {}
        self._by_parent: dict[str, list[int]] = {}      # parent_event_id → child indices

    def emit(self, event: ChainEvent) -> ChainEvent:
        """Record an event and index it."""
        idx = len(self._events)
        self._events.append(event)

        # Index by primary IDs
        if event.source_finding_id:
            self._by_finding.setdefault(event.source_finding_id, []).append(idx)
        if event.source_hypothesis_id:
            self._by_hypothesis.setdefault(event.source_hypothesis_id, []).append(idx)
        if event.dispatch_id:
            self._by_dispatch.setdefault(event.dispatch_id, []).append(idx)
        if event.chain_id:
            self._by_chain.setdefault(event.chain_id, []).append(idx)
        if event.parent_event_id:
            self._by_parent.setdefault(event.parent_event_id, []).append(idx)

        return event

    def emit_finding_created(
        self,
        finding_id: str,
        mission_id: str = "",
        chain_id: str = "",
        branch_id: str = "",
        source_engine: str = "",
        depth: int = 0,
        scientific_subject: str = "",
        parent_event_id: str = "",
        **extra,
    ) -> ChainEvent:
        """Convenience: emit a finding-created event."""
        return self.emit(ChainEvent(
            event_type=ChainEventTypeV2.FINDING_CREATED,
            mission_id=mission_id,
            chain_id=chain_id,
            branch_id=branch_id,
            source_finding_id=finding_id,
            source_engine=source_engine,
            depth=depth,
            scientific_subject=scientific_subject,
            parent_event_id=parent_event_id,
            payload=extra,
        ))

    def emit_dispatched(
        self,
        finding_id: str,
        hypothesis_id: str,
        dispatch_id: str,
        source_engine: str,
        target_engine: str,
        rule_id: str,
        depth: int,
        operation_fingerprint: str,
        idempotency_key: str,
        parent_event_id: str = "",
        chain_id: str = "",
        mission_id: str = "",
        **extra,
    ) -> ChainEvent:
        """Convenience: emit a hypothesis-executed event."""
        return self.emit(ChainEvent(
            event_type=ChainEventTypeV2.HYPOTHESIS_EXECUTED,
            mission_id=mission_id,
            chain_id=chain_id,
            source_finding_id=finding_id,
            source_hypothesis_id=hypothesis_id,
            dispatch_id=dispatch_id,
            source_engine=source_engine,
            target_engine=target_engine,
            rule_id=rule_id,
            depth=depth,
            operation_fingerprint=operation_fingerprint,
            idempotency_key=idempotency_key,
            parent_event_id=parent_event_id,
            payload=extra,
        ))

    def emit_terminated(
        self,
        event_type: ChainEventTypeV2,
        chain_id: str,
        branch_id: str,
        finding_id: str = "",
        reason: str = "",
        parent_event_id: str = "",
    ) -> ChainEvent:
        """Convenience: emit a branch or chain termination event."""
        return self.emit(ChainEvent(
            event_type=event_type,
            chain_id=chain_id,
            branch_id=branch_id,
            source_finding_id=finding_id,
            payload={"reason": reason},
            parent_event_id=parent_event_id,
        ))

    # ── Lineage Reconstruction ──

    def get_events_by_finding(self, finding_id: str) -> list[ChainEvent]:
        """Get all events related to a finding."""
        indices = self._by_finding.get(finding_id, [])
        return [self._events[i] for i in indices]

    def get_events_by_chain(self, chain_id: str) -> list[ChainEvent]:
        """Get all events in a chain."""
        indices = self._by_chain.get(chain_id, [])
        return [self._events[i] for i in indices]

    def get_ancestor_chain(self, event_id: str) -> list[ChainEvent]:
        """Walk parent_event_id links backward to reconstruct ancestor path."""
        ancestors: list[ChainEvent] = []
        current_id = event_id
        visited = set()

        while current_id and current_id not in visited:
            visited.add(current_id)
            # Find the event with this ID
            event = self._find_by_id(current_id)
            if event:
                ancestors.append(event)
                current_id = event.parent_event_id
            else:
                break

        return list(reversed(ancestors))

    def get_descendant_chain(self, event_id: str) -> list[ChainEvent]:
        """Walk parent_event_id links forward to reconstruct descendant path."""
        descendants: list[ChainEvent] = []
        queue = [event_id]
        visited = set()

        while queue:
            current_id = queue.pop(0)
            if current_id in visited:
                continue
            visited.add(current_id)

            child_indices = self._by_parent.get(current_id, [])
            for idx in child_indices:
                child = self._events[idx]
                descendants.append(child)
                queue.append(child.event_id)

        return descendants

    def get_full_lineage(self, finding_id: str) -> dict:
        """Reconstruct full ancestor + descendant graph from a finding."""
        finding_events = self.get_events_by_finding(finding_id)
        if not finding_events:
            return {"finding_id": finding_id, "ancestors": [], "descendants": []}

        # Use the first event's ID as anchor
        anchor = finding_events[0].event_id
        ancestors = self.get_ancestor_chain(anchor)
        descendants = self.get_descendant_chain(anchor)

        return {
            "finding_id": finding_id,
            "ancestors": [e.to_dict() for e in ancestors],
            "descendants": [e.to_dict() for e in descendants],
        }

    def get_engine_transitions(self, chain_id: str) -> list[dict]:
        """Extract all engine-to-engine transitions in a chain."""
        events = self.get_events_by_chain(chain_id)
        transitions = []
        for e in events:
            if e.source_engine and e.target_engine:
                transitions.append({
                    "from": e.source_engine,
                    "to": e.target_engine,
                    "rule_id": e.rule_id,
                    "depth": e.depth,
                    "timestamp": e.timestamp,
                })
        return transitions

    def get_rejected_routes(self, chain_id: str) -> list[dict]:
        """Get all rejected routes in a chain."""
        events = self.get_events_by_chain(chain_id)
        rejected = []
        for e in events:
            if e.event_type == ChainEventTypeV2.ROUTE_REJECTED:
                rejected.append({
                    "rule_id": e.rule_id,
                    "reason": e.governance_decision,
                    "timestamp": e.timestamp,
                })
        return rejected

    def get_event_count(self) -> int:
        return len(self._events)

    def _find_by_id(self, event_id: str) -> ChainEvent | None:
        for e in self._events:
            if e.event_id == event_id:
                return e
        return None

    def replay(self) -> list[ChainEvent]:
        """Return all events in insertion order (for replay)."""
        return list(self._events)

    # ── Query helpers added for Track C ──

    def get_event_count_by_type(self) -> dict[str, int]:
        """Return count of events grouped by event_type string value."""
        counts: dict[str, int] = {}
        for e in self._events:
            key = e.event_type.value
            counts[key] = counts.get(key, 0) + 1
        return counts

    def get_finding_ids(self) -> list[str]:
        """Return all unique finding IDs known to the store."""
        return list(self._by_finding.keys())

    def get_chain_ids(self) -> list[str]:
        """Return all unique chain IDs known to the store."""
        return list(self._by_chain.keys())

    def get_branch_ids(self) -> list[str]:
        """Return all unique branch IDs known to the store."""
        branch_ids: set[str] = set()
        for e in self._events:
            if e.branch_id:
                branch_ids.add(e.branch_id)
        return sorted(branch_ids)
