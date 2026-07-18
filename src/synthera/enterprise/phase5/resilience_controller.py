"""Phase 5G: Resilience Controller — state machine, checkpoint, retry, idempotency, recovery."""

from __future__ import annotations
import hashlib, json
from datetime import datetime, timezone
from collections import OrderedDict

from .resilience_types import (
    OperationalState, FailureClass, Severity, IsolationScope, RecoveryMode,
    CircuitState, StateEvent, FailureRecord, Checkpoint, RecoveryRecord,
)

# Allowed state transitions
ALLOWED_TRANSITIONS = {
    OperationalState.INITIALIZED: {OperationalState.RUNNING},
    OperationalState.RUNNING: {OperationalState.DEGRADED, OperationalState.PAUSED, OperationalState.RETRY_PENDING, OperationalState.FAILED, OperationalState.COMPLETED},
    OperationalState.DEGRADED: {OperationalState.RUNNING, OperationalState.PAUSED, OperationalState.RETRY_PENDING, OperationalState.FAILED, OperationalState.COMPLETED},
    OperationalState.PAUSED: {OperationalState.RUNNING, OperationalState.RECOVERING, OperationalState.FAILED},
    OperationalState.RETRY_PENDING: {OperationalState.RUNNING, OperationalState.RECOVERING, OperationalState.FAILED},
    OperationalState.RECOVERING: {OperationalState.RUNNING, OperationalState.DEGRADED, OperationalState.FAILED, OperationalState.COMPLETED},
    OperationalState.COMPLETED: set(),
    OperationalState.FAILED: set(),
}


class OperationalStateMachine:
    def __init__(self, mission_id="", initial=OperationalState.INITIALIZED):
        self.mission_id = mission_id
        self.state = initial
        self.history: list[StateEvent] = []

    def transition(self, new_state: str, reason="", failure_id="", checkpoint_id="", actor="system", fingerprint=""):
        if new_state not in {s.value for s in OperationalState}:
            raise ValueError(f"Invalid state: {new_state}")
        if self.state.value == new_state:
            return None
        allowed = ALLOWED_TRANSITIONS.get(self.state, set())
        if OperationalState(new_state) not in allowed:
            raise ValueError(f"Invalid transition: {self.state.value} → {new_state}")
        event = StateEvent(mission_id=self.mission_id, prior_state=self.state.value,
                          new_state=new_state, reason=reason, failure_id=failure_id,
                          checkpoint_id=checkpoint_id, actor=actor, new_fingerprint=fingerprint)
        self.state = OperationalState(new_state)
        self.history.append(event)
        return event

    def can_complete(self):
        return self.state not in (OperationalState.FAILED, OperationalState.RETRY_PENDING)


class IdempotencyManager:
    def __init__(self):
        self._keys: dict[str, str] = {}
    def execute(self, key: str, fn, *args, **kwargs):
        if key in self._keys:
            return self._keys[key], True  # already executed
        result = fn(*args, **kwargs)
        self._keys[key] = str(result)[:200]
        return result, False  # fresh execution
    def clear(self): self._keys.clear()


class CheckpointStore:
    def __init__(self):
        self._checkpoints: OrderedDict[str, Checkpoint] = OrderedDict()
    def save(self, cp: Checkpoint):
        cp.compute_hash()
        self._checkpoints[cp.checkpoint_id] = cp
    def get(self, cpid: str) -> Checkpoint | None:
        return self._checkpoints.get(cpid)
    def validate(self, cp: Checkpoint) -> bool:
        orig = cp.integrity_hash
        cp.compute_hash()
        if orig and orig != cp.integrity_hash:
            return False
        if cp.parent_checkpoint and cp.parent_checkpoint not in self._checkpoints:
            return False
        return cp.recovery_eligible
    def latest_valid(self, mission_id="") -> Checkpoint | None:
        for cp in reversed(list(self._checkpoints.values())):
            if cp.mission_id == mission_id and self.validate(cp):
                return cp
        return None
    def clear(self): self._checkpoints.clear()


class FailureInjector:
    SCENARIOS = {
        "F01-lit-timeout": FailureRecord(scenario="F01-lit-timeout", failure_class=FailureClass.TIMEOUT.value, severity=Severity.ERROR.value, source_stage="evidence_retrieval", retryable=True, isolation=IsolationScope.CONNECTOR.value, max_retries=3, expected_state=OperationalState.RETRY_PENDING.value),
        "F02-ct-rate-limit": FailureRecord(scenario="F02-ct-rate-limit", failure_class=FailureClass.RATE_LIMIT.value, severity=Severity.WARNING.value, source_stage="evidence_retrieval", retryable=True, isolation=IsolationScope.CONNECTOR.value, max_retries=3, backoff_seconds=2.0, expected_state=OperationalState.RETRY_PENDING.value),
        "F03-patent-malformed": FailureRecord(scenario="F03-patent-malformed", failure_class=FailureClass.CORRUPTION.value, severity=Severity.ERROR.value, source_stage="evidence_retrieval", retryable=False, isolation=IsolationScope.RECORD.value, expected_state=OperationalState.DEGRADED.value),
        "F04-reg-unavailable": FailureRecord(scenario="F04-reg-unavailable", failure_class=FailureClass.DEPENDENCY_UNAVAILABLE.value, severity=Severity.WARNING.value, source_stage="evidence_retrieval", retryable=True, isolation=IsolationScope.CONNECTOR.value, max_retries=2, expected_state=OperationalState.DEGRADED.value),
        "F05-com-auth-fail": FailureRecord(scenario="F05-com-auth-fail", failure_class=FailureClass.AUTHENTICATION.value, severity=Severity.CRITICAL.value, source_stage="evidence_retrieval", retryable=False, isolation=IsolationScope.CONNECTOR.value, expected_state=OperationalState.DEGRADED.value),
        "F06-partial-evidence": FailureRecord(scenario="F06-partial-evidence", failure_class=FailureClass.PARTIAL.value, severity=Severity.WARNING.value, source_stage="evidence_retrieval", retryable=True, isolation=IsolationScope.STAGE.value, max_retries=1, expected_state=OperationalState.DEGRADED.value),
        "F07-claim-construction": FailureRecord(scenario="F07-claim-construction", failure_class=FailureClass.INVALID_INPUT.value, severity=Severity.ERROR.value, source_stage="claim_mapping", retryable=False, isolation=IsolationScope.CLAIM.value, expected_state=OperationalState.DEGRADED.value),
        "F08-evidence-linkage": FailureRecord(scenario="F08-evidence-linkage", failure_class=FailureClass.INTEGRITY_FAILURE.value, severity=Severity.ERROR.value, source_stage="evidence_linkage", retryable=False, isolation=IsolationScope.CLAIM.value, expected_state=OperationalState.DEGRADED.value),
        "F09-primary-verification": FailureRecord(scenario="F09-primary-verification", failure_class=FailureClass.TRANSIENT.value, severity=Severity.ERROR.value, source_stage="verification", retryable=True, isolation=IsolationScope.CLAIM.value, max_retries=2, expected_state=OperationalState.RETRY_PENDING.value),
        "F10-independent-verifier": FailureRecord(scenario="F10-independent-verifier", failure_class=FailureClass.INTEGRITY_FAILURE.value, severity=Severity.CRITICAL.value, source_stage="verification", retryable=False, isolation=IsolationScope.CLAIM.value, expected_state=OperationalState.FAILED.value),
        "F11-adjudication": FailureRecord(scenario="F11-adjudication", failure_class=FailureClass.POLICY_VIOLATION.value, severity=Severity.CRITICAL.value, source_stage="adjudication", retryable=False, isolation=IsolationScope.CLAIM.value, expected_state=OperationalState.FAILED.value),
        "F12-calibration": FailureRecord(scenario="F12-calibration", failure_class=FailureClass.TRANSIENT.value, severity=Severity.ERROR.value, source_stage="calibration", retryable=True, isolation=IsolationScope.CLAIM.value, max_retries=2, expected_state=OperationalState.RETRY_PENDING.value),
        "F13-revalidation-agg": FailureRecord(scenario="F13-revalidation-agg", failure_class=FailureClass.PARTIAL.value, severity=Severity.WARNING.value, source_stage="revalidation", retryable=True, isolation=IsolationScope.MISSION.value, max_retries=1, expected_state=OperationalState.DEGRADED.value),
        "F14-checkpoint-corrupt": FailureRecord(scenario="F14-checkpoint-corrupt", failure_class=FailureClass.CORRUPTION.value, severity=Severity.FATAL.value, source_stage="checkpoint", retryable=False, isolation=IsolationScope.MISSION.value, expected_state=OperationalState.FAILED.value),
        "F15-report-interrupt": FailureRecord(scenario="F15-report-interrupt", failure_class=FailureClass.TRANSIENT.value, severity=Severity.ERROR.value, source_stage="reporting", retryable=True, isolation=IsolationScope.MISSION.value, max_retries=3, expected_state=OperationalState.RETRY_PENDING.value),
    }

    @classmethod
    def inject(cls, scenario_id: str, mission_id="") -> FailureRecord:
        rec = cls.SCENARIOS.get(scenario_id)
        if rec:
            rec.failure_id = f"{scenario_id}-{datetime.now(timezone.utc).strftime('%H%M%S')}"
            rec.mission_id = mission_id
            rec.timestamp = datetime.now(timezone.utc).isoformat()
        return rec

    @classmethod
    def all_scenarios(cls): return list(cls.SCENARIOS.keys())


class RecoveryPolicy:
    @staticmethod
    def determine_mode(failure: FailureRecord) -> str:
        if failure.retryable and failure.max_retries > 0:
            return RecoveryMode.REPLAY_STAGE.value
        if failure.failure_class == FailureClass.CORRUPTION.value:
            return RecoveryMode.RESUME_FROM_CHECKPOINT.value
        if failure.isolation == IsolationScope.CONNECTOR.value:
            return RecoveryMode.CONTINUE_DEGRADED.value
        if failure.severity in (Severity.CRITICAL.value, Severity.FATAL.value):
            return RecoveryMode.REQUIRE_HUMAN_REVIEW.value
        return RecoveryMode.REPLAY_STAGE.value


class ResilienceRegistry:
    def __init__(self):
        self._missions: OrderedDict[str, OperationalStateMachine] = OrderedDict()
        self._failures: OrderedDict[str, FailureRecord] = OrderedDict()
        self._recoveries: OrderedDict[str, RecoveryRecord] = OrderedDict()
        self._checkpoints = CheckpointStore()
        self._idempotency = IdempotencyManager()

    def register_mission(self, sm: OperationalStateMachine):
        self._missions[sm.mission_id] = sm

    def record_failure(self, fr: FailureRecord):
        self._failures[fr.failure_id] = fr

    def record_recovery(self, rr: RecoveryRecord):
        self._recoveries[rr.recovery_id] = rr

    def save_checkpoint(self, cp: Checkpoint):
        self._checkpoints.save(cp)

    def get_checkpoint(self, cpid: str): return self._checkpoints.get(cpid)

    def latest_valid_checkpoint(self, mission_id=""): return self._checkpoints.latest_valid(mission_id)

    def count_failures(self): return len(self._failures)
    def count_recoveries(self): return len(self._recoveries)

    def clear(self):
        self._missions.clear(); self._failures.clear(); self._recoveries.clear()
        self._checkpoints.clear(); self._idempotency.clear()
