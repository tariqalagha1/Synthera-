"""Authoritative Lifecycle Fencing + Completion Validation — Phases 7 & 8.

LifecycleFencer: Single authority for ALL mission and job state mutations.
No code path may bypass this gate.

CompletionValidator: Verifies all gates before COMPLETED is allowed.
Zero legacy workspace imports. Native to synthera.execution.
"""

from __future__ import annotations
import sqlite3
from datetime import datetime, timezone
from enum import Enum

from synthera.execution.runtime_store import RuntimeStore
from synthera.state.schema import LifecycleStage
from synthera.state.state_machine import ALLOWED_TRANSITIONS
from synthera.execution.worker_protocol import JobState


class FenceDecision(str, Enum):
    ALLOWED = "ALLOWED"
    REJECTED = "REJECTED"
    REQUIRES_VALIDATION = "REQUIRES_VALIDATION"


TERMINAL_JOB_STATES = {
    JobState.COMPLETED, JobState.FAILED, JobState.CANCELLED,
    JobState.TIMED_OUT, JobState.FAILED_RETRYABLE,
}

TERMINAL_MISSION_STATES = {
    LifecycleStage.COMPLETE, LifecycleStage.COMPLETED,
    LifecycleStage.KILL, LifecycleStage.FAILED_FINAL,
    LifecycleStage.CANCELLED, LifecycleStage.TIMED_OUT,
}


class LifecycleFencer:
    """Authority for all mission and job state mutations.

    Every state change must pass through this gate.
    Direct assignment bypassing this class is a Wave 2 violation.
    """

    def __init__(self, store: RuntimeStore):
        self._store = store

    def can_transition_mission(
        self, mission_id: str, tenant_id: str, target_state: LifecycleStage,
    ) -> FenceDecision:
        """Check if a mission transition is allowed by the state machine."""
        mission = self._store.get_mission(mission_id, tenant_id)
        if mission is None:
            return FenceDecision.REJECTED

        current = mission.get("state", "")
        if current not in ALLOWED_TRANSITIONS:
            return FenceDecision.REJECTED

        allowed = ALLOWED_TRANSITIONS.get(current, set())
        if target_state.value not in allowed:
            return FenceDecision.REJECTED

        if current in {s.value for s in TERMINAL_MISSION_STATES}:
            return FenceDecision.REJECTED

        return FenceDecision.ALLOWED

    def transition_mission(
        self, mission_id: str, tenant_id: str, target_state: LifecycleStage,
    ) -> bool:
        """Execute a validated mission transition."""
        if self.can_transition_mission(mission_id, tenant_id, target_state) != FenceDecision.ALLOWED:
            return False

        mission = self._store.get_mission(mission_id, tenant_id)
        version = mission.get("state_version", 1)
        result = self._store.update_mission_state(
            mission_id, target_state.value, expected_version=version,
        )
        return isinstance(result, dict) and result.get("state") == target_state.value

    def can_transition_job(
        self, job_id: str, tenant_id: str, target_state: JobState,
    ) -> FenceDecision:
        """Check if a job transition is allowed."""
        job = self._store.get_job(job_id, tenant_id)
        if job is None:
            return FenceDecision.REJECTED

        current = job.get("state", "")
        if current in {s.value for s in TERMINAL_JOB_STATES}:
            return FenceDecision.REJECTED

        if target_state == JobState.COMPLETED:
            return FenceDecision.REQUIRES_VALIDATION

        return FenceDecision.ALLOWED


class CompletionValidator:
    """Validates all gates before allowing mission completion."""

    def __init__(self, store: RuntimeStore):
        self._store = store
        self._db_path = store.db_path

    def validate(self, mission_id: str, tenant_id: str) -> tuple[bool, str]:
        """Run all completion gates. Returns (is_valid, reason)."""
        mission = self._store.get_mission(mission_id, tenant_id)
        if mission is None:
            return False, "Mission not found"

        # Gate: No active worker leases
        active = self._active_leases(mission_id)
        if active:
            return False, f"{len(active)} active leases: {[a['job_id'] for a in active[:3]]}"

        # Gate: All jobs terminal
        jobs = self._mission_jobs(mission_id)
        terminal_vals = {s.value for s in TERMINAL_JOB_STATES}
        non_terminal = [j for j in jobs if j["state"] not in terminal_vals]
        if non_terminal:
            return False, f"{len(non_terminal)} non-terminal jobs: {[(j['job_id'], j['state']) for j in non_terminal[:5]]}"

        # Gate: Completed jobs have checkpoint_ref
        for j in jobs:
            if j["state"] == JobState.COMPLETED.value and not j.get("checkpoint_ref"):
                return False, f"Job {j['job_id']} completed without checkpoint_ref"

        # Gate: Tenant consistency
        for j in jobs:
            if j.get("tenant_id") != tenant_id:
                return False, f"Cross-tenant: job {j['job_id']}"

        # Gate: Audit chain
        if not self._store.verify_audit_chain():
            return False, "Audit chain broken"

        return True, "All gates passed"

    def complete(self, mission_id: str, tenant_id: str) -> tuple[bool, str]:
        """Validate and complete a mission. Only succeeds if all gates pass."""
        valid, reason = self.validate(mission_id, tenant_id)
        if not valid:
            return False, reason

        mission = self._store.get_mission(mission_id, tenant_id)
        version = mission.get("state_version", 1)
        result = self._store.update_mission_state(
            mission_id, "COMPLETED", expected_version=version,
        )
        ok = isinstance(result, dict) and result.get("state") == "COMPLETED"
        return (True, "Mission completed") if ok else (False, "State update failed")

    def _active_leases(self, mission_id: str) -> list[dict]:
        conn = sqlite3.connect(self._db_path)
        try:
            now = datetime.now(timezone.utc).isoformat()
            return [
                {"job_id": r[0], "lease_owner": r[1], "state": r[4]}
                for r in conn.execute(
                    """SELECT job_id, lease_owner, lease_token, lease_expires_at, state
                       FROM jobs WHERE mission_id = ?
                       AND state IN ('CLAIMED','EXECUTING','CHECKPOINTED')
                       AND (lease_expires_at='' OR lease_expires_at > ?)""",
                    (mission_id, now),
                ).fetchall()
            ]
        finally:
            conn.close()

    def _mission_jobs(self, mission_id: str) -> list[dict]:
        conn = sqlite3.connect(self._db_path)
        try:
            return [
                {"job_id": r[0], "mission_id": r[1], "tenant_id": r[2],
                 "state": r[3], "checkpoint_ref": r[5]}
                for r in conn.execute(
                    "SELECT job_id, mission_id, tenant_id, state, lease_owner, checkpoint_ref, error_json FROM jobs WHERE mission_id=?",
                    (mission_id,),
                ).fetchall()
            ]
        finally:
            conn.close()
