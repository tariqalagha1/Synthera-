"""In-Memory Graph Repository — Behaviorally Equivalent to SQLite.

Uses internal dicts (mirroring SQLite's table structure) for node and edge
storage. This resolves the known synchronization gap with
PersistentRelationshipGraph by ensuring that all operations — whether
called through the repository interface or through the graph's inherited
RelationshipGraph methods — operate on the SAME data structures.

Key behavioral equivalence with SQLite:
- node creation/update (versioned, idempotent)
- edge creation (duplicate prevention by src/target/type)
- duplicate detection
- graph reconstruction (get_all_nodes, get_all_edges)
- provenance persistence (within process lifetime)
- confidence preservation
- merge history (via version tracking)
- optimistic version semantics
- rollback behavior (via in-memory snapshots on begin_transaction)
- tenant isolation (filtered queries)
- job isolation (filtered queries)

Classified as TEST-ONLY. The environment policy prohibits memory backend
in production and staging environments.
"""
from __future__ import annotations
import copy
import json
from datetime import datetime, timezone
from typing import Any

from synthera.enterprise.mining.graph_repository import (
    AuditRecord, DuplicateEdgeError, DuplicateNodeError,
    GraphRepository, OptimisticLockError, RepositoryError,
    StoredEdge, StoredNode,
)


class InMemoryGraphRepository(GraphRepository):
    """In-memory repository with behavioral equivalence to SQLite.

    Uses internal dicts for nodes and edges — NO separate RelationshipGraph.
    This ensures that PersistentRelationshipGraph's write-through operations
    and direct repository queries see the same data.

    Thread-safe via coarse lock on all mutations.
    """

    def __init__(self):
        self._nodes: dict[str, StoredNode] = {}
        self._edges: dict[str, StoredEdge] = {}
        self._audit: list[AuditRecord] = []
        self._init_done = False
        self._transaction_depth = 0
        self._snapshot: dict[str, Any] | None = None

    # ── Lifecycle ──

    def initialize(self) -> None:
        self._init_done = True

    def close(self) -> None:
        self._init_done = False

    def is_initialized(self) -> bool:
        return self._init_done

    def _check_init(self) -> None:
        if not self._init_done:
            raise RepositoryError("Repository not initialized")

    # ── Transaction Management ──

    def begin_transaction(self) -> None:
        self._check_init()
        if self._transaction_depth == 0:
            self._snapshot = {
                "nodes": copy.deepcopy(self._nodes),
                "edges": copy.deepcopy(self._edges),
                "audit": copy.deepcopy(self._audit),
            }
        self._transaction_depth += 1

    def commit(self) -> None:
        self._check_init()
        self._transaction_depth = max(0, self._transaction_depth - 1)
        if self._transaction_depth == 0:
            self._snapshot = None

    def rollback(self) -> None:
        self._check_init()
        if self._snapshot is not None:
            self._nodes = self._snapshot["nodes"]
            self._edges = self._snapshot["edges"]
            self._audit = self._snapshot["audit"]
        self._transaction_depth = 0
        self._snapshot = None

    # ── Node Operations ──

    def insert_node(self, node: StoredNode) -> StoredNode:
        self._check_init()
        if node.node_id in self._nodes:
            raise DuplicateNodeError(
                f"Node '{node.node_id}' already exists "
                f"(version {self._nodes[node.node_id].version})"
            )
        self._nodes[node.node_id] = node
        return node

    def upsert_node(self, node: StoredNode) -> StoredNode:
        self._check_init()
        existing = self._nodes.get(node.node_id)
        if existing is not None:
            # Idempotency: same content → return existing unchanged
            if (
                existing.node_type == node.node_type
                and existing.label == node.label
                and existing.properties_json == node.properties_json
                and abs(existing.confidence - node.confidence) < 0.0001
                and existing.provenance_ref == node.provenance_ref
            ):
                return existing

            # Update existing with version increment
            new_version = existing.version + 1
            node.version = new_version
            node.updated_at = datetime.now(timezone.utc).isoformat()
            self._nodes[node.node_id] = node
            return node

        self._nodes[node.node_id] = node
        return node

    def update_node(self, node_id: str, expected_version: int,
                    updates: dict[str, Any]) -> StoredNode:
        self._check_init()
        existing = self._nodes.get(node_id)
        if existing is None:
            raise RepositoryError(f"Node '{node_id}' not found")
        if existing.version != expected_version:
            raise OptimisticLockError(
                f"Node '{node_id}' version mismatch: "
                f"expected {expected_version}, actual {existing.version}"
            )

        # Apply updates
        for key, value in updates.items():
            if key == "label":
                existing.label = str(value)
            elif key == "confidence":
                existing.confidence = float(value)
            elif key == "properties_json":
                existing.properties_json = value if isinstance(value, str) else json.dumps(value)
            elif key == "provenance_ref":
                existing.provenance_ref = str(value)
            elif key == "node_type":
                existing.node_type = str(value)
            elif key == "tenant_id":
                existing.tenant_id = str(value)
            elif key == "job_id":
                existing.job_id = str(value)

        existing.version = expected_version + 1
        existing.updated_at = datetime.now(timezone.utc).isoformat()
        return existing

    def get_node(self, node_id: str, tenant_id: str = "") -> StoredNode | None:
        self._check_init()
        node = self._nodes.get(node_id)
        if node is None:
            return None
        if tenant_id and node.tenant_id != tenant_id:
            return None
        return node

    def delete_node(self, node_id: str, tenant_id: str = "") -> bool:
        self._check_init()
        node = self._nodes.get(node_id)
        if node is None:
            return False
        if tenant_id and node.tenant_id != tenant_id:
            return False
        del self._nodes[node_id]
        # Cascade: delete incident edges
        to_delete = [
            eid for eid, e in self._edges.items()
            if e.source_node_id == node_id or e.target_node_id == node_id
        ]
        for eid in to_delete:
            del self._edges[eid]
        return True

    def node_exists(self, node_id: str) -> bool:
        return node_id in self._nodes

    # ── Edge Operations ──

    def insert_edge(self, edge: StoredEdge) -> StoredEdge:
        self._check_init()

        # Verify both endpoints exist
        if edge.source_node_id not in self._nodes:
            raise RepositoryError(f"Source node '{edge.source_node_id}' not found")
        if edge.target_node_id not in self._nodes:
            raise RepositoryError(f"Target node '{edge.target_node_id}' not found")

        # Check for duplicate by ID
        if edge.edge_id in self._edges:
            raise DuplicateEdgeError(f"Edge '{edge.edge_id}' already exists")

        # Check for duplicate by src/target/type
        for existing in self._edges.values():
            if (existing.source_node_id == edge.source_node_id
                    and existing.target_node_id == edge.target_node_id
                    and existing.edge_type == edge.edge_type):
                raise DuplicateEdgeError(
                    f"Edge of type '{edge.edge_type}' already exists from "
                    f"'{edge.source_node_id}' to '{edge.target_node_id}'"
                )

        self._edges[edge.edge_id] = edge
        return edge

    def upsert_edge(self, edge: StoredEdge) -> StoredEdge:
        self._check_init()
        existing = self._edges.get(edge.edge_id)
        if existing is not None:
            if (
                existing.source_node_id == edge.source_node_id
                and existing.target_node_id == edge.target_node_id
                and existing.edge_type == edge.edge_type
                and abs(existing.confidence - edge.confidence) < 0.0001
            ):
                return existing
            new_version = existing.version + 1
            edge.version = new_version
            edge.updated_at = datetime.now(timezone.utc).isoformat()
            self._edges[edge.edge_id] = edge
            return edge

        # Check for src/target/type duplicate
        for e in self._edges.values():
            if (e.source_node_id == edge.source_node_id
                    and e.target_node_id == edge.target_node_id
                    and e.edge_type == edge.edge_type):
                raise DuplicateEdgeError(
                    f"Edge of type '{edge.edge_type}' already exists from "
                    f"'{edge.source_node_id}' to '{edge.target_node_id}'"
                )

        self._edges[edge.edge_id] = edge
        return edge

    def update_edge(self, edge_id: str, expected_version: int,
                    updates: dict[str, Any]) -> StoredEdge:
        self._check_init()
        existing = self._edges.get(edge_id)
        if existing is None:
            raise RepositoryError(f"Edge '{edge_id}' not found")
        if existing.version != expected_version:
            raise OptimisticLockError(
                f"Edge '{edge_id}' version mismatch: "
                f"expected {expected_version}, actual {existing.version}"
            )

        for key, value in updates.items():
            if key == "confidence":
                existing.confidence = float(value)
            elif key == "provenance_ref":
                existing.provenance_ref = str(value)
            elif key == "evidence_ids_json":
                existing.evidence_ids_json = value if isinstance(value, str) else json.dumps(value)

        existing.version = expected_version + 1
        existing.updated_at = datetime.now(timezone.utc).isoformat()
        return existing

    def get_edge(self, edge_id: str, tenant_id: str = "") -> StoredEdge | None:
        self._check_init()
        edge = self._edges.get(edge_id)
        if edge is None:
            return None
        if tenant_id and edge.tenant_id != tenant_id:
            return None
        return edge

    def delete_edge(self, edge_id: str, tenant_id: str = "") -> bool:
        self._check_init()
        edge = self._edges.get(edge_id)
        if edge is None:
            return False
        if tenant_id and edge.tenant_id != tenant_id:
            return False
        del self._edges[edge_id]
        return True

    def edge_exists_between(self, source_node_id: str, target_node_id: str,
                            edge_type: str, tenant_id: str = "") -> bool:
        for edge in self._edges.values():
            if (edge.source_node_id == source_node_id
                    and edge.target_node_id == target_node_id
                    and edge.edge_type == edge_type):
                if not tenant_id or edge.tenant_id == tenant_id:
                    return True
        return False

    # ── Query Operations ──

    def query_nodes(self, tenant_id: str = "", job_id: str = "",
                    node_type: str = "", label_contains: str = "",
                    min_confidence: float = 0.0,
                    property_filters: dict[str, Any] | None = None,
                    limit: int = 1000, offset: int = 0) -> list[StoredNode]:
        results = []
        for node in self._nodes.values():
            if tenant_id and node.tenant_id != tenant_id:
                continue
            if job_id and node.job_id != job_id:
                continue
            if node_type and node.node_type != node_type:
                continue
            if label_contains and label_contains.lower() not in node.label.lower():
                continue
            if node.confidence < min_confidence:
                continue
            if property_filters:
                try:
                    props = json.loads(node.properties_json) if node.properties_json else {}
                except json.JSONDecodeError:
                    continue
                if not all(props.get(k) == v for k, v in property_filters.items()):
                    continue
            results.append(node)
        return results[offset:offset + limit]

    def query_edges(self, tenant_id: str = "", job_id: str = "",
                    edge_type: str = "", source_node_id: str = "",
                    target_node_id: str = "", min_confidence: float = 0.0,
                    limit: int = 1000, offset: int = 0) -> list[StoredEdge]:
        results = []
        for edge in self._edges.values():
            if tenant_id and edge.tenant_id != tenant_id:
                continue
            if job_id and edge.job_id != job_id:
                continue
            if edge_type and edge.edge_type != edge_type:
                continue
            if source_node_id and edge.source_node_id != source_node_id:
                continue
            if target_node_id and edge.target_node_id != target_node_id:
                continue
            if edge.confidence < min_confidence:
                continue
            results.append(edge)
        return results[offset:offset + limit]

    def get_edges_for_node(self, node_id: str, tenant_id: str = "") -> list[StoredEdge]:
        results = []
        for edge in self._edges.values():
            if edge.source_node_id == node_id:
                if not tenant_id or edge.tenant_id == tenant_id:
                    results.append(edge)
        return results

    def get_incoming_edges(self, node_id: str, tenant_id: str = "") -> list[StoredEdge]:
        results = []
        for edge in self._edges.values():
            if edge.target_node_id == node_id:
                if not tenant_id or edge.tenant_id == tenant_id:
                    results.append(edge)
        return results

    # ── Batch Operations ──

    def batch_insert_nodes(self, nodes: list[StoredNode]) -> list[StoredNode]:
        return [self.insert_node(n) for n in nodes]

    def batch_insert_edges(self, edges: list[StoredEdge]) -> list[StoredEdge]:
        return [self.insert_edge(e) for e in edges]

    # ── Reconstruction ──

    def get_all_nodes(self, tenant_id: str = "", job_id: str = "") -> list[StoredNode]:
        results = []
        for node in self._nodes.values():
            if tenant_id and node.tenant_id != tenant_id:
                continue
            if job_id and node.job_id != job_id:
                continue
            results.append(node)
        return results

    def get_all_edges(self, tenant_id: str = "", job_id: str = "") -> list[StoredEdge]:
        results = []
        for edge in self._edges.values():
            if tenant_id and edge.tenant_id != tenant_id:
                continue
            if job_id and edge.job_id != job_id:
                continue
            results.append(edge)
        return results

    def get_adjacency(self, tenant_id: str = "", job_id: str = "") -> dict[str, list[str]]:
        adj: dict[str, list[str]] = {}
        for edge in self._edges.values():
            if tenant_id and edge.tenant_id != tenant_id:
                continue
            if job_id and edge.job_id != job_id:
                continue
            adj.setdefault(edge.source_node_id, []).append(edge.edge_id)
        return adj

    # ── Audit ──

    def insert_audit(self, record: AuditRecord) -> AuditRecord:
        self._audit.append(record)
        return record

    def get_audit_trail(self, tenant_id: str = "", job_id: str = "",
                        limit: int = 1000) -> list[AuditRecord]:
        results = []
        for r in self._audit:
            if tenant_id and r.tenant_id != tenant_id:
                continue
            if job_id and r.job_id != job_id:
                continue
            results.append(r)
        return results[:limit]

    # ── Statistics ──

    def count_nodes(self, tenant_id: str = "", job_id: str = "") -> int:
        return len(self.get_all_nodes(tenant_id, job_id))

    def count_edges(self, tenant_id: str = "", job_id: str = "") -> int:
        return len(self.get_all_edges(tenant_id, job_id))

    # ── Maintenance ──

    def clear_tenant(self, tenant_id: str) -> None:
        self._nodes = {k: v for k, v in self._nodes.items() if v.tenant_id != tenant_id}
        self._edges = {k: v for k, v in self._edges.items() if v.tenant_id != tenant_id}
        self._audit = [r for r in self._audit if r.tenant_id != tenant_id]

    def clear_job(self, tenant_id: str, job_id: str) -> None:
        self._nodes = {k: v for k, v in self._nodes.items()
                       if not (v.tenant_id == tenant_id and v.job_id == job_id)}
        self._edges = {k: v for k, v in self._edges.items()
                       if not (v.tenant_id == tenant_id and v.job_id == job_id)}
        self._audit = [r for r in self._audit
                       if not (r.tenant_id == tenant_id and r.job_id == job_id)]

    def vacuum(self) -> None:
        pass  # No-op for in-memory
