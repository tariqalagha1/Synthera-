"""Atomic Job Claimer — SQLite optimistic concurrency for worker leases.

Implements atomic job claiming via SQLite UPDATE WHERE with state versioning.
Two workers racing for the same job: only one succeeds. Stale workers are fenced.

Uses RuntimeStore.db_path for direct SQLite access.
Zero legacy workspace imports. Native to synthera.execution.
"""

from __future__ import annotations
import sqlite3
from datetime import datetime, timezone, timedelta
from uuid import uuid4

from synthera.execution.runtime_store import RuntimeStore
from synthera.execution.worker_protocol import (
    WorkerIdentity, LeaseToken, JobClaim, ExecutionResult,
)


class JobClaimer:
    """Atomic job claiming via SQLite UPDATE WHERE with state versioning.

    Two workers attempting claim_job() for the same job_id:
    - UPDATE matches 1 row for first worker → success
    - UPDATE matches 0 rows for second → rejected (state no longer QUEUED)

    Lease expiry: workers call heartbeat() to renew. Expired leases are
    reclaimable via claim_job(preempt_expired=True).
    """

    DEFAULT_LEASE_SECONDS = 30
    DEFAULT_HEARTBEAT_SECONDS = 10

    def __init__(self, store: RuntimeStore, lease_seconds: int = 30):
        self._store = store
        self._db_path = store.db_path
        self._lease_seconds = lease_seconds
        self._heartbeat_seconds = max(5, lease_seconds // 3)
        # Ensure WAL mode on the DB for concurrent access
        conn = sqlite3.connect(self._db_path)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.close()

    def _now(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def _expires(self) -> str:
        return (datetime.now(timezone.utc) + timedelta(seconds=self._lease_seconds)).isoformat()

    # ── Atomic Job Claiming ──

    def claim_job(
        self,
        job_id: str,
        worker: WorkerIdentity,
        preempt_expired: bool = True,
    ) -> JobClaim:
        """Atomically claim a job.

        Only one worker can claim a QUEUED job. Expired leases are reclaimable.

        Returns JobClaim with success=True only if we acquired the lease.
        """
        now_str = self._now()
        expires_str = self._expires()
        token = str(uuid4())

        conn = sqlite3.connect(self._db_path)
        try:
            with conn:
                # Attempt 1: claim a QUEUED job
                cursor = conn.execute(
                    """UPDATE jobs SET
                        state = 'CLAIMED',
                        lease_owner = ?,
                        lease_token = ?,
                        lease_expires_at = ?,
                        updated_at = ?
                    WHERE job_id = ? AND state = 'QUEUED'""",
                    (worker.worker_id, token, expires_str, now_str, job_id),
                )
                if cursor.rowcount > 0:
                    lease = LeaseToken(
                        job_id=job_id, worker_id=worker.worker_id,
                        token=token, acquired_at=now_str,
                        expires_at=expires_str, heartbeat_at=now_str,
                    )
                    return JobClaim(success=True, job_id=job_id, lease_token=lease)

                # Attempt 2: preempt expired lease (any worker-owned state)
                if preempt_expired:
                    cursor = conn.execute(
                        """UPDATE jobs SET
                            state = 'CLAIMED',
                            lease_owner = ?,
                            lease_token = ?,
                            lease_expires_at = ?,
                            updated_at = ?
                        WHERE job_id = ?
                          AND state IN ('CLAIMED', 'EXECUTING', 'CHECKPOINTED')
                          AND lease_expires_at < ?
                          AND lease_expires_at != ''""",
                        (worker.worker_id, token, expires_str, now_str,
                         job_id, now_str),
                    )
                    if cursor.rowcount > 0:
                        lease = LeaseToken(
                            job_id=job_id, worker_id=worker.worker_id,
                            token=token, acquired_at=now_str,
                            expires_at=expires_str, heartbeat_at=now_str,
                        )
                        return JobClaim(
                            success=True, job_id=job_id,
                            lease_token=lease,
                            preempted_worker="(expired lease)",
                        )

                # Not claimable — report current state
                row = conn.execute(
                    "SELECT state, lease_owner FROM jobs WHERE job_id = ?",
                    (job_id,),
                ).fetchone()
                if row is None:
                    return JobClaim(success=False, error="Job not found")
                return JobClaim(
                    success=False,
                    error=f"Job state={row[0]}, owned by {row[1] or 'none'}",
                )
        finally:
            conn.close()

    # ── Lease Renewal ──

    def heartbeat(self, lease: LeaseToken) -> bool:
        """Renew a lease. Succeeds only if worker still holds the lease.

        Atomic UPDATE checks lease_owner AND lease_token match.
        Stale workers (expired/reassigned) get False.
        """
        now_str = self._now()
        expires_str = self._expires()

        conn = sqlite3.connect(self._db_path)
        try:
            with conn:
                cursor = conn.execute(
                    """UPDATE jobs SET
                        lease_expires_at = ?,
                        updated_at = ?
                    WHERE job_id = ?
                      AND lease_owner = ?
                      AND lease_token = ?""",
                    (expires_str, now_str, lease.job_id,
                     lease.worker_id, lease.token),
                )
                if cursor.rowcount > 0:
                    lease.expires_at = expires_str
                    lease.heartbeat_at = now_str
                    return True
                return False
        finally:
            conn.close()

    # ── Result Submission ──

    def submit_result(self, result: ExecutionResult) -> bool:
        """Submit execution result. Only succeeds if lease is valid.

        Stale workers (lease reassigned to another worker) cannot submit.
        """
        now_str = self._now()

        conn = sqlite3.connect(self._db_path)
        try:
            with conn:
                cursor = conn.execute(
                    """UPDATE jobs SET
                        state = ?,
                        result_ref = ?,
                        updated_at = ?
                    WHERE job_id = ?
                      AND lease_owner = ?
                      AND lease_token = ?""",
                    (result.status, now_str, now_str,
                     result.job_id, result.worker_id, result.lease_token),
                )
                return cursor.rowcount > 0
        finally:
            conn.close()

    # ── Expired Lease Detection ──

    def find_expired_leases(self) -> list[dict]:
        """Find all jobs with expired leases for recovery."""
        now_str = self._now()
        conn = sqlite3.connect(self._db_path)
        try:
            rows = conn.execute(
                """SELECT job_id, mission_id, tenant_id, lease_owner,
                   lease_expires_at, state
                FROM jobs
                WHERE state IN ('CLAIMED', 'EXECUTING', 'CHECKPOINTED')
                  AND lease_expires_at < ?
                  AND lease_expires_at != ''""",
                (now_str,),
            ).fetchall()
            return [
                {
                    "job_id": r[0], "mission_id": r[1], "tenant_id": r[2],
                    "lease_owner": r[3], "lease_expires_at": r[4], "state": r[5],
                }
                for r in rows
            ]
        finally:
            conn.close()
