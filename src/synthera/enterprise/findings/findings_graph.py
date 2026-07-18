"""Findings Graph — Mission-Scoped Finding-Chaining Knowledge Graph.

Implements HERMES-CHAIN-INV-001: maintains an in-memory directed graph of
FindingNode instances connected by FindingEdge relationships, with full
event auditing, chain hypothesis generation, and impact computation.

Tenant + mission scoped. All operations are in-memory with dict-based
indices for fast lookups. Event emission via internal ChainEvent log.

Usage:
    graph = FindingsGraph(tenant_id="t1")
    finding = graph.register_finding(FindingNode(...), mission_id="m1")
    hypothesis = graph.create_hypothesis(ChainHypothesis(...), ["f1"])
    graph.validate_edge("edge_1")
"""

from __future__ import annotations

from collections import defaultdict, deque
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from synthera.enterprise.findings.finding_types import (
    AssetStatus,
    AuthorizationStatus,
    CausalLevel,
    ChainEvent,
    ChainEventType,
    ChainHypothesis,
    CommercialStatus,
    ConfidenceClass,
    DispositionStatus,
    FinancialClassification,
    FindingChainImpact,
    FindingEdge,
    FindingEdgeType,
    FindingNode,
    FindingNodeType,
    HypothesisStatus,
    PreExecutionStatus,
    ScientificStatus,
    ValidationStatus,
)
from synthera.enterprise.mining.graph_repository import StoredEdge, StoredNode


# ═══════════════════════════════════════════════════════════════════════
# Exceptions
# ═══════════════════════════════════════════════════════════════════════


class FindingsGraphError(Exception):
    """Base error for findings graph operations."""
    pass


class NodeExistsError(FindingsGraphError):
    """A finding node with the given ID already exists."""
    pass


class EdgeExistsError(FindingsGraphError):
    """A finding edge with the given ID already exists."""
    pass


class NodeNotFoundError(FindingsGraphError):
    """Referenced finding node does not exist in the graph."""
    pass


class EdgeNotFoundError(FindingsGraphError):
    """Referenced finding edge does not exist in the graph."""
    pass


class MissionScopeError(FindingsGraphError):
    """Operation attempted across mission boundaries."""
    pass


# ═══════════════════════════════════════════════════════════════════════
# Provenance Chain Types
# ═══════════════════════════════════════════════════════════════════════

# Edge types that form upstream provenance links (trace from child → parent)
_PROVENANCE_EDGE_TYPES: set[FindingEdgeType] = {
    FindingEdgeType.SUPPORTS,
    FindingEdgeType.REQUIRES,
    FindingEdgeType.DEPENDS_ON,
    FindingEdgeType.VALIDATED_BY,
}

# Edge types that form downstream consequence links (trace from parent → child)
_CONSEQUENCE_EDGE_TYPES: set[FindingEdgeType] = {
    FindingEdgeType.MAY_ENABLE,
    FindingEdgeType.MAY_FORM_ASSET,
    FindingEdgeType.INCREASES_CONFIDENCE,
}

# Edge types that represent blocking relationships
_BLOCKING_EDGE_TYPES: set[FindingEdgeType] = {
    FindingEdgeType.BLOCKED_BY,
    FindingEdgeType.CONTRADICTS,
    FindingEdgeType.REDUCES_CONFIDENCE,
}


# ═══════════════════════════════════════════════════════════════════════
# Block Types
# ═══════════════════════════════════════════════════════════════════════

class BlockType:
    """Standard block reason types for chain blocking."""
    SCOPE = "SCOPE"
    INSTRUCTION = "INSTRUCTION"
    AUTHORIZATION = "AUTHORIZATION"
    EVIDENCE = "EVIDENCE"
    RESOURCES = "RESOURCES"
    SAFETY = "SAFETY"


# Map block types to their corresponding ChainEventType
_BLOCK_TYPE_TO_EVENT: dict[str, ChainEventType] = {
    BlockType.SCOPE: ChainEventType.CHAIN_BLOCKED_BY_SCOPE,
    BlockType.INSTRUCTION: ChainEventType.CHAIN_BLOCKED_BY_INSTRUCTION,
    BlockType.AUTHORIZATION: ChainEventType.CHAIN_BLOCKED_BY_AUTHORIZATION,
    BlockType.EVIDENCE: ChainEventType.CHAIN_BLOCKED_BY_EVIDENCE,
    BlockType.RESOURCES: ChainEventType.CHAIN_BLOCKED_BY_RESOURCES,
}


# ═══════════════════════════════════════════════════════════════════════
# Findings Graph
# ═══════════════════════════════════════════════════════════════════════


class FindingsGraph:
    """Mission-scoped findings graph with event auditing.

    Maintains in-memory collections of FindingNode and FindingEdge instances,
    indexed for fast lookup by node_id, edge_id, mission_id, and node_type.

    All operations are tenant + mission scoped. Events are appended to an
    internal event log for downstream audit and replay.

    Args:
        tenant_id: Tenant scope for all operations
    """

    def __init__(self, tenant_id: str = "") -> None:
        self._tenant_id: str = tenant_id

        # Primary storage
        self._nodes: dict[str, FindingNode] = {}
        self._edges: dict[str, FindingEdge] = {}

        # Indices
        self._by_mission: dict[str, list[str]] = defaultdict(list)       # mission_id → [node_id, ...]
        self._by_node_type: dict[str, list[str]] = defaultdict(list)     # node_type → [node_id, ...]
        self._by_edge_type: dict[str, list[str]] = defaultdict(list)     # edge_type → [edge_id, ...]
        self._by_source: dict[str, list[str]] = defaultdict(list)        # source_node_id → [edge_id, ...]
        self._by_target: dict[str, list[str]] = defaultdict(list)        # target_node_id → [edge_id, ...]
        self._by_mission_edge: dict[str, list[str]] = defaultdict(list)  # mission_id → [edge_id, ...]

        # Adjacency (forward + reverse) for fast traversal
        self._outgoing: dict[str, set[str]] = defaultdict(set)           # node_id → {target_node_id, ...}
        self._incoming: dict[str, set[str]] = defaultdict(set)            # node_id → {source_node_id, ...}

        # Hypothesis tracking
        self._hypotheses: dict[str, ChainHypothesis] = {}                # hypothesis_id → ChainHypothesis
        self._hypothesis_nodes: dict[str, list[str]] = defaultdict(list) # hypothesis_id → [node_ids]

        # Event log (append-only)
        self._events: list[ChainEvent] = []

        # Blocked chains
        self._blocked_hypotheses: set[str] = set()

    # ── Properties ──

    @property
    def tenant_id(self) -> str:
        return self._tenant_id

    @property
    def node_count(self) -> int:
        return len(self._nodes)

    @property
    def edge_count(self) -> int:
        return len(self._edges)

    @property
    def event_count(self) -> int:
        return len(self._events)

    @property
    def events(self) -> list[ChainEvent]:
        """Return the full event log (read-only view)."""
        return list(self._events)

    # ── Event Helpers ──

    def _emit(
        self,
        event_type: ChainEventType,
        mission_id: str = "",
        chain_id: str = "",
        finding_id: str = "",
        hypothesis_id: str = "",
        correlation_id: str = "",
        causation_id: str = "",
        producer_role: str = "",
        receiver_role: str = "",
        evidence_reference: str = "",
        instruction_version: str = "",
        authorization_reference: str = "",
        status: str = "",
        reason: str = "",
    ) -> ChainEvent:
        """Create, append, and return a ChainEvent."""
        event = ChainEvent(
            event_id=str(uuid4()),
            event_type=event_type,
            mission_id=mission_id,
            chain_id=chain_id,
            finding_id=finding_id,
            hypothesis_id=hypothesis_id,
            correlation_id=correlation_id,
            causation_id=causation_id,
            producer_role=producer_role,
            receiver_role=receiver_role,
            evidence_reference=evidence_reference,
            instruction_version=instruction_version,
            authorization_reference=authorization_reference,
            timestamp=datetime.now(timezone.utc).isoformat(),
            status=status,
            reason=reason,
        )
        self._events.append(event)
        return event

    def get_events(
        self,
        mission_id: str = "",
        event_type: ChainEventType | None = None,
        finding_id: str = "",
        hypothesis_id: str = "",
    ) -> list[ChainEvent]:
        """Query the event log with optional filters."""
        results: list[ChainEvent] = []
        for event in self._events:
            if mission_id and event.mission_id != mission_id:
                continue
            if event_type is not None and event.event_type != event_type:
                continue
            if finding_id and event.finding_id != finding_id:
                continue
            if hypothesis_id and event.hypothesis_id != hypothesis_id:
                continue
            results.append(event)
        return results

    # ── Node Operations ──

    def add_finding_node(self, node: FindingNode) -> FindingNode:
        """Add a finding node to the graph.

        Args:
            node: FindingNode to add (must have unique node_id)

        Returns:
            The added FindingNode

        Raises:
            NodeExistsError: If a node with the same node_id already exists
        """
        if node.node_id in self._nodes:
            raise NodeExistsError(
                f"Finding node '{node.node_id}' already exists"
            )

        self._nodes[node.node_id] = node
        self._outgoing.setdefault(node.node_id, set())
        self._incoming.setdefault(node.node_id, set())

        # Update indices
        if node.mission_id:
            self._by_mission[node.mission_id].append(node.node_id)
        self._by_node_type[node.node_type.value].append(node.node_id)

        return node

    def add_finding_edge(self, edge: FindingEdge) -> FindingEdge:
        """Add a finding edge to the graph.

        Args:
            edge: FindingEdge to add (must have unique edge_id and valid
                  source/target node references)

        Returns:
            The added FindingEdge

        Raises:
            EdgeExistsError: If an edge with the same edge_id already exists
            NodeNotFoundError: If source or target node does not exist
        """
        if edge.edge_id in self._edges:
            raise EdgeExistsError(
                f"Finding edge '{edge.edge_id}' already exists"
            )

        if edge.source_node_id not in self._nodes:
            raise NodeNotFoundError(
                f"Source node '{edge.source_node_id}' not found"
            )
        if edge.target_node_id not in self._nodes:
            raise NodeNotFoundError(
                f"Target node '{edge.target_node_id}' not found"
            )

        self._edges[edge.edge_id] = edge

        # Update indices
        self._by_edge_type[edge.edge_type.value].append(edge.edge_id)
        self._by_source[edge.source_node_id].append(edge.edge_id)
        self._by_target[edge.target_node_id].append(edge.edge_id)
        if edge.mission_id:
            self._by_mission_edge[edge.mission_id].append(edge.edge_id)

        # Update adjacency
        self._outgoing[edge.source_node_id].add(edge.target_node_id)
        self._incoming[edge.target_node_id].add(edge.source_node_id)

        return edge

    def get_finding(self, node_id: str) -> FindingNode:
        """Retrieve a finding node by ID.

        Args:
            node_id: The node ID to retrieve

        Returns:
            The FindingNode

        Raises:
            NodeNotFoundError: If the node does not exist
        """
        if node_id not in self._nodes:
            raise NodeNotFoundError(
                f"Finding node '{node_id}' not found"
            )
        return self._nodes[node_id]

    def get_node(self, node_id: str) -> FindingNode | None:
        """Retrieve a finding node by ID, returning None if not found."""
        return self._nodes.get(node_id)

    def get_edge(self, edge_id: str) -> FindingEdge:
        """Retrieve a finding edge by ID.

        Args:
            edge_id: The edge ID to retrieve

        Returns:
            The FindingEdge

        Raises:
            EdgeNotFoundError: If the edge does not exist
        """
        if edge_id not in self._edges:
            raise EdgeNotFoundError(
                f"Finding edge '{edge_id}' not found"
            )
        return self._edges[edge_id]

    def get_edge_optional(self, edge_id: str) -> FindingEdge | None:
        """Retrieve a finding edge by ID, returning None if not found."""
        return self._edges.get(edge_id)

    def node_exists(self, node_id: str) -> bool:
        """Check if a finding node exists."""
        return node_id in self._nodes

    def edge_exists(self, edge_id: str) -> bool:
        """Check if a finding edge exists."""
        return edge_id in self._edges

    # ── Query Operations ──

    def query_by_type(
        self, mission_id: str, node_type: FindingNodeType
    ) -> list[FindingNode]:
        """Query finding nodes by mission and node type.

        Args:
            mission_id: Mission scope filter
            node_type: Node type to filter by

        Returns:
            List of matching FindingNode instances
        """
        results: list[FindingNode] = []
        for node_id in self._by_node_type.get(node_type.value, []):
            node = self._nodes[node_id]
            if mission_id and node.mission_id != mission_id:
                continue
            results.append(node)
        return results

    def query_nodes(
        self,
        mission_id: str = "",
        node_type: FindingNodeType | None = None,
        scientific_status: str = "",
        validation_status: str = "",
        disposition_status: str = "",
    ) -> list[FindingNode]:
        """Query finding nodes with multiple optional filters.

        Args:
            mission_id: Mission scope filter
            node_type: Node type filter (optional)
            scientific_status: Scientific status filter (optional)
            validation_status: Validation status filter (optional)
            disposition_status: Disposition status filter (optional)

        Returns:
            List of matching FindingNode instances
        """
        results: list[FindingNode] = []
        candidates: list[str] = []

        if mission_id:
            candidates = self._by_mission.get(mission_id, [])
        else:
            candidates = list(self._nodes.keys())

        for node_id in candidates:
            node = self._nodes[node_id]
            if node_type is not None and node.node_type != node_type:
                continue
            if scientific_status and node.scientific_status != scientific_status:
                continue
            if validation_status and node.validation_status != validation_status:
                continue
            if disposition_status and node.disposition_status != disposition_status:
                continue
            results.append(node)

        return results

    def query_edges(
        self,
        mission_id: str = "",
        edge_type: FindingEdgeType | None = None,
        source_id: str = "",
        target_id: str = "",
    ) -> list[FindingEdge]:
        """Query finding edges with optional filters.

        Args:
            mission_id: Mission scope filter
            edge_type: Edge type filter (optional)
            source_id: Source node ID filter (optional)
            target_id: Target node ID filter (optional)

        Returns:
            List of matching FindingEdge instances
        """
        # Determine candidate edge IDs
        candidates: set[str] | None = None

        if mission_id:
            mission_edges = set(self._by_mission_edge.get(mission_id, []))
            if candidates is None:
                candidates = mission_edges
            else:
                candidates &= mission_edges

        if edge_type is not None:
            type_edges = set(self._by_edge_type.get(edge_type.value, []))
            if candidates is None:
                candidates = type_edges
            else:
                candidates &= type_edges

        if source_id:
            src_edges = set(self._by_source.get(source_id, []))
            if candidates is None:
                candidates = src_edges
            else:
                candidates &= src_edges

        if target_id:
            tgt_edges = set(self._by_target.get(target_id, []))
            if candidates is None:
                candidates = tgt_edges
            else:
                candidates &= tgt_edges

        if candidates is None:
            candidates = set(self._edges.keys())

        return [self._edges[eid] for eid in candidates if eid in self._edges]

    def get_edges_for_node(self, node_id: str) -> list[FindingEdge]:
        """Get all edges incident to a node (both outgoing and incoming).

        Args:
            node_id: The node ID

        Returns:
            List of FindingEdge instances connected to the node

        Raises:
            NodeNotFoundError: If the node does not exist
        """
        if node_id not in self._nodes:
            raise NodeNotFoundError(
                f"Finding node '{node_id}' not found"
            )

        edge_ids: set[str] = set()
        edge_ids.update(self._by_source.get(node_id, []))
        edge_ids.update(self._by_target.get(node_id, []))

        return [self._edges[eid] for eid in edge_ids]

    def get_outgoing_edges(self, node_id: str) -> list[FindingEdge]:
        """Get all outgoing edges from a node.

        Args:
            node_id: The source node ID

        Returns:
            List of outgoing FindingEdge instances
        """
        return [self._edges[eid] for eid in self._by_source.get(node_id, [])]

    def get_incoming_edges(self, node_id: str) -> list[FindingEdge]:
        """Get all incoming edges to a node.

        Args:
            node_id: The target node ID

        Returns:
            List of incoming FindingEdge instances
        """
        return [self._edges[eid] for eid in self._by_target.get(node_id, [])]

    def get_neighbors(
        self, node_id: str, direction: str = "both"
    ) -> list[str]:
        """Get neighbor node IDs.

        Args:
            node_id: The node ID
            direction: "outgoing", "incoming", or "both" (default)

        Returns:
            List of neighbor node IDs
        """
        neighbors: set[str] = set()
        if direction in ("outgoing", "both"):
            neighbors.update(self._outgoing.get(node_id, set()))
        if direction in ("incoming", "both"):
            neighbors.update(self._incoming.get(node_id, set()))
        return list(neighbors)

    # ── Provenance Chain ──

    def build_provenance_chain(self, node_id: str) -> list[FindingEdge]:
        """Build the upstream provenance chain from a node.

        Traces SUPPORTS, REQUIRES, DEPENDS_ON, and VALIDATED_BY edges
        upward (from child → parent) to build a complete provenance trace.

        Uses iterative BFS to handle arbitrarily deep chains.

        Args:
            node_id: The starting node ID

        Returns:
            Ordered list of FindingEdge instances forming the provenance chain
            (edges encountered during BFS traversal, from nearest to furthest)
        """
        if node_id not in self._nodes:
            raise NodeNotFoundError(
                f"Finding node '{node_id}' not found"
            )

        visited_edges: set[str] = set()
        visited_nodes: set[str] = {node_id}
        chain: list[FindingEdge] = []
        queue: deque[str] = deque([node_id])

        while queue:
            current = queue.popleft()

            # Look at incoming edges of provenance types
            for edge_id in self._by_target.get(current, []):
                if edge_id in visited_edges:
                    continue

                edge = self._edges[edge_id]
                if edge.edge_type in _PROVENANCE_EDGE_TYPES:
                    visited_edges.add(edge_id)
                    chain.append(edge)

                    if edge.source_node_id not in visited_nodes:
                        visited_nodes.add(edge.source_node_id)
                        queue.append(edge.source_node_id)

        return chain

    def build_downstream_chain(self, node_id: str) -> list[FindingEdge]:
        """Build the downstream consequence chain from a node.

        Traces MAY_ENABLE, MAY_FORM_ASSET, INCREASES_CONFIDENCE edges
        downward (from parent → child).

        Args:
            node_id: The starting node ID

        Returns:
            Ordered list of FindingEdge instances forming the downstream chain
        """
        if node_id not in self._nodes:
            raise NodeNotFoundError(
                f"Finding node '{node_id}' not found"
            )

        visited_edges: set[str] = set()
        visited_nodes: set[str] = {node_id}
        chain: list[FindingEdge] = []
        queue: deque[str] = deque([node_id])

        while queue:
            current = queue.popleft()

            for edge_id in self._by_source.get(current, []):
                if edge_id in visited_edges:
                    continue

                edge = self._edges[edge_id]
                if edge.edge_type in _CONSEQUENCE_EDGE_TYPES:
                    visited_edges.add(edge_id)
                    chain.append(edge)

                    if edge.target_node_id not in visited_nodes:
                        visited_nodes.add(edge.target_node_id)
                        queue.append(edge.target_node_id)

        return chain

    # ── Impact Computation ──

    def compute_impact(self, chain_id: str) -> FindingChainImpact:
        """Compute chain-level impact for a set of related findings.

        Aggregates validated and rejected edges across the full graph
        (or a subset if chain-specific filtering is needed), and produces
        a FindingChainImpact summary including confidence levels and
        affected domains.

        Args:
            chain_id: The chain identifier (typically a hypothesis_id or
                      a correlation_id that groups related findings)

        Returns:
            FindingChainImpact with aggregated impact metrics
        """
        impact = FindingChainImpact(
            chain_id=chain_id,
        )

        # Collect all nodes and edges that belong to this chain
        # A "chain" is identified by nodes/edges carrying the chain_id
        # in their correlation_id or causation_id fields.
        chain_nodes: list[FindingNode] = []
        chain_edges: list[FindingEdge] = []

        for node in self._nodes.values():
            if node.correlation_id == chain_id or node.causation_id == chain_id:
                chain_nodes.append(node)
                impact.finding_ids.append(node.node_id)

        for edge in self._edges.values():
            if edge.correlation_id == chain_id or edge.causation_id == chain_id:
                chain_edges.append(edge)
                if edge.status == "VALIDATED":
                    impact.validated_edges.append(edge.edge_id)
                elif edge.status in ("REJECTED", "FALSIFIED"):
                    impact.rejected_edges.append(edge.edge_id)

        # Build lists of affected domains
        for node in chain_nodes:
            impact.affected_scientific_models.extend(node.affected_diseases)
            impact.affected_assets.extend(node.affected_assets)
            impact.affected_decisions.extend(node.affected_workstreams)

        # Build step-level breakdown
        all_steps: list[str] = []
        validated_steps: list[str] = []
        blocked_steps: list[str] = []
        missing_links: list[str] = []

        for edge in chain_edges:
            step_desc = f"{edge.source_node_id} --[{edge.edge_type.value}]--> {edge.target_node_id}"
            all_steps.append(step_desc)
            if edge.status == "VALIDATED":
                validated_steps.append(step_desc)
            elif edge.status in ("BLOCKED", "REJECTED"):
                blocked_steps.append(step_desc)

        # Find nodes without incoming provenance edges (missing links)
        chain_node_ids = {n.node_id for n in chain_nodes}
        for node in chain_nodes:
            incoming = {
                self._edges[eid].source_node_id
                for eid in self._by_target.get(node.node_id, [])
                if eid in self._edges
                and self._edges[eid].edge_type in _PROVENANCE_EDGE_TYPES
            }
            if not incoming and node.node_type != FindingNodeType.OBSERVATION:
                missing_links.append(f"No provenance for {node.node_id} ({node.node_type.value})")

        impact.hypothetical_steps = all_steps
        impact.validated_steps = validated_steps
        impact.blocked_steps = blocked_steps
        impact.missing_links = missing_links

        # Compute confidence aggregations
        if chain_nodes:
            sci_confidences = [
                n.confidence_classification
                for n in chain_nodes
                if n.scientific_status in (
                    ScientificStatus.VALIDATED.value,
                    ScientificStatus.PARTIALLY_VALIDATED.value,
                )
            ]
            if sci_confidences:
                impact.scientific_confidence = self._aggregate_confidence(sci_confidences)

            asset_confidences = [
                n.confidence_classification
                for n in chain_nodes
                if n.asset_status != AssetStatus.NOT_AN_ASSET.value
            ]
            if asset_confidences:
                impact.asset_confidence = self._aggregate_confidence(asset_confidences)

            commercial_confidences = [
                n.confidence_classification
                for n in chain_nodes
                if n.commercial_status != CommercialStatus.NOT_COMMERCIAL.value
            ]
            if commercial_confidences:
                impact.commercial_confidence = self._aggregate_confidence(commercial_confidences)

        # Set final disposition based on blocked/validated ratio
        if not chain_edges:
            impact.final_disposition = "NO_EVIDENCE"
        elif blocked_steps and not validated_steps:
            impact.final_disposition = "BLOCKED"
        elif validated_steps and not blocked_steps:
            impact.final_disposition = "VALIDATED"
        else:
            impact.final_disposition = "PARTIALLY_VALIDATED"

        impact.updated_at = datetime.now(timezone.utc).isoformat()
        return impact

    @staticmethod
    def _aggregate_confidence(confidences: list[str]) -> str:
        """Aggregate a list of confidence classifications.

        Conservative aggregation: if any member is LOW or INSUFFICIENT,
        the aggregate reflects the lowest confidence.
        """
        if not confidences:
            return ConfidenceClass.INSUFFICIENT_EVIDENCE.value

        low_confidences = {
            ConfidenceClass.INSUFFICIENT_EVIDENCE.value,
            ConfidenceClass.LOW.value,
        }

        if any(c in low_confidences for c in confidences):
            return ConfidenceClass.LOW.value

        high_count = sum(1 for c in confidences if c == ConfidenceClass.HIGH.value)

        if high_count == len(confidences):
            return ConfidenceClass.HIGH.value

        return ConfidenceClass.MODERATE.value

    # ── Register Finding ──

    def register_finding(
        self,
        finding: FindingNode,
        mission_id: str = "",
        producer_role: str = "",
    ) -> FindingNode:
        """Register a new finding and emit FINDING_REGISTERED event.

        Args:
            finding: The FindingNode to register
            mission_id: Mission scope (set on the node if not already set)
            producer_role: Role of the agent registering the finding

        Returns:
            The registered FindingNode

        Raises:
            NodeExistsError: If a node with the same node_id already exists
        """
        if mission_id and not finding.mission_id:
            finding.mission_id = mission_id

        node = self.add_finding_node(finding)

        self._emit(
            event_type=ChainEventType.FINDING_REGISTERED,
            mission_id=finding.mission_id,
            chain_id=finding.correlation_id,
            finding_id=finding.node_id,
            correlation_id=finding.correlation_id,
            causation_id=finding.causation_id or "",
            producer_role=producer_role,
            status=finding.validation_status,
        )

        return node

    # ── Hypothesis Operations ──

    def create_hypothesis(
        self,
        hypothesis: ChainHypothesis,
        parent_finding_ids: list[str],
    ) -> ChainHypothesis:
        """Create a hypothesis node and MAY_ENABLE edges from parent findings.

        Creates:
            - A HYPOTHESIS node in the findings graph
            - MAY_ENABLE edges from each parent finding to the hypothesis node
            - CHAIN_HYPOTHESIS_CREATED event

        Args:
            hypothesis: The ChainHypothesis to register
            parent_finding_ids: List of parent finding node IDs

        Returns:
            The registered ChainHypothesis

        Raises:
            NodeNotFoundError: If any parent finding does not exist
        """
        mission_id = hypothesis.mission_id

        # Validate all parent findings exist
        for pid in parent_finding_ids:
            if pid not in self._nodes:
                raise NodeNotFoundError(
                    f"Parent finding '{pid}' not found"
                )

        # Create the hypothesis finding node
        hypothesis_node = FindingNode(
            node_id=hypothesis.hypothesis_id,
            mission_id=mission_id,
            correlation_id=hypothesis.hypothesis_id,
            node_type=FindingNodeType.HYPOTHESIS,
            title=hypothesis.title,
            description=hypothesis.rationale,
            source_team="",
            source_agent_id=hypothesis.proposed_by,
            evidence_ids=hypothesis.expected_evidence,
            scientific_status=ScientificStatus.HYPOTHESIZED.value,
            validation_status=ValidationStatus.UNVALIDATED.value,
            disposition_status=DispositionStatus.ACTIVE.value,
        )

        self.add_finding_node(hypothesis_node)

        # Create MAY_ENABLE edges from each parent to the hypothesis
        for pid in parent_finding_ids:
            edge = FindingEdge(
                edge_id=str(uuid4()),
                mission_id=mission_id,
                source_node_id=pid,
                target_node_id=hypothesis.hypothesis_id,
                edge_type=FindingEdgeType.MAY_ENABLE,
                correlation_id=hypothesis.hypothesis_id,
                source_agent_id=hypothesis.proposed_by,
                confidence_classification=ConfidenceClass.QUALITATIVE_CONFIDENCE_ONLY.value,
                status="ACTIVE",
            )
            self.add_finding_edge(edge)

        # Store hypothesis
        self._hypotheses[hypothesis.hypothesis_id] = hypothesis
        self._hypothesis_nodes[hypothesis.hypothesis_id].append(hypothesis.hypothesis_id)

        self._emit(
            event_type=ChainEventType.CHAIN_HYPOTHESIS_CREATED,
            mission_id=mission_id,
            chain_id=hypothesis.hypothesis_id,
            finding_id=hypothesis_node.node_id,
            hypothesis_id=hypothesis.hypothesis_id,
            correlation_id=hypothesis.hypothesis_id,
            producer_role=hypothesis.proposed_by,
            status=hypothesis.status,
        )

        return hypothesis

    def get_hypothesis(self, hypothesis_id: str) -> ChainHypothesis:
        """Retrieve a registered hypothesis.

        Args:
            hypothesis_id: The hypothesis ID

        Returns:
            The ChainHypothesis

        Raises:
            NodeNotFoundError: If the hypothesis is not registered
        """
        if hypothesis_id not in self._hypotheses:
            raise NodeNotFoundError(
                f"Hypothesis '{hypothesis_id}' not found"
            )
        return self._hypotheses[hypothesis_id]

    def update_hypothesis_status(
        self, hypothesis_id: str, new_status: str, decided_by: str = ""
    ) -> ChainHypothesis:
        """Update the status of a hypothesis.

        Args:
            hypothesis_id: The hypothesis to update
            new_status: New HypothesisStatus value
            decided_by: Identity of the decider

        Returns:
            Updated ChainHypothesis
        """
        hyp = self.get_hypothesis(hypothesis_id)
        hyp.status = new_status
        if new_status in (
            HypothesisStatus.APPROVED.value,
            HypothesisStatus.APPROVED_CONDITIONALLY.value,
            HypothesisStatus.REJECTED.value,
            HypothesisStatus.DEFERRED.value,
        ):
            hyp.decided_at = datetime.now(timezone.utc).isoformat()
            hyp.reviewed_by.append(decided_by)
        hyp.version += 1
        return hyp

    # ── Edge Validation ──

    def validate_edge(
        self,
        edge_id: str,
        evidence_reference: str = "",
        producer_role: str = "",
    ) -> FindingEdge:
        """Validate a finding edge and emit CHAIN_EDGE_VALIDATED event.

        Args:
            edge_id: The edge to validate
            evidence_reference: Evidence supporting the validation
            producer_role: Role performing the validation

        Returns:
            The validated FindingEdge

        Raises:
            EdgeNotFoundError: If the edge does not exist
        """
        edge = self.get_edge(edge_id)
        edge.status = "VALIDATED"
        edge.updated_at = datetime.now(timezone.utc).isoformat()

        self._emit(
            event_type=ChainEventType.CHAIN_EDGE_VALIDATED,
            mission_id=edge.mission_id,
            chain_id=edge.correlation_id,
            finding_id=edge.source_node_id,
            correlation_id=edge.correlation_id,
            causation_id=edge.causation_id or "",
            producer_role=producer_role,
            evidence_reference=evidence_reference,
            status="VALIDATED",
        )

        return edge

    def reject_edge(
        self,
        edge_id: str,
        reason: str = "",
        producer_role: str = "",
    ) -> FindingEdge:
        """Reject a finding edge and emit CHAIN_EDGE_REJECTED event.

        Args:
            edge_id: The edge to reject
            reason: Reason for rejection
            producer_role: Role performing the rejection

        Returns:
            The rejected FindingEdge

        Raises:
            EdgeNotFoundError: If the edge does not exist
        """
        edge = self.get_edge(edge_id)
        edge.status = "REJECTED"
        edge.updated_at = datetime.now(timezone.utc).isoformat()

        self._emit(
            event_type=ChainEventType.CHAIN_EDGE_REJECTED,
            mission_id=edge.mission_id,
            chain_id=edge.correlation_id,
            finding_id=edge.source_node_id,
            correlation_id=edge.correlation_id,
            causation_id=edge.causation_id or "",
            producer_role=producer_role,
            status="REJECTED",
            reason=reason,
        )

        return edge

    # ── Chain Blocking ──

    def block_chain(
        self,
        hypothesis_id: str,
        reason: str,
        blocker_type: str = BlockType.SCOPE,
        producer_role: str = "",
    ) -> ChainHypothesis:
        """Block a hypothesis chain and emit a CHAIN_BLOCKED event.

        Updates the hypothesis status to the appropriate BLOCKED state
        based on blocker_type. Marks the hypothesis node and all incident
        edges as blocked.

        Args:
            hypothesis_id: The hypothesis to block
            reason: Human-readable block reason
            blocker_type: One of BlockType constants
            producer_role: Role performing the block

        Returns:
            The updated ChainHypothesis

        Raises:
            NodeNotFoundError: If the hypothesis does not exist
        """
        hyp = self.get_hypothesis(hypothesis_id)

        # Map blocker type to hypothesis status
        blocked_status_map: dict[str, str] = {
            BlockType.SCOPE: HypothesisStatus.BLOCKED_BY_SCOPE.value,
            BlockType.INSTRUCTION: HypothesisStatus.BLOCKED_BY_INSTRUCTION.value,
            BlockType.AUTHORIZATION: HypothesisStatus.BLOCKED_BY_AUTHORIZATION.value,
            BlockType.EVIDENCE: HypothesisStatus.REQUIRES_ADDITIONAL_EVIDENCE.value,
            BlockType.RESOURCES: HypothesisStatus.BLOCKED_BY_RESOURCES.value,
            BlockType.SAFETY: HypothesisStatus.BLOCKED_BY_SAFETY.value,
        }

        new_status = blocked_status_map.get(
            blocker_type, HypothesisStatus.BLOCKED_BY_SCOPE.value
        )
        hyp.status = new_status
        hyp.decided_at = datetime.now(timezone.utc).isoformat()
        hyp.version += 1

        self._blocked_hypotheses.add(hypothesis_id)

        # Block the corresponding hypothesis node
        if hypothesis_id in self._nodes:
            node = self._nodes[hypothesis_id]
            node.disposition_status = DispositionStatus.BLOCKED.value
            node.updated_at = datetime.now(timezone.utc).isoformat()

        # Block all edges incident to the hypothesis node
        if hypothesis_id in self._nodes:
            for edge_id in self._by_source.get(hypothesis_id, []) + self._by_target.get(hypothesis_id, []):
                if edge_id in self._edges:
                    self._edges[edge_id].status = "BLOCKED"

        # Emit the appropriate block event
        event_type = _BLOCK_TYPE_TO_EVENT.get(blocker_type, ChainEventType.CHAIN_BLOCKED_BY_SCOPE)

        self._emit(
            event_type=event_type,
            mission_id=hyp.mission_id,
            chain_id=hypothesis_id,
            hypothesis_id=hypothesis_id,
            producer_role=producer_role,
            status=new_status,
            reason=reason,
        )

        return hyp

    def is_blocked(self, hypothesis_id: str) -> bool:
        """Check if a hypothesis chain is blocked."""
        return hypothesis_id in self._blocked_hypotheses

    def unblock_chain(
        self,
        hypothesis_id: str,
        reason: str = "",
        producer_role: str = "",
    ) -> ChainHypothesis:
        """Unblock a previously blocked hypothesis chain.

        Args:
            hypothesis_id: The hypothesis to unblock
            reason: Reason for unblocking
            producer_role: Role performing the unblock

        Returns:
            The updated ChainHypothesis
        """
        hyp = self.get_hypothesis(hypothesis_id)
        hyp.status = HypothesisStatus.PROPOSED.value
        hyp.decided_at = None
        hyp.version += 1

        self._blocked_hypotheses.discard(hypothesis_id)

        if hypothesis_id in self._nodes:
            self._nodes[hypothesis_id].disposition_status = DispositionStatus.ACTIVE.value

        self._emit(
            event_type=ChainEventType.CHAIN_DISPOSITION_RECORDED,
            mission_id=hyp.mission_id,
            chain_id=hypothesis_id,
            hypothesis_id=hypothesis_id,
            producer_role=producer_role,
            status=HypothesisStatus.PROPOSED.value,
            reason=reason,
        )

        return hyp

    # ── Serialization ──

    def to_dict(self) -> dict[str, Any]:
        """Serialize the full graph state to a dictionary.

        Returns:
            Dict with nodes, edges, hypotheses, events, and metadata
        """
        return {
            "tenant_id": self._tenant_id,
            "nodes": [node.to_dict() for node in self._nodes.values()],
            "edges": [edge.to_dict() for edge in self._edges.values()],
            "hypotheses": [hyp.to_dict() for hyp in self._hypotheses.values()],
            "blocked_hypotheses": list(self._blocked_hypotheses),
            "events": [event.to_dict() for event in self._events],
            "stats": {
                "node_count": len(self._nodes),
                "edge_count": len(self._edges),
                "hypothesis_count": len(self._hypotheses),
                "event_count": len(self._events),
                "blocked_count": len(self._blocked_hypotheses),
            },
        }

    @classmethod
    def from_dict(cls, data: dict) -> FindingsGraph:
        """Reconstruct a FindingsGraph from a serialized dictionary.

        Args:
            data: Dict from to_dict()

        Returns:
            Reconstructed FindingsGraph instance
        """
        graph = cls(tenant_id=data.get("tenant_id", ""))

        # Restore nodes
        for node_dict in data.get("nodes", []):
            node = cls._dict_to_finding_node(node_dict)
            graph._nodes[node.node_id] = node
            if node.mission_id:
                graph._by_mission[node.mission_id].append(node.node_id)
            graph._by_node_type[node.node_type.value].append(node.node_id)
            graph._outgoing[node.node_id] = set()
            graph._incoming[node.node_id] = set()

        # Restore edges
        for edge_dict in data.get("edges", []):
            edge = cls._dict_to_finding_edge(edge_dict)
            graph._edges[edge.edge_id] = edge
            graph._by_edge_type[edge.edge_type.value].append(edge.edge_id)
            graph._by_source[edge.source_node_id].append(edge.edge_id)
            graph._by_target[edge.target_node_id].append(edge.edge_id)
            if edge.mission_id:
                graph._by_mission_edge[edge.mission_id].append(edge.edge_id)
            graph._outgoing[edge.source_node_id].add(edge.target_node_id)
            graph._incoming[edge.target_node_id].add(edge.source_node_id)

        # Restore hypotheses
        for hyp_dict in data.get("hypotheses", []):
            hyp = cls._dict_to_chain_hypothesis(hyp_dict)
            graph._hypotheses[hyp.hypothesis_id] = hyp
            graph._hypothesis_nodes[hyp.hypothesis_id].append(hyp.hypothesis_id)

        # Restore blocked set
        graph._blocked_hypotheses = set(data.get("blocked_hypotheses", []))

        # Restore events
        for event_dict in data.get("events", []):
            event = cls._dict_to_chain_event(event_dict)
            graph._events.append(event)

        return graph

    # ── Dict-to-Object Helpers ──

    @staticmethod
    def _dict_to_finding_node(d: dict) -> FindingNode:
        """Reconstruct a FindingNode from its to_dict() output."""
        return FindingNode(
            node_id=d.get("node_id", ""),
            mission_id=d.get("mission_id", ""),
            correlation_id=d.get("correlation_id", ""),
            causation_id=d.get("causation_id"),
            node_type=FindingNodeType(d.get("node_type", "FINDING")),
            title=d.get("title", ""),
            description=d.get("description", ""),
            source_team=d.get("source_team", ""),
            source_agent_id=d.get("source_agent_id", ""),
            approving_manager_id=d.get("approving_manager_id"),
            evidence_ids=d.get("evidence_ids", []),
            artifact_ids=d.get("artifact_ids", []),
            source_references=d.get("source_references", []),
            observed_fact=d.get("observed_fact"),
            published_observation=d.get("published_observation"),
            internal_observation=d.get("internal_observation"),
            inferred_meaning=d.get("inferred_meaning"),
            evidence_type=d.get("evidence_type", ""),
            evidence_quality=d.get("evidence_quality", "UNVERIFIED"),
            confidence_classification=d.get("confidence_classification", "QUALITATIVE_CONFIDENCE_ONLY"),
            causal_level=d.get("causal_level"),
            scientific_status=d.get("scientific_status", "OBSERVED"),
            asset_status=d.get("asset_status", "NOT_AN_ASSET"),
            commercial_status=d.get("commercial_status", "NOT_COMMERCIAL"),
            materiality=d.get("materiality", ""),
            affected_diseases=d.get("affected_diseases", []),
            affected_populations=d.get("affected_populations", []),
            affected_treatment_classes=d.get("affected_treatment_classes", []),
            affected_assets=d.get("affected_assets", []),
            affected_workstreams=d.get("affected_workstreams", []),
            assumption_ids=d.get("assumption_ids", []),
            contradiction_ids=d.get("contradiction_ids", []),
            authorization_status=d.get("authorization_status", "PENDING"),
            validation_status=d.get("validation_status", "UNVALIDATED"),
            disposition_status=d.get("disposition_status", "ACTIVE"),
            created_at=d.get("created_at", ""),
            updated_at=d.get("updated_at", ""),
            version=d.get("version", 1),
        )

    @staticmethod
    def _dict_to_finding_edge(d: dict) -> FindingEdge:
        """Reconstruct a FindingEdge from its to_dict() output."""
        return FindingEdge(
            edge_id=d.get("edge_id", ""),
            mission_id=d.get("mission_id", ""),
            source_node_id=d.get("source_node_id", ""),
            target_node_id=d.get("target_node_id", ""),
            edge_type=FindingEdgeType(d.get("edge_type", "SUPPORTS")),
            correlation_id=d.get("correlation_id", ""),
            causation_id=d.get("causation_id"),
            source_role=d.get("source_role", ""),
            source_team=d.get("source_team", ""),
            source_agent_id=d.get("source_agent_id", ""),
            evidence_references=d.get("evidence_references", []),
            artifact_references=d.get("artifact_references", []),
            instruction_version=d.get("instruction_version", ""),
            authorization_reference=d.get("authorization_reference", ""),
            scope_reference=d.get("scope_reference", ""),
            confidence_classification=d.get("confidence_classification", "QUALITATIVE_CONFIDENCE_ONLY"),
            created_at=d.get("created_at", ""),
            updated_at=d.get("updated_at", ""),
            status=d.get("status", "ACTIVE"),
            version=d.get("version", 1),
        )

    @staticmethod
    def _dict_to_chain_hypothesis(d: dict) -> ChainHypothesis:
        """Reconstruct a ChainHypothesis from its to_dict() output."""
        return ChainHypothesis(
            hypothesis_id=d.get("hypothesis_id", ""),
            mission_id=d.get("mission_id", ""),
            parent_finding_ids=d.get("parent_finding_ids", []),
            title=d.get("title", ""),
            rationale=d.get("rationale", ""),
            hypothesis_class=d.get("hypothesis_class", ""),
            expected_observation=d.get("expected_observation", ""),
            strongest_competing_explanation=d.get("strongest_competing_explanation", ""),
            critical_unproven_assumption=d.get("critical_unproven_assumption", ""),
            target_domain=d.get("target_domain", ""),
            target_entity=d.get("target_entity", ""),
            proposed_method=d.get("proposed_method", ""),
            expected_evidence=d.get("expected_evidence", []),
            scientific_value=d.get("scientific_value", ""),
            commercial_value_hypothesis=d.get("commercial_value_hypothesis"),
            expected_information_gain=d.get("expected_information_gain", ""),
            risk_level=d.get("risk_level", ""),
            scope_impact=d.get("scope_impact", ""),
            instruction_impact=d.get("instruction_impact", ""),
            authorization_impact=d.get("authorization_impact", ""),
            resource_impact=d.get("resource_impact", ""),
            ethical_impact=d.get("ethical_impact", ""),
            safe_validation_available=d.get("safe_validation_available", False),
            safe_validation_description=d.get("safe_validation_description"),
            falsification_test=d.get("falsification_test", ""),
            termination_result=d.get("termination_result", ""),
            continuation_result=d.get("continuation_result", ""),
            proposed_by=d.get("proposed_by", ""),
            reviewed_by=d.get("reviewed_by", []),
            responsible_owner=d.get("responsible_owner"),
            status=d.get("status", "PROPOSED"),
            created_at=d.get("created_at", ""),
            decided_at=d.get("decided_at"),
            version=d.get("version", 1),
        )

    @staticmethod
    def _dict_to_chain_event(d: dict) -> ChainEvent:
        """Reconstruct a ChainEvent from its to_dict() output."""
        return ChainEvent(
            event_id=d.get("event_id", ""),
            event_type=ChainEventType(d.get("event_type", "FINDING_REGISTERED")),
            mission_id=d.get("mission_id", ""),
            chain_id=d.get("chain_id", ""),
            finding_id=d.get("finding_id", ""),
            hypothesis_id=d.get("hypothesis_id", ""),
            correlation_id=d.get("correlation_id", ""),
            causation_id=d.get("causation_id", ""),
            producer_role=d.get("producer_role", ""),
            receiver_role=d.get("receiver_role", ""),
            evidence_reference=d.get("evidence_reference", ""),
            instruction_version=d.get("instruction_version", ""),
            authorization_reference=d.get("authorization_reference", ""),
            timestamp=d.get("timestamp", ""),
            status=d.get("status", ""),
            reason=d.get("reason", ""),
        )

    # ── Graph Utilities ──

    def get_all_nodes(self) -> list[FindingNode]:
        """Return all finding nodes in the graph."""
        return list(self._nodes.values())

    def get_all_edges(self) -> list[FindingEdge]:
        """Return all finding edges in the graph."""
        return list(self._edges.values())

    def get_mission_node_ids(self, mission_id: str) -> list[str]:
        """Return all node IDs for a mission."""
        return list(self._by_mission.get(mission_id, []))

    def get_mission_stats(self, mission_id: str) -> dict[str, object]:
        """Return basic statistics for a mission."""
        node_ids = self._by_mission.get(mission_id, [])
        edge_ids = self._by_mission_edge.get(mission_id, [])

        type_counts: dict[str, int] = defaultdict(int)
        for nid in node_ids:
            node = self._nodes.get(nid)
            if node:
                type_counts[node.node_type.value] += 1

        return {
            "node_count": len(node_ids),
            "edge_count": len(edge_ids),
            "by_type": dict(type_counts),
        }

    def clear(self) -> None:
        """Clear all in-memory state (nodes, edges, hypotheses, events)."""
        self._nodes.clear()
        self._edges.clear()
        self._by_mission.clear()
        self._by_node_type.clear()
        self._by_edge_type.clear()
        self._by_source.clear()
        self._by_target.clear()
        self._by_mission_edge.clear()
        self._outgoing.clear()
        self._incoming.clear()
        self._hypotheses.clear()
        self._hypothesis_nodes.clear()
        self._events.clear()
        self._blocked_hypotheses.clear()

    def summary(self) -> dict[str, Any]:
        """Return a human-readable summary of graph state."""
        node_types: dict[str, int] = defaultdict(int)
        for node in self._nodes.values():
            node_types[node.node_type.value] += 1

        edge_types: dict[str, int] = defaultdict(int)
        for edge in self._edges.values():
            edge_types[edge.edge_type.value] += 1

        return {
            "tenant_id": self._tenant_id,
            "nodes": len(self._nodes),
            "edges": len(self._edges),
            "hypotheses": len(self._hypotheses),
            "blocked": len(self._blocked_hypotheses),
            "events": len(self._events),
            "node_types": dict(node_types),
            "edge_types": dict(edge_types),
        }
