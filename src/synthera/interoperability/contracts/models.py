"""
Interoperability Contracts — Typed models for capability, trust, cost, governance.

Used by the policy router to make deterministic routing decisions.
Never free-form LLM choice — always typed, auditable, policy-enforced.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class CapabilityDomain(str, Enum):
    """Granular capability domains for routing — one per scientific agent."""
    # Coarse domains (existing)
    DRUG_REPURPOSING = "drug_repurposing"
    EVIDENCE_SYNTHESIS = "evidence_synthesis"
    CANDIDATE_PRIORITIZATION = "candidate_prioritization"
    DOSSIER_GENERATION = "dossier_generation"

    # Fine-grained scientific domains (new — one per agent)
    LITERATURE_ANALYSIS = "literature_analysis"
    MECHANISM_ANALYSIS = "mechanism_analysis"
    TARGET_IDENTIFICATION = "target_identification"
    PATHWAY_MAPPING = "pathway_mapping"
    SAFETY_ANALYSIS = "safety_analysis"
    ETHNOMEDICINE_MINING = "ethnomedicine_mining"
    RWE_ANALYSIS = "rwe_analysis"
    SERENDIPITY_DISCOVERY = "serendipity_discovery"
    OMICS_ANALYSIS = "omics_analysis"
    BIOMARKER_DISCOVERY = "biomarker_discovery"
    CLINICAL_EVIDENCE_GRADING = "clinical_evidence_grading"
    TRANSLATIONAL_ASSESSMENT = "translational_assessment"
    RANKING = "candidate_ranking"

    # Legacy — kept for backward compat
    SAFETY_REVIEW = "safety_review"
    TRANSLATIONAL_READINESS = "translational_readiness"
    LITERATURE_SEARCH = "literature_search"
    CHEMICAL_PROPERTY = "chemical_property"
    PROTEIN_STRUCTURE = "protein_structure"
    PATHWAY_ANALYSIS = "pathway_analysis"
    DATABASE_QUERY = "database_query"
    EXTERNAL_VALIDATION = "external_validation"
    REGULATORY_ANALYSIS = "regulatory_analysis"


class TrustTier(str, Enum):
    """Trust classification for external agents/tools."""
    INTERNAL_AUTHORITATIVE = "internal_authoritative"    # Synthera-2 itself
    VERIFIED_PARTNER = "verified_partner"                # Approved, tested
    COMMUNITY_REVIEWED = "community_reviewed"            # Public, audited
    UNTRUSTED = "untrusted"                              # Unknown — validate everything


class DataSensitivity(str, Enum):
    """Data sensitivity classification."""
    PUBLIC = "public"
    INTERNAL = "internal"
    SENSITIVE = "sensitive"
    REGULATED = "regulated"


@dataclass
class CapabilityContract:
    """What a capability provider (local, MCP, A2A) can do."""
    domain: CapabilityDomain
    provider_id: str              # "synthera-2", "mcp_pubchem", "a2a_literature_bot"
    provider_type: str            # "local", "mcp_tool", "a2a_agent"
    trust_tier: TrustTier = TrustTier.UNTRUSTED
    max_input_sensitivity: DataSensitivity = DataSensitivity.PUBLIC
    requires_approval: bool = False
    estimated_cost_per_call: float = 0.0
    estimated_latency_ms: int = 5000
    rate_limit_per_minute: int = 60
    requires_human_review: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class TrustPolicy:
    """Policy rules for trust-based routing decisions."""
    # Minimum trust tier required for each sensitivity level
    min_trust_for_sensitivity: dict[DataSensitivity, TrustTier] = field(default_factory=lambda: {
        DataSensitivity.PUBLIC: TrustTier.UNTRUSTED,
        DataSensitivity.INTERNAL: TrustTier.COMMUNITY_REVIEWED,
        DataSensitivity.SENSITIVE: TrustTier.VERIFIED_PARTNER,
        DataSensitivity.REGULATED: TrustTier.INTERNAL_AUTHORITATIVE,
    })
    # Domains that must never be delegated externally
    authoritative_only: list[CapabilityDomain] = field(default_factory=lambda: [
        CapabilityDomain.DRUG_REPURPOSING,
        CapabilityDomain.CANDIDATE_PRIORITIZATION,
        CapabilityDomain.DOSSIER_GENERATION,
    ])
    # Max delegation depth for external calls
    max_delegation_depth: int = 3
    # Require human review when trust tier is below this
    human_review_below: TrustTier = TrustTier.COMMUNITY_REVIEWED


@dataclass
class CostPolicy:
    """Budget and cost constraints for routing decisions."""
    max_cost_per_mission: float = 50.0
    max_cost_per_external_call: float = 10.0
    max_concurrent_external_calls: int = 3
    warn_at_cost_percent: float = 0.8  # Warn at 80% of budget


@dataclass
class RoutingContract:
    """Complete routing contract — capability + trust + cost."""
    capability: CapabilityContract
    trust: TrustPolicy
    cost: CostPolicy


# ═══════════════════════════════════════════════════════════
# Synthera-2 Canonical Capabilities (internal authoritative)
# ═══════════════════════════════════════════════════════════

SYNTHERA_INTERNAL_CAPABILITIES = [
    # Coarse entry points
    CapabilityContract(
        domain=CapabilityDomain.DRUG_REPURPOSING,
        provider_id="synthera-2",
        provider_type="local",
        trust_tier=TrustTier.INTERNAL_AUTHORITATIVE,
        max_input_sensitivity=DataSensitivity.REGULATED,
        estimated_cost_per_call=0.0,
        estimated_latency_ms=20000,
    ),
    CapabilityContract(
        domain=CapabilityDomain.EVIDENCE_SYNTHESIS,
        provider_id="synthera-2",
        provider_type="local",
        trust_tier=TrustTier.INTERNAL_AUTHORITATIVE,
        max_input_sensitivity=DataSensitivity.REGULATED,
        estimated_cost_per_call=0.0,
        estimated_latency_ms=15000,
    ),
    CapabilityContract(
        domain=CapabilityDomain.CANDIDATE_PRIORITIZATION,
        provider_id="synthera-2",
        provider_type="local",
        trust_tier=TrustTier.INTERNAL_AUTHORITATIVE,
        max_input_sensitivity=DataSensitivity.REGULATED,
    ),
    CapabilityContract(
        domain=CapabilityDomain.DOSSIER_GENERATION,
        provider_id="synthera-2",
        provider_type="local",
        trust_tier=TrustTier.INTERNAL_AUTHORITATIVE,
        max_input_sensitivity=DataSensitivity.REGULATED,
    ),
    # Fine-grained scientific domains — one per agent
    CapabilityContract(
        domain=CapabilityDomain.LITERATURE_ANALYSIS,
        provider_id="synthera-2",
        provider_type="local",
        trust_tier=TrustTier.INTERNAL_AUTHORITATIVE,
        max_input_sensitivity=DataSensitivity.REGULATED,
        estimated_cost_per_call=0.0,
        estimated_latency_ms=5000,
    ),
    CapabilityContract(
        domain=CapabilityDomain.MECHANISM_ANALYSIS,
        provider_id="synthera-2",
        provider_type="local",
        trust_tier=TrustTier.INTERNAL_AUTHORITATIVE,
        max_input_sensitivity=DataSensitivity.REGULATED,
        estimated_cost_per_call=0.0,
        estimated_latency_ms=8000,
    ),
    CapabilityContract(
        domain=CapabilityDomain.TARGET_IDENTIFICATION,
        provider_id="synthera-2",
        provider_type="local",
        trust_tier=TrustTier.INTERNAL_AUTHORITATIVE,
        max_input_sensitivity=DataSensitivity.REGULATED,
        estimated_cost_per_call=0.0,
        estimated_latency_ms=5000,
    ),
    CapabilityContract(
        domain=CapabilityDomain.PATHWAY_MAPPING,
        provider_id="synthera-2",
        provider_type="local",
        trust_tier=TrustTier.INTERNAL_AUTHORITATIVE,
        max_input_sensitivity=DataSensitivity.REGULATED,
        estimated_cost_per_call=0.0,
        estimated_latency_ms=10000,
    ),
    CapabilityContract(
        domain=CapabilityDomain.SAFETY_ANALYSIS,
        provider_id="synthera-2",
        provider_type="local",
        trust_tier=TrustTier.INTERNAL_AUTHORITATIVE,
        max_input_sensitivity=DataSensitivity.REGULATED,
        estimated_cost_per_call=0.0,
        estimated_latency_ms=5000,
    ),
    CapabilityContract(
        domain=CapabilityDomain.ETHNOMEDICINE_MINING,
        provider_id="synthera-2",
        provider_type="local",
        trust_tier=TrustTier.INTERNAL_AUTHORITATIVE,
        max_input_sensitivity=DataSensitivity.REGULATED,
        estimated_cost_per_call=0.0,
        estimated_latency_ms=8000,
    ),
    CapabilityContract(
        domain=CapabilityDomain.RWE_ANALYSIS,
        provider_id="synthera-2",
        provider_type="local",
        trust_tier=TrustTier.INTERNAL_AUTHORITATIVE,
        max_input_sensitivity=DataSensitivity.REGULATED,
        estimated_cost_per_call=0.0,
        estimated_latency_ms=10000,
    ),
    CapabilityContract(
        domain=CapabilityDomain.SERENDIPITY_DISCOVERY,
        provider_id="synthera-2",
        provider_type="local",
        trust_tier=TrustTier.INTERNAL_AUTHORITATIVE,
        max_input_sensitivity=DataSensitivity.REGULATED,
        estimated_cost_per_call=0.0,
        estimated_latency_ms=12000,
    ),
    CapabilityContract(
        domain=CapabilityDomain.OMICS_ANALYSIS,
        provider_id="synthera-2",
        provider_type="local",
        trust_tier=TrustTier.INTERNAL_AUTHORITATIVE,
        max_input_sensitivity=DataSensitivity.REGULATED,
        estimated_cost_per_call=0.0,
        estimated_latency_ms=15000,
    ),
    CapabilityContract(
        domain=CapabilityDomain.BIOMARKER_DISCOVERY,
        provider_id="synthera-2",
        provider_type="local",
        trust_tier=TrustTier.INTERNAL_AUTHORITATIVE,
        max_input_sensitivity=DataSensitivity.REGULATED,
        estimated_cost_per_call=0.0,
        estimated_latency_ms=10000,
    ),
    CapabilityContract(
        domain=CapabilityDomain.CLINICAL_EVIDENCE_GRADING,
        provider_id="synthera-2",
        provider_type="local",
        trust_tier=TrustTier.INTERNAL_AUTHORITATIVE,
        max_input_sensitivity=DataSensitivity.REGULATED,
        estimated_cost_per_call=0.0,
        estimated_latency_ms=8000,
    ),
    CapabilityContract(
        domain=CapabilityDomain.TRANSLATIONAL_ASSESSMENT,
        provider_id="synthera-2",
        provider_type="local",
        trust_tier=TrustTier.INTERNAL_AUTHORITATIVE,
        max_input_sensitivity=DataSensitivity.REGULATED,
        estimated_cost_per_call=0.0,
        estimated_latency_ms=10000,
    ),
    CapabilityContract(
        domain=CapabilityDomain.RANKING,
        provider_id="synthera-2",
        provider_type="local",
        trust_tier=TrustTier.INTERNAL_AUTHORITATIVE,
        max_input_sensitivity=DataSensitivity.REGULATED,
        estimated_cost_per_call=0.0,
        estimated_latency_ms=5000,
    ),
]
