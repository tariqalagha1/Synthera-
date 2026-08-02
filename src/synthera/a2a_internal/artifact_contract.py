"""Internal A2A Artifact Contract — Governed Hybrid A2A Fabric.

Every agent output must be wrapped in this typed artifact envelope.
Artifacts without complete origin are ORIGIN_UNVERIFIED and must not be consumed.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4
from typing import Any
import hashlib, json


class ArtifactValidationStatus(str, Enum):
    VALID = "valid"
    PARTIAL = "partial"
    INVALID = "invalid"
    ORIGIN_UNVERIFIED = "origin_unverified"
    CROSS_MISSION_REJECTED = "cross_mission_rejected"
    SCHEMA_REJECTED = "schema_rejected"
    EVIDENCE_UNLINKED = "evidence_unlinked"
    NOT_IMPLEMENTED = "not_implemented"


@dataclass
class InternalA2AArtifact:
    """Versioned internal A2A artifact envelope — v1.0."""

    # Identity
    artifact_id: str = field(default_factory=lambda: f"IARTF-{uuid4().hex[:8]}")
    artifact_type: str = "scientific_finding"
    payload_type: str = ""

    # Origin — MUST be SYNTHERA for internal agents
    generated_by: str = "SYNTHERA"
    agent_id: str = ""
    agent_execution_id: str = field(default_factory=lambda: f"EXEC-{uuid4().hex[:6]}")

    # Task linkage
    task_id: str = ""
    mission_id: str = ""
    workflow_id: str = ""
    tenant_id: str = ""

    # Hierarchy
    supervisor_id: str = ""
    manager_id: str = ""

    # Provenance
    input_artifact_ids: list[str] = field(default_factory=list)
    evidence_ids: list[str] = field(default_factory=list)
    source_query_ids: list[str] = field(default_factory=list)

    # Versions
    implementation_version: str = "1.0.0"
    model_or_rule_version: str = ""

    # Confidence
    confidence: float = 0.0
    confidence_rationale: str = ""

    # Output
    payload: dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    # Integrity
    content_hash: str = ""
    audit_event_ids: list[str] = field(default_factory=list)

    # Consumption
    downstream_consumers: list[str] = field(default_factory=list)
    validation_status: ArtifactValidationStatus = ArtifactValidationStatus.ORIGIN_UNVERIFIED

    def compute_hash(self) -> str:
        """Content hash over payload + evidence + provenance."""
        data = json.dumps({
            "payload": self.payload,
            "evidence_ids": sorted(self.evidence_ids),
            "agent_id": self.agent_id,
            "mission_id": self.mission_id,
            "task_id": self.task_id,
        }, sort_keys=True, default=str)
        self.content_hash = hashlib.sha256(data.encode()).hexdigest()
        return self.content_hash

    def validate(self) -> ArtifactValidationStatus:
        """Validate artifact completeness and scope. Does not downgrade existing PARTIAL."""
        if self.validation_status in (
            ArtifactValidationStatus.PARTIAL,
            ArtifactValidationStatus.VALID,
        ):
            # Already validated — don't downgrade
            if not self.content_hash:
                self.compute_hash()
            return self.validation_status

        if not all([self.agent_id, self.mission_id, self.workflow_id, self.task_id]):
            self.validation_status = ArtifactValidationStatus.ORIGIN_UNVERIFIED
            return self.validation_status

        if not self.evidence_ids and self.artifact_type != "insufficient_evidence":
            self.validation_status = ArtifactValidationStatus.EVIDENCE_UNLINKED
            return self.validation_status

        if not self.content_hash:
            self.compute_hash()

        self.validation_status = ArtifactValidationStatus.VALID
        return self.validation_status

    def validate_mission_scope(self, expected_mission_id: str, expected_tenant_id: str) -> bool:
        """Reject cross-mission or cross-tenant artifacts."""
        if self.mission_id != expected_mission_id:
            self.validation_status = ArtifactValidationStatus.CROSS_MISSION_REJECTED
            return False
        if self.tenant_id != expected_tenant_id:
            self.validation_status = ArtifactValidationStatus.CROSS_MISSION_REJECTED
            return False
        return True

    def to_dict(self) -> dict:
        return {
            "artifact_id": self.artifact_id,
            "artifact_type": self.artifact_type,
            "payload_type": self.payload_type,
            "generated_by": self.generated_by,
            "agent_id": self.agent_id,
            "agent_execution_id": self.agent_execution_id,
            "task_id": self.task_id,
            "mission_id": self.mission_id,
            "workflow_id": self.workflow_id,
            "tenant_id": self.tenant_id,
            "supervisor_id": self.supervisor_id,
            "manager_id": self.manager_id,
            "evidence_ids": self.evidence_ids,
            "source_query_ids": self.source_query_ids,
            "confidence": self.confidence,
            "confidence_rationale": self.confidence_rationale,
            "payload": self.payload,
            "content_hash": self.content_hash,
            "validation_status": self.validation_status.value,
            "created_at": self.created_at,
            "implementation_version": self.implementation_version,
        }
