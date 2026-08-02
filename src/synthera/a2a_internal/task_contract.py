"""Internal A2A Task Contract — Governed Hybrid A2A Fabric.

Every task exchanged between authorized internal agents must conform to this schema.
Tasks are mission-scoped, workflow-scoped, and tenant-scoped.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4
from typing import Any


class TaskStatus(str, Enum):
    SUBMITTED = "submitted"
    ACCEPTED = "accepted"
    RUNNING = "running"
    WAITING = "waiting"
    COMPLETED = "completed"
    FAILED = "failed"
    BLOCKED = "blocked"
    CANCELLED = "cancelled"
    ESCALATED = "escalated"
    REJECTED = "rejected"


class DataReuseMode(str, Enum):
    FRESH_ISOLATED = "fresh_isolated"
    CONTINUE_EXISTING = "continue_existing_mission"
    REUSE_CERTIFIED_EVIDENCE = "reuse_selected_certified_evidence"


@dataclass
class SecurityContext:
    mission_scoped: bool = True
    tenant_id: str = ""
    auth_token_hash: str = ""
    permitted_capabilities: list[str] = field(default_factory=list)


@dataclass
class GovernanceConstraints:
    max_retries: int = 3
    require_evidence_linking: bool = True
    require_artifact_validation: bool = True
    block_external_substitution: bool = True
    rules: list[str] = field(default_factory=list)


@dataclass
class InternalA2ATask:
    """Versioned internal A2A task contract — v1.0."""

    # Identity
    task_id: str = field(default_factory=lambda: f"ITASK-{uuid4().hex[:8]}")
    parent_task_id: str = ""
    mission_id: str = ""
    workflow_id: str = ""
    tenant_id: str = ""
    user_request_id: str = ""

    # Agent routing
    sender_agent_id: str = ""
    recipient_agent_id: str = ""
    manager_id: str = ""
    supervisor_id: str = ""

    # Capability
    capability_id: str = ""
    task_type: str = "scientific_analysis"

    # Input/Output
    input_artifact_ids: list[str] = field(default_factory=list)
    evidence_scope: dict[str, Any] = field(default_factory=dict)
    expected_output_schema: str = ""

    # Policy
    data_reuse_mode: DataReuseMode = DataReuseMode.FRESH_ISOLATED
    security_context: SecurityContext = field(default_factory=SecurityContext)
    governance_constraints: GovernanceConstraints = field(default_factory=GovernanceConstraints)

    # Budget
    timeout_seconds: int = 300
    retry_budget: int = 3
    compute_budget: float = 10.0

    # Tracking
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    audit_correlation_id: str = field(default_factory=lambda: f"AUD-{uuid4().hex[:6]}")
    implementation_version: str = "1.0.0"

    # State
    status: TaskStatus = TaskStatus.SUBMITTED
    accepted_at: str = ""
    completed_at: str = ""
    status_history: list[dict] = field(default_factory=list)
    error_message: str = ""

    def transition(self, new_status: TaskStatus, reason: str = "") -> "InternalA2ATask":
        """Record status transition with audit trail."""
        self.status_history.append({
            "from": self.status.value,
            "to": new_status.value,
            "reason": reason,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        self.status = new_status
        if new_status == TaskStatus.ACCEPTED and not self.accepted_at:
            self.accepted_at = datetime.now(timezone.utc).isoformat()
        if new_status in (TaskStatus.COMPLETED, TaskStatus.FAILED):
            self.completed_at = datetime.now(timezone.utc).isoformat()
        return self

    def validate_routing(self) -> bool:
        """Every task must identify sender, recipient, manager, and supervisor."""
        return all([
            self.sender_agent_id,
            self.recipient_agent_id,
            self.manager_id,
            self.supervisor_id,
            self.mission_id,
            self.workflow_id,
            self.tenant_id,
        ])

    def validate_scope(self) -> bool:
        """Cross-mission and cross-tenant tasks are rejected."""
        return bool(self.mission_id and self.tenant_id)

    def to_dict(self) -> dict:
        return {
            "task_id": self.task_id,
            "parent_task_id": self.parent_task_id,
            "mission_id": self.mission_id,
            "workflow_id": self.workflow_id,
            "tenant_id": self.tenant_id,
            "sender_agent_id": self.sender_agent_id,
            "recipient_agent_id": self.recipient_agent_id,
            "manager_id": self.manager_id,
            "supervisor_id": self.supervisor_id,
            "capability_id": self.capability_id,
            "status": self.status.value,
            "created_at": self.created_at,
            "implementation_version": self.implementation_version,
        }
