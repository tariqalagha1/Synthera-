"""Graph Repository — Abstract Interface for Swappable Graph Storage Backends.

Defines the stable repository contract that all graph storage backends must
implement. This allows the RelationshipGraph to persist nodes and edges to
SQLite, PostgreSQL, or a dedicated graph database without changing
orchestration logic.

Design:
- Abstract base class (ABC) with abstract methods
- All operations are tenant and job scoped
- Optimistic concurrency control via version integers
- Atomic batch operations
- Idempotent upserts (same ID + same content = no-op)
- Full audit trail preservation
"""
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


# ═══════════════════════════════════════════
# Repository Data Transfer Objects
# ═══════════════════════════════════════════

@dataclass
class StoredNode:
    """A node as stored in the persistent backend."""
    node_id: str
    node_type: str
    label: str
    properties_json: str  # JSON-serialized dict
    confidence: float
    provenance_ref: str
    tenant_id: str
    job_id: str
    version: int = 1
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = ""

    def to_dict(self) -> dict:
        import json
        return {
            "node_id": self.node_id,
            "node_type": self.node_type,
            "label": self.label,
            "properties": json.loads(self.properties_json) if self.properties_json else {},
            "confidence": self.confidence,
            "provenance_ref": self.provenance_ref,
            "tenant_id": self.tenant_id,
            "job_id": self.job_id,
            "version": self.version,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


@dataclass
class StoredEdge:
    """An edge as stored in the persistent backend."""
    edge_id: str
    source_node_id: str
    target_node_id: str
    edge_type: str
    confidence: float
    provenance_ref: str
    evidence_ids_json: str  # JSON-serialized list
    tenant_id: str
    job_id: str
    version: int = 1
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = ""

    def to_dict(self) -> dict:
        import json
        return {
            "edge_id": self.edge_id,
            "source_node_id": self.source_node_id,
            "target_node_id": self.target_node_id,
            "edge_type": self.edge_type,
            "confidence": self.confidence,
            "provenance_ref": self.provenance_ref,
            "evidence_ids": json.loads(self.evidence_ids_json) if self.evidence_ids_json else [],
            "tenant_id": self.tenant_id,
            "job_id": self.job_id,
            "version": self.version,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


@dataclass
class AuditRecord:
    """An audit event stored in the persistent backend."""
    event_id: str
    event_type: str
    target_id: str
    tenant_id: str
    job_id: str
    detail_json: str
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    previous_hash: str = ""

    def to_dict(self) -> dict:
        import json
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "target_id": self.target_id,
            "tenant_id": self.tenant_id,
            "job_id": self.job_id,
            "detail": json.loads(self.detail_json) if self.detail_json else {},
            "timestamp": self.timestamp,
            "previous_hash": self.previous_hash,
        }


# ═══════════════════════════════════════════
# Repository Exceptions
# ═══════════════════════════════════════════

class RepositoryError(Exception):
    """Base error for repository operations."""
    pass


class OptimisticLockError(RepositoryError):
    """Version conflict — another writer modified the record concurrently."""
    pass


class DuplicateNodeError(RepositoryError):
    """A node with the same ID already exists."""
    pass


class DuplicateEdgeError(RepositoryError):
    """An edge with the same source/target/type already exists."""
    pass


class TenantIsolationError(RepositoryError):
    """Attempted cross-tenant access."""
    pass


# ═══════════════════════════════════════════
# Abstract Graph Repository
# ═══════════════════════════════════════════

class GraphRepository(ABC):
    """Abstract repository for graph persistence.

    Implementations: SQLiteGraphRepository, PostgresGraphRepository,
    Neo4jGraphRepository, InMemoryGraphRepository.

    All operations are tenant-scoped and job-scoped. Optimistic locking
    via version integers prevents lost updates under concurrent writers.
    """

    # ── Lifecycle ──

    @abstractmethod
    def initialize(self) -> None:
        """Create schema, run migrations, verify integrity."""
        ...

    @abstractmethod
    def close(self) -> None:
        """Close connections, flush writes."""
        ...

    @abstractmethod
    def is_initialized(self) -> bool:
        """Check if the repository is ready for operations."""
        ...

    # ── Node Operations ──

    @abstractmethod
    def insert_node(self, node: StoredNode) -> StoredNode:
        """Insert a new node. Raises DuplicateNodeError if node_id exists."""
        ...

    @abstractmethod
    def upsert_node(self, node: StoredNode) -> StoredNode:
        """Insert or update a node. Returns the stored node with updated version."""
        ...

    @abstractmethod
    def update_node(self, node_id: str, expected_version: int,
                    updates: dict[str, Any]) -> StoredNode:
        """Update a node with optimistic locking.

        Args:
            node_id: Node to update
            expected_version: Version the caller last read
            updates: Dict of field→new_value

        Returns:
            Updated StoredNode with incremented version

        Raises:
            OptimisticLockError: If version doesn't match current
        """
        ...

    @abstractmethod
    def get_node(self, node_id: str, tenant_id: str = "") -> StoredNode | None:
        """Retrieve a node by ID, optionally tenant-scoped."""
        ...

    @abstractmethod
    def delete_node(self, node_id: str, tenant_id: str = "") -> bool:
        """Delete a node. Returns True if deleted, False if not found."""
        ...

    @abstractmethod
    def node_exists(self, node_id: str) -> bool:
        """Check if a node exists."""
        ...

    # ── Edge Operations ──

    @abstractmethod
    def insert_edge(self, edge: StoredEdge) -> StoredEdge:
        """Insert a new edge. Raises DuplicateEdgeError if same src/target/type exists."""
        ...

    @abstractmethod
    def upsert_edge(self, edge: StoredEdge) -> StoredEdge:
        """Insert or update an edge. Returns stored edge with updated version."""
        ...

    @abstractmethod
    def update_edge(self, edge_id: str, expected_version: int,
                    updates: dict[str, Any]) -> StoredEdge:
        """Update an edge with optimistic locking."""
        ...

    @abstractmethod
    def get_edge(self, edge_id: str, tenant_id: str = "") -> StoredEdge | None:
        """Retrieve an edge by ID, optionally tenant-scoped."""
        ...

    @abstractmethod
    def delete_edge(self, edge_id: str, tenant_id: str = "") -> bool:
        """Delete an edge."""
        ...

    @abstractmethod
    def edge_exists_between(self, source_node_id: str, target_node_id: str,
                            edge_type: str, tenant_id: str = "") -> bool:
        """Check if an edge of given type already connects source→target."""
        ...

    # ── Query Operations ──

    @abstractmethod
    def query_nodes(self, tenant_id: str = "", job_id: str = "",
                    node_type: str = "", label_contains: str = "",
                    min_confidence: float = 0.0,
                    property_filters: dict[str, Any] | None = None,
                    limit: int = 1000, offset: int = 0) -> list[StoredNode]:
        """Query nodes with optional filters. Tenant+job isolation enforced."""
        ...

    @abstractmethod
    def query_edges(self, tenant_id: str = "", job_id: str = "",
                    edge_type: str = "", source_node_id: str = "",
                    target_node_id: str = "", min_confidence: float = 0.0,
                    limit: int = 1000, offset: int = 0) -> list[StoredEdge]:
        """Query edges with optional filters."""
        ...

    @abstractmethod
    def get_edges_for_node(self, node_id: str, tenant_id: str = "") -> list[StoredEdge]:
        """Get all outgoing edges from a node."""
        ...

    @abstractmethod
    def get_incoming_edges(self, node_id: str, tenant_id: str = "") -> list[StoredEdge]:
        """Get all edges where this node is the target."""
        ...

    # ── Batch / Transactional Operations ──

    @abstractmethod
    def begin_transaction(self) -> None:
        """Begin an atomic transaction."""
        ...

    @abstractmethod
    def commit(self) -> None:
        """Commit the current transaction."""
        ...

    @abstractmethod
    def rollback(self) -> None:
        """Roll back the current transaction."""
        ...

    @abstractmethod
    def batch_insert_nodes(self, nodes: list[StoredNode]) -> list[StoredNode]:
        """Insert multiple nodes atomically."""
        ...

    @abstractmethod
    def batch_insert_edges(self, edges: list[StoredEdge]) -> list[StoredEdge]:
        """Insert multiple edges atomically."""
        ...

    # ── Reconstruction ──

    @abstractmethod
    def get_all_nodes(self, tenant_id: str = "", job_id: str = "") -> list[StoredNode]:
        """Retrieve all nodes for a tenant/job — used for graph reconstruction."""
        ...

    @abstractmethod
    def get_all_edges(self, tenant_id: str = "", job_id: str = "") -> list[StoredEdge]:
        """Retrieve all edges for a tenant/job — used for graph reconstruction."""
        ...

    @abstractmethod
    def get_adjacency(self, tenant_id: str = "", job_id: str = "") -> dict[str, list[str]]:
        """Get adjacency map: node_id → [edge_ids] for reconstruction."""
        ...

    # ── Audit ──

    @abstractmethod
    def insert_audit(self, record: AuditRecord) -> AuditRecord:
        """Insert an audit record into the persistent audit chain."""
        ...

    @abstractmethod
    def get_audit_trail(self, tenant_id: str = "", job_id: str = "",
                        limit: int = 1000) -> list[AuditRecord]:
        """Retrieve audit trail with optional filters."""
        ...

    # ── Statistics ──

    @abstractmethod
    def count_nodes(self, tenant_id: str = "", job_id: str = "") -> int:
        """Count nodes matching filters."""
        ...

    @abstractmethod
    def count_edges(self, tenant_id: str = "", job_id: str = "") -> int:
        """Count edges matching filters."""
        ...

    # ── Maintenance ──

    @abstractmethod
    def clear_tenant(self, tenant_id: str) -> None:
        """Remove all data for a tenant (compliance/cleanup)."""
        ...

    @abstractmethod
    def clear_job(self, tenant_id: str, job_id: str) -> None:
        """Remove all data for a specific job within a tenant."""
        ...

    @abstractmethod
    def vacuum(self) -> None:
        """Reclaim storage space (backend-specific)."""
        ...
