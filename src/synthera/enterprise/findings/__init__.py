"""Hermes Governed Finding-Chaining Engine.

Implements HERMES-CHAIN-INV-001 and HERMES-FINDING-CHAIN-001.

Phase 1 adds: ScientificRouter, engine adapters, budget tracking,
duplicate detection, and the finding-to-dispatch pipeline.
"""

from synthera.enterprise.findings.finding_types import (
    AssetStatus,
    CausalLevel,
    ChainEvent,
    ChainEventType,
    ChainHypothesis,
    CommercialStatus,
    ConfidenceClass,
    EvidenceQuality,
    FindingChainImpact,
    FindingEdge,
    FindingEdgeType,
    FindingNode,
    FindingNodeType,
    FunctionPerspective,
    HypothesisStatus,
    ScientificStatus,
    TargetedFollowUpRequest,
)
from synthera.enterprise.findings.finding_chain_planner import (
    FindingChainPlanner,
)
from synthera.enterprise.findings.engine_adapters import (
    Engine,
    EngineResult,
    DispatchedJob,
    ScientificEngineAdapter,
    EvidenceEngineAdapter,
    MechanismEngineAdapter,
    AssetEngineAdapter,
    get_adapter,
)
from synthera.enterprise.findings.scientific_router import (
    ScientificRouter,
    RouteCandidate,
    RoutingRule,
    DEFAULT_ROUTING_RULES,
)
from synthera.enterprise.findings.chain_budget import (
    ChainBudgetTracker,
    BudgetConfig,
    TerminationReason,
)
from synthera.enterprise.findings.duplicate_detector import (
    DuplicateDetector,
)

__all__ = [
    # Core types
    "FindingNode", "FindingEdge", "FindingNodeType", "FindingEdgeType",
    "ChainHypothesis", "ChainEvent", "ChainEventType", "FindingChainImpact",
    "TargetedFollowUpRequest",
    # Status enums
    "HypothesisStatus", "ConfidenceClass", "CausalLevel",
    "ScientificStatus", "AssetStatus", "CommercialStatus",
    "EvidenceQuality", "FunctionPerspective",
    # Planner
    "FindingChainPlanner",
    # Phase 1 — Engine dispatch
    "Engine", "EngineResult", "DispatchedJob",
    "ScientificEngineAdapter",
    "EvidenceEngineAdapter", "MechanismEngineAdapter",
    "AssetEngineAdapter", "get_adapter",
    # Phase 1 — Routing
    "ScientificRouter", "RouteCandidate", "RoutingRule",
    "DEFAULT_ROUTING_RULES",
    # Phase 1 — Budget & duplicate
    "ChainBudgetTracker", "BudgetConfig", "TerminationReason",
    "DuplicateDetector",
]
