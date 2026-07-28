"""Canonical shared models — single authority for all Synthera contracts.

Every model is a native Pydantic v2 BaseModel. Zero imports from legacy workspaces.
Schema version tracking on every contract.
"""

from synthera.shared.models.common_enums import (
    ConfidenceLevel,
    RiskLevel,
    JobState,
    MissionState,
)
from synthera.shared.models.mission import (
    MissionRequest,
    MissionRecord,
)
from synthera.shared.models.job import (
    JobContract,
    JobRecord,
    WorkerLease,
)
from synthera.shared.models.checkpoint import (
    CheckpointRecord,
)
from synthera.shared.models.artifact import (
    ArtifactRecord,
)
from synthera.shared.models.audit_event import (
    AuditEvent,
    AuditEventAction,
)

__all__ = [
    # Enums
    "ConfidenceLevel",
    "RiskLevel",
    "JobState",
    "MissionState",
    # Mission
    "MissionRequest",
    "MissionRecord",
    # Job
    "JobContract",
    "JobRecord",
    "WorkerLease",
    # Checkpoint
    "CheckpointRecord",
    # Artifact
    "ArtifactRecord",
    # Audit
    "AuditEvent",
    "AuditEventAction",
]
