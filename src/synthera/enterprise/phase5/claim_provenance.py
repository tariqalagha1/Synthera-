"""Phase 5B: Claim Provenance — append-only ledger.

Records all claim lifecycle events: creation, evidence attachment/opposition,
status transitions, derivation, split, merge, supersession, withdrawal,
rule violations, and failed mutation attempts. Immutable, auditable,
deterministically serializable.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4


class ProvenanceEventType(str, Enum):
    """Types of provenance events recorded in the ledger."""
    CLAIM_CREATED = "CLAIM_CREATED"
    EVIDENCE_ATTACHED = "EVIDENCE_ATTACHED"
    EVIDENCE_OPPOSED = "EVIDENCE_OPPOSED"
    CONTEXT_ATTACHED = "CONTEXT_ATTACHED"
    STATUS_TRANSITION = "STATUS_TRANSITION"
    CLAIM_REVISED = "CLAIM_REVISED"
    CLAIM_DERIVED = "CLAIM_DERIVED"
    CLAIM_SPLIT = "CLAIM_SPLIT"
    CLAIM_MERGED = "CLAIM_MERGED"
    CLAIM_SUPERSEDED = "CLAIM_SUPERSEDED"
    CLAIM_WITHDRAWN = "CLAIM_WITHDRAWN"
    RULE_VIOLATION = "RULE_VIOLATION"
    FAILED_MUTATION = "FAILED_MUTATION"
    SERIALIZATION = "SERIALIZATION"


@dataclass
class ProvenanceEvent:
    """Immutable provenance event."""

    event_id: str = field(default_factory=lambda: str(uuid4()))
    claim_id: str = ""
    event_type: str = ""
    actor: str = "system"
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    prior_state_fingerprint: str = ""
    new_state_fingerprint: str = ""
    evidence_references: list[str] = field(default_factory=list)
    reason: str = ""
    rule_results: dict[str, bool] = field(default_factory=dict)
    schema_version: str = "1.0.0"
    integrity_fingerprint: str = ""

    def __post_init__(self):
        if not self.integrity_fingerprint:
            self.integrity_fingerprint = self._compute_fingerprint()

    def _compute_fingerprint(self) -> str:
        components = [
            self.event_id, self.claim_id, self.event_type,
            self.prior_state_fingerprint, self.new_state_fingerprint,
            str(sorted(self.evidence_references)), self.reason,
            self.timestamp, self.schema_version,
        ]
        return hashlib.sha256("|".join(components).encode()).hexdigest()[:32]

    def to_dict(self) -> dict:
        return {
            "event_id": self.event_id,
            "claim_id": self.claim_id,
            "event_type": self.event_type,
            "actor": self.actor,
            "timestamp": self.timestamp,
            "prior_state_fingerprint": self.prior_state_fingerprint,
            "new_state_fingerprint": self.new_state_fingerprint,
            "evidence_references": self.evidence_references,
            "reason": self.reason,
            "rule_results": self.rule_results,
            "schema_version": self.schema_version,
            "integrity_fingerprint": self.integrity_fingerprint,
        }


class ClaimProvenanceLedger:
    """Append-only provenance ledger for claim lifecycle events.

    Each event is immutable once recorded. Events may be superseded
    (via new events) but never deleted. Supports deterministic
    serialization and independent audit.
    """

    def __init__(self):
        self._events: list[ProvenanceEvent] = []

    def record(self, event: ProvenanceEvent) -> ProvenanceEvent:
        """Append an event to the ledger. Returns the recorded event."""
        self._events.append(event)
        return event

    def record_creation(
        self,
        claim_id: str,
        fingerprint: str,
        actor: str = "system",
    ) -> ProvenanceEvent:
        return self.record(ProvenanceEvent(
            claim_id=claim_id,
            event_type=ProvenanceEventType.CLAIM_CREATED.value,
            actor=actor,
            prior_state_fingerprint="",
            new_state_fingerprint=fingerprint,
        ))

    def record_evidence_attached(
        self,
        claim_id: str,
        evidence_id: str,
        relationship: str,
        prior_fp: str,
        new_fp: str,
        actor: str = "system",
    ) -> ProvenanceEvent:
        event_type = {
            "SUPPORTS": ProvenanceEventType.EVIDENCE_ATTACHED.value,
            "OPPOSES": ProvenanceEventType.EVIDENCE_OPPOSED.value,
            "CONTEXTUALIZES": ProvenanceEventType.CONTEXT_ATTACHED.value,
        }.get(relationship, ProvenanceEventType.EVIDENCE_ATTACHED.value)

        return self.record(ProvenanceEvent(
            claim_id=claim_id,
            event_type=event_type,
            actor=actor,
            prior_state_fingerprint=prior_fp,
            new_state_fingerprint=new_fp,
            evidence_references=[evidence_id],
        ))

    def record_transition(
        self,
        claim_id: str,
        from_status: str,
        to_status: str,
        prior_fp: str,
        new_fp: str,
        reason: str = "",
        actor: str = "system",
        rule_results: dict[str, bool] | None = None,
    ) -> ProvenanceEvent:
        return self.record(ProvenanceEvent(
            claim_id=claim_id,
            event_type=ProvenanceEventType.STATUS_TRANSITION.value,
            actor=actor,
            prior_state_fingerprint=prior_fp,
            new_state_fingerprint=new_fp,
            reason=f"{from_status} → {to_status}: {reason}",
            rule_results=rule_results or {},
        ))

    def record_derivation(
        self,
        claim_id: str,
        parent_id: str,
        derivation_type: str,
        fingerprint: str,
        actor: str = "system",
    ) -> ProvenanceEvent:
        return self.record(ProvenanceEvent(
            claim_id=claim_id,
            event_type=ProvenanceEventType.CLAIM_DERIVED.value,
            actor=actor,
            prior_state_fingerprint="",
            new_state_fingerprint=fingerprint,
            evidence_references=[parent_id],
            reason=f"Derived from {parent_id} ({derivation_type})",
        ))

    def record_split(
        self,
        original_id: str,
        child_ids: list[str],
        actor: str = "system",
    ) -> ProvenanceEvent:
        return self.record(ProvenanceEvent(
            claim_id=original_id,
            event_type=ProvenanceEventType.CLAIM_SPLIT.value,
            actor=actor,
            evidence_references=child_ids,
            reason=f"Split into: {', '.join(child_ids)}",
        ))

    def record_merge(
        self,
        merged_id: str,
        parent_ids: list[str],
        merge_rule: str,
        fingerprint: str,
        actor: str = "system",
    ) -> ProvenanceEvent:
        return self.record(ProvenanceEvent(
            claim_id=merged_id,
            event_type=ProvenanceEventType.CLAIM_MERGED.value,
            actor=actor,
            new_state_fingerprint=fingerprint,
            evidence_references=parent_ids,
            reason=f"Merged from {', '.join(parent_ids)} (rule: {merge_rule})",
        ))

    def record_supersession(
        self,
        superseded_id: str,
        superseding_id: str,
        prior_fp: str,
        new_fp: str,
        actor: str = "system",
    ) -> ProvenanceEvent:
        return self.record(ProvenanceEvent(
            claim_id=superseded_id,
            event_type=ProvenanceEventType.CLAIM_SUPERSEDED.value,
            actor=actor,
            prior_state_fingerprint=prior_fp,
            new_state_fingerprint=new_fp,
            evidence_references=[superseding_id],
            reason=f"Superseded by {superseding_id}",
        ))

    def record_withdrawal(
        self,
        claim_id: str,
        prior_fp: str,
        new_fp: str,
        reason: str = "",
        actor: str = "system",
    ) -> ProvenanceEvent:
        return self.record(ProvenanceEvent(
            claim_id=claim_id,
            event_type=ProvenanceEventType.CLAIM_WITHDRAWN.value,
            actor=actor,
            prior_state_fingerprint=prior_fp,
            new_state_fingerprint=new_fp,
            reason=reason,
        ))

    def record_rule_violation(
        self,
        claim_id: str,
        rule_name: str,
        fingerprint: str,
        error_message: str,
        actor: str = "system",
    ) -> ProvenanceEvent:
        return self.record(ProvenanceEvent(
            claim_id=claim_id,
            event_type=ProvenanceEventType.RULE_VIOLATION.value,
            actor=actor,
            new_state_fingerprint=fingerprint,
            reason=f"{rule_name}: {error_message}",
        ))

    def record_failed_mutation(
        self,
        claim_id: str,
        fingerprint: str,
        error_message: str,
        actor: str = "system",
    ) -> ProvenanceEvent:
        return self.record(ProvenanceEvent(
            claim_id=claim_id,
            event_type=ProvenanceEventType.FAILED_MUTATION.value,
            actor=actor,
            new_state_fingerprint=fingerprint,
            reason=error_message,
        ))

    # ── Query ─────────────────────────────────────────────────────────

    def get_events(self, claim_id: str) -> list[ProvenanceEvent]:
        """Return all events for a claim, ordered chronologically."""
        return [e for e in self._events if e.claim_id == claim_id]

    def get_all_events(self) -> list[ProvenanceEvent]:
        """Return all events in insertion order (immutable)."""
        return list(self._events)

    def count(self) -> int:
        return len(self._events)

    def to_dict_list(self) -> list[dict]:
        return [e.to_dict() for e in self._events]

    def history_fingerprint(self) -> str:
        """Deterministic fingerprint of the entire ledger history."""
        all_fps = "|".join(e.integrity_fingerprint for e in self._events)
        return hashlib.sha256(all_fps.encode()).hexdigest()[:32]
