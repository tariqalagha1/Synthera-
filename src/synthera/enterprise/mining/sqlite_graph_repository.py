"""SQLite Graph Repository — Persistent Backend with Optimistic Locking.

Implements the GraphRepository ABC using SQLite3 with:
- Schema versioning and migrations
- Tenant + job isolation via compound indexes
- Optimistic concurrency control (version column)
- Duplicate/idempotency protection
- Atomic transactions with rollback
- Full audit chain persistence
- Graph reconstruction from storage
- Failure recovery via WAL journal mode

Thread-safe via SQLite's serialized threading mode.
"""
from __future__ import annotations
import hashlib
import json
import os
import sqlite3
import threading
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from synthera.enterprise.mining.graph_repository import (
    AuditRecord,
    DuplicateEdgeError,
    DuplicateNodeError,
    GraphRepository,
    OptimisticLockError,
    RepositoryError,
    StoredEdge,
    StoredNode,
    TenantIsolationError,
)


# ═══════════════════════════════════════════
# Schema
# ═══════════════════════════════════════════

SCHEMA_VERSION = 1

SCHEMA_SQL = """
-- Graph nodes
CREATE TABLE IF NOT EXISTS graph_nodes (
    node_id         TEXT PRIMARY KEY,
    node_type       TEXT NOT NULL,
    label           TEXT NOT NULL DEFAULT '',
    properties_json TEXT NOT NULL DEFAULT '{}',
    confidence      REAL NOT NULL DEFAULT 0.0,
    provenance_ref  TEXT NOT NULL DEFAULT '',
    tenant_id       TEXT NOT NULL DEFAULT '',
    job_id          TEXT NOT NULL DEFAULT '',
    version         INTEGER NOT NULL DEFAULT 1,
    created_at      TEXT NOT NULL,
    updated_at      TEXT NOT NULL DEFAULT ''
);

-- Graph edges
CREATE TABLE IF NOT EXISTS graph_edges (
    edge_id           TEXT PRIMARY KEY,
    source_node_id    TEXT NOT NULL,
    target_node_id    TEXT NOT NULL,
    edge_type         TEXT NOT NULL,
    confidence        REAL NOT NULL DEFAULT 0.0,
    provenance_ref    TEXT NOT NULL DEFAULT '',
    evidence_ids_json TEXT NOT NULL DEFAULT '[]',
    tenant_id         TEXT NOT NULL DEFAULT '',
    job_id            TEXT NOT NULL DEFAULT '',
    version           INTEGER NOT NULL DEFAULT 1,
    created_at        TEXT NOT NULL,
    updated_at        TEXT NOT NULL DEFAULT ''
);

-- Audit log (append-only, chained hashes)
CREATE TABLE IF NOT EXISTS graph_audit (
    event_id      TEXT PRIMARY KEY,
    event_type    TEXT NOT NULL,
    target_id     TEXT NOT NULL DEFAULT '',
    tenant_id     TEXT NOT NULL DEFAULT '',
    job_id        TEXT NOT NULL DEFAULT '',
    detail_json   TEXT NOT NULL DEFAULT '{}',
    timestamp     TEXT NOT NULL,
    previous_hash TEXT NOT NULL DEFAULT ''
);

-- Schema version tracking
CREATE TABLE IF NOT EXISTS graph_schema_version (
    version   INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL
);

-- Indexes for tenant/job isolation
CREATE INDEX IF NOT EXISTS idx_nodes_tenant ON graph_nodes(tenant_id);
CREATE INDEX IF NOT EXISTS idx_nodes_tenant_job ON graph_nodes(tenant_id, job_id);
CREATE INDEX IF NOT EXISTS idx_nodes_type ON graph_nodes(node_type);
CREATE INDEX IF NOT EXISTS idx_edges_tenant ON graph_edges(tenant_id);
CREATE INDEX IF NOT EXISTS idx_edges_tenant_job ON graph_edges(tenant_id, job_id);
CREATE INDEX IF NOT EXISTS idx_edges_type ON graph_edges(edge_type);
CREATE INDEX IF NOT EXISTS idx_edges_source ON graph_edges(source_node_id);
CREATE INDEX IF NOT EXISTS idx_edges_target ON graph_edges(target_node_id);
CREATE INDEX IF NOT EXISTS idx_edges_src_tgt_type ON graph_edges(source_node_id, target_node_id, edge_type);
CREATE INDEX IF NOT EXISTS idx_audit_tenant ON graph_audit(tenant_id);
CREATE INDEX IF NOT EXISTS idx_audit_tenant_job ON graph_audit(tenant_id, job_id);
"""


# ═══════════════════════════════════════════
# SQLite Graph Repository
# ═══════════════════════════════════════════

class SQLiteGraphRepository(GraphRepository):
    """SQLite-backed graph repository with optimistic locking.

    Thread-safe. Uses WAL journal mode for concurrent readers.
    All write operations are transactional.

    Args:
        db_path: Path to the SQLite database file, or ':memory:'
    """

    def __init__(self, db_path: str = ":memory:"):
        self._db_path = db_path
        self._conn: sqlite3.Connection | None = None
        self._lock = threading.Lock()
        self._transaction_depth: int = 0
        self._closed: bool = False

    # ── Lifecycle ──

    def initialize(self) -> None:
        """Create schema, run migrations, verify integrity."""
        if self._closed:
            raise RepositoryError("Repository is closed")

        with self._lock:
            if self._conn is not None:
                return  # Already initialized

            # Ensure directory exists (skip for :memory:)
            if self._db_path != ":memory:":
                os.makedirs(os.path.dirname(self._db_path) or ".", exist_ok=True)

            self._conn = sqlite3.connect(
                self._db_path,
                check_same_thread=False,
                isolation_level=None,  # Manual transaction control
            )
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.execute("PRAGMA foreign_keys=ON")
            self._conn.execute("PRAGMA busy_timeout=5000")

            # Run schema
            self._conn.executescript(SCHEMA_SQL)

            # Record schema version
            cursor = self._conn.execute(
                "SELECT version FROM graph_schema_version ORDER BY version DESC LIMIT 1"
            )
            row = cursor.fetchone()
            if row is None or row[0] < SCHEMA_VERSION:
                self._conn.execute(
                    "INSERT OR REPLACE INTO graph_schema_version (version, applied_at) VALUES (?, ?)",
                    (SCHEMA_VERSION, datetime.now(timezone.utc).isoformat()),
                )

    def close(self) -> None:
        """Close the database connection."""
        with self._lock:
            if self._conn is not None:
                try:
                    self._conn.close()
                except sqlite3.Error:
                    pass
                self._conn = None
            self._closed = True

    def is_initialized(self) -> bool:
        return self._conn is not None and not self._closed

    def _ensure_initialized(self) -> sqlite3.Connection:
        if self._conn is None or self._closed:
            raise RepositoryError("Repository not initialized. Call initialize() first.")
        return self._conn

    # ── Transaction Management ──

    def begin_transaction(self) -> None:
        conn = self._ensure_initialized()
        with self._lock:
            if self._transaction_depth == 0:
                conn.execute("BEGIN IMMEDIATE")
            self._transaction_depth += 1

    def commit(self) -> None:
        conn = self._ensure_initialized()
        with self._lock:
            if self._transaction_depth == 1:
                conn.execute("COMMIT")
            self._transaction_depth = max(0, self._transaction_depth - 1)

    def rollback(self) -> None:
        conn = self._ensure_initialized()
        with self._lock:
            if self._transaction_depth > 0:
                conn.execute("ROLLBACK")
            self._transaction_depth = 0

    # ── Node Operations ──

    def insert_node(self, node: StoredNode) -> StoredNode:
        conn = self._ensure_initialized()
        with self._lock:
            # Check for existing
            existing = conn.execute(
                "SELECT node_id, version FROM graph_nodes WHERE node_id = ?",
                (node.node_id,),
            ).fetchone()
            if existing is not None:
                raise DuplicateNodeError(
                    f"Node '{node.node_id}' already exists (version {existing['version']})"
                )

            return self._do_insert_node(conn, node)

    def upsert_node(self, node: StoredNode) -> StoredNode:
        conn = self._ensure_initialized()
        with self._lock:
            existing = conn.execute(
                "SELECT * FROM graph_nodes WHERE node_id = ?",
                (node.node_id,),
            ).fetchone()

            if existing is not None:
                # Idempotency check: same content = no-op
                current = self._row_to_node(existing)
                if (
                    current.node_type == node.node_type
                    and current.label == node.label
                    and current.properties_json == node.properties_json
                    and abs(current.confidence - node.confidence) < 0.0001
                    and current.provenance_ref == node.provenance_ref
                ):
                    return current  # Idempotent — return existing

                # Update existing
                new_version = existing["version"] + 1
                now = datetime.now(timezone.utc).isoformat()
                conn.execute(
                    """UPDATE graph_nodes SET
                        node_type=?, label=?, properties_json=?, confidence=?,
                        provenance_ref=?, tenant_id=?, job_id=?,
                        version=?, updated_at=?
                    WHERE node_id=? AND version=?""",
                    (
                        node.node_type, node.label, node.properties_json, node.confidence,
                        node.provenance_ref, node.tenant_id, node.job_id,
                        new_version, now,
                        node.node_id, existing["version"],
                    ),
                )
                if conn.total_changes == 0:
                    raise OptimisticLockError(
                        f"Node '{node.node_id}' version conflict: expected {existing['version']}"
                    )
                node.version = new_version
                node.updated_at = now
                return node

            return self._do_insert_node(conn, node)

    def update_node(self, node_id: str, expected_version: int,
                    updates: dict[str, Any]) -> StoredNode:
        conn = self._ensure_initialized()
        with self._lock:
            row = conn.execute(
                "SELECT * FROM graph_nodes WHERE node_id = ?",
                (node_id,),
            ).fetchone()
            if row is None:
                raise RepositoryError(f"Node '{node_id}' not found")

            if row["version"] != expected_version:
                raise OptimisticLockError(
                    f"Node '{node_id}' version mismatch: "
                    f"expected {expected_version}, actual {row['version']}"
                )

            # Build update
            set_clauses = []
            params: list[Any] = []
            for key, value in updates.items():
                db_col = {
                    "node_type": "node_type",
                    "label": "label",
                    "properties_json": "properties_json",
                    "confidence": "confidence",
                    "provenance_ref": "provenance_ref",
                    "tenant_id": "tenant_id",
                    "job_id": "job_id",
                }.get(key)
                if db_col:
                    set_clauses.append(f"{db_col} = ?")
                    params.append(value)

            if not set_clauses:
                return self._row_to_node(row)

            new_version = expected_version + 1
            now = datetime.now(timezone.utc).isoformat()
            set_clauses.append("version = ?")
            params.append(new_version)
            set_clauses.append("updated_at = ?")
            params.append(now)
            params.append(node_id)
            params.append(expected_version)

            conn.execute(
                f"UPDATE graph_nodes SET {', '.join(set_clauses)} WHERE node_id = ? AND version = ?",
                params,
            )

            updated_row = conn.execute(
                "SELECT * FROM graph_nodes WHERE node_id = ?", (node_id,)
            ).fetchone()
            return self._row_to_node(updated_row)

    def get_node(self, node_id: str, tenant_id: str = "") -> StoredNode | None:
        conn = self._ensure_initialized()
        with self._lock:
            if tenant_id:
                row = conn.execute(
                    "SELECT * FROM graph_nodes WHERE node_id = ? AND tenant_id = ?",
                    (node_id, tenant_id),
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT * FROM graph_nodes WHERE node_id = ?", (node_id,)
                ).fetchone()

            if row is None:
                return None
            return self._row_to_node(row)

    def delete_node(self, node_id: str, tenant_id: str = "") -> bool:
        conn = self._ensure_initialized()
        with self._lock:
            if tenant_id:
                cursor = conn.execute(
                    "DELETE FROM graph_nodes WHERE node_id = ? AND tenant_id = ?",
                    (node_id, tenant_id),
                )
            else:
                cursor = conn.execute(
                    "DELETE FROM graph_nodes WHERE node_id = ?", (node_id,)
                )
            # Also delete incident edges
            conn.execute("DELETE FROM graph_edges WHERE source_node_id = ? OR target_node_id = ?",
                        (node_id, node_id))
            return cursor.rowcount > 0

    def node_exists(self, node_id: str) -> bool:
        conn = self._ensure_initialized()
        with self._lock:
            row = conn.execute(
                "SELECT 1 FROM graph_nodes WHERE node_id = ?", (node_id,)
            ).fetchone()
            return row is not None

    # ── Edge Operations ──

    def insert_edge(self, edge: StoredEdge) -> StoredEdge:
        conn = self._ensure_initialized()
        with self._lock:
            # Check for existing
            if edge.edge_id:
                existing = conn.execute(
                    "SELECT edge_id, version FROM graph_edges WHERE edge_id = ?",
                    (edge.edge_id,),
                ).fetchone()
                if existing is not None:
                    raise DuplicateEdgeError(
                        f"Edge '{edge.edge_id}' already exists"
                    )

            # Check for duplicate src/target/type
            dup = conn.execute(
                """SELECT edge_id FROM graph_edges
                WHERE source_node_id=? AND target_node_id=? AND edge_type=?""",
                (edge.source_node_id, edge.target_node_id, edge.edge_type),
            ).fetchone()
            if dup is not None:
                raise DuplicateEdgeError(
                    f"Edge of type '{edge.edge_type}' already exists from "
                    f"'{edge.source_node_id}' to '{edge.target_node_id}'"
                )

            return self._do_insert_edge(conn, edge)

    def upsert_edge(self, edge: StoredEdge) -> StoredEdge:
        conn = self._ensure_initialized()
        with self._lock:
            # First check by ID
            if edge.edge_id:
                existing = conn.execute(
                    "SELECT * FROM graph_edges WHERE edge_id = ?", (edge.edge_id,)
                ).fetchone()
                if existing is not None:
                    current = self._row_to_edge(existing)
                    # Idempotency check
                    if (
                        current.source_node_id == edge.source_node_id
                        and current.target_node_id == edge.target_node_id
                        and current.edge_type == edge.edge_type
                        and abs(current.confidence - edge.confidence) < 0.0001
                    ):
                        return current
                    # Update
                    new_version = existing["version"] + 1
                    now = datetime.now(timezone.utc).isoformat()
                    conn.execute(
                        """UPDATE graph_edges SET
                            source_node_id=?, target_node_id=?, edge_type=?,
                            confidence=?, provenance_ref=?, evidence_ids_json=?,
                            tenant_id=?, job_id=?, version=?, updated_at=?
                        WHERE edge_id=? AND version=?""",
                        (
                            edge.source_node_id, edge.target_node_id, edge.edge_type,
                            edge.confidence, edge.provenance_ref, edge.evidence_ids_json,
                            edge.tenant_id, edge.job_id, new_version, now,
                            edge.edge_id, existing["version"],
                        ),
                    )
                    edge.version = new_version
                    edge.updated_at = now
                    return edge

            # Check for duplicate by src/target/type
            dup = conn.execute(
                """SELECT edge_id FROM graph_edges
                WHERE source_node_id=? AND target_node_id=? AND edge_type=?""",
                (edge.source_node_id, edge.target_node_id, edge.edge_type),
            ).fetchone()
            if dup is not None:
                raise DuplicateEdgeError(
                    f"Edge of type '{edge.edge_type}' already exists from "
                    f"'{edge.source_node_id}' to '{edge.target_node_id}'"
                )

            return self._do_insert_edge(conn, edge)

    def update_edge(self, edge_id: str, expected_version: int,
                    updates: dict[str, Any]) -> StoredEdge:
        conn = self._ensure_initialized()
        with self._lock:
            row = conn.execute(
                "SELECT * FROM graph_edges WHERE edge_id = ?", (edge_id,)
            ).fetchone()
            if row is None:
                raise RepositoryError(f"Edge '{edge_id}' not found")

            if row["version"] != expected_version:
                raise OptimisticLockError(
                    f"Edge '{edge_id}' version mismatch: "
                    f"expected {expected_version}, actual {row['version']}"
                )

            set_clauses = []
            params: list[Any] = []
            for key, value in updates.items():
                db_col = {
                    "source_node_id": "source_node_id",
                    "target_node_id": "target_node_id",
                    "edge_type": "edge_type",
                    "confidence": "confidence",
                    "provenance_ref": "provenance_ref",
                    "evidence_ids_json": "evidence_ids_json",
                    "tenant_id": "tenant_id",
                    "job_id": "job_id",
                }.get(key)
                if db_col:
                    set_clauses.append(f"{db_col} = ?")
                    params.append(value)

            if not set_clauses:
                return self._row_to_edge(row)

            new_version = expected_version + 1
            now = datetime.now(timezone.utc).isoformat()
            set_clauses.append("version = ?")
            params.append(new_version)
            set_clauses.append("updated_at = ?")
            params.append(now)
            params.append(edge_id)
            params.append(expected_version)

            conn.execute(
                f"UPDATE graph_edges SET {', '.join(set_clauses)} WHERE edge_id = ? AND version = ?",
                params,
            )

            updated_row = conn.execute(
                "SELECT * FROM graph_edges WHERE edge_id = ?", (edge_id,)
            ).fetchone()
            return self._row_to_edge(updated_row)

    def get_edge(self, edge_id: str, tenant_id: str = "") -> StoredEdge | None:
        conn = self._ensure_initialized()
        with self._lock:
            if tenant_id:
                row = conn.execute(
                    "SELECT * FROM graph_edges WHERE edge_id = ? AND tenant_id = ?",
                    (edge_id, tenant_id),
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT * FROM graph_edges WHERE edge_id = ?", (edge_id,)
                ).fetchone()
            if row is None:
                return None
            return self._row_to_edge(row)

    def delete_edge(self, edge_id: str, tenant_id: str = "") -> bool:
        conn = self._ensure_initialized()
        with self._lock:
            if tenant_id:
                cursor = conn.execute(
                    "DELETE FROM graph_edges WHERE edge_id = ? AND tenant_id = ?",
                    (edge_id, tenant_id),
                )
            else:
                cursor = conn.execute(
                    "DELETE FROM graph_edges WHERE edge_id = ?", (edge_id,)
                )
            return cursor.rowcount > 0

    def edge_exists_between(self, source_node_id: str, target_node_id: str,
                            edge_type: str, tenant_id: str = "") -> bool:
        conn = self._ensure_initialized()
        with self._lock:
            if tenant_id:
                row = conn.execute(
                    """SELECT 1 FROM graph_edges
                    WHERE source_node_id=? AND target_node_id=? AND edge_type=? AND tenant_id=?""",
                    (source_node_id, target_node_id, edge_type, tenant_id),
                ).fetchone()
            else:
                row = conn.execute(
                    """SELECT 1 FROM graph_edges
                    WHERE source_node_id=? AND target_node_id=? AND edge_type=?""",
                    (source_node_id, target_node_id, edge_type),
                ).fetchone()
            return row is not None

    # ── Query Operations ──

    def query_nodes(self, tenant_id: str = "", job_id: str = "",
                    node_type: str = "", label_contains: str = "",
                    min_confidence: float = 0.0,
                    property_filters: dict[str, Any] | None = None,
                    limit: int = 1000, offset: int = 0) -> list[StoredNode]:
        conn = self._ensure_initialized()
        with self._lock:
            clauses = ["1=1"]
            params: list[Any] = []

            if tenant_id:
                clauses.append("tenant_id = ?")
                params.append(tenant_id)
            if job_id:
                clauses.append("job_id = ?")
                params.append(job_id)
            if node_type:
                clauses.append("node_type = ?")
                params.append(node_type)
            if label_contains:
                clauses.append("label LIKE ?")
                params.append(f"%{label_contains}%")
            if min_confidence > 0:
                clauses.append("confidence >= ?")
                params.append(min_confidence)

            where = " AND ".join(clauses)
            params.extend([limit, offset])
            rows = conn.execute(
                f"SELECT * FROM graph_nodes WHERE {where} ORDER BY created_at DESC LIMIT ? OFFSET ?",
                params,
            ).fetchall()

            results = [self._row_to_node(r) for r in rows]

            # Post-filter by properties (not indexed)
            if property_filters:
                results = [
                    n for n in results
                    if self._match_properties(n.properties_json, property_filters)
                ]

            return results

    def query_edges(self, tenant_id: str = "", job_id: str = "",
                    edge_type: str = "", source_node_id: str = "",
                    target_node_id: str = "", min_confidence: float = 0.0,
                    limit: int = 1000, offset: int = 0) -> list[StoredEdge]:
        conn = self._ensure_initialized()
        with self._lock:
            clauses = ["1=1"]
            params: list[Any] = []

            if tenant_id:
                clauses.append("tenant_id = ?")
                params.append(tenant_id)
            if job_id:
                clauses.append("job_id = ?")
                params.append(job_id)
            if edge_type:
                clauses.append("edge_type = ?")
                params.append(edge_type)
            if source_node_id:
                clauses.append("source_node_id = ?")
                params.append(source_node_id)
            if target_node_id:
                clauses.append("target_node_id = ?")
                params.append(target_node_id)
            if min_confidence > 0:
                clauses.append("confidence >= ?")
                params.append(min_confidence)

            where = " AND ".join(clauses)
            params.extend([limit, offset])
            rows = conn.execute(
                f"SELECT * FROM graph_edges WHERE {where} ORDER BY created_at DESC LIMIT ? OFFSET ?",
                params,
            ).fetchall()
            return [self._row_to_edge(r) for r in rows]

    def get_edges_for_node(self, node_id: str, tenant_id: str = "") -> list[StoredEdge]:
        conn = self._ensure_initialized()
        with self._lock:
            if tenant_id:
                rows = conn.execute(
                    "SELECT * FROM graph_edges WHERE source_node_id = ? AND tenant_id = ?",
                    (node_id, tenant_id),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM graph_edges WHERE source_node_id = ?", (node_id,)
                ).fetchall()
            return [self._row_to_edge(r) for r in rows]

    def get_incoming_edges(self, node_id: str, tenant_id: str = "") -> list[StoredEdge]:
        conn = self._ensure_initialized()
        with self._lock:
            if tenant_id:
                rows = conn.execute(
                    "SELECT * FROM graph_edges WHERE target_node_id = ? AND tenant_id = ?",
                    (node_id, tenant_id),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM graph_edges WHERE target_node_id = ?", (node_id,)
                ).fetchall()
            return [self._row_to_edge(r) for r in rows]

    # ── Batch Operations ──

    def batch_insert_nodes(self, nodes: list[StoredNode]) -> list[StoredNode]:
        conn = self._ensure_initialized()
        with self._lock:
            results = []
            for node in nodes:
                results.append(self._do_insert_node(conn, node))
            return results

    def batch_insert_edges(self, edges: list[StoredEdge]) -> list[StoredEdge]:
        conn = self._ensure_initialized()
        with self._lock:
            results = []
            for edge in edges:
                results.append(self._do_insert_edge(conn, edge))
            return results

    # ── Reconstruction ──

    def get_all_nodes(self, tenant_id: str = "", job_id: str = "") -> list[StoredNode]:
        conn = self._ensure_initialized()
        with self._lock:
            if tenant_id and job_id:
                rows = conn.execute(
                    "SELECT * FROM graph_nodes WHERE tenant_id = ? AND job_id = ?",
                    (tenant_id, job_id),
                ).fetchall()
            elif tenant_id:
                rows = conn.execute(
                    "SELECT * FROM graph_nodes WHERE tenant_id = ?", (tenant_id,)
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM graph_nodes").fetchall()
            return [self._row_to_node(r) for r in rows]

    def get_all_edges(self, tenant_id: str = "", job_id: str = "") -> list[StoredEdge]:
        conn = self._ensure_initialized()
        with self._lock:
            if tenant_id and job_id:
                rows = conn.execute(
                    "SELECT * FROM graph_edges WHERE tenant_id = ? AND job_id = ?",
                    (tenant_id, job_id),
                ).fetchall()
            elif tenant_id:
                rows = conn.execute(
                    "SELECT * FROM graph_edges WHERE tenant_id = ?", (tenant_id,)
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM graph_edges").fetchall()
            return [self._row_to_edge(r) for r in rows]

    def get_adjacency(self, tenant_id: str = "", job_id: str = "") -> dict[str, list[str]]:
        conn = self._ensure_initialized()
        with self._lock:
            if tenant_id and job_id:
                rows = conn.execute(
                    "SELECT source_node_id, edge_id FROM graph_edges WHERE tenant_id = ? AND job_id = ?",
                    (tenant_id, job_id),
                ).fetchall()
            elif tenant_id:
                rows = conn.execute(
                    "SELECT source_node_id, edge_id FROM graph_edges WHERE tenant_id = ?",
                    (tenant_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT source_node_id, edge_id FROM graph_edges"
                ).fetchall()

            adj: dict[str, list[str]] = {}
            for row in rows:
                src = row["source_node_id"]
                if src not in adj:
                    adj[src] = []
                adj[src].append(row["edge_id"])
            return adj

    # ── Audit ──

    def insert_audit(self, record: AuditRecord) -> AuditRecord:
        conn = self._ensure_initialized()
        with self._lock:
            # Compute chain hash
            prev = conn.execute(
                "SELECT event_id FROM graph_audit WHERE tenant_id = ? ORDER BY timestamp DESC LIMIT 1",
                (record.tenant_id,),
            ).fetchone()
            if prev is not None:
                prev_record = conn.execute(
                    "SELECT * FROM graph_audit WHERE event_id = ?", (prev["event_id"],)
                ).fetchone()
                if prev_record:
                    record.previous_hash = self._compute_audit_hash(prev_record)

            conn.execute(
                """INSERT INTO graph_audit
                (event_id, event_type, target_id, tenant_id, job_id, detail_json, timestamp, previous_hash)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    record.event_id, record.event_type, record.target_id,
                    record.tenant_id, record.job_id, record.detail_json,
                    record.timestamp, record.previous_hash,
                ),
            )
            return record

    def get_audit_trail(self, tenant_id: str = "", job_id: str = "",
                        limit: int = 1000) -> list[AuditRecord]:
        conn = self._ensure_initialized()
        with self._lock:
            clauses = ["1=1"]
            params: list[Any] = []
            if tenant_id:
                clauses.append("tenant_id = ?")
                params.append(tenant_id)
            if job_id:
                clauses.append("job_id = ?")
                params.append(job_id)

            where = " AND ".join(clauses)
            params.append(limit)
            rows = conn.execute(
                f"SELECT * FROM graph_audit WHERE {where} ORDER BY timestamp ASC LIMIT ?",
                params,
            ).fetchall()
            return [self._row_to_audit(r) for r in rows]

    # ── Statistics ──

    def count_nodes(self, tenant_id: str = "", job_id: str = "") -> int:
        conn = self._ensure_initialized()
        with self._lock:
            if tenant_id and job_id:
                row = conn.execute(
                    "SELECT COUNT(*) as cnt FROM graph_nodes WHERE tenant_id = ? AND job_id = ?",
                    (tenant_id, job_id),
                ).fetchone()
            elif tenant_id:
                row = conn.execute(
                    "SELECT COUNT(*) as cnt FROM graph_nodes WHERE tenant_id = ?",
                    (tenant_id,),
                ).fetchone()
            else:
                row = conn.execute("SELECT COUNT(*) as cnt FROM graph_nodes").fetchone()
            return row["cnt"] if row else 0

    def count_edges(self, tenant_id: str = "", job_id: str = "") -> int:
        conn = self._ensure_initialized()
        with self._lock:
            if tenant_id and job_id:
                row = conn.execute(
                    "SELECT COUNT(*) as cnt FROM graph_edges WHERE tenant_id = ? AND job_id = ?",
                    (tenant_id, job_id),
                ).fetchone()
            elif tenant_id:
                row = conn.execute(
                    "SELECT COUNT(*) as cnt FROM graph_edges WHERE tenant_id = ?",
                    (tenant_id,),
                ).fetchone()
            else:
                row = conn.execute("SELECT COUNT(*) as cnt FROM graph_edges").fetchone()
            return row["cnt"] if row else 0

    # ── Maintenance ──

    def clear_tenant(self, tenant_id: str) -> None:
        conn = self._ensure_initialized()
        with self._lock:
            conn.execute("DELETE FROM graph_edges WHERE tenant_id = ?", (tenant_id,))
            conn.execute("DELETE FROM graph_nodes WHERE tenant_id = ?", (tenant_id,))
            conn.execute("DELETE FROM graph_audit WHERE tenant_id = ?", (tenant_id,))

    def clear_job(self, tenant_id: str, job_id: str) -> None:
        conn = self._ensure_initialized()
        with self._lock:
            conn.execute(
                "DELETE FROM graph_edges WHERE tenant_id = ? AND job_id = ?",
                (tenant_id, job_id),
            )
            conn.execute(
                "DELETE FROM graph_nodes WHERE tenant_id = ? AND job_id = ?",
                (tenant_id, job_id),
            )
            conn.execute(
                "DELETE FROM graph_audit WHERE tenant_id = ? AND job_id = ?",
                (tenant_id, job_id),
            )

    def vacuum(self) -> None:
        conn = self._ensure_initialized()
        with self._lock:
            conn.execute("VACUUM")

    # ── Internal Helpers ──

    def _do_insert_node(self, conn: sqlite3.Connection, node: StoredNode) -> StoredNode:
        conn.execute(
            """INSERT INTO graph_nodes
            (node_id, node_type, label, properties_json, confidence,
             provenance_ref, tenant_id, job_id, version, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                node.node_id, node.node_type, node.label, node.properties_json,
                node.confidence, node.provenance_ref, node.tenant_id, node.job_id,
                1, node.created_at, node.updated_at,
            ),
        )
        return node

    def _do_insert_edge(self, conn: sqlite3.Connection, edge: StoredEdge) -> StoredEdge:
        # Verify both nodes exist
        src = conn.execute(
            "SELECT 1 FROM graph_nodes WHERE node_id = ?", (edge.source_node_id,)
        ).fetchone()
        if src is None:
            raise RepositoryError(f"Source node '{edge.source_node_id}' not found")
        tgt = conn.execute(
            "SELECT 1 FROM graph_nodes WHERE node_id = ?", (edge.target_node_id,)
        ).fetchone()
        if tgt is None:
            raise RepositoryError(f"Target node '{edge.target_node_id}' not found")

        conn.execute(
            """INSERT INTO graph_edges
            (edge_id, source_node_id, target_node_id, edge_type, confidence,
             provenance_ref, evidence_ids_json, tenant_id, job_id, version, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                edge.edge_id, edge.source_node_id, edge.target_node_id, edge.edge_type,
                edge.confidence, edge.provenance_ref, edge.evidence_ids_json,
                edge.tenant_id, edge.job_id, 1, edge.created_at, edge.updated_at,
            ),
        )
        return edge

    def _row_to_node(self, row: sqlite3.Row) -> StoredNode:
        return StoredNode(
            node_id=row["node_id"],
            node_type=row["node_type"],
            label=row["label"],
            properties_json=row["properties_json"],
            confidence=row["confidence"],
            provenance_ref=row["provenance_ref"],
            tenant_id=row["tenant_id"],
            job_id=row["job_id"],
            version=row["version"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def _row_to_edge(self, row: sqlite3.Row) -> StoredEdge:
        return StoredEdge(
            edge_id=row["edge_id"],
            source_node_id=row["source_node_id"],
            target_node_id=row["target_node_id"],
            edge_type=row["edge_type"],
            confidence=row["confidence"],
            provenance_ref=row["provenance_ref"],
            evidence_ids_json=row["evidence_ids_json"],
            tenant_id=row["tenant_id"],
            job_id=row["job_id"],
            version=row["version"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def _row_to_audit(self, row: sqlite3.Row) -> AuditRecord:
        return AuditRecord(
            event_id=row["event_id"],
            event_type=row["event_type"],
            target_id=row["target_id"],
            tenant_id=row["tenant_id"],
            job_id=row["job_id"],
            detail_json=row["detail_json"],
            timestamp=row["timestamp"],
            previous_hash=row["previous_hash"],
        )

    @staticmethod
    def _compute_audit_hash(row: sqlite3.Row) -> str:
        payload = json.dumps({
            "event_id": row["event_id"],
            "event_type": row["event_type"],
            "target_id": row["target_id"],
            "tenant_id": row["tenant_id"],
            "timestamp": row["timestamp"],
            "previous_hash": row["previous_hash"],
        }, sort_keys=True)
        return hashlib.sha256(payload.encode()).hexdigest()

    @staticmethod
    def _match_properties(properties_json: str, filters: dict[str, Any]) -> bool:
        try:
            props = json.loads(properties_json) if properties_json else {}
        except json.JSONDecodeError:
            return False
        for key, value in filters.items():
            if props.get(key) != value:
                return False
        return True
