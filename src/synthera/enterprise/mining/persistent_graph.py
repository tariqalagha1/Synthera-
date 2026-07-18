"""Persistent Relationship Graph — Repository-Backed Knowledge Graph.

Extends the existing RelationshipGraph with persistence through the
GraphRepository interface. All mutations are written through to the
configured backend (SQLite, PostgreSQL, etc.) while maintaining the
same in-memory API for zero-change integration with mining agents.

Load-on-start: Graph is reconstructed from storage on initialization.
Write-through: All mutations are immediately persisted.
Optimistic locking: Concurrent mutations detected and rejected.
Job isolation: All nodes and edges are scoped to job_id.

Usage:
    repo = SQLiteGraphRepository(":memory:")
    repo.initialize()
    graph = PersistentRelationshipGraph(repo, tenant_id="t1", job_id="j1")
    graph.add_node(NodeType.FINDING, "Finding 1", tenant_id="t1")
    # ... use exactly like RelationshipGraph ...
"""
from __future__ import annotations
import json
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
)
from synthera.enterprise.mining.mining_types import (
    EdgeType,
    EnrichedFinding,
    EvidenceReference,
    ExtractedFact,
    GraphEdge,
    GraphNode,
    MinedPattern,
    NodeType,
    ResolvedEntity,
)
from synthera.enterprise.mining.relationship_graph import (
    EdgeConflictError,
    GraphStats,
    NodeNotFoundError,
    RelationshipGraph,
    RelationshipGraphError,
)


class PersistentRelationshipGraph(RelationshipGraph):
    """Repository-backed knowledge graph with optimistic concurrency.

    Extends RelationshipGraph with persistence. All mutations write through
    to the configured GraphRepository backend. On construction, the graph
    is reconstructed from storage.

    Thread-safe. Tenant and job isolated.

    Args:
        repository: The GraphRepository backend
        tenant_id: Tenant scope for all operations
        job_id: Job scope for all operations
        auto_load: If True, call load() on construction
    """

    def __init__(
        self,
        repository: GraphRepository,
        tenant_id: str = "",
        job_id: str = "",
        auto_load: bool = True,
    ):
        super().__init__()
        self._repo = repository
        self._tenant_id = tenant_id
        self._job_id = job_id

        if auto_load and repository.is_initialized():
            self.load()

    # ── Persistence Lifecycle ──

    @property
    def repository(self) -> GraphRepository:
        return self._repo

    def load(self) -> int:
        """Load (or reload) the graph from the persistent repository.

        Clears in-memory state and reconstructs all nodes and edges
        for the configured tenant and job.

        Returns:
            Total number of nodes loaded
        """
        self._nodes.clear()
        self._edges.clear()
        self._adjacency.clear()
        self._by_tenant.clear()
        self._by_type.clear()
        self._by_edge_type.clear()

        # Load nodes
        stored_nodes = self._repo.get_all_nodes(
            tenant_id=self._tenant_id, job_id=self._job_id,
        )
        for sn in stored_nodes:
            node = GraphNode(
                node_id=sn.node_id,
                node_type=NodeType(sn.node_type),
                label=sn.label,
                properties=json.loads(sn.properties_json) if sn.properties_json else {},
                confidence=sn.confidence,
                provenance_ref=sn.provenance_ref,
                tenant_id=sn.tenant_id,
            )
            self._nodes[node.node_id] = node
            self._adjacency.setdefault(node.node_id, [])
            if sn.tenant_id:
                self._by_tenant.setdefault(sn.tenant_id, []).append(node.node_id)
            type_key = sn.node_type
            self._by_type.setdefault(type_key, []).append(node.node_id)

        # Load edges
        stored_edges = self._repo.get_all_edges(
            tenant_id=self._tenant_id, job_id=self._job_id,
        )
        for se in stored_edges:
            edge = GraphEdge(
                edge_id=se.edge_id,
                source_node_id=se.source_node_id,
                target_node_id=se.target_node_id,
                edge_type=EdgeType(se.edge_type),
                confidence=se.confidence,
                provenance_ref=se.provenance_ref,
                evidence_ids=json.loads(se.evidence_ids_json) if se.evidence_ids_json else [],
                tenant_id=se.tenant_id,
            )
            self._edges[edge.edge_id] = edge
            self._adjacency.setdefault(edge.source_node_id, []).append(edge.edge_id)
            type_key = se.edge_type
            self._by_edge_type.setdefault(type_key, []).append(edge.edge_id)

        return len(self._nodes)

    # ── Node Operations (write-through) ──

    def add_node(
        self,
        node_type: NodeType,
        label: str,
        properties: dict | None = None,
        confidence: float = 0.0,
        provenance_ref: str = "",
        tenant_id: str = "",
        node_id: str = "",
    ) -> GraphNode:
        # Super creates the in-memory node
        node = super().add_node(
            node_type=node_type, label=label, properties=properties,
            confidence=confidence, provenance_ref=provenance_ref,
            tenant_id=tenant_id or self._tenant_id, node_id=node_id,
        )

        # Persist
        try:
            sn = StoredNode(
                node_id=node.node_id,
                node_type=node_type.value,
                label=label,
                properties_json=json.dumps(properties or {}),
                confidence=confidence,
                provenance_ref=provenance_ref,
                tenant_id=tenant_id or self._tenant_id,
                job_id=self._job_id,
            )
            self._repo.insert_node(sn)
        except DuplicateNodeError:
            pass  # Already persisted — idempotent
        except RepositoryError as e:
            self._audit("PERSIST_ERROR", node.node_id, tenant_id, {"error": str(e)})

        return node

    def add_edge(
        self,
        source_node_id: str,
        target_node_id: str,
        edge_type: EdgeType,
        confidence: float = 0.0,
        provenance_ref: str = "",
        evidence_ids: list[str] | None = None,
        tenant_id: str = "",
        edge_id: str = "",
    ) -> GraphEdge:
        # Super creates the in-memory edge
        edge = super().add_edge(
            source_node_id=source_node_id, target_node_id=target_node_id,
            edge_type=edge_type, confidence=confidence,
            provenance_ref=provenance_ref, evidence_ids=evidence_ids,
            tenant_id=tenant_id or self._tenant_id, edge_id=edge_id,
        )

        # Persist
        try:
            se = StoredEdge(
                edge_id=edge.edge_id,
                source_node_id=source_node_id,
                target_node_id=target_node_id,
                edge_type=edge_type.value,
                confidence=confidence,
                provenance_ref=provenance_ref,
                evidence_ids_json=json.dumps(evidence_ids or []),
                tenant_id=tenant_id or self._tenant_id,
                job_id=self._job_id,
            )
            self._repo.insert_edge(se)
        except DuplicateEdgeError:
            pass
        except RepositoryError as e:
            self._audit("PERSIST_ERROR", edge.edge_id, tenant_id, {"error": str(e)})

        return edge

    # ── Optimistic Update Operations ──

    def update_node_optimistic(self, node_id: str, expected_version: int,
                               updates: dict[str, Any]) -> GraphNode:
        """Update a node with optimistic concurrency control.

        Args:
            node_id: Node to update
            expected_version: Version the caller last read
            updates: Field→value dict

        Returns:
            Updated GraphNode

        Raises:
            OptimisticLockError: If version doesn't match
        """
        sn = self._repo.update_node(node_id, expected_version, updates)

        # Reflect in memory
        node = self._nodes.get(node_id)
        if node is not None:
            if "label" in updates:
                node.label = updates["label"]
            if "confidence" in updates:
                node.confidence = float(updates["confidence"])
            if "properties_json" in updates:
                node.properties = json.loads(updates["properties_json"]) if isinstance(updates["properties_json"], str) else updates["properties_json"]
            if "provenance_ref" in updates:
                node.provenance_ref = updates["provenance_ref"]

        return node

    def update_edge_optimistic(self, edge_id: str, expected_version: int,
                               updates: dict[str, Any]) -> GraphEdge:
        """Update an edge with optimistic concurrency control."""
        se = self._repo.update_edge(edge_id, expected_version, updates)

        edge = self._edges.get(edge_id)
        if edge is not None:
            if "confidence" in updates:
                edge.confidence = float(updates["confidence"])
            if "provenance_ref" in updates:
                edge.provenance_ref = updates["provenance_ref"]

        return edge

    # ── Transaction Support ──

    def begin(self) -> None:
        """Begin an atomic transaction on the repository."""
        self._repo.begin_transaction()

    def commit(self) -> None:
        """Commit the current transaction."""
        self._repo.commit()

    def rollback(self) -> None:
        """Roll back the current transaction. Reloads in-memory state."""
        self._repo.rollback()
        self.load()  # Reconstruct from stable storage

    # ── Reconstruction Verification ──

    def verify_storage_consistency(self) -> dict:
        """Verify in-memory state matches persistent storage.

        Returns:
            Dict with consistency check results
        """
        issues: list[str] = []

        # Check node count
        stored_count = self._repo.count_nodes(self._tenant_id, self._job_id)
        mem_count = len(self._nodes)
        if stored_count != mem_count:
            issues.append(f"Node count mismatch: storage={stored_count}, memory={mem_count}")

        # Check edge count
        stored_edges = self._repo.count_edges(self._tenant_id, self._job_id)
        mem_edges = len(self._edges)
        if stored_edges != mem_edges:
            issues.append(f"Edge count mismatch: storage={stored_edges}, memory={mem_edges}")

        # Spot-check some nodes
        stored_nodes = self._repo.get_all_nodes(self._tenant_id, self._job_id)
        for sn in stored_nodes[:10]:  # Check first 10
            mem_node = self._nodes.get(sn.node_id)
            if mem_node is None:
                issues.append(f"Node {sn.node_id} in storage but not in memory")
            elif mem_node.label != sn.label:
                issues.append(f"Node {sn.node_id} label mismatch")

        return {
            "consistent": len(issues) == 0,
            "issues": issues,
            "stored_nodes": stored_count,
            "memory_nodes": mem_count,
            "stored_edges": stored_edges,
            "memory_edges": mem_edges,
        }

    # ── Statistics (with storage-aware counts) ──

    def compute_graph_stats(self, tenant_id: str = "") -> GraphStats:
        stats = super().compute_graph_stats(tenant_id)
        # Augment with storage-level counts
        stats.total_nodes = self._repo.count_nodes(self._tenant_id, self._job_id)
        stats.total_edges = self._repo.count_edges(self._tenant_id, self._job_id)
        return stats
