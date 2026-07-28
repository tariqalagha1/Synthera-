"""Native Synthera Worker Protocol — Phase 5.

Defines the strict native worker contract: worker identity, capability
declaration, job claiming, lease lifecycle, heartbeat, checkpoint, result
submission, failure reporting, and stale-worker fencing.

All coordination through RuntimeStore (SQLite, WAL, FK). No external brokers.
Zero legacy workspace imports. Native to synthera.execution.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4


class WorkerState(str, Enum):
    """Worker lifecycle states."""
    REGISTERED = "REGISTERED"
    IDLE = "IDLE"
    CLAIMING = "CLAIMING"
    EXECUTING = "EXECUTING"
    CHECKPOINTING = "CHECKPOINTING"
    REPORTING = "REPORTING"
    SHUTDOWN = "SHUTDOWN"
    FAILED = "FAILED"
    STALE = "STALE"


class JobState(str, Enum):
    """Durable job states — canonical for Wave 2 worker protocol."""
    PENDING = "PENDING"
    QUEUED = "QUEUED"
    CLAIMED = "CLAIMED"
    EXECUTING = "EXECUTING"
    CHECKPOINTED = "CHECKPOINTED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    FAILED_RETRYABLE = "FAILED_RETRYABLE"
    TIMED_OUT = "TIMED_OUT"
    CANCELLED = "CANCELLED"


@dataclass
class WorkerIdentity:
    """Immutable worker identity for durable ownership tracking."""
    worker_id: str = field(default_factory=lambda: str(uuid4()))
    process_id: int = 0
    hostname: str = ""
    version: str = "1.0.0"
    
    def to_dict(self) -> dict:
        return {
            "worker_id": self.worker_id,
            "process_id": self.process_id,
            "hostname": self.hostname,
            "version": self.version,
        }


@dataclass
class WorkerCapability:
    """Capability declaration — what job types this worker can execute."""
    capability_id: str
    job_types: list[str]  # e.g. ["literature", "mining", "evidence"]
    version: str = "1.0.0"

    def supports(self, job_type: str) -> bool:
        return job_type in self.job_types


@dataclass
class LeaseToken:
    """Durable lease token proving job ownership."""
    job_id: str
    worker_id: str
    token: str = field(default_factory=lambda: str(uuid4()))
    acquired_at: str = ""
    expires_at: str = ""
    renewed_at: str = ""
    heartbeat_at: str = ""
    
    def is_expired(self) -> bool:
        if not self.expires_at:
            return False
        return datetime.now(timezone.utc).isoformat() > self.expires_at
    
    def to_dict(self) -> dict:
        return {
            "job_id": self.job_id,
            "worker_id": self.worker_id,
            "token": self.token,
            "acquired_at": self.acquired_at,
            "expires_at": self.expires_at,
            "renewed_at": self.renewed_at,
            "heartbeat_at": self.heartbeat_at,
        }


@dataclass
class JobClaim:
    """Result of an atomic job claim attempt."""
    success: bool
    job_id: str = ""
    lease_token: LeaseToken | None = None
    error: str = ""
    preempted_worker: str = ""  # If we reclaimed from a stale worker


@dataclass  
class ExecutionResult:
    """Worker execution result — submitted after job completion."""
    job_id: str
    worker_id: str
    lease_token: str
    status: str  # COMPLETED, FAILED, FAILED_RETRYABLE
    output: dict = field(default_factory=dict)
    checkpoints: list[str] = field(default_factory=list)  # checkpoint IDs
    artifacts: list[str] = field(default_factory=list)  # artifact IDs
    error: str = ""
    submitted_at: str = ""


@dataclass
class Heartbeat:
    """Worker heartbeat — proves liveness."""
    worker_id: str
    job_id: str
    lease_token: str
    timestamp: str = ""
    progress: float = 0.0  # 0.0 to 1.0
