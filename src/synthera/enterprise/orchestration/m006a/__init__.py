"""
MISSION 006A — Supervised Orchestration & Bounded Cascade Architecture

Package providing:
- types: 11 versioned contracts, supervisor registry, cascade budget
- cascade_engine: deterministic 10-condition cascade admission
- supervisor_registry: capability-first routing with domain enforcement
"""

from synthera.enterprise.orchestration.m006a.types import (
    ApprovalRequest,
    CascadeAdmissionResult,
    CascadeBudget,
    CascadeDecision,
    CompletionEnvelope,
    DelegationContract,
    EvidenceContract,
    FindingContract,
    MissionContract,
    OrgLevel,
    SupervisorContract,
    SupervisorDomain,
    SupervisorRegistryEntry,
    TypedHandoffContract,
    ValidationContract,
    WorkerCapabilityContract,
)

from synthera.enterprise.orchestration.m006a.cascade_engine import (
    BoundedCascadeEngine,
)

from synthera.enterprise.orchestration.m006a.supervisor_registry import (
    DOMAIN_CAPABILITIES,
    SupervisorRegistry,
)

__all__ = [
    # Types
    "ApprovalRequest",
    "CascadeAdmissionResult",
    "CascadeBudget",
    "CascadeDecision",
    "CompletionEnvelope",
    "DelegationContract",
    "EvidenceContract",
    "FindingContract",
    "MissionContract",
    "OrgLevel",
    "SupervisorContract",
    "SupervisorDomain",
    "SupervisorRegistryEntry",
    "TypedHandoffContract",
    "ValidationContract",
    "WorkerCapabilityContract",
    # Engine
    "BoundedCascadeEngine",
    # Registry
    "DOMAIN_CAPABILITIES",
    "SupervisorRegistry",
]
