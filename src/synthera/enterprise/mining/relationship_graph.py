"""Relationship Graph Builder — Knowledge Graph for Data Mining.

Extends the existing findings graph with mined entities and relationships.
Provides a complete knowledge graph connecting sources, records, entities,
events, findings, hypotheses, tasks, decisions, recommendations, and outputs.

Follows Synthera patterns: UUID-based identifiers, tenant isolation,
provenance tracking, hash-based fingerprinting, version tracking.
"""

from __future__ import annotations

import hashlib
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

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


# ═══════════════════════════════════════════════════════════════════════
# Exceptions
# ═══════════════════════════════════════════════════════════════════════

class RelationshipGraphError(Exception):
    """Base error for relationship graph operations."""
    pass


class NodeNotFoundError(RelationshipGraphError):
    """Referenced node does not exist in the graph."""
    pass


class EdgeConflictError(RelationshipGraphError):
    """Edge between given nodes already exists."""
    pass


# ═══════════════════════════════════════════════════════════════════════
# Graph Statistics
# ═══════════════════════════════════════════════════════════════════════

@dataclass
class GraphStats:
    """Computed statistics for the relationship graph."""
    total_nodes: int = 0
    total_edges: int = 0
    node_type_counts: dict[str, int] = field(default_factory=dict)
    edge_type_counts: dict[str, int] = field(default_factory=dict)
    isolated_nodes: int = 0
    max_degree: int = 0
    max_degree_node_id: str = ""
    avg_degree: float = 0.0
    avg_confidence: float = 0.0
    tenant_id: str = ""
    computed_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict:
        return {
            "total_nodes": self.total_nodes,
            "total_edges": self.total_edges,
            "node_type_counts": self.node_type_counts,
            "edge_type_counts": self.edge_type_counts,
            "isolated_nodes": self.isolated_nodes,
            "max_degree": self.max_degree,
            "max_degree_node_id": self.max_degree_node_id,
            "avg_degree": self.avg_degree,
            "avg_confidence": self.avg_confidence,
            "tenant_id": self.tenant_id,
        }


# ═══════════════════════════════════════════════════════════════════════
# Relationship Graph
# ═══════════════════════════════════════════════════════════════════════

class RelationshipGraph:
    """Knowledge graph builder connecting mined entities and relationships.

    Node types: SOURCE, RECORD, ENTITY, EVENT, FINDING, HYPOTHESIS,
                TASK, DECISION, RECOMMENDATION, OUTPUT

    Edge types: DERIVED_FROM, MENTIONS, RELATED_TO, CAUSED_BY, PRECEDED,
                FOLLOWED, SUPPORTS, CONTRADICTS, DUPLICATES, DEPENDS_ON,
                TRANSFORMED_INTO, REVIEWED_BY, INCLUDED_IN

    Tenant-isolated: queries scoped to tenant_id.
    """

    # ── Initialization ─────────────────────────────────────────────────

    def __init__(self):
        self._nodes: dict[str, GraphNode] = {}          # node_id → node
        self._edges: dict[str, GraphEdge] = {}          # edge_id → edge
        self._adjacency: dict[str, list[str]] = {}      # node_id → [edge_ids]
        self._by_tenant: dict[str, list[str]] = {}      # tenant_id → [node_ids]
        self._by_type: dict[str, list[str]] = {}        # node_type → [node_ids]
        self._by_edge_type: dict[str, list[str]] = {}   # edge_type → [edge_ids]
        self._audit_log: list[dict] = []

    # ── Node Operations ────────────────────────────────────────────────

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
        """Add a node to the graph.

        Args:
            node_type: Type of node (SOURCE, RECORD, ENTITY, etc.)
            label: Human-readable label
            properties: Arbitrary key-value metadata
            confidence: Confidence score [0.0, 1.0]
            provenance_ref: Reference to source provenance record
            tenant_id: Tenant isolation key
            node_id: Optional pre-generated node ID

        Returns:
            The created GraphNode

        Raises:
            RelationshipGraphError: If node_id already exists
        """
        if not node_id:
            node_id = str(uuid4())

        if node_id in self._nodes:
            raise RelationshipGraphError(
                f"Node '{node_id}' already exists in the graph"
            )

        node = GraphNode(
            node_id=node_id,
            node_type=node_type,
            label=label,
            properties=dict(properties or {}),
            confidence=confidence,
            provenance_ref=provenance_ref,
            tenant_id=tenant_id,
        )

        self._nodes[node_id] = node
        self._adjacency.setdefault(node_id, [])

        if tenant_id:
            self._by_tenant.setdefault(tenant_id, []).append(node_id)

        type_key = node_type.value
        self._by_type.setdefault(type_key, []).append(node_id)

        self._audit("NODE_ADDED", node_id, tenant_id, {
            "node_type": type_key,
            "label": label,
        })

        return node

    def get_node(self, node_id: str) -> GraphNode:
        """Retrieve a node by ID.

        Raises:
            NodeNotFoundError: If node_id is not in the graph
        """
        node = self._nodes.get(node_id)
        if node is None:
            raise NodeNotFoundError(f"Node '{node_id}' not found in the graph")
        return node

    def has_node(self, node_id: str) -> bool:
        """Check whether a node exists."""
        return node_id in self._nodes

    # ── Edge Operations ────────────────────────────────────────────────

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
        """Add a directed edge between two nodes.

        Args:
            source_node_id: Source node ID
            target_node_id: Target node ID
            edge_type: Type of relationship
            confidence: Confidence score [0.0, 1.0]
            provenance_ref: Reference to provenance record
            evidence_ids: Evidence IDs supporting this edge
            tenant_id: Tenant isolation key
            edge_id: Optional pre-generated edge ID

        Returns:
            The created GraphEdge

        Raises:
            NodeNotFoundError: If either node does not exist
            EdgeConflictError: If an edge of the same type already connects
                               the same source→target
        """
        if source_node_id not in self._nodes:
            raise NodeNotFoundError(
                f"Source node '{source_node_id}' not found in the graph"
            )
        if target_node_id not in self._nodes:
            raise NodeNotFoundError(
                f"Target node '{target_node_id}' not found in the graph"
            )

        # Prevent exact duplicate edges (same source, target, type)
        existing = self._find_edge(source_node_id, target_node_id, edge_type)
        if existing is not None:
            raise EdgeConflictError(
                f"Edge of type '{edge_type.value}' already exists from "
                f"'{source_node_id}' to '{target_node_id}' "
                f"(edge_id: {existing.edge_id})"
            )

        if not edge_id:
            edge_id = str(uuid4())

        edge = GraphEdge(
            edge_id=edge_id,
            source_node_id=source_node_id,
            target_node_id=target_node_id,
            edge_type=edge_type,
            confidence=confidence,
            provenance_ref=provenance_ref,
            evidence_ids=list(evidence_ids or []),
            tenant_id=tenant_id,
        )

        self._edges[edge_id] = edge
        self._adjacency.setdefault(source_node_id, []).append(edge_id)

        type_key = edge_type.value
        self._by_edge_type.setdefault(type_key, []).append(edge_id)

        self._audit("EDGE_ADDED", edge_id, tenant_id, {
            "edge_type": type_key,
            "source": source_node_id,
            "target": target_node_id,
        })

        return edge

    def get_edge(self, edge_id: str) -> GraphEdge:
        """Retrieve an edge by ID.

        Raises:
            RelationshipGraphError: If edge_id is not in the graph
        """
        edge = self._edges.get(edge_id)
        if edge is None:
            raise RelationshipGraphError(f"Edge '{edge_id}' not found in the graph")
        return edge

    def get_edges_for_node(self, node_id: str) -> list[GraphEdge]:
        """Get all edges incident to a node (outgoing)."""
        if node_id not in self._nodes:
            raise NodeNotFoundError(f"Node '{node_id}' not found")
        edge_ids = self._adjacency.get(node_id, [])
        return [self._edges[eid] for eid in edge_ids if eid in self._edges]

    def get_incoming_edges(self, node_id: str) -> list[GraphEdge]:
        """Get all edges where this node is the target."""
        if node_id not in self._nodes:
            raise NodeNotFoundError(f"Node '{node_id}' not found")
        return [
            e for e in self._edges.values()
            if e.target_node_id == node_id
        ]

    def _find_edge(
        self, source_node_id: str, target_node_id: str,
        edge_type: EdgeType | None = None,
    ) -> GraphEdge | None:
        """Find an existing edge between two nodes, optionally filtered by type."""
        for edge in self._edges.values():
            if edge.source_node_id == source_node_id and edge.target_node_id == target_node_id:
                if edge_type is None or edge.edge_type == edge_type:
                    return edge
        return None

    # ── Build Methods ───────────────────────────────────────────────────

    def build_from_extraction(
        self,
        facts: list[ExtractedFact],
        tenant_id: str = "",
    ) -> dict[str, list[str]]:
        """Build graph nodes and edges from extracted facts.

        Creates ENTITY nodes for each fact and DERIVED_FROM edges linking
        entities back to their source records.

        Args:
            facts: List of extracted facts
            tenant_id: Tenant scope

        Returns:
            Dict mapping category to list of created node/edge IDs:
            {"node_ids": [...], "edge_ids": [...]}
        """
        created_nodes: list[str] = []
        created_edges: list[str] = []

        # Build a lookup: source_record_id → node_id for RECORD nodes
        record_node_map: dict[str, str] = {}

        for fact in facts:
            # Create ENTITY node for the extracted fact
            fact_node = self.add_node(
                node_type=NodeType.ENTITY,
                label=fact.entity_value,
                properties={
                    "entity_type": fact.entity_type.value,
                    "extraction_method": fact.extraction_method.value,
                    "context_snippet": fact.context_snippet,
                    "fact_id": fact.fact_id,
                },
                confidence=fact.confidence_score,
                provenance_ref=fact.fact_id,
                tenant_id=fact.tenant_id or tenant_id,
            )
            created_nodes.append(fact_node.node_id)

            # Ensure RECORD node exists for the source record
            record_nid: str = ""
            if fact.source_record_id:
                record_nid = record_node_map.get(fact.source_record_id, "")
                if not record_nid:
                    try:
                        record_node = self.add_node(
                            node_type=NodeType.RECORD,
                            label=f"Record {fact.source_record_id[:8]}",
                            properties={
                                "record_id": fact.source_record_id,
                                "ingestion_id": fact.source_ingestion_id,
                            },
                            provenance_ref=fact.source_record_id,
                            tenant_id=fact.tenant_id or tenant_id,
                        )
                        record_nid = record_node.node_id
                        created_nodes.append(record_nid)
                        record_node_map[fact.source_record_id] = record_nid
                    except RelationshipGraphError:
                        # RECORD might already exist; attempt lookup
                        for nid, n in self._nodes.items():
                            if (n.properties.get("record_id") == fact.source_record_id
                                    and n.node_type == NodeType.RECORD):
                                record_nid = nid
                                record_node_map[fact.source_record_id] = nid
                                break

                if record_nid:
                    # Create DERIVED_FROM edge: ENTITY → RECORD
                    try:
                        edge = self.add_edge(
                            source_node_id=fact_node.node_id,
                            target_node_id=record_nid,
                            edge_type=EdgeType.DERIVED_FROM,
                            confidence=fact.confidence_score,
                            provenance_ref=fact.fact_id,
                            tenant_id=fact.tenant_id or tenant_id,
                        )
                        created_edges.append(edge.edge_id)
                    except EdgeConflictError:
                        pass  # Edge already exists; skip

            # Create MENTIONS edge: RECORD → ENTITY (reverse direction)
            if record_nid:
                try:
                    edge = self.add_edge(
                        source_node_id=record_nid,
                        target_node_id=fact_node.node_id,
                        edge_type=EdgeType.MENTIONS,
                        confidence=fact.confidence_score,
                        provenance_ref=fact.fact_id,
                        tenant_id=fact.tenant_id or tenant_id,
                    )
                    created_edges.append(edge.edge_id)
                except EdgeConflictError:
                    pass

        self._audit("BUILD_FROM_EXTRACTION", "", tenant_id, {
            "facts_processed": len(facts),
            "nodes_created": len(created_nodes),
            "edges_created": len(created_edges),
        })

        return {"node_ids": created_nodes, "edge_ids": created_edges}

    def build_from_patterns(
        self,
        patterns: list[MinedPattern],
        tenant_id: str = "",
    ) -> dict[str, list[str]]:
        """Build graph nodes and edges from mined patterns.

        Creates relationships based on pattern detection:
        - CORRELATION → RELATED_TO
        - CAUSAL claims → CAUSED_BY
        - SEQUENCE → PRECEDED / FOLLOWED
        - SUPPORTS/CONTRADICTS → SUPPORTS / CONTRADICTS edges

        Args:
            patterns: List of mined patterns
            tenant_id: Tenant scope

        Returns:
            Dict with created node_ids and edge_ids
        """
        created_nodes: list[str] = []
        created_edges: list[str] = []

        for pattern in patterns:
            # Ensure ENTITY nodes exist for entities involved
            entity_node_ids: list[str] = []
            for entity_id in pattern.entities_involved:
                existing = self._resolve_or_create_entity_node(
                    entity_id, pattern.tenant_id or tenant_id, pattern.pattern_id
                )
                if existing:
                    entity_node_ids.append(existing)

            # Map pattern type to edge types
            edge_types = self._pattern_to_edge_types(pattern)

            # Create edges between involved entities
            if len(entity_node_ids) >= 2:
                for edge_type in edge_types:
                    for i in range(len(entity_node_ids) - 1):
                        try:
                            edge = self.add_edge(
                                source_node_id=entity_node_ids[i],
                                target_node_id=entity_node_ids[i + 1],
                                edge_type=edge_type,
                                confidence=pattern.confidence,
                                provenance_ref=pattern.pattern_id,
                                evidence_ids=(
                                    pattern.supporting_evidence
                                    + pattern.contradicting_evidence
                                ),
                                tenant_id=pattern.tenant_id or tenant_id,
                            )
                            created_edges.append(edge.edge_id)
                        except EdgeConflictError:
                            pass

            # Create EVENT node for the pattern itself if it represents an event
            if pattern.pattern_type.value in (
                "RECURRING_EVENT", "BEHAVIOR_CHANGE", "ANOMALY"
            ):
                try:
                    event_node = self.add_node(
                        node_type=NodeType.EVENT,
                        label=pattern.pattern_name or pattern.description[:80],
                        properties={
                            "pattern_type": pattern.pattern_type.value,
                            "pattern_id": pattern.pattern_id,
                            "description": pattern.description,
                            "statistical_significance": pattern.statistical_significance,
                        },
                        confidence=pattern.confidence,
                        provenance_ref=pattern.pattern_id,
                        tenant_id=pattern.tenant_id or tenant_id,
                    )
                    created_nodes.append(event_node.node_id)

                    # Link event to entities
                    for eid in entity_node_ids:
                        try:
                            edge = self.add_edge(
                                source_node_id=event_node.node_id,
                                target_node_id=eid,
                                edge_type=EdgeType.RELATED_TO,
                                confidence=pattern.confidence,
                                provenance_ref=pattern.pattern_id,
                                tenant_id=pattern.tenant_id or tenant_id,
                            )
                            created_edges.append(edge.edge_id)
                        except EdgeConflictError:
                            pass
                except RelationshipGraphError:
                    pass

        self._audit("BUILD_FROM_PATTERNS", "", tenant_id, {
            "patterns_processed": len(patterns),
            "nodes_created": len(created_nodes),
            "edges_created": len(created_edges),
        })

        return {"node_ids": created_nodes, "edge_ids": created_edges}

    def build_from_enrichment(
        self,
        enriched_findings: list[EnrichedFinding],
        tenant_id: str = "",
    ) -> dict[str, list[str]]:
        """Build graph nodes and edges from enriched findings.

        Creates FINDING nodes with SUPPORTS/CONTRADICTS edges to evidence,
        and RELATED_TO edges to other findings.

        Args:
            enriched_findings: List of enriched findings
            tenant_id: Tenant scope

        Returns:
            Dict with created node_ids and edge_ids
        """
        created_nodes: list[str] = []
        created_edges: list[str] = []

        for finding in enriched_findings:
            # Create FINDING node
            try:
                finding_node = self.add_node(
                    node_type=NodeType.FINDING,
                    label=finding.original_finding_ref or f"Finding {finding.finding_id[:8]}",
                    properties={
                        "finding_id": finding.finding_id,
                        "trend_direction": finding.trend_direction,
                        "estimated_impact": finding.estimated_impact,
                        "enrichment_version": finding.enrichment_version,
                        "scores": finding.scores.to_dict(),
                    },
                    confidence=finding.scores.confidence_score,
                    provenance_ref=finding.finding_id,
                    tenant_id=finding.tenant_id or tenant_id,
                )
                created_nodes.append(finding_node.node_id)
            except RelationshipGraphError:
                # Finding node may already exist; find it
                for nid, n in self._nodes.items():
                    if n.properties.get("finding_id") == finding.finding_id:
                        finding_node = n
                        break
                else:
                    continue  # Can't proceed without the node

            # Link supporting evidence
            for evidence in finding.supporting_evidence:
                evidence_nid = self._ensure_evidence_node(
                    evidence, finding.tenant_id or tenant_id, created_nodes
                )
                if evidence_nid:
                    try:
                        edge = self.add_edge(
                            source_node_id=evidence_nid,
                            target_node_id=finding_node.node_id,
                            edge_type=EdgeType.SUPPORTS,
                            confidence=finding.scores.confidence_score,
                            provenance_ref=evidence.reference_id,
                            tenant_id=finding.tenant_id or tenant_id,
                        )
                        created_edges.append(edge.edge_id)
                    except EdgeConflictError:
                        pass

            # Link contradicting evidence
            for evidence in finding.contradicting_evidence:
                evidence_nid = self._ensure_evidence_node(
                    evidence, finding.tenant_id or tenant_id, created_nodes
                )
                if evidence_nid:
                    try:
                        edge = self.add_edge(
                            source_node_id=evidence_nid,
                            target_node_id=finding_node.node_id,
                            edge_type=EdgeType.CONTRADICTS,
                            confidence=finding.scores.confidence_score,
                            provenance_ref=evidence.reference_id,
                            tenant_id=finding.tenant_id or tenant_id,
                        )
                        created_edges.append(edge.edge_id)
                    except EdgeConflictError:
                        pass

            # Link related findings
            for related_id in finding.related_findings:
                related_nid = self._resolve_or_create_finding_node(
                    related_id, finding.tenant_id or tenant_id, created_nodes
                )
                if related_nid:
                    try:
                        edge = self.add_edge(
                            source_node_id=finding_node.node_id,
                            target_node_id=related_nid,
                            edge_type=EdgeType.RELATED_TO,
                            provenance_ref=finding.finding_id,
                            tenant_id=finding.tenant_id or tenant_id,
                        )
                        created_edges.append(edge.edge_id)
                    except EdgeConflictError:
                        pass

            # Link historical examples
            for hist_id in finding.historical_examples:
                hist_nid = self._resolve_or_create_finding_node(
                    hist_id, finding.tenant_id or tenant_id, created_nodes
                )
                if hist_nid:
                    try:
                        edge = self.add_edge(
                            source_node_id=hist_nid,
                            target_node_id=finding_node.node_id,
                            edge_type=EdgeType.PRECEDED,
                            provenance_ref=finding.finding_id,
                            tenant_id=finding.tenant_id or tenant_id,
                        )
                        created_edges.append(edge.edge_id)
                        # Also add INVERSE edge
                        self.add_edge(
                            source_node_id=finding_node.node_id,
                            target_node_id=hist_nid,
                            edge_type=EdgeType.FOLLOWED,
                            provenance_ref=finding.finding_id,
                            tenant_id=finding.tenant_id or tenant_id,
                        )
                    except EdgeConflictError:
                        pass

        self._audit("BUILD_FROM_ENRICHMENT", "", tenant_id, {
            "findings_processed": len(enriched_findings),
            "nodes_created": len(created_nodes),
            "edges_created": len(created_edges),
        })

        return {"node_ids": created_nodes, "edge_ids": created_edges}

    def build_provenance_chain(
        self,
        evidence: EvidenceReference,
        tenant_id: str = "",
    ) -> list[str]:
        """Build a complete provenance chain in the graph from an evidence reference.

        Creates nodes and edges representing the full chain:
        SOURCE → RECORD → ENTITY (extracted fact) → PATTERN → FINDING

        Args:
            evidence: Evidence reference with full chain IDs
            tenant_id: Tenant scope

        Returns:
            List of created edge IDs in the chain
        """
        edge_ids: list[str] = []
        previous_node_id: str = ""
        tid = evidence.tenant_id or tenant_id

        # Step 1: SOURCE node
        if evidence.source_id:
            source_node = self._add_node_if_missing(
                node_type=NodeType.SOURCE,
                label=f"Source {evidence.source_id[:8]}",
                properties={"source_id": evidence.source_id},
                provenance_ref=evidence.source_id,
                tenant_id=tid,
            )
            previous_node_id = source_node.node_id

        # Step 2: Ingestion → RECORD node (via ingestion_id)
        record_node: GraphNode | None = None
        if evidence.ingestion_id:
            record_node = self._add_node_if_missing(
                node_type=NodeType.RECORD,
                label=f"Record {evidence.normalized_record_id[:8]}" if evidence.normalized_record_id else f"Ingestion {evidence.ingestion_id[:8]}",
                properties={
                    "ingestion_id": evidence.ingestion_id,
                    "normalized_record_id": evidence.normalized_record_id,
                },
                provenance_ref=evidence.ingestion_id,
                tenant_id=tid,
            )
            if previous_node_id:
                try:
                    edge = self.add_edge(
                        source_node_id=record_node.node_id,
                        target_node_id=previous_node_id,
                        edge_type=EdgeType.DERIVED_FROM,
                        provenance_ref=evidence.reference_id,
                        tenant_id=tid,
                    )
                    edge_ids.append(edge.edge_id)
                except (EdgeConflictError, NodeNotFoundError):
                    pass
            previous_node_id = record_node.node_id

        # Step 3: Extracted fact → ENTITY node
        if evidence.extracted_fact_id:
            entity_node = self._add_node_if_missing(
                node_type=NodeType.ENTITY,
                label=f"Fact {evidence.extracted_fact_id[:8]}",
                properties={"extracted_fact_id": evidence.extracted_fact_id},
                provenance_ref=evidence.extracted_fact_id,
                tenant_id=tid,
            )
            if previous_node_id:
                try:
                    edge = self.add_edge(
                        source_node_id=entity_node.node_id,
                        target_node_id=previous_node_id,
                        edge_type=EdgeType.DERIVED_FROM,
                        provenance_ref=evidence.reference_id,
                        tenant_id=tid,
                    )
                    edge_ids.append(edge.edge_id)
                except (EdgeConflictError, NodeNotFoundError):
                    pass
            previous_node_id = entity_node.node_id

        # Step 4: Pattern node (if applicable)
        if evidence.pattern_id:
            pattern_node = self._add_node_if_missing(
                node_type=NodeType.EVENT,
                label=f"Pattern {evidence.pattern_id[:8]}",
                properties={"pattern_id": evidence.pattern_id},
                provenance_ref=evidence.pattern_id,
                tenant_id=tid,
            )
            if previous_node_id:
                try:
                    edge = self.add_edge(
                        source_node_id=pattern_node.node_id,
                        target_node_id=previous_node_id,
                        edge_type=EdgeType.RELATED_TO,
                        provenance_ref=evidence.reference_id,
                        tenant_id=tid,
                    )
                    edge_ids.append(edge.edge_id)
                except (EdgeConflictError, NodeNotFoundError):
                    pass
            previous_node_id = pattern_node.node_id

        # Step 5: Finding node
        finding_node: GraphNode | None = None
        if evidence.finding_id:
            finding_node = self._add_node_if_missing(
                node_type=NodeType.FINDING,
                label=f"Finding {evidence.finding_id[:8]}",
                properties={"finding_id": evidence.finding_id},
                provenance_ref=evidence.finding_id,
                tenant_id=tid,
            )
            if previous_node_id:
                try:
                    edge = self.add_edge(
                        source_node_id=finding_node.node_id,
                        target_node_id=previous_node_id,
                        edge_type=EdgeType.DERIVED_FROM,
                        provenance_ref=evidence.reference_id,
                        tenant_id=tid,
                    )
                    edge_ids.append(edge.edge_id)
                except (EdgeConflictError, NodeNotFoundError):
                    pass

        # If contradictory evidence exists, add CONTRADICTS edges
        if evidence.has_contradictory_evidence and evidence.contradictory_references:
            if finding_node:
                for contra_ref in evidence.contradictory_references:
                    contra_nid = self._add_node_if_missing(
                        node_type=NodeType.FINDING,
                        label=f"Contradiction {contra_ref[:8]}",
                        properties={"contradiction_ref": contra_ref},
                        provenance_ref=contra_ref,
                        tenant_id=tid,
                    ).node_id
                    try:
                        edge = self.add_edge(
                            source_node_id=contra_nid,
                            target_node_id=finding_node.node_id,
                            edge_type=EdgeType.CONTRADICTS,
                            provenance_ref=evidence.reference_id,
                            tenant_id=tid,
                        )
                        edge_ids.append(edge.edge_id)
                    except (EdgeConflictError, NodeNotFoundError):
                        pass

        self._audit("PROVENANCE_CHAIN_BUILT", evidence.reference_id, tid, {
            "edges_created": len(edge_ids),
            "provenance_complete": evidence.provenance_complete(),
        })

        return edge_ids

    # ── Query Methods ───────────────────────────────────────────────────

    def query_nodes(
        self,
        node_type: NodeType | None = None,
        tenant_id: str = "",
        label_contains: str = "",
        min_confidence: float = 0.0,
        property_filters: dict | None = None,
    ) -> list[GraphNode]:
        """Query nodes with optional filters.

        Args:
            node_type: Filter by node type
            tenant_id: Filter by tenant
            label_contains: Substring match on label (case-insensitive)
            min_confidence: Minimum confidence threshold
            property_filters: Dict of property key→value to match

        Returns:
            List of matching GraphNode objects
        """
        # Start with type-filtered or all nodes
        if node_type:
            candidate_ids = self._by_type.get(node_type.value, [])
        else:
            candidate_ids = list(self._nodes.keys())

        results: list[GraphNode] = []
        for nid in candidate_ids:
            node = self._nodes.get(nid)
            if node is None:
                continue

            # Tenant filter
            if tenant_id and node.tenant_id and node.tenant_id != tenant_id:
                continue

            # Label substring filter
            if label_contains and label_contains.lower() not in node.label.lower():
                continue

            # Confidence threshold
            if node.confidence < min_confidence:
                continue

            # Property filters
            if property_filters:
                match = True
                for key, value in property_filters.items():
                    if node.properties.get(key) != value:
                        match = False
                        break
                if not match:
                    continue

            results.append(node)

        return results

    def query_edges(
        self,
        edge_type: EdgeType | None = None,
        tenant_id: str = "",
        source_node_id: str = "",
        target_node_id: str = "",
        min_confidence: float = 0.0,
    ) -> list[GraphEdge]:
        """Query edges with optional filters.

        Args:
            edge_type: Filter by edge type
            tenant_id: Filter by tenant
            source_node_id: Filter by source node
            target_node_id: Filter by target node
            min_confidence: Minimum confidence threshold

        Returns:
            List of matching GraphEdge objects
        """
        if edge_type:
            candidate_ids = self._by_edge_type.get(edge_type.value, [])
        else:
            candidate_ids = list(self._edges.keys())

        results: list[GraphEdge] = []
        for eid in candidate_ids:
            edge = self._edges.get(eid)
            if edge is None:
                continue

            if tenant_id and edge.tenant_id and edge.tenant_id != tenant_id:
                continue
            if source_node_id and edge.source_node_id != source_node_id:
                continue
            if target_node_id and edge.target_node_id != target_node_id:
                continue
            if edge.confidence < min_confidence:
                continue

            results.append(edge)

        return results

    def get_subgraph(
        self,
        root_node_id: str,
        max_depth: int = 3,
        edge_types: list[EdgeType] | None = None,
        direction: str = "outgoing",
    ) -> dict[str, list[dict]]:
        """Extract a subgraph centered on a root node via BFS.

        Args:
            root_node_id: Starting node ID
            max_depth: Maximum traversal depth (1 = immediate neighbors)
            edge_types: Optional list of edge types to traverse
            direction: "outgoing", "incoming", or "both"

        Returns:
            Dict with "nodes" and "edges" lists (as dicts)
        """
        if root_node_id not in self._nodes:
            raise NodeNotFoundError(f"Root node '{root_node_id}' not found")

        visited_nodes: set[str] = set()
        visited_edges: set[str] = set()
        queue: deque[tuple[str, int]] = deque([(root_node_id, 0)])
        visited_nodes.add(root_node_id)
        edge_type_values = {et.value for et in (edge_types or [])}

        while queue:
            current_id, depth = queue.popleft()
            if depth >= max_depth:
                continue

            # Outgoing edges
            if direction in ("outgoing", "both"):
                for eid in self._adjacency.get(current_id, []):
                    edge = self._edges.get(eid)
                    if edge is None:
                        continue
                    if edge_type_values and edge.edge_type.value not in edge_type_values:
                        continue
                    visited_edges.add(eid)
                    if edge.target_node_id not in visited_nodes:
                        visited_nodes.add(edge.target_node_id)
                        queue.append((edge.target_node_id, depth + 1))

            # Incoming edges
            if direction in ("incoming", "both"):
                for eid, edge in self._edges.items():
                    if edge.target_node_id == current_id:
                        if edge_type_values and edge.edge_type.value not in edge_type_values:
                            continue
                        visited_edges.add(eid)
                        if edge.source_node_id not in visited_nodes:
                            visited_nodes.add(edge.source_node_id)
                            queue.append((edge.source_node_id, depth + 1))

        return {
            "nodes": [self._nodes[nid].to_dict() for nid in visited_nodes if nid in self._nodes],
            "edges": [self._edges[eid].to_dict() for eid in visited_edges if eid in self._edges],
        }

    # ── Statistics ──────────────────────────────────────────────────────

    def compute_graph_stats(self, tenant_id: str = "") -> GraphStats:
        """Compute statistics for the current graph state.

        Args:
            tenant_id: Optionally scope stats to a tenant

        Returns:
            GraphStats dataclass with computed metrics
        """
        if tenant_id:
            tenant_node_ids = set(self._by_tenant.get(tenant_id, []))
            nodes_subset = {
                nid: node for nid, node in self._nodes.items()
                if nid in tenant_node_ids
            }
            edges_subset = {
                eid: edge for eid, edge in self._edges.items()
                if edge.source_node_id in tenant_node_ids
                or edge.target_node_id in tenant_node_ids
            }
        else:
            nodes_subset = self._nodes
            edges_subset = self._edges

        total_nodes = len(nodes_subset)
        total_edges = len(edges_subset)

        # Node type counts
        node_type_counts: dict[str, int] = defaultdict(int)
        for node in nodes_subset.values():
            node_type_counts[node.node_type.value] += 1

        # Edge type counts
        edge_type_counts: dict[str, int] = defaultdict(int)
        for edge in edges_subset.values():
            edge_type_counts[edge.edge_type.value] += 1

        # Degree computation
        degree: dict[str, int] = defaultdict(int)
        for edge in edges_subset.values():
            degree[edge.source_node_id] += 1
            degree[edge.target_node_id] += 1

        isolated_nodes = sum(
            1 for nid in nodes_subset
            if degree.get(nid, 0) == 0
        )

        max_degree = 0
        max_degree_node_id = ""
        for nid, deg in degree.items():
            if deg > max_degree:
                max_degree = deg
                max_degree_node_id = nid

        avg_degree = (
            round(sum(degree.values()) / max(total_nodes, 1), 2)
            if total_nodes > 0
            else 0.0
        )

        # Average confidence
        if total_nodes > 0:
            avg_confidence = round(
                sum(n.confidence for n in nodes_subset.values()) / total_nodes, 4
            )
        else:
            avg_confidence = 0.0

        return GraphStats(
            total_nodes=total_nodes,
            total_edges=total_edges,
            node_type_counts=dict(node_type_counts),
            edge_type_counts=dict(edge_type_counts),
            isolated_nodes=isolated_nodes,
            max_degree=max_degree,
            max_degree_node_id=max_degree_node_id,
            avg_degree=avg_degree,
            avg_confidence=avg_confidence,
            tenant_id=tenant_id,
        )

    # ── Helpers ─────────────────────────────────────────────────────────

    def _add_node_if_missing(
        self,
        node_type: NodeType,
        label: str,
        properties: dict,
        provenance_ref: str,
        tenant_id: str,
    ) -> GraphNode:
        """Add a node only if a node with the same provenance_ref doesn't already exist."""
        # Check for existing node with same provenance_ref
        for nid, node in self._nodes.items():
            if node.provenance_ref == provenance_ref and node.node_type == node_type:
                return node

        return self.add_node(
            node_type=node_type,
            label=label,
            properties=properties,
            provenance_ref=provenance_ref,
            tenant_id=tenant_id,
        )

    def _resolve_or_create_entity_node(
        self, entity_id: str, tenant_id: str, provenance_ref: str,
    ) -> str:
        """Find an existing ENTITY node by entity_id in properties, or create one."""
        for nid, node in self._nodes.items():
            if (node.node_type == NodeType.ENTITY
                    and node.properties.get("entity_id") == entity_id):
                return nid

        # Check if any node has this provenance_ref
        for nid, node in self._nodes.items():
            if node.provenance_ref == entity_id:
                return nid

        node = self.add_node(
            node_type=NodeType.ENTITY,
            label=f"Entity {entity_id[:8]}",
            properties={"entity_id": entity_id},
            provenance_ref=provenance_ref,
            tenant_id=tenant_id,
        )
        return node.node_id

    def _resolve_or_create_finding_node(
        self, finding_id: str, tenant_id: str,
        created_nodes: list[str],
    ) -> str | None:
        """Find or create a FINDING node."""
        for nid, node in self._nodes.items():
            if (node.node_type == NodeType.FINDING
                    and node.properties.get("finding_id") == finding_id):
                return nid

        try:
            node = self.add_node(
                node_type=NodeType.FINDING,
                label=f"Finding {finding_id[:8]}",
                properties={"finding_id": finding_id},
                provenance_ref=finding_id,
                tenant_id=tenant_id,
            )
            created_nodes.append(node.node_id)
            return node.node_id
        except RelationshipGraphError:
            return None

    def _ensure_evidence_node(
        self, evidence: EvidenceReference, tenant_id: str,
        created_nodes: list[str],
    ) -> str | None:
        """Ensure an evidence node exists in the graph."""
        for nid, node in self._nodes.items():
            if node.provenance_ref == evidence.reference_id:
                return nid

        try:
            node = self.add_node(
                node_type=NodeType.FINDING,
                label=f"Evidence {evidence.reference_id[:8]}",
                properties={
                    "reference_id": evidence.reference_id,
                    "source_id": evidence.source_id,
                    "is_verified": evidence.is_verified,
                },
                provenance_ref=evidence.reference_id,
                tenant_id=evidence.tenant_id or tenant_id,
            )
            created_nodes.append(node.node_id)
            return node.node_id
        except RelationshipGraphError:
            return None

    def _pattern_to_edge_types(self, pattern: MinedPattern) -> list[EdgeType]:
        """Map a mined pattern to appropriate edge types."""
        mapping: dict[str, list[EdgeType]] = {
            "CORRELATION": [EdgeType.RELATED_TO],
            "CO_OCCURRENCE": [EdgeType.RELATED_TO],
            "FREQUENCY": [EdgeType.RELATED_TO],
            "TEMPORAL_TREND": [EdgeType.PRECEDED],
            "RECURRING_EVENT": [EdgeType.RELATED_TO],
            "CLUSTER": [EdgeType.RELATED_TO],
            "SEQUENCE": [EdgeType.PRECEDED, EdgeType.FOLLOWED],
            "DEPENDENCY": [EdgeType.DEPENDS_ON],
            "OUTLIER": [EdgeType.RELATED_TO],
            "ANOMALY": [EdgeType.RELATED_TO],
            "EMERGING_THEME": [EdgeType.RELATED_TO],
            "BEHAVIOR_CHANGE": [EdgeType.RELATED_TO],
            "REPEATED_CAUSE": [EdgeType.CAUSED_BY],
            "REPEATED_OUTCOME": [EdgeType.CAUSED_BY],
        }

        edge_types = mapping.get(pattern.pattern_type.value, [EdgeType.RELATED_TO])

        # Evidence-direction overrides
        if pattern.evidence_direction.value == "SUPPORTS":
            if EdgeType.RELATED_TO in edge_types:
                edge_types = [EdgeType.SUPPORTS if e == EdgeType.RELATED_TO else e for e in edge_types]
        elif pattern.evidence_direction.value == "CONTRADICTS":
            if EdgeType.RELATED_TO in edge_types:
                edge_types = [EdgeType.CONTRADICTS if e == EdgeType.RELATED_TO else e for e in edge_types]

        return edge_types

    # ── Audit ───────────────────────────────────────────────────────────

    def _audit(self, event: str, entity_id: str, tenant_id: str,
               detail: dict) -> None:
        self._audit_log.append({
            "event": event,
            "entity_id": entity_id,
            "tenant_id": tenant_id,
            "detail": detail,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

    def get_audit_log(self, tenant_id: str = "") -> list[dict]:
        """Get the audit log, optionally filtered by tenant."""
        if tenant_id:
            return [e for e in self._audit_log if e["tenant_id"] == tenant_id]
        return list(self._audit_log)

    # ── Graph-wide Operations ───────────────────────────────────────────

    def node_count(self) -> int:
        """Total number of nodes in the graph."""
        return len(self._nodes)

    def edge_count(self) -> int:
        """Total number of edges in the graph."""
        return len(self._edges)

    def get_all_nodes(self) -> list[GraphNode]:
        """Return all nodes."""
        return list(self._nodes.values())

    def get_all_edges(self) -> list[GraphEdge]:
        """Return all edges."""
        return list(self._edges.values())

    def to_dict(self) -> dict:
        """Serialize the entire graph to a dictionary."""
        return {
            "nodes": [n.to_dict() for n in self._nodes.values()],
            "edges": [e.to_dict() for e in self._edges.values()],
            "stats": self.compute_graph_stats().to_dict(),
        }

    def clear_tenant(self, tenant_id: str) -> int:
        """Remove all nodes and edges for a specific tenant.

        Returns:
            Number of nodes removed
        """
        tenant_node_ids = set(self._by_tenant.get(tenant_id, []))
        count = 0

        for nid in list(tenant_node_ids):
            if nid in self._nodes:
                # Remove incident edges
                incident_edges = list(self._adjacency.get(nid, []))
                for eid in incident_edges:
                    if eid in self._edges:
                        del self._edges[eid]
                        # Remove from edge type index
                        for et_list in self._by_edge_type.values():
                            if eid in et_list:
                                et_list.remove(eid)
                del self._nodes[nid]
                self._adjacency.pop(nid, None)
                count += 1

        self._by_tenant.pop(tenant_id, None)
        self._audit("TENANT_CLEARED", "", tenant_id, {"nodes_removed": count})
        return count
