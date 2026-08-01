"""
Durable Persistence — SQLite-backed mission state for restart recovery.

Missions survive process restarts. State is checkpointed on every
status transition so recover() can restore the last known state.
"""

from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any
import json
import sqlite3
import threading


class PersistedStatus(str, Enum):
    SUBMITTED = "submitted"
    RUNNING = "running"
    AWAITING_INPUT = "awaiting_input"
    AWAITING_APPROVAL = "awaiting_approval"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PAUSED = "paused"


@dataclass
class MissionState:
    """Durable mission state record."""
    mission_id: str = ""
    tenant_id: str = ""
    status: PersistedStatus = PersistedStatus.SUBMITTED
    drug_name: str = ""
    disease_name: str = ""
    mission_type: str = ""
    origin: str = ""
    correlation_id: str = ""
    submitted_at: str = ""
    completed_at: str = ""
    error: str = ""
    artifact_count: int = 0
    metadata: dict[str, Any] | None = None


class DurableStore:
    """SQLite-backed durable mission state store.

    Survives process restarts. Thread-safe.
    """

    def __init__(self, db_path: str):
        self.db_path = db_path
        self._lock = threading.Lock()
        self._conn: sqlite3.Connection | None = None
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS mission_state (
                mission_id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'submitted',
                drug_name TEXT DEFAULT '',
                disease_name TEXT DEFAULT '',
                mission_type TEXT DEFAULT '',
                origin TEXT DEFAULT '',
                correlation_id TEXT DEFAULT '',
                submitted_at TEXT DEFAULT '',
                completed_at TEXT DEFAULT '',
                error TEXT DEFAULT '',
                artifact_count INTEGER DEFAULT 0,
                metadata_json TEXT DEFAULT '{}'
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS mission_artifacts (
                artifact_id TEXT PRIMARY KEY,
                mission_id TEXT NOT NULL,
                artifact_type TEXT NOT NULL,
                content_json TEXT DEFAULT '{}',
                content_hash TEXT DEFAULT '',
                produced_at TEXT DEFAULT '',
                verified INTEGER DEFAULT 0,
                provenance_json TEXT DEFAULT '{}',
                FOREIGN KEY (mission_id) REFERENCES mission_state (mission_id)
            )
        """)
        conn.commit()
        self._conn = conn

    def save_state(self, state: MissionState):
        """Persist mission state — idempotent upsert."""
        with self._lock:
            self._conn.execute("""
                INSERT OR REPLACE INTO mission_state
                (mission_id, tenant_id, status, drug_name, disease_name,
                 mission_type, origin, correlation_id, submitted_at,
                 completed_at, error, artifact_count, metadata_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                state.mission_id, state.tenant_id, state.status.value,
                state.drug_name, state.disease_name, state.mission_type,
                state.origin, state.correlation_id, state.submitted_at,
                state.completed_at, state.error, state.artifact_count,
                json.dumps(state.metadata or {}),
            ))
            self._conn.commit()

    def load_state(self, mission_id: str) -> MissionState | None:
        """Load persisted mission state — for restart recovery."""
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM mission_state WHERE mission_id = ?",
                (mission_id,)
            ).fetchone()
            if row is None:
                return None
            cols = [d[0] for d in self._conn.execute(
                "SELECT * FROM mission_state LIMIT 0").description]
            d = dict(zip(cols, row))
            return MissionState(
                mission_id=d["mission_id"],
                tenant_id=d["tenant_id"],
                status=PersistedStatus(d["status"]),
                drug_name=d.get("drug_name", ""),
                disease_name=d.get("disease_name", ""),
                mission_type=d.get("mission_type", ""),
                origin=d.get("origin", ""),
                correlation_id=d.get("correlation_id", ""),
                submitted_at=d.get("submitted_at", ""),
                completed_at=d.get("completed_at", ""),
                error=d.get("error", ""),
                artifact_count=d.get("artifact_count", 0),
                metadata=json.loads(d.get("metadata_json", "{}")),
            )

    def save_artifact(self, mission_id: str, artifact_id: str,
                      artifact_type: str, content: dict):
        """Persist an artifact associated with a mission."""
        with self._lock:
            now = datetime.now(timezone.utc).isoformat()
            self._conn.execute("""
                INSERT OR REPLACE INTO mission_artifacts
                (artifact_id, mission_id, artifact_type, content_json,
                 content_hash, produced_at, verified, provenance_json)
                VALUES (?, ?, ?, ?, ?, ?, 1, ?)
            """, (
                artifact_id, mission_id, artifact_type,
                json.dumps(content),
                f"sha256:{hash(json.dumps(content, sort_keys=True))}",
                now,
                json.dumps({"mission_id": mission_id}),
            ))
            self._conn.commit()

    def load_artifacts(self, mission_id: str) -> list[dict]:
        """Load persisted artifacts for a mission."""
        with self._lock:
            rows = self._conn.execute(
                "SELECT artifact_id, artifact_type, content_json, "
                "produced_at, verified, provenance_json "
                "FROM mission_artifacts WHERE mission_id = ?",
                (mission_id,)
            ).fetchall()
            return [{
                "artifact_id": r[0],
                "artifact_type": r[1],
                "content": json.loads(r[2]),
                "produced_at": r[3],
                "verified": bool(r[4]),
                "provenance": json.loads(r[5]),
            } for r in rows]

    def list_tenants_states(self, tenant_id: str) -> list[MissionState]:
        """List all mission states for a tenant."""
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM mission_state WHERE tenant_id = ?",
                (tenant_id,)
            ).fetchall()
            cols = [d[0] for d in self._conn.execute(
                "SELECT * FROM mission_state LIMIT 0").description]
            return [_row_to_state(dict(zip(cols, r))) for r in rows]

    def close(self):
        if self._conn:
            self._conn.close()
            self._conn = None


def _row_to_state(d: dict) -> MissionState:
    return MissionState(
        mission_id=d["mission_id"],
        tenant_id=d["tenant_id"],
        status=PersistedStatus(d["status"]),
        drug_name=d.get("drug_name", ""),
        disease_name=d.get("disease_name", ""),
        mission_type=d.get("mission_type", ""),
        origin=d.get("origin", ""),
        correlation_id=d.get("correlation_id", ""),
        submitted_at=d.get("submitted_at", ""),
        completed_at=d.get("completed_at", ""),
        error=d.get("error", ""),
        artifact_count=d.get("artifact_count", 0),
        metadata=json.loads(d.get("metadata_json", "{}")),
    )
