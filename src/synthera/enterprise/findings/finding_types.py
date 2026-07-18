"""Hermes Governed Finding-Chaining Engine — Core Types.

Implements HERMES-CHAIN-INV-001: every validated finding may generate
zero or more bounded follow-up hypotheses. No hypothesis may become
an executable task until evidence, scope, authorization, safety,
expected output, cost, responsible owner, and stop conditions are approved.

Follows existing Synthera patterns: dataclasses with to_dict(),
UUID-based identifiers, mission-scoped, version-tracked, audit-ready.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4


# ═══════════════════════════════════════════
# Node Types (Section 4)
# ═══════════════════════════════════════════

class FindingNodeType(str, Enum):
    OBSERVATION = "OBSERVATION"
    PUBLISHED_EVIDENCE = "PUBLISHED_EVIDENCE"
    INTERNAL_EVIDENCE = "INTERNAL_EVIDENCE"
    FINDING = "FINDING"
    CONTRADICTION = "CONTRADICTION"
    HYPOTHESIS = "HYPOTHESIS"
    ASSUMPTION = "ASSUMPTION"
    CAUSAL_MODEL = "CAUSAL_MODEL"
    RESIDUAL_BIOLOGY_HUB = "RESIDUAL_BIOLOGY_HUB"
    TREATMENT_ESCAPE = "TREATMENT_ESCAPE"
    VALIDATION_TASK = "VALIDATION_TASK"
    EXPERIMENT = "EXPERIMENT"
    THERAPEUTIC_FUNCTION = "THERAPEUTIC_FUNCTION"
    INTERVENTION_CONCEPT = "INTERVENTION_CONCEPT"
    ASSET_FORMATION_OPPORTUNITY = "ASSET_FORMATION_OPPORTUNITY"
    OWNED_ASSET = "OWNED_ASSET"
    IP_CONDITION = "IP_CONDITION"
    COMMERCIAL_HYPOTHESIS = "COMMERCIAL_HYPOTHESIS"
    BUYER_SIGNAL = "BUYER_SIGNAL"
    FINANCIAL_EVIDENCE = "FINANCIAL_EVIDENCE"
    IMPACT = "IMPACT"
    MITIGATION = "MITIGATION"
    AUTHORIZATION_BLOCKER = "AUTHORIZATION_BLOCKER"
    RESOURCE_BLOCKER = "RESOURCE_BLOCKER"
    TERMINATION = "TERMINATION"


# ═══════════════════════════════════════════
# Edge Types (Section 4)
# ═══════════════════════════════════════════

class FindingEdgeType(str, Enum):
    SUPPORTS = "SUPPORTS"
    CONTRADICTS = "CONTRADICTS"
    MAY_ENABLE = "MAY_ENABLE"
    REQUIRES = "REQUIRES"
    VALIDATED_BY = "VALIDATED_BY"
    FALSIFIED_BY = "FALSIFIED_BY"
    BLOCKED_BY = "BLOCKED_BY"
    DEPENDS_ON = "DEPENDS_ON"
    AFFECTS = "AFFECTS"
    REDUCES_CONFIDENCE = "REDUCES_CONFIDENCE"
    INCREASES_CONFIDENCE = "INCREASES_CONFIDENCE"
    REVISES = "REVISES"
    TERMINATES = "TERMINATES"
    MITIGATED_BY = "MITIGATED_BY"
    MAY_FORM_ASSET = "MAY_FORM_ASSET"
    OWNED_BY = "OWNED_BY"
    REQUIRES_ACCESS_TO = "REQUIRES_ACCESS_TO"
    MAY_GENERATE_INCOME = "MAY_GENERATE_INCOME"
    HAS_FINANCIAL_BASIS = "HAS_FINANCIAL_BASIS"
    LACKS_FINANCIAL_BASIS = "LACKS_FINANCIAL_BASIS"


# ═══════════════════════════════════════════
# Confidence Classification (Section 5)
# ═══════════════════════════════════════════

class ConfidenceClass(str, Enum):
    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"
    QUALITATIVE_CONFIDENCE_ONLY = "QUALITATIVE_CONFIDENCE_ONLY"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"


class CausalLevel(str, Enum):
    L0_OBSERVATION = "L0_OBSERVATION"
    L1_ASSOCIATION = "L1_ASSOCIATION"
    L2_TEMPORAL = "L2_TEMPORAL"
    L3_PREDICTION = "L3_PREDICTION"
    L4_SUFFICIENCY = "L4_SUFFICIENCY"
    L5_NECESSITY = "L5_NECESSITY"
    L6_DURABLE_PREVENTION = "L6_DURABLE_PREVENTION"


class EvidenceQuality(str, Enum):
    HIGH_QUALITY_MULTI_SOURCE = "HIGH_QUALITY_MULTI_SOURCE"
    MODERATE_QUALITY_SINGLE_SOURCE = "MODERATE_QUALITY_SINGLE_SOURCE"
    LOW_QUALITY_INDIRECT = "LOW_QUALITY_INDIRECT"
    UNVERIFIED = "UNVERIFIED"
    CONTESTED = "CONTESTED"


class ScientificStatus(str, Enum):
    OBSERVED = "OBSERVED"
    HYPOTHESIZED = "HYPOTHESIZED"
    PARTIALLY_VALIDATED = "PARTIALLY_VALIDATED"
    VALIDATED = "VALIDATED"
    FALSIFIED = "FALSIFIED"
    CONTESTED = "CONTESTED"


class AssetStatus(str, Enum):
    NOT_AN_ASSET = "NOT_AN_ASSET"
    SCIENTIFIC_OPPORTUNITY = "SCIENTIFIC_OPPORTUNITY"
    ASSET_FORMATION_UNDER_REVIEW = "ASSET_FORMATION_UNDER_REVIEW"
    PROTECTABLE_DIFFERENTIATION = "PROTECTABLE_DIFFERENTIATION"
    OWNERSHIP_PATH_ESTABLISHED = "OWNERSHIP_PATH_ESTABLISHED"
    ACCESS_CONFIRMED = "ACCESS_CONFIRMED"
    OWNED_OR_CONTROLLED = "OWNED_OR_CONTROLLED"


class CommercialStatus(str, Enum):
    NOT_COMMERCIAL = "NOT_COMMERCIAL"
    COMMERCIAL_HYPOTHESIS = "COMMERCIAL_HYPOTHESIS"
    BUYER_INTEREST_INDICATED = "BUYER_INTEREST_INDICATED"
    TERM_SHEET_RECEIVED = "TERM_SHEET_RECEIVED"
    REVENUE_GENERATING = "REVENUE_GENERATING"


class AuthorizationStatus(str, Enum):
    PENDING = "PENDING"
    UNDER_REVIEW = "UNDER_REVIEW"
    APPROVED = "APPROVED"
    APPROVED_CONDITIONALLY = "APPROVED_CONDITIONALLY"
    REJECTED = "REJECTED"
    BLOCKED = "BLOCKED"


class ValidationStatus(str, Enum):
    UNVALIDATED = "UNVALIDATED"
    UNDER_VALIDATION = "UNDER_VALIDATION"
    PARTIALLY_VALIDATED = "PARTIALLY_VALIDATED"
    VALIDATED = "VALIDATED"
    FALSIFIED = "FALSIFIED"
    INCONCLUSIVE = "INCONCLUSIVE"


class DispositionStatus(str, Enum):
    ACTIVE = "ACTIVE"
    DEFERRED = "DEFERRED"
    BLOCKED = "BLOCKED"
    TERMINATED = "TERMINATED"
    COMPLETED = "COMPLETED"
    FALSIFIED = "FALSIFIED"


# ═══════════════════════════════════════════
# Hypothesis Statuses (Section 6)
# ═══════════════════════════════════════════

class HypothesisStatus(str, Enum):
    PROPOSED = "PROPOSED"
    UNDER_REVIEW = "UNDER_REVIEW"
    PRE_EXECUTION_REVIEW = "PRE_EXECUTION_REVIEW"
    SAFE_VALIDATION_AVAILABLE = "SAFE_VALIDATION_AVAILABLE"
    REQUIRES_ADDITIONAL_EVIDENCE = "REQUIRES_ADDITIONAL_EVIDENCE"
    REQUIRES_ADDITIONAL_AUTHORIZATION = "REQUIRES_ADDITIONAL_AUTHORIZATION"
    REQUIRES_EXTERNAL_ACCESS = "REQUIRES_EXTERNAL_ACCESS"
    REQUIRES_PHYSICAL_EXPERIMENT = "REQUIRES_PHYSICAL_EXPERIMENT"
    APPROVED = "APPROVED"
    APPROVED_CONDITIONALLY = "APPROVED_CONDITIONALLY"
    REJECTED = "REJECTED"
    DEFERRED = "DEFERRED"
    BLOCKED_BY_SCOPE = "BLOCKED_BY_SCOPE"
    BLOCKED_BY_INSTRUCTION = "BLOCKED_BY_INSTRUCTION"
    BLOCKED_BY_AUTHORIZATION = "BLOCKED_BY_AUTHORIZATION"
    BLOCKED_BY_SAFETY = "BLOCKED_BY_SAFETY"
    BLOCKED_BY_RESOURCES = "BLOCKED_BY_RESOURCES"
    EXECUTED = "EXECUTED"
    VALIDATED = "VALIDATED"
    PARTIALLY_SUPPORTED = "PARTIALLY_SUPPORTED"
    NOT_SUPPORTED = "NOT_SUPPORTED"
    FALSIFIED = "FALSIFIED"
    TERMINATED = "TERMINATED"


# ═══════════════════════════════════════════
# Pre-Execution Statuses (Section 3)
# ═══════════════════════════════════════════

class PreExecutionStatus(str, Enum):
    READY_TO_EXECUTE = "READY_TO_EXECUTE"
    READY_TO_EXECUTE_CONDITIONALLY = "READY_TO_EXECUTE_CONDITIONALLY"
    REQUIRES_CORRECTION_BEFORE_EXECUTION = "REQUIRES_CORRECTION_BEFORE_EXECUTION"
    BLOCKED = "BLOCKED"


# ═══════════════════════════════════════════
# Financial Classifications (Section 9G)
# ═══════════════════════════════════════════

class FinancialClassification(str, Enum):
    OBSERVED_QUOTE = "OBSERVED_QUOTE"
    SIGNED_COMMERCIAL_TERM = "SIGNED_COMMERCIAL_TERM"
    COMPARABLE_TRANSACTION = "COMPARABLE_TRANSACTION"
    VENDOR_ESTIMATE = "VENDOR_ESTIMATE"
    INTERNAL_CALCULATED_BUDGET = "INTERNAL_CALCULATED_BUDGET"
    SCENARIO_ASSUMPTION = "SCENARIO_ASSUMPTION"
    UNVERIFIED_RANGE = "UNVERIFIED_RANGE"
    UNSOURCED_ASSERTION = "UNSOURCED_ASSERTION"


# ═══════════════════════════════════════════
# Cross-Functional Perspectives (Section 8)
# ═══════════════════════════════════════════

class FunctionPerspective(str, Enum):
    CLINICAL = "CLINICAL"
    BIOLOGY = "BIOLOGY"
    CAUSAL_INFERENCE = "CAUSAL_INFERENCE"
    EVIDENCE = "EVIDENCE"
    CONTRADICTION = "CONTRADICTION"
    THERAPEUTICS = "THERAPEUTICS"
    PK_PD = "PK_PD"
    DELIVERY = "DELIVERY"
    SAFETY = "SAFETY"
    EXPERIMENTAL_DESIGN = "EXPERIMENTAL_DESIGN"
    IP_OWNERSHIP = "IP_OWNERSHIP"
    COMMERCIAL = "COMMERCIAL"
    FINANCIAL = "FINANCIAL"
    OPERATIONS = "OPERATIONS"
    QUALITY = "QUALITY"


# ═══════════════════════════════════════════
# Chain Events (Section 20)
# ═══════════════════════════════════════════

class ChainEventType(str, Enum):
    FINDING_REGISTERED = "FINDING_REGISTERED"
    FINDING_VALIDATED = "FINDING_VALIDATED"
    FINDING_BROADCAST = "FINDING_BROADCAST"
    CHAIN_HYPOTHESIS_CREATED = "CHAIN_HYPOTHESIS_CREATED"
    CHAIN_HYPOTHESIS_REVIEW_STARTED = "CHAIN_HYPOTHESIS_REVIEW_STARTED"
    CHAIN_HYPOTHESIS_APPROVED = "CHAIN_HYPOTHESIS_APPROVED"
    CHAIN_HYPOTHESIS_APPROVED_CONDITIONALLY = "CHAIN_HYPOTHESIS_APPROVED_CONDITIONALLY"
    CHAIN_HYPOTHESIS_REJECTED = "CHAIN_HYPOTHESIS_REJECTED"
    CHAIN_BLOCKED_BY_SCOPE = "CHAIN_BLOCKED_BY_SCOPE"
    CHAIN_BLOCKED_BY_INSTRUCTION = "CHAIN_BLOCKED_BY_INSTRUCTION"
    CHAIN_BLOCKED_BY_AUTHORIZATION = "CHAIN_BLOCKED_BY_AUTHORIZATION"
    CHAIN_BLOCKED_BY_EVIDENCE = "CHAIN_BLOCKED_BY_EVIDENCE"
    CHAIN_BLOCKED_BY_RESOURCES = "CHAIN_BLOCKED_BY_RESOURCES"
    TARGETED_FOLLOW_UP_REQUESTED = "TARGETED_FOLLOW_UP_REQUESTED"
    TARGETED_FOLLOW_UP_APPROVED = "TARGETED_FOLLOW_UP_APPROVED"
    CHAIN_VALIDATION_STARTED = "CHAIN_VALIDATION_STARTED"
    CHAIN_VALIDATION_STOPPED = "CHAIN_VALIDATION_STOPPED"
    CHAIN_VALIDATION_COMPLETED = "CHAIN_VALIDATION_COMPLETED"
    CHAIN_EDGE_VALIDATED = "CHAIN_EDGE_VALIDATED"
    CHAIN_EDGE_REJECTED = "CHAIN_EDGE_REJECTED"
    CHAIN_MODEL_REVISED = "CHAIN_MODEL_REVISED"
    CHAIN_MODEL_FALSIFIED = "CHAIN_MODEL_FALSIFIED"
    ASSET_FORMATION_REVIEW_OPENED = "ASSET_FORMATION_REVIEW_OPENED"
    ASSET_STATUS_CHANGED = "ASSET_STATUS_CHANGED"
    COMMERCIAL_HYPOTHESIS_OPENED = "COMMERCIAL_HYPOTHESIS_OPENED"
    FINANCIAL_CLAIM_DOWNGRADED = "FINANCIAL_CLAIM_DOWNGRADED"
    CHAIN_IMPACT_RECALCULATED = "CHAIN_IMPACT_RECALCULATED"
    CHAIN_CONTRADICTION_OPENED = "CHAIN_CONTRADICTION_OPENED"
    CHAIN_QA_REWORK_REQUIRED = "CHAIN_QA_REWORK_REQUIRED"
    CHAIN_QA_APPROVED = "CHAIN_QA_APPROVED"
    CHAIN_DISPOSITION_RECORDED = "CHAIN_DISPOSITION_RECORDED"


# ═══════════════════════════════════════════
# Core Data Objects
# ═══════════════════════════════════════════

@dataclass
class FindingNode:
    """A single finding node in the persistent findings graph (Section 5)."""
    node_id: str = field(default_factory=lambda: str(uuid4()))
    mission_id: str = ""
    correlation_id: str = ""
    causation_id: str | None = None
    node_type: FindingNodeType = FindingNodeType.FINDING

    title: str = ""
    description: str = ""

    source_team: str = ""
    source_agent_id: str = ""
    approving_manager_id: str | None = None

    evidence_ids: list[str] = field(default_factory=list)
    artifact_ids: list[str] = field(default_factory=list)
    source_references: list[str] = field(default_factory=list)

    observed_fact: str | None = None
    published_observation: str | None = None
    internal_observation: str | None = None
    inferred_meaning: str | None = None

    evidence_type: str = ""
    evidence_quality: str = EvidenceQuality.UNVERIFIED.value
    confidence_classification: str = ConfidenceClass.QUALITATIVE_CONFIDENCE_ONLY.value
    causal_level: str | None = None

    scientific_status: str = ScientificStatus.OBSERVED.value
    asset_status: str = AssetStatus.NOT_AN_ASSET.value
    commercial_status: str = CommercialStatus.NOT_COMMERCIAL.value

    materiality: str = ""
    affected_diseases: list[str] = field(default_factory=list)
    affected_populations: list[str] = field(default_factory=list)
    affected_treatment_classes: list[str] = field(default_factory=list)
    affected_assets: list[str] = field(default_factory=list)
    affected_workstreams: list[str] = field(default_factory=list)

    assumption_ids: list[str] = field(default_factory=list)
    contradiction_ids: list[str] = field(default_factory=list)
    authorization_status: str = AuthorizationStatus.PENDING.value
    validation_status: str = ValidationStatus.UNVALIDATED.value
    disposition_status: str = DispositionStatus.ACTIVE.value

    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = ""
    version: int = 1

    def to_dict(self) -> dict:
        return {
            "node_id": self.node_id, "mission_id": self.mission_id,
            "correlation_id": self.correlation_id, "causation_id": self.causation_id,
            "node_type": self.node_type.value, "title": self.title,
            "description": self.description, "source_team": self.source_team,
            "source_agent_id": self.source_agent_id,
            "approving_manager_id": self.approving_manager_id,
            "evidence_ids": self.evidence_ids, "artifact_ids": self.artifact_ids,
            "source_references": self.source_references,
            "observed_fact": self.observed_fact,
            "published_observation": self.published_observation,
            "internal_observation": self.internal_observation,
            "inferred_meaning": self.inferred_meaning,
            "evidence_type": self.evidence_type,
            "evidence_quality": self.evidence_quality,
            "confidence_classification": self.confidence_classification,
            "causal_level": self.causal_level,
            "scientific_status": self.scientific_status,
            "asset_status": self.asset_status,
            "commercial_status": self.commercial_status,
            "materiality": self.materiality,
            "affected_diseases": self.affected_diseases,
            "affected_populations": self.affected_populations,
            "affected_treatment_classes": self.affected_treatment_classes,
            "affected_assets": self.affected_assets,
            "affected_workstreams": self.affected_workstreams,
            "assumption_ids": self.assumption_ids,
            "contradiction_ids": self.contradiction_ids,
            "authorization_status": self.authorization_status,
            "validation_status": self.validation_status,
            "disposition_status": self.disposition_status,
            "created_at": self.created_at, "updated_at": self.updated_at,
            "version": self.version,
        }


@dataclass
class FindingEdge:
    """A directed edge in the findings graph."""
    edge_id: str = field(default_factory=lambda: str(uuid4()))
    mission_id: str = ""
    source_node_id: str = ""
    target_node_id: str = ""
    edge_type: FindingEdgeType = FindingEdgeType.SUPPORTS
    correlation_id: str = ""
    causation_id: str | None = None
    source_role: str = ""
    source_team: str = ""
    source_agent_id: str = ""
    evidence_references: list[str] = field(default_factory=list)
    artifact_references: list[str] = field(default_factory=list)
    instruction_version: str = ""
    authorization_reference: str = ""
    scope_reference: str = ""
    confidence_classification: str = ConfidenceClass.QUALITATIVE_CONFIDENCE_ONLY.value
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = ""
    status: str = "ACTIVE"
    version: int = 1

    def to_dict(self) -> dict:
        return {
            "edge_id": self.edge_id, "mission_id": self.mission_id,
            "source_node_id": self.source_node_id, "target_node_id": self.target_node_id,
            "edge_type": self.edge_type.value,
            "correlation_id": self.correlation_id, "causation_id": self.causation_id,
            "source_role": self.source_role, "source_team": self.source_team,
            "source_agent_id": self.source_agent_id,
            "evidence_references": self.evidence_references,
            "artifact_references": self.artifact_references,
            "instruction_version": self.instruction_version,
            "authorization_reference": self.authorization_reference,
            "scope_reference": self.scope_reference,
            "confidence_classification": self.confidence_classification,
            "created_at": self.created_at, "updated_at": self.updated_at,
            "status": self.status, "version": self.version,
        }


@dataclass
class ChainHypothesis:
    """A bounded follow-up hypothesis generated from a finding (Section 6)."""
    hypothesis_id: str = field(default_factory=lambda: str(uuid4()))
    mission_id: str = ""
    parent_finding_ids: list[str] = field(default_factory=list)

    title: str = ""
    rationale: str = ""
    hypothesis_class: str = ""

    expected_observation: str = ""
    strongest_competing_explanation: str = ""
    critical_unproven_assumption: str = ""

    target_domain: str = ""
    target_entity: str = ""
    proposed_method: str = ""
    expected_evidence: list[str] = field(default_factory=list)

    scientific_value: str = ""
    commercial_value_hypothesis: str | None = None
    expected_information_gain: str = ""

    risk_level: str = ""
    scope_impact: str = ""
    instruction_impact: str = ""
    authorization_impact: str = ""
    resource_impact: str = ""
    ethical_impact: str = ""
    safe_validation_available: bool = False
    safe_validation_description: str | None = None

    falsification_test: str = ""
    termination_result: str = ""
    continuation_result: str = ""

    proposed_by: str = ""
    reviewed_by: list[str] = field(default_factory=list)
    responsible_owner: str | None = None

    status: str = HypothesisStatus.PROPOSED.value
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    decided_at: str | None = None
    version: int = 1

    def to_dict(self) -> dict:
        return {
            "hypothesis_id": self.hypothesis_id, "mission_id": self.mission_id,
            "parent_finding_ids": self.parent_finding_ids,
            "title": self.title, "rationale": self.rationale,
            "hypothesis_class": self.hypothesis_class,
            "expected_observation": self.expected_observation,
            "strongest_competing_explanation": self.strongest_competing_explanation,
            "critical_unproven_assumption": self.critical_unproven_assumption,
            "target_domain": self.target_domain, "target_entity": self.target_entity,
            "proposed_method": self.proposed_method,
            "expected_evidence": self.expected_evidence,
            "scientific_value": self.scientific_value,
            "commercial_value_hypothesis": self.commercial_value_hypothesis,
            "expected_information_gain": self.expected_information_gain,
            "risk_level": self.risk_level,
            "scope_impact": self.scope_impact,
            "instruction_impact": self.instruction_impact,
            "authorization_impact": self.authorization_impact,
            "resource_impact": self.resource_impact,
            "ethical_impact": self.ethical_impact,
            "safe_validation_available": self.safe_validation_available,
            "safe_validation_description": self.safe_validation_description,
            "falsification_test": self.falsification_test,
            "termination_result": self.termination_result,
            "continuation_result": self.continuation_result,
            "proposed_by": self.proposed_by,
            "reviewed_by": self.reviewed_by,
            "responsible_owner": self.responsible_owner,
            "status": self.status, "created_at": self.created_at,
            "decided_at": self.decided_at, "version": self.version,
        }


@dataclass
class TargetedFollowUpRequest:
    """A bounded follow-up triggered by an approved hypothesis (Section 11)."""
    request_id: str = field(default_factory=lambda: str(uuid4()))
    mission_id: str = ""
    trigger_finding_ids: list[str] = field(default_factory=list)

    objective: str = ""
    affected_models: list[str] = field(default_factory=list)
    affected_assets: list[str] = field(default_factory=list)
    affected_workstreams: list[str] = field(default_factory=list)

    approved_data_sources: list[str] = field(default_factory=list)
    approved_methods: list[str] = field(default_factory=list)
    resource_budget: str = ""
    time_budget: str = ""

    expected_evidence: list[str] = field(default_factory=list)
    expected_decision: str = ""

    stop_conditions: list[str] = field(default_factory=list)
    manager_id: str = ""
    authorization_reference: str = ""
    instruction_version: str = ""
    status: str = "REQUESTED"
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict:
        return {
            "request_id": self.request_id, "mission_id": self.mission_id,
            "trigger_finding_ids": self.trigger_finding_ids,
            "objective": self.objective,
            "affected_models": self.affected_models,
            "affected_assets": self.affected_assets,
            "affected_workstreams": self.affected_workstreams,
            "approved_data_sources": self.approved_data_sources,
            "approved_methods": self.approved_methods,
            "resource_budget": self.resource_budget,
            "time_budget": self.time_budget,
            "expected_evidence": self.expected_evidence,
            "expected_decision": self.expected_decision,
            "stop_conditions": self.stop_conditions,
            "manager_id": self.manager_id,
            "authorization_reference": self.authorization_reference,
            "instruction_version": self.instruction_version,
            "status": self.status, "created_at": self.created_at,
        }


@dataclass
class FindingChainImpact:
    """Chain-level impact separate from individual findings (Section 13)."""
    chain_id: str = field(default_factory=lambda: str(uuid4()))
    mission_id: str = ""

    finding_ids: list[str] = field(default_factory=list)
    validated_edges: list[str] = field(default_factory=list)
    rejected_edges: list[str] = field(default_factory=list)

    entry_condition: str = ""
    intermediate_conditions: list[str] = field(default_factory=list)
    final_demonstrated_impact: str | None = None

    affected_scientific_models: list[str] = field(default_factory=list)
    affected_assets: list[str] = field(default_factory=list)
    affected_commercial_paths: list[str] = field(default_factory=list)
    affected_decisions: list[str] = field(default_factory=list)

    scientific_confidence: str = ConfidenceClass.INSUFFICIENT_EVIDENCE.value
    asset_confidence: str = ConfidenceClass.INSUFFICIENT_EVIDENCE.value
    commercial_confidence: str = ConfidenceClass.INSUFFICIENT_EVIDENCE.value

    hypothetical_steps: list[str] = field(default_factory=list)
    validated_steps: list[str] = field(default_factory=list)
    blocked_steps: list[str] = field(default_factory=list)
    missing_links: list[str] = field(default_factory=list)

    final_disposition: str = ""
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = ""

    def to_dict(self) -> dict:
        return {
            "chain_id": self.chain_id, "mission_id": self.mission_id,
            "finding_ids": self.finding_ids,
            "validated_edges": self.validated_edges,
            "rejected_edges": self.rejected_edges,
            "entry_condition": self.entry_condition,
            "intermediate_conditions": self.intermediate_conditions,
            "final_demonstrated_impact": self.final_demonstrated_impact,
            "affected_scientific_models": self.affected_scientific_models,
            "affected_assets": self.affected_assets,
            "affected_commercial_paths": self.affected_commercial_paths,
            "affected_decisions": self.affected_decisions,
            "scientific_confidence": self.scientific_confidence,
            "asset_confidence": self.asset_confidence,
            "commercial_confidence": self.commercial_confidence,
            "hypothetical_steps": self.hypothetical_steps,
            "validated_steps": self.validated_steps,
            "blocked_steps": self.blocked_steps,
            "missing_links": self.missing_links,
            "final_disposition": self.final_disposition,
        }


@dataclass
class ChainEvent:
    """A chain event emitted during finding-chaining operations (Section 20)."""
    event_id: str = field(default_factory=lambda: str(uuid4()))
    event_type: ChainEventType = ChainEventType.FINDING_REGISTERED
    mission_id: str = ""
    chain_id: str = ""
    finding_id: str = ""
    hypothesis_id: str = ""
    correlation_id: str = ""
    causation_id: str = ""
    producer_role: str = ""
    receiver_role: str = ""
    evidence_reference: str = ""
    instruction_version: str = ""
    authorization_reference: str = ""
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    status: str = ""
    reason: str = ""

    def to_dict(self) -> dict:
        return {
            "event_id": self.event_id, "event_type": self.event_type.value,
            "mission_id": self.mission_id, "chain_id": self.chain_id,
            "finding_id": self.finding_id, "hypothesis_id": self.hypothesis_id,
            "correlation_id": self.correlation_id, "causation_id": self.causation_id,
            "producer_role": self.producer_role, "receiver_role": self.receiver_role,
            "evidence_reference": self.evidence_reference,
            "instruction_version": self.instruction_version,
            "authorization_reference": self.authorization_reference,
            "timestamp": self.timestamp, "status": self.status, "reason": self.reason,
        }
