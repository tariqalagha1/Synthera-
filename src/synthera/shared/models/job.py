"""Canonical Job contracts — native Pydantic models.

Single authority for job identity, contract, record, and worker lease.
"""
from __future__ import annotations
from datetime import datetime, timezone
from uuid import uuid4

from pydantic import BaseModel, Field

from synthera.shared.models.common_enums import JobState


class JobContract(BaseModel):
    """Immutable job definition submitted to the runtime."""
    schema_version: str = Field(default="1.0", frozen=True)
    job_id: str = Field(default_factory=lambda: str(uuid4()))
    mission_id: str
    tenant_id: str
    job_type: str  # ACQUISITION, MINING, EVIDENCE, FINDING, REPORT, etc.
    dependencies: list[str] = Field(default_factory=list)  # job_ids that must complete first
    params: dict = Field(default_factory=dict)
    max_attempts: int = 3
    idempotency_key: str = ""


class JobRecord(BaseModel):
    """Durable job state record.

    Persisted to SQLite jobs table. Survives process restart.
    """
    schema_version: str = Field(default="1.0", frozen=True)
    job_id: str
    mission_id: str
    job_type: str
    state: JobState = JobState.PENDING
    lease_owner: str = ""
    lease_expires_at: str = ""
    attempts: int = 0
    max_attempts: int = 3
    checkpoint_ref: str = ""
    result_ref: str = ""
    error_json: str = "{}"
    idempotency_key: str = ""
    created_at: str = ""
    updated_at: str = ""


class WorkerLease(BaseModel):
    """Worker lease record for job ownership."""
    worker_id: str
    job_id: str
    mission_id: str
    lease_expires_at: str
    heartbeat_at: str = ""
    acquired_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
