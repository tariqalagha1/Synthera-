"""Phase 5G: Resilience Types — operational states, failures, checkpoints, recovery."""

from __future__ import annotations
import hashlib, json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4


class OperationalState(str, Enum):
    INITIALIZED="INITIALIZED"
    RUNNING="RUNNING"
    DEGRADED="DEGRADED"
    PAUSED="PAUSED"
    RETRY_PENDING="RETRY_PENDING"
    RECOVERING="RECOVERING"
    COMPLETED="COMPLETED"
    FAILED="FAILED"

class FailureClass(str, Enum):
    TRANSIENT="TRANSIENT"
    PERSISTENT="PERSISTENT"
    PARTIAL="PARTIAL"
    CORRUPTION="CORRUPTION"
    POLICY_VIOLATION="POLICY_VIOLATION"
    AUTHENTICATION="AUTHENTICATION"
    AUTHORIZATION="AUTHORIZATION"
    RATE_LIMIT="RATE_LIMIT"
    TIMEOUT="TIMEOUT"
    DEPENDENCY_UNAVAILABLE="DEPENDENCY_UNAVAILABLE"
    INVALID_INPUT="INVALID_INPUT"
    INTEGRITY_FAILURE="INTEGRITY_FAILURE"
    NON_IDEMPOTENT_RISK="NON_IDEMPOTENT_RISK"
    HUMAN_REVIEW_REQUIRED="HUMAN_REVIEW_REQUIRED"
    UNKNOWN="UNKNOWN"

class Severity(str, Enum):
    INFO="INFO"; WARNING="WARNING"; ERROR="ERROR"; CRITICAL="CRITICAL"; FATAL="FATAL"

class IsolationScope(str, Enum):
    RECORD="RECORD"; CLAIM="CLAIM"; CONNECTOR="CONNECTOR"; STAGE="STAGE"
    ASSET="ASSET"; MISSION="MISSION"; SYSTEM="SYSTEM"

class RecoveryMode(str, Enum):
    RESUME_FROM_CHECKPOINT="RESUME_FROM_CHECKPOINT"
    REPLAY_STAGE="REPLAY_STAGE"
    REPLAY_FROM_PARENT_CHECKPOINT="REPLAY_FROM_PARENT_CHECKPOINT"
    CLEAN_RESTART="CLEAN_RESTART"
    CONTINUE_DEGRADED="CONTINUE_DEGRADED"
    ABORT="ABORT"
    REQUIRE_HUMAN_REVIEW="REQUIRE_HUMAN_REVIEW"

class CircuitState(str, Enum):
    CLOSED="CLOSED"; OPEN="OPEN"; HALF_OPEN="HALF_OPEN"

@dataclass
class StateEvent:
    event_id: str = field(default_factory=lambda: str(uuid4()))
    mission_id: str = ""
    prior_state: str = ""
    new_state: str = ""
    reason: str = ""
    failure_id: str = ""
    checkpoint_id: str = ""
    actor: str = "system"
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    prior_fingerprint: str = ""
    new_fingerprint: str = ""
    def to_dict(self): return {k: str(v) for k, v in self.__dict__.items()}

@dataclass
class FailureRecord:
    failure_id: str = field(default_factory=lambda: str(uuid4()))
    scenario: str = ""; failure_class: str = ""; severity: str = ""
    source_stage: str = ""; retryable: bool = False; isolation: str = ""
    max_retries: int = 0; backoff_seconds: float = 1.0
    stop_condition: str = ""; expected_state: str = ""
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    mission_id: str = ""

@dataclass
class Checkpoint:
    checkpoint_id: str = field(default_factory=lambda: str(uuid4()))
    mission_id: str = ""; stage: str = ""
    completed: list[str] = field(default_factory=list)
    pending: list[str] = field(default_factory=list)
    failed: list[str] = field(default_factory=list)
    input_fingerprint: str = ""; output_fingerprint: str = ""
    integrity_hash: str = ""; parent_checkpoint: str = ""
    recovery_eligible: bool = True; timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    def compute_hash(self):
        self.integrity_hash = hashlib.sha256(
            f"{self.checkpoint_id}|{self.mission_id}|{self.stage}|{sorted(self.completed)}|{self.parent_checkpoint}".encode()
        ).hexdigest()[:32]

@dataclass
class RecoveryRecord:
    recovery_id: str = field(default_factory=lambda: str(uuid4()))
    mission_id: str = ""; failure_id: str = ""; scenario: str = ""
    state_at_failure: str = ""; last_valid_checkpoint: str = ""
    recovery_mode: str = ""; retry_attempts: int = 0
    records_reused: list[str] = field(default_factory=list)
    records_replayed: list[str] = field(default_factory=list)
    recovery_result: str = ""; equivalence: str = ""
    limitations: list[str] = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
