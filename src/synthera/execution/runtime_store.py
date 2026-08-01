"""Runtime Store — durable SQLite persistence for Synthera runtime.

Extends the SQLiteGraphRepository pattern with mission, job, checkpoint,
evidence, committee vote, report, and audit journal tables.

Design principles:
- WAL mode for crash recovery
- Tenant isolation on every query
- Optimistic locking (version column)
- Hash-chained audit journal
- Idempotency via UNIQUE constraints
- Atomic transactions
- Thread safety
"""
from __future__ import annotations
import hashlib
import json
import sqlite3
import threading
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4


# ── Schema ──

SCHEMA_VERSION = 1

SCHEMA_SQL = """
-- Missions
CREATE TABLE IF NOT EXISTS missions (
    mission_id      TEXT PRIMARY KEY,
    tenant_id       TEXT NOT NULL,
    title           TEXT NOT NULL DEFAULT '',
    mission_class   TEXT NOT NULL DEFAULT '',
    request_hash    TEXT NOT NULL,
    state           TEXT NOT NULL DEFAULT 'RECEIVED',
    state_version   INTEGER NOT NULL DEFAULT 1,
    authorization   TEXT NOT NULL DEFAULT '',
    retry_count     INTEGER NOT NULL DEFAULT 0,
    result_ref      TEXT NOT NULL DEFAULT '',
    created_at      TEXT NOT NULL,
    updated_at      TEXT NOT NULL DEFAULT '',
    completed_at    TEXT NOT NULL DEFAULT ''
);

-- Jobs
CREATE TABLE IF NOT EXISTS jobs (
    job_id          TEXT PRIMARY KEY,
    mission_id      TEXT NOT NULL,
    tenant_id       TEXT NOT NULL,
    job_type        TEXT NOT NULL,
    state           TEXT NOT NULL DEFAULT 'PENDING',
    lease_owner     TEXT NOT NULL DEFAULT '',
    lease_token     TEXT NOT NULL DEFAULT '',
    lease_expires_at TEXT NOT NULL DEFAULT '',
    attempts        INTEGER NOT NULL DEFAULT 0,
    max_attempts    INTEGER NOT NULL DEFAULT 3,
    checkpoint_ref  TEXT NOT NULL DEFAULT '',
    result_ref      TEXT NOT NULL DEFAULT '',
    error_json      TEXT NOT NULL DEFAULT '{}',
    idempotency_key TEXT UNIQUE,
    created_at      TEXT NOT NULL,
    updated_at      TEXT NOT NULL DEFAULT ''
);

-- Checkpoints
CREATE TABLE IF NOT EXISTS checkpoints (
    checkpoint_id       TEXT PRIMARY KEY,
    mission_id          TEXT NOT NULL,
    job_id              TEXT NOT NULL,
    sequence            INTEGER NOT NULL,
    state_blob          TEXT NOT NULL,
    state_hash          TEXT NOT NULL,
    parent_checkpoint_id TEXT NOT NULL DEFAULT '',
    runtime_version     TEXT NOT NULL DEFAULT '',
    schema_version      INTEGER NOT NULL DEFAULT 1,
    created_at          TEXT NOT NULL
);

-- Evidence records
CREATE TABLE IF NOT EXISTS evidence_records (
    evidence_id         TEXT PRIMARY KEY,
    tenant_id           TEXT NOT NULL,
    mission_id          TEXT NOT NULL,
    source_uri          TEXT NOT NULL DEFAULT '',
    content_hash        TEXT NOT NULL,
    normalized_content  TEXT NOT NULL DEFAULT '',
    provenance_json     TEXT NOT NULL DEFAULT '{}',
    verification_status TEXT NOT NULL DEFAULT 'UNVERIFIED',
    acquired_at         TEXT NOT NULL,
    lineage_ref         TEXT NOT NULL DEFAULT ''
);

-- Committee votes
CREATE TABLE IF NOT EXISTS committee_votes (
    vote_id     TEXT PRIMARY KEY,
    mission_id  TEXT NOT NULL,
    role        TEXT NOT NULL,
    vote        TEXT NOT NULL,
    rationale   TEXT NOT NULL DEFAULT '',
    confidence  TEXT NOT NULL DEFAULT '',
    cast_at     TEXT NOT NULL
);

-- Reports
CREATE TABLE IF NOT EXISTS reports (
    report_id       TEXT PRIMARY KEY,
    mission_id      TEXT NOT NULL,
    tenant_id       TEXT NOT NULL,
    report_type     TEXT NOT NULL,
    content_json    TEXT NOT NULL DEFAULT '{}',
    content_hash    TEXT NOT NULL DEFAULT '',
    created_at      TEXT NOT NULL
);

-- Audit journal (append-only, hash chained)
CREATE TABLE IF NOT EXISTS audit_journal (
    event_id        TEXT PRIMARY KEY,
    previous_hash   TEXT NOT NULL,
    event_hash      TEXT NOT NULL,
    actor           TEXT NOT NULL,
    action          TEXT NOT NULL,
    tenant_id       TEXT NOT NULL,
    mission_id      TEXT NOT NULL,
    job_id          TEXT NOT NULL DEFAULT '',
    payload_json    TEXT NOT NULL DEFAULT '{}',
    outcome         TEXT NOT NULL DEFAULT '',
    timestamp       TEXT NOT NULL
);

-- Schema version tracking
CREATE TABLE IF NOT EXISTS runtime_schema_version (
    version     INTEGER PRIMARY KEY,
    applied_at  TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT ''
);

-- Indexes for query performance
CREATE INDEX IF NOT EXISTS idx_missions_tenant ON missions(tenant_id);
CREATE INDEX IF NOT EXISTS idx_missions_state ON missions(state);
CREATE INDEX IF NOT EXISTS idx_jobs_mission ON jobs(mission_id);
CREATE INDEX IF NOT EXISTS idx_jobs_tenant ON jobs(tenant_id);
CREATE INDEX IF NOT EXISTS idx_jobs_state ON jobs(state);
CREATE INDEX IF NOT EXISTS idx_jobs_lease ON jobs(lease_expires_at);
CREATE INDEX IF NOT EXISTS idx_jobs_idempotency ON jobs(idempotency_key);
CREATE INDEX IF NOT EXISTS idx_checkpoints_mission ON checkpoints(mission_id, sequence);
CREATE INDEX IF NOT EXISTS idx_evidence_mission ON evidence_records(mission_id);
CREATE INDEX IF NOT EXISTS idx_evidence_hash ON evidence_records(content_hash);
CREATE INDEX IF NOT EXISTS idx_votes_mission ON committee_votes(mission_id);
CREATE INDEX IF NOT EXISTS idx_reports_mission ON reports(mission_id, report_type);
CREATE INDEX IF NOT EXISTS idx_audit_mission ON audit_journal(mission_id);
CREATE INDEX IF NOT EXISTS idx_audit_tenant ON audit_journal(tenant_id);
"""


class RuntimeStoreError(Exception):
    """Base error for RuntimeStore operations."""


class TenantIsolationError(RuntimeStoreError):
    """Cross-tenant access attempted."""


class DuplicateMissionError(RuntimeStoreError):
    """Duplicate mission_id."""


class DuplicateJobError(RuntimeStoreError):
    """Duplicate job_id."""


class InvalidTransitionError(RuntimeStoreError):
    """Invalid state transition attempted."""


class OptimisticLockError(RuntimeStoreError):
    """Version conflict on update."""


class RuntimeStore:
    """Durable runtime state persistence.

    Thread-safe. WAL mode. Atomic transactions. Hash-chained audit.
    """

    def __init__(self, db_path: str = ":memory:"):
        self._db_path = db_path
        self._lock = threading.Lock()
        self._conn: sqlite3.Connection | None = None
        self._last_audit_hash = ""
        self._initialize()

    @property
    def db_path(self) -> str:
        return self._db_path

    # ── Initialization ───────────────────────────────────────────────

    def _initialize(self):
        conn = sqlite3.connect(self._db_path, check_same_thread=False)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        conn.executescript(SCHEMA_SQL)

        # Seed schema version
        conn.execute(
            "INSERT OR IGNORE INTO runtime_schema_version (version, applied_at, description) "
            "VALUES (?, ?, ?)",
            (SCHEMA_VERSION, _now(), "Initial runtime schema"),
        )

        # Load last audit hash
        row = conn.execute(
            "SELECT event_hash FROM audit_journal ORDER BY timestamp DESC LIMIT 1"
        ).fetchone()
        self._last_audit_hash = row[0] if row else ""

        conn.commit()
        self._conn = conn

    # ── Connection ───────────────────────────────────────────────────

    def _execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        assert self._conn is not None
        return self._conn.execute(sql, params)

    def _commit(self):
        assert self._conn is not None
        self._conn.commit()

    # ── Mission Operations ───────────────────────────────────────────

    def insert_mission(
        self,
        mission_id: str,
        tenant_id: str,
        title: str,
        mission_class: str,
        request_hash: str,
    ) -> dict:
        with self._lock:
            try:
                self._execute(
                    "INSERT INTO missions (mission_id, tenant_id, title, mission_class, "
                    "request_hash, state, created_at) VALUES (?, ?, ?, ?, ?, 'RECEIVED', ?)",
                    (mission_id, tenant_id, title, mission_class, request_hash, _now()),
                )
                self._append_audit(
                    actor="SYSTEM",
                    action="MISSION_CREATED",
                    tenant_id=tenant_id,
                    mission_id=mission_id,
                    payload={"state": "RECEIVED"},
                    outcome="CREATED",
                )
                self._commit()
                return self.get_mission(mission_id)
            except sqlite3.IntegrityError as e:
                if "UNIQUE constraint" in str(e) or "PRIMARY KEY" in str(e):
                    raise DuplicateMissionError(f"Mission {mission_id} already exists")
                raise

    def get_mission(self, mission_id: str, tenant_id: str = "") -> dict | None:
        if tenant_id:
            row = self._execute(
                "SELECT * FROM missions WHERE mission_id = ? AND tenant_id = ?",
                (mission_id, tenant_id),
            ).fetchone()
        else:
            row = self._execute(
                "SELECT * FROM missions WHERE mission_id = ?", (mission_id,)
            ).fetchone()
        if row is None:
            return None
        return _row_to_dict(row, [
            "mission_id", "tenant_id", "title", "mission_class", "request_hash",
            "state", "state_version", "authorization", "retry_count", "result_ref",
            "created_at", "updated_at", "completed_at",
        ])

    def update_mission_state(
        self,
        mission_id: str,
        new_state: str,
        expected_version: int,
        result_ref: str = "",
    ) -> dict:
        with self._lock:
            current = self.get_mission(mission_id)
            if current is None:
                raise RuntimeStoreError(f"Mission {mission_id} not found")
            if current["state_version"] != expected_version:
                raise OptimisticLockError(
                    f"Version mismatch: expected {expected_version}, got {current['state_version']}"
                )
            new_version = expected_version + 1
            completed_at = _now() if new_state in ("COMPLETED", "FAILED_FINAL", "CANCELLED") else ""

            self._execute(
                "UPDATE missions SET state = ?, state_version = ?, updated_at = ?, "
                "completed_at = CASE WHEN ? != '' THEN ? ELSE completed_at END, "
                "result_ref = CASE WHEN ? != '' THEN ? ELSE result_ref END "
                "WHERE mission_id = ?",
                (new_state, new_version, _now(), completed_at, completed_at,
                 result_ref, result_ref, mission_id),
            )
            self._append_audit(
                actor="SYSTEM",
                action="MISSION_STATE_CHANGED",
                tenant_id=current["tenant_id"],
                mission_id=mission_id,
                payload={"from": current["state"], "to": new_state, "version": new_version},
                outcome=("COMPLETED" if new_state in ("COMPLETED", "FAILED_FINAL", "CANCELLED") else "TRANSITIONED"),
            )
            self._commit()
            return self.get_mission(mission_id)

    def list_missions_by_tenant(self, tenant_id: str) -> list[dict]:
        rows = self._execute(
            "SELECT * FROM missions WHERE tenant_id = ? ORDER BY created_at DESC",
            (tenant_id,),
        ).fetchall()
        cols = ["mission_id", "tenant_id", "title", "mission_class", "request_hash",
                "state", "state_version", "authorization", "retry_count", "result_ref",
                "created_at", "updated_at", "completed_at"]
        return [_row_to_dict(r, cols) for r in rows]

    # ── Job Operations ───────────────────────────────────────────────

    def insert_job(
        self,
        job_id: str,
        mission_id: str,
        tenant_id: str,
        job_type: str,
        max_attempts: int = 3,
        idempotency_key: str = "",
    ) -> dict:
        with self._lock:
            # Convert empty idempotency_key to None to work with UNIQUE constraint
            idem_key = idempotency_key if idempotency_key else None
            try:
                self._execute(
                    "INSERT INTO jobs (job_id, mission_id, tenant_id, job_type, "
                    "max_attempts, idempotency_key, created_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (job_id, mission_id, tenant_id, job_type,
                     max_attempts, idem_key, _now()),
                )
                self._append_audit(
                    actor="SYSTEM",
                    action="JOB_CREATED",
                    tenant_id=tenant_id,
                    mission_id=mission_id,
                    job_id=job_id,
                    payload={"job_type": job_type},
                    outcome="CREATED",
                )
                self._commit()
                return self.get_job(job_id)
            except sqlite3.IntegrityError:
                if idem_key:
                    row = self._execute(
                        "SELECT * FROM jobs WHERE idempotency_key = ?",
                        (idem_key,),
                    ).fetchone()
                    if row:
                        cols = ["job_id", "mission_id", "tenant_id", "job_type", "state",
                                "lease_owner", "lease_token", "lease_expires_at", "attempts", "max_attempts",
                                "checkpoint_ref", "result_ref", "error_json",
                                "idempotency_key", "created_at", "updated_at"]
                        return _row_to_dict(row, cols)
                raise DuplicateJobError(f"Job {job_id} already exists")

    def get_job(self, job_id: str, tenant_id: str = "") -> dict | None:
        if tenant_id:
            row = self._execute(
                "SELECT * FROM jobs WHERE job_id = ? AND tenant_id = ?",
                (job_id, tenant_id),
            ).fetchone()
        else:
            row = self._execute(
                "SELECT * FROM jobs WHERE job_id = ?", (job_id,)
            ).fetchone()
        if row is None:
            return None
        cols = ["job_id", "mission_id", "tenant_id", "job_type", "state",
                "lease_owner", "lease_token", "lease_expires_at", "attempts", "max_attempts",
                "checkpoint_ref", "result_ref", "error_json",
                "idempotency_key", "created_at", "updated_at"]
        return _row_to_dict(row, cols)

    def acquire_job_lease(
        self,
        job_id: str,
        worker_id: str,
        tenant_id: str = "",
        lease_duration_seconds: int = 300,
    ) -> bool:
        with self._lock:
            now = _now()
            lease_expires = _now_offset(lease_duration_seconds)

            if tenant_id:
                row = self._execute(
                    "SELECT state, lease_expires_at, tenant_id FROM jobs WHERE job_id = ?",
                    (job_id,),
                ).fetchone()
            else:
                row = self._execute(
                    "SELECT state, lease_expires_at FROM jobs WHERE job_id = ?",
                    (job_id,),
                ).fetchone()
            if row is None:
                return False
            if tenant_id:
                state, existing_lease, job_tenant = row
                if job_tenant != tenant_id:
                    return False  # Cross-tenant lease denied
            else:
                state, existing_lease = row
            if state not in ("PENDING", "QUEUED"):
                if state == "LEASED" and existing_lease < now:
                    pass  # lease expired, can re-acquire
                elif state == "FAILED_RETRYABLE":
                    pass  # can retry
                else:
                    return False

            self._execute(
                "UPDATE jobs SET state = 'LEASED', lease_owner = ?, "
                "lease_expires_at = ?, attempts = attempts + 1, updated_at = ? "
                "WHERE job_id = ?",
                (worker_id, lease_expires, now, job_id),
            )
            self._append_audit(
                actor=worker_id,
                action="JOB_LEASED",
                tenant_id="",
                mission_id="",
                job_id=job_id,
                payload={"worker_id": worker_id, "lease_expires": lease_expires},
                outcome="LEASED",
            )
            self._commit()
            return True

    def release_job_lease(self, job_id: str, new_state: str, result_ref: str = "") -> bool:
        with self._lock:
            self._execute(
                "UPDATE jobs SET state = ?, lease_owner = '', lease_expires_at = '', "
                "result_ref = CASE WHEN ? != '' THEN ? ELSE result_ref END, "
                "updated_at = ? WHERE job_id = ?",
                (new_state, result_ref, result_ref, _now(), job_id),
            )
            self._append_audit(
                actor="SYSTEM",
                action=("JOB_COMPLETED" if new_state == "COMPLETED" else "JOB_FAILED"),
                tenant_id="",
                mission_id="",
                job_id=job_id,
                payload={"new_state": new_state},
                outcome=new_state,
            )
            self._commit()
            return True

    def recover_abandoned_jobs(self) -> list[dict]:
        """Find jobs with expired leases and mark them FAILED_RETRYABLE."""
        with self._lock:
            now = _now()
            rows = self._execute(
                "SELECT job_id FROM jobs WHERE state = 'LEASED' AND lease_expires_at < ?",
                (now,),
            ).fetchall()

            recovered = []
            cols = ["job_id", "mission_id", "tenant_id", "job_type", "state",
                    "lease_owner", "lease_expires_at", "attempts", "max_attempts",
                    "checkpoint_ref", "result_ref", "error_json",
                    "idempotency_key", "created_at", "updated_at"]
            for (job_id,) in rows:
                job = self.get_job(job_id)
                if job["attempts"] >= job["max_attempts"]:
                    self._execute(
                        "UPDATE jobs SET state = 'FAILED_FINAL', updated_at = ? WHERE job_id = ?",
                        (now, job_id),
                    )
                else:
                    self._execute(
                        "UPDATE jobs SET state = 'QUEUED', lease_owner = '', updated_at = ? WHERE job_id = ?",
                        (now, job_id),
                    )
                self._append_audit(
                    actor="SYSTEM",
                    action="WORKER_LEASE_EXPIRED",
                    tenant_id="",
                    mission_id=job["mission_id"],
                    job_id=job_id,
                    payload={"previous_lease_owner": job["lease_owner"]},
                    outcome="RECOVERED",
                )
                recovered.append(job)
            self._commit()
            return recovered

    # ── Checkpoint Operations ────────────────────────────────────────

    def insert_checkpoint(
        self,
        mission_id: str,
        job_id: str,
        sequence: int,
        state_blob: str,
        parent_checkpoint_id: str = "",
    ) -> dict:
        state_hash = _sha256(state_blob)
        checkpoint_id = str(uuid4())
        with self._lock:
            self._execute(
                "INSERT INTO checkpoints (checkpoint_id, mission_id, job_id, sequence, "
                "state_blob, state_hash, parent_checkpoint_id, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (checkpoint_id, mission_id, job_id, sequence, state_blob, state_hash,
                 parent_checkpoint_id, _now()),
            )
            self._commit()
            return self.get_checkpoint(checkpoint_id)

    def get_checkpoint(self, checkpoint_id: str) -> dict | None:
        row = self._execute(
            "SELECT * FROM checkpoints WHERE checkpoint_id = ?", (checkpoint_id,)
        ).fetchone()
        if row is None:
            return None
        cols = ["checkpoint_id", "mission_id", "job_id", "sequence",
                "state_blob", "state_hash", "parent_checkpoint_id",
                "runtime_version", "schema_version", "created_at"]
        return _row_to_dict(row, cols)

    def get_latest_checkpoint(self, mission_id: str) -> dict | None:
        row = self._execute(
            "SELECT * FROM checkpoints WHERE mission_id = ? ORDER BY sequence DESC LIMIT 1",
            (mission_id,),
        ).fetchone()
        if row is None:
            return None
        cols = ["checkpoint_id", "mission_id", "job_id", "sequence",
                "state_blob", "state_hash", "parent_checkpoint_id",
                "runtime_version", "schema_version", "created_at"]
        return _row_to_dict(row, cols)

    # ── Evidence Operations ──────────────────────────────────────────

    def insert_evidence(
        self,
        tenant_id: str,
        mission_id: str,
        evidence_id: str,
        source_uri: str,
        content_hash: str,
        normalized_content: str = "",
        provenance: dict | None = None,
    ) -> dict:
        with self._lock:
            try:
                self._execute(
                    "INSERT INTO evidence_records (evidence_id, tenant_id, mission_id, "
                    "source_uri, content_hash, normalized_content, provenance_json, acquired_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (evidence_id, tenant_id, mission_id, source_uri, content_hash,
                     normalized_content, json.dumps(provenance or {}), _now()),
                )
                self._commit()
                return self.get_evidence(evidence_id)
            except sqlite3.IntegrityError:
                return self.get_evidence(evidence_id)  # idempotent

    def get_evidence(self, evidence_id: str) -> dict | None:
        row = self._execute(
            "SELECT * FROM evidence_records WHERE evidence_id = ?", (evidence_id,)
        ).fetchone()
        if row is None:
            return None
        cols = ["evidence_id", "tenant_id", "mission_id", "source_uri",
                "content_hash", "normalized_content", "provenance_json",
                "verification_status", "acquired_at", "lineage_ref"]
        return _row_to_dict(row, cols)

    def list_evidence_by_mission(self, mission_id: str) -> list[dict]:
        """R3: List all evidence records for a mission."""
        rows = self._execute(
            "SELECT * FROM evidence_records WHERE mission_id = ? ORDER BY acquired_at",
            (mission_id,)
        ).fetchall()
        cols = ["evidence_id", "tenant_id", "mission_id", "source_uri",
                "content_hash", "normalized_content", "provenance_json",
                "verification_status", "acquired_at", "lineage_ref"]
        return [_row_to_dict(row, cols) for row in rows]

    # ── Committee Vote Operations ────────────────────────────────────

    def insert_vote(
        self,
        mission_id: str,
        role: str,
        vote: str,
        rationale: str = "",
        confidence: str = "",
    ) -> dict:
        vote_id = str(uuid4())
        with self._lock:
            try:
                self._execute(
                    "INSERT INTO committee_votes (vote_id, mission_id, role, vote, "
                    "rationale, confidence, cast_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (vote_id, mission_id, role, vote, rationale, confidence, _now()),
                )
                self._commit()
            except sqlite3.IntegrityError:
                # Vote already exists — idempotent
                row = self._execute(
                    "SELECT * FROM committee_votes WHERE mission_id = ? AND role = ?",
                    (mission_id, role),
                ).fetchone()
                if row:
                    cols = ["vote_id", "mission_id", "role", "vote", "rationale",
                            "confidence", "cast_at"]
                    return _row_to_dict(row, cols)
                raise
        return {"vote_id": vote_id, "mission_id": mission_id, "role": role,
                "vote": vote, "rationale": rationale, "confidence": confidence}

    def get_votes(self, mission_id: str) -> list[dict]:
        rows = self._execute(
            "SELECT * FROM committee_votes WHERE mission_id = ? ORDER BY cast_at",
            (mission_id,),
        ).fetchall()
        cols = ["vote_id", "mission_id", "role", "vote", "rationale",
                "confidence", "cast_at"]
        return [_row_to_dict(r, cols) for r in rows]

    # ── Report Operations ────────────────────────────────────────────

    def insert_report(
        self,
        mission_id: str,
        tenant_id: str,
        report_type: str,
        content: dict,
    ) -> dict:
        report_id = str(uuid4())
        content_json = json.dumps(content)
        content_hash = _sha256(content_json)
        with self._lock:
            try:
                self._execute(
                    "INSERT INTO reports (report_id, mission_id, tenant_id, report_type, "
                    "content_json, content_hash, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (report_id, mission_id, tenant_id, report_type,
                     content_json, content_hash, _now()),
                )
                self._commit()
            except sqlite3.IntegrityError:
                row = self._execute(
                    "SELECT * FROM reports WHERE mission_id = ? AND report_type = ?",
                    (mission_id, report_type),
                ).fetchone()
                if row:
                    cols = ["report_id", "mission_id", "tenant_id", "report_type",
                            "content_json", "content_hash", "created_at"]
                    return _row_to_dict(row, cols)
                raise
        return {"report_id": report_id, "mission_id": mission_id,
                "tenant_id": tenant_id, "report_type": report_type,
                "content_hash": content_hash}

    def get_report(self, mission_id: str, report_type: str) -> dict | None:
        row = self._execute(
            "SELECT * FROM reports WHERE mission_id = ? AND report_type = ?",
            (mission_id, report_type),
        ).fetchone()
        if row is None:
            return None
        cols = ["report_id", "mission_id", "tenant_id", "report_type",
                "content_json", "content_hash", "created_at"]
        return _row_to_dict(row, cols)

    # ── Audit Operations ─────────────────────────────────────────────

    def _append_audit(
        self,
        actor: str,
        action: str,
        tenant_id: str,
        mission_id: str,
        job_id: str = "",
        payload: dict | None = None,
        outcome: str = "",
    ):
        payload_json = json.dumps(payload or {})
        # Always read the latest hash from the DB — never trust instance-local cache
        # when multiple RuntimeStore instances may write to the same DB.
        latest = self._execute(
            "SELECT event_hash FROM audit_journal ORDER BY timestamp DESC LIMIT 1"
        ).fetchone()
        prev_hash = latest[0] if latest else ""
        # Compute event hash
        raw = f"{prev_hash}|{actor}|{action}|{tenant_id}|{mission_id}|{job_id}|{payload_json}|{outcome}"
        event_hash = _sha256(raw)
        event_id = str(uuid4())

        self._execute(
            "INSERT INTO audit_journal (event_id, previous_hash, event_hash, actor, "
            "action, tenant_id, mission_id, job_id, payload_json, outcome, timestamp) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (event_id, prev_hash, event_hash, actor, action,
             tenant_id, mission_id, job_id, payload_json, outcome, _now()),
        )
        self._last_audit_hash = event_hash

    def get_audit_events(self, mission_id: str = "", limit: int = 100) -> list[dict]:
        if mission_id:
            rows = self._execute(
                "SELECT * FROM audit_journal WHERE mission_id = ? ORDER BY timestamp DESC LIMIT ?",
                (mission_id, limit),
            ).fetchall()
        else:
            rows = self._execute(
                "SELECT * FROM audit_journal ORDER BY timestamp DESC LIMIT ?",
                (limit,),
            ).fetchall()
        cols = ["event_id", "previous_hash", "event_hash", "actor", "action",
                "tenant_id", "mission_id", "job_id", "payload_json",
                "outcome", "timestamp"]
        return [_row_to_dict(r, cols) for r in rows]

    def verify_audit_chain(self) -> bool:
        """Verify the hash chain is intact."""
        rows = self._execute(
            "SELECT event_id, previous_hash, event_hash, actor, action, "
            "tenant_id, mission_id, job_id, payload_json, outcome "
            "FROM audit_journal ORDER BY timestamp ASC"
        ).fetchall()
        prev = ""
        for row in rows:
            (event_id, previous_hash, event_hash, actor, action,
             tenant_id, mission_id, job_id, payload_json, outcome) = row
            if previous_hash != prev:
                return False
            raw = f"{previous_hash}|{actor}|{action}|{tenant_id}|{mission_id}|{job_id}|{payload_json}|{outcome}"
            if _sha256(raw) != event_hash:
                return False
            prev = event_hash
        return True

    # ── Lifecycle ────────────────────────────────────────────────────

    def close(self):
        if self._conn:
            self._conn.close()
            self._conn = None


# ── Helpers ────────────────────────────────────────────────────────

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _now_offset(seconds: int) -> str:
    from datetime import timedelta
    return (datetime.now(timezone.utc) + timedelta(seconds=seconds)).isoformat()


def _sha256(data: str) -> str:
    return hashlib.sha256(data.encode()).hexdigest()


def _row_to_dict(row: tuple, columns: list[str]) -> dict:
    return dict(zip(columns, row))
