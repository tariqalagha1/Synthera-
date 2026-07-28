"""Execution Backend ABC — abstract interface for mission execution.

Implementations:
- InProcessBackend: single-process, SQLite-backed (Phase 1-2)
- DurableBackend: multi-process worker pool (Phase 8)
"""
from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any

from synthera.shared.models.mission import MissionRequest, MissionRecord
from synthera.shared.models.job import JobContract, JobRecord, WorkerLease
from synthera.shared.models.checkpoint import CheckpointRecord
from synthera.state.schema import LifecycleStage


class ExecutionBackend(ABC):
    """Abstract execution backend.

    All implementations must be durable — state survives process restart.
    """

    @abstractmethod
    def submit_mission(self, request: MissionRequest) -> MissionRecord:
        """Submit a new mission. Idempotent on mission_id."""
        ...

    @abstractmethod
    def submit_job(self, contract: JobContract) -> JobRecord:
        """Submit a job for execution. Idempotent on idempotency_key."""
        ...

    @abstractmethod
    def acquire_lease(self, job_id: str, worker_id: str, tenant_id: str = "") -> bool:
        """Acquire a worker lease on a job. Returns True if acquired. Tenant-scoped."""
        ...

    @abstractmethod
    def create_checkpoint(self, record: CheckpointRecord) -> CheckpointRecord:
        """Persist an execution checkpoint."""
        ...

    @abstractmethod
    def get_latest_checkpoint(self, mission_id: str) -> CheckpointRecord | None:
        """Retrieve the latest checkpoint for a mission."""
        ...

    @abstractmethod
    def transition_state(
        self, mission_id: str, target: LifecycleStage
    ) -> MissionRecord:
        """Transition a mission to a new state."""
        ...

    @abstractmethod
    def recover_abandoned_jobs(self) -> list[JobRecord]:
        """Find and recover jobs with expired leases."""
        ...

    @abstractmethod
    def get_mission(self, mission_id: str, tenant_id: str = "") -> MissionRecord | None:
        """Retrieve a mission by ID. Tenant-scoped when tenant_id provided."""
        ...

    @abstractmethod
    def get_job(self, job_id: str, tenant_id: str = "") -> JobRecord | None:
        """Retrieve a job by ID. Tenant-scoped when tenant_id provided."""
        ...
