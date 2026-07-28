"""Canonical Audit Event contract — native Pydantic model.

Unified audit event replacing OrchestrationEvent and StateEvent.
Hash-chained for tamper detection.
"""
from __future__ import annotations
from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4

from pydantic import BaseModel, Field


class AuditEventAction(str, Enum):
    """Audit event action types."""
    MISSION_CREATED = "MISSION_CREATED"
    MISSION_STATE_CHANGED = "MISSION_STATE_CHANGED"
    JOB_CREATED = "JOB_CREATED"
    JOB_LEASED = "JOB_LEASED"
    JOB_COMPLETED = "JOB_COMPLETED"
    JOB_FAILED = "JOB_FAILED"
    CHECKPOINT_CREATED = "CHECKPOINT_CREATED"
    CHECKPOINT_RECOVERED = "CHECKPOINT_RECOVERED"
    EVIDENCE_INGESTED = "EVIDENCE_INGESTED"
    VOTE_CAST = "VOTE_CAST"
    DECISION_RENDERED = "DECISION_RENDERED"
    FINDING_CREATED = "FINDING_CREATED"
    REPORT_GENERATED = "REPORT_GENERATED"
    ARTIFACT_PRODUCED = "ARTIFACT_PRODUCED"
    RECOVERY_STARTED = "RECOVERY_STARTED"
    RECOVERY_COMPLETED = "RECOVERY_COMPLETED"
    TENANT_ACCESS_DENIED = "TENANT_ACCESS_DENIED"
    INVALID_TRANSITION_ATTEMPTED = "INVALID_TRANSITION_ATTEMPTED"
    SCHEMA_VERSION_MISMATCH = "SCHEMA_VERSION_MISMATCH"
    WORKER_LEASE_EXPIRED = "WORKER_LEASE_EXPIRED"


class AuditEvent(BaseModel):
    """Immutable audit event with hash chain.

    Each event links to the previous via previous_hash, forming a
    tamper-evident chain. Events are append-only.
    """
    event_id: str = Field(default_factory=lambda: str(uuid4()))
    previous_hash: str = ""  # SHA-256 of previous AuditEvent
    event_hash: str = ""  # SHA-256 of this event (computed after construction)
    actor: str  # agent_id or "SYSTEM"
    action: AuditEventAction
    tenant_id: str
    mission_id: str
    job_id: str = ""
    payload_json: str = "{}"
    outcome: str = ""
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
