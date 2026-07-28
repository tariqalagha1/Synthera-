"""In-Process Execution Backend — SQLite-backed, single-process.

Implements ExecutionBackend using RuntimeStore. Suitable for Phase 1-2
deployment. Multi-process worker pool deferred to Phase 8.
"""
from __future__ import annotations
import json
from typing import Any

from synthera.execution.backend import ExecutionBackend
from synthera.execution.runtime_store import (
    RuntimeStore,
    InvalidTransitionError,
    OptimisticLockError,
)
from synthera.shared.models.mission import MissionRequest, MissionRecord
from synthera.shared.models.job import JobContract, JobRecord, WorkerLease
from synthera.shared.models.checkpoint import CheckpointRecord
from synthera.shared.models.common_enums import MissionState, JobState
from synthera.state.schema import LifecycleStage
from synthera.state.state_machine import validate_transition


class InProcessBackend(ExecutionBackend):
    """Single-process execution backed by SQLite RuntimeStore."""

    def __init__(self, db_path: str = ":memory:"):
        self._store = RuntimeStore(db_path)

    # ── Mission ──────────────────────────────────────────────────────

    def submit_mission(self, request: MissionRequest) -> MissionRecord:
        import hashlib
        request_hash = hashlib.sha256(
            request.model_dump_json().encode()
        ).hexdigest()

        rec = self._store.insert_mission(
            mission_id=request.mission_id,
            tenant_id=request.tenant_id,
            title=request.title,
            mission_class=request.mission_class,
            request_hash=request_hash,
        )
        return _mission_record_from_dict(rec)

    def get_mission(self, mission_id: str, tenant_id: str = "") -> MissionRecord | None:
        rec = self._store.get_mission(mission_id, tenant_id)
        return _mission_record_from_dict(rec) if rec else None

    def transition_state(
        self, mission_id: str, target: LifecycleStage
    ) -> MissionRecord:
        current = self.get_mission(mission_id)
        if current is None:
            raise InvalidTransitionError(f"Mission {mission_id} not found")

        current_stage = LifecycleStage(current.state)
        if not validate_transition(current_stage, target):
            raise InvalidTransitionError(
                f"Cannot transition from {current_stage.value} to {target.value}"
            )

        rec = self._store.update_mission_state(
            mission_id=mission_id,
            new_state=target.value,
            expected_version=current.state_version,
        )
        return _mission_record_from_dict(rec)

    # ── Job ──────────────────────────────────────────────────────────

    def submit_job(self, contract: JobContract) -> JobRecord:
        rec = self._store.insert_job(
            job_id=contract.job_id,
            mission_id=contract.mission_id,
            tenant_id=contract.tenant_id,
            job_type=contract.job_type,
            max_attempts=contract.max_attempts,
            idempotency_key=contract.idempotency_key,
        )
        return _job_record_from_dict(rec)

    def get_job(self, job_id: str, tenant_id: str = "") -> JobRecord | None:
        rec = self._store.get_job(job_id, tenant_id)
        return _job_record_from_dict(rec) if rec else None

    def acquire_lease(self, job_id: str, worker_id: str, tenant_id: str = "") -> bool:
        return self._store.acquire_job_lease(job_id, worker_id, tenant_id)

    # ── Checkpoint ───────────────────────────────────────────────────

    def create_checkpoint(self, record: CheckpointRecord) -> CheckpointRecord:
        rec = self._store.insert_checkpoint(
            mission_id=record.mission_id,
            job_id=record.job_id,
            sequence=record.sequence,
            state_blob=record.state_blob,
            parent_checkpoint_id=record.parent_checkpoint_id,
        )
        return CheckpointRecord(
            checkpoint_id=rec["checkpoint_id"],
            mission_id=rec["mission_id"],
            job_id=rec["job_id"],
            sequence=rec["sequence"],
            state_blob=rec["state_blob"],
            state_hash=rec["state_hash"],
            parent_checkpoint_id=rec["parent_checkpoint_id"],
            runtime_version=rec.get("runtime_version", ""),
            created_at=rec["created_at"],
        )

    def get_latest_checkpoint(self, mission_id: str) -> CheckpointRecord | None:
        rec = self._store.get_latest_checkpoint(mission_id)
        if rec is None:
            return None
        return CheckpointRecord(
            checkpoint_id=rec["checkpoint_id"],
            mission_id=rec["mission_id"],
            job_id=rec["job_id"],
            sequence=rec["sequence"],
            state_blob=rec["state_blob"],
            state_hash=rec["state_hash"],
            parent_checkpoint_id=rec["parent_checkpoint_id"],
            runtime_version=rec.get("runtime_version", ""),
            created_at=rec["created_at"],
        )

    # ── Recovery ─────────────────────────────────────────────────────

    def recover_abandoned_jobs(self) -> list[JobRecord]:
        jobs = self._store.recover_abandoned_jobs()
        return [_job_record_from_dict(j) for j in jobs]

    # ── Audit ────────────────────────────────────────────────────────

    def verify_audit_chain(self) -> bool:
        return self._store.verify_audit_chain()

    # ── Evidence / Votes / Reports (delegated) ───────────────────────

    def insert_evidence(
        self, tenant_id: str, mission_id: str, evidence_id: str,
        source_uri: str, content_hash: str,
        normalized_content: str = "", provenance: dict | None = None,
    ) -> dict:
        return self._store.insert_evidence(
            tenant_id, mission_id, evidence_id, source_uri,
            content_hash, normalized_content, provenance,
        )

    def insert_vote(
        self, mission_id: str, role: str, vote: str,
        rationale: str = "", confidence: str = "",
    ) -> dict:
        return self._store.insert_vote(mission_id, role, vote, rationale, confidence)

    def insert_report(
        self, mission_id: str, tenant_id: str, report_type: str, content: dict,
    ) -> dict:
        return self._store.insert_report(mission_id, tenant_id, report_type, content)

    # ── Lifecycle ────────────────────────────────────────────────────

    def close(self):
        self._store.close()


# ── Helpers ─────────────────────────────────────────────────────────

def _mission_record_from_dict(d: dict) -> MissionRecord:
    return MissionRecord(
        mission_id=d["mission_id"],
        tenant_id=d["tenant_id"],
        request_hash=d["request_hash"],
        state=d["state"],
        state_version=d["state_version"],
        authorization=d.get("authorization", ""),
        retry_count=d.get("retry_count", 0),
        created_at=d.get("created_at", ""),
        updated_at=d.get("updated_at", ""),
        completed_at=d.get("completed_at", ""),
        result_ref=d.get("result_ref", ""),
    )


def _job_record_from_dict(d: dict) -> JobRecord:
    return JobRecord(
        job_id=d["job_id"],
        mission_id=d["mission_id"],
        job_type=d["job_type"],
        state=d["state"],
        lease_owner=d.get("lease_owner", ""),
        lease_expires_at=d.get("lease_expires_at", ""),
        attempts=d.get("attempts", 0),
        max_attempts=d.get("max_attempts", 3),
        checkpoint_ref=d.get("checkpoint_ref", ""),
        result_ref=d.get("result_ref", ""),
        error_json=d.get("error_json", "{}"),
        idempotency_key=d.get("idempotency_key") or "",
        created_at=d.get("created_at", ""),
        updated_at=d.get("updated_at", ""),
    )
