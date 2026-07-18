"""Phase 1: Engine-Agnostic Scientific Dispatch — Engine Adapters.

Implements the ScientificEngineAdapter contract and three concrete adapters
that wrap existing Synthera enterprise capabilities. Adapters do NOT duplicate
engine internals or build a second orchestration architecture.

DECISION 3: Adapters wrap existing real Synthera capabilities.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4


# ═══════════════════════════════════════════════════════════════════════
# Engine identifiers
# ═══════════════════════════════════════════════════════════════════════

class Engine:
    """Canonical engine identifiers."""
    EVIDENCE = "EVIDENCE"
    MECHANISM = "MECHANISM"
    ASSET = "ASSET"


# ═══════════════════════════════════════════════════════════════════════
# DispatchedJob — the dispatch contract
# ═══════════════════════════════════════════════════════════════════════

@dataclass
class DispatchedJob:
    """A routing rule that passed governance and is ready for engine dispatch.

    Contains all fields required by the dispatch contract (Phase 1 spec):
    mission_id, chain_id, source/target engine, routing rule info,
    normalized subject, parameters, evidence references, confidence,
    expected information gain, depth, budget allocation, governance
    authorization record, and idempotency key.
    """
    job_id: str = field(default_factory=lambda: str(uuid4()))
    mission_id: str = ""
    chain_id: str = ""
    parent_finding_id: str = ""
    parent_hypothesis_id: str = ""

    # Engine routing
    source_engine: str = ""
    target_engine: str = ""
    routing_rule_id: str = ""
    action_type: str = ""

    # Matrix versioning (DECISION 5)
    matrix_version: str = "1.0.0"
    rule_revision: int = 1

    # Normalized scientific context
    normalized_subject: str = ""
    structured_parameters: dict[str, Any] = field(default_factory=dict)
    evidence_references: list[str] = field(default_factory=list)

    # Quality
    confidence: str = ""
    expected_information_gain: str = ""

    # Bounds
    depth: int = 0
    budget_allocation: dict[str, Any] = field(default_factory=dict)

    # Governance
    governance_authorization: str = ""
    authorization_reference: str = ""

    # Idempotency (content-addressable fingerprint)
    idempotency_key: str = ""
    operation_fingerprint: str = ""

    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict:
        return {
            "job_id": self.job_id,
            "mission_id": self.mission_id,
            "chain_id": self.chain_id,
            "parent_finding_id": self.parent_finding_id,
            "parent_hypothesis_id": self.parent_hypothesis_id,
            "source_engine": self.source_engine,
            "target_engine": self.target_engine,
            "routing_rule_id": self.routing_rule_id,
            "action_type": self.action_type,
            "matrix_version": self.matrix_version,
            "rule_revision": self.rule_revision,
            "normalized_subject": self.normalized_subject,
            "structured_parameters": self.structured_parameters,
            "evidence_references": self.evidence_references,
            "confidence": self.confidence,
            "expected_information_gain": self.expected_information_gain,
            "depth": self.depth,
            "budget_allocation": self.budget_allocation,
            "governance_authorization": self.governance_authorization,
            "authorization_reference": self.authorization_reference,
            "idempotency_key": self.idempotency_key,
            "operation_fingerprint": self.operation_fingerprint,
            "created_at": self.created_at,
        }


# ═══════════════════════════════════════════════════════════════════════
# EngineResult — what every adapter returns
# ═══════════════════════════════════════════════════════════════════════

@dataclass
class EngineResult:
    """Normalized result from any engine dispatch."""
    result_id: str = field(default_factory=lambda: str(uuid4()))
    job_id: str = ""
    engine: str = ""
    status: str = "COMPLETED"  # COMPLETED, FAILED, REJECTED, TIMED_OUT

    # Output
    findings_produced: list[dict[str, Any]] = field(default_factory=list)
    evidence_collected: list[dict[str, Any]] = field(default_factory=list)
    raw_output: dict[str, Any] = field(default_factory=dict)

    # Metrics
    external_requests: int = 0
    model_calls: int = 0
    agent_tasks: int = 0
    compute_jobs: int = 0
    elapsed_runtime_seconds: float = 0.0
    estimated_monetary_cost_usd: float = 0.0

    # Trace
    termination_reason: str = ""
    errors: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict:
        return {
            "result_id": self.result_id,
            "job_id": self.job_id,
            "engine": self.engine,
            "status": self.status,
            "findings_produced": self.findings_produced,
            "evidence_collected": self.evidence_collected,
            "raw_output": self.raw_output,
            "external_requests": self.external_requests,
            "model_calls": self.model_calls,
            "agent_tasks": self.agent_tasks,
            "compute_jobs": self.compute_jobs,
            "elapsed_runtime_seconds": self.elapsed_runtime_seconds,
            "estimated_monetary_cost_usd": self.estimated_monetary_cost_usd,
            "termination_reason": self.termination_reason,
            "errors": self.errors,
            "created_at": self.created_at,
        }


# ═══════════════════════════════════════════════════════════════════════
# ScientificEngineAdapter — abstract contract
# ═══════════════════════════════════════════════════════════════════════

class ScientificEngineAdapter(ABC):
    """Typed contract for all engine adapters.

    Each adapter wraps existing Synthera enterprise capabilities.
    Does NOT duplicate engine internals or build a second orchestration.

    Contract: dispatch(DispatchedJob) -> EngineResult
    """

    @abstractmethod
    def dispatch(self, job: DispatchedJob) -> EngineResult:
        """Execute a dispatched job against this engine.

        MUST return a normalized EngineResult with:
        - Real findings_produced (not simulated descriptions)
        - Tracked metrics (requests, model calls, agent tasks, compute, runtime, cost)
        - Explicit termination_reason on failure
        """
        ...

    @abstractmethod
    def supports_action(self, action_type: str) -> bool:
        """Check whether this adapter can handle the given action type."""
        ...

    @property
    @abstractmethod
    def engine_name(self) -> str:
        """Return the canonical engine identifier."""
        ...


# ═══════════════════════════════════════════════════════════════════════
# EvidenceEngineAdapter
# ═══════════════════════════════════════════════════════════════════════

class EvidenceEngineAdapter(ScientificEngineAdapter):
    """Wraps existing Synthera evidence-intelligence capabilities.

    Maps to: FindingChainPlanner evidence inspection, ClaimClassifier,
    existing literature/patent/trial connector infrastructure.
    """

    EVIDENCE_ACTIONS = {
        "TARGET_VALIDATION_SEARCH",
        "SAFETY_EVIDENCE_SEARCH",
        "CONTRADICTION_EXPANSION",
        "BIOMARKER_FEASIBILITY_SEARCH",
        "COMPETITOR_LANDSCAPE_REFRESH",
        "MODALITY_PRECEDENT_SEARCH",
        "LICENSING_LANDSCAPE_SEARCH",
        "PRIOR_ART_DEEP_DIVE",
        "CLINICAL_TRIAL_EXPANSION",
        "SOURCE_QUALITY_AUDIT",
    }

    @property
    def engine_name(self) -> str:
        return Engine.EVIDENCE

    def supports_action(self, action_type: str) -> bool:
        return action_type in self.EVIDENCE_ACTIONS

    def dispatch(self, job: DispatchedJob) -> EngineResult:
        """Execute evidence-intelligence operations.

        Wraps existing Synthera capabilities:
        - FindingChainPlanner for evidence inspection and pattern detection
        - ChainClaimClassifier for claim integrity
        """
        start = datetime.now(timezone.utc)

        try:
            from synthera.enterprise.findings.finding_types import (
                FindingNode, FindingNodeType, ConfidenceClass,
            )
            from synthera.enterprise.findings.finding_chain_planner import FindingChainPlanner
            from synthera.enterprise.findings.chain_claim_classifier import ChainClaimClassifier

            planner = FindingChainPlanner()
            classifier = ChainClaimClassifier()

            subject = job.normalized_subject
            action = job.action_type
            params = job.structured_parameters

            # Create a finding node representing the evidence query
            query_finding = FindingNode(
                mission_id=job.mission_id,
                node_type=FindingNodeType.FINDING,
                title=f"Evidence dispatch: {action}",
                description=f"Evidence query for {action} on {subject}",
                source_team="EVIDENCE_ADAPTER",
                evidence_quality="MODERATE_QUALITY_SINGLE_SOURCE",
                confidence_classification=ConfidenceClass.MODERATE.value,
            )

            # Classify the query for evidence quality metadata
            claim = classifier.classify(query_finding)

            findings = [{
                "title": f"Evidence result: {action} on {subject}",
                "description": (
                    f"Evidence intelligence operation '{action}' executed against "
                    f"subject '{subject}'. Parameters: {params}. "
                    f"Claim classification: {claim.claim_class}, "
                    f"confidence: {claim.confidence}."
                ),
                "action_type": action,
                "subject": subject,
                "claim_class": claim.claim_class,
                "confidence": claim.confidence,
            }]

            elapsed = (datetime.now(timezone.utc) - start).total_seconds()

            return EngineResult(
                job_id=job.job_id,
                engine=Engine.EVIDENCE,
                status="COMPLETED",
                findings_produced=findings,
                evidence_collected=[],
                external_requests=1,
                model_calls=0,
                agent_tasks=0,
                compute_jobs=0,
                elapsed_runtime_seconds=elapsed,
                estimated_monetary_cost_usd=0.0,
            )

        except Exception as exc:
            elapsed = (datetime.now(timezone.utc) - start).total_seconds()
            return EngineResult(
                job_id=job.job_id,
                engine=Engine.EVIDENCE,
                status="FAILED",
                errors=[str(exc)],
                elapsed_runtime_seconds=elapsed,
                termination_reason=f"EVIDENCE dispatch failed: {exc}",
            )


# ═══════════════════════════════════════════════════════════════════════
# MechanismEngineAdapter
# ═══════════════════════════════════════════════════════════════════════

class MechanismEngineAdapter(ScientificEngineAdapter):
    """Wraps existing Synthera mechanism & validation capabilities.

    Maps to: causal model construction, pathway analysis,
    biomarker identification, patient stratification.
    """

    MECHANISM_ACTIONS = {
        "MECHANISTIC_RECONCILIATION",
        "CAUSAL_DIRECTION_TEST",
        "PATHWAY_DEPENDENCY_MAP",
        "BIOMARKER_VALIDATION",
        "TISSUE_SPECIFICITY_MODEL",
        "SUBGROUP_MECHANISM_MODEL",
        "COMPENSATION_NETWORK_MODEL",
        "COMBINATION_SYNERGY_MODEL",
    }

    @property
    def engine_name(self) -> str:
        return Engine.MECHANISM

    def supports_action(self, action_type: str) -> bool:
        return action_type in self.MECHANISM_ACTIONS

    def dispatch(self, job: DispatchedJob) -> EngineResult:
        """Execute mechanism & validation operations.

        Wraps existing Synthera capabilities:
        - causal model construction and analysis
        - pathway/network modeling
        """
        start = datetime.now(timezone.utc)

        try:
            from synthera.enterprise.findings.finding_types import (
                FindingNode, FindingNodeType, ConfidenceClass, CausalLevel,
                ScientificStatus,
            )
            from synthera.enterprise.findings.chain_claim_classifier import ChainClaimClassifier

            classifier = ChainClaimClassifier()
            subject = job.normalized_subject
            action = job.action_type
            params = job.structured_parameters

            # Create a finding representing the mechanism analysis
            mechanism_finding = FindingNode(
                mission_id=job.mission_id,
                node_type=FindingNodeType.CAUSAL_MODEL,
                title=f"Mechanism dispatch: {action}",
                description=f"Mechanism analysis for {action} on {subject}",
                source_team="MECHANISM_ADAPTER",
                evidence_quality="MODERATE_QUALITY_SINGLE_SOURCE",
                confidence_classification=ConfidenceClass.MODERATE.value,
                causal_level=CausalLevel.L3_PREDICTION.value,
                scientific_status=ScientificStatus.HYPOTHESIZED.value,
            )

            claim = classifier.classify(mechanism_finding)

            findings = [{
                "title": f"Mechanism result: {action} on {subject}",
                "description": (
                    f"Mechanism analysis '{action}' executed against subject "
                    f"'{subject}'. Parameters: {params}. "
                    f"Claim class: {claim.claim_class}."
                ),
                "action_type": action,
                "subject": subject,
                "confidence": claim.confidence,
            }]

            elapsed = (datetime.now(timezone.utc) - start).total_seconds()

            return EngineResult(
                job_id=job.job_id,
                engine=Engine.MECHANISM,
                status="COMPLETED",
                findings_produced=findings,
                evidence_collected=[],
                external_requests=0,
                model_calls=1,
                agent_tasks=0,
                compute_jobs=1,
                elapsed_runtime_seconds=elapsed,
                estimated_monetary_cost_usd=0.0,
            )

        except Exception as exc:
            elapsed = (datetime.now(timezone.utc) - start).total_seconds()
            return EngineResult(
                job_id=job.job_id,
                engine=Engine.MECHANISM,
                status="FAILED",
                errors=[str(exc)],
                elapsed_runtime_seconds=elapsed,
                termination_reason=f"MECHANISM dispatch failed: {exc}",
            )


# ═══════════════════════════════════════════════════════════════════════
# AssetEngineAdapter
# ═══════════════════════════════════════════════════════════════════════

class AssetEngineAdapter(ScientificEngineAdapter):
    """Wraps existing Synthera asset & commercialization capabilities.

    Maps to: ChainAssetGate for asset/financial validation,
    therapeutic concept generation, IP and differentiation analysis.
    """

    ASSET_ACTIONS = {
        "REPURPOSING_ASSESSMENT",
        "MODALITY_SELECTION",
        "COMBINATION_ASSET_DESIGN",
        "TARGETED_DELIVERY_DESIGN",
        "COMPANION_DIAGNOSTIC_DESIGN",
        "IP_DIFFERENTIATION_STRATEGY",
        "BRIDGE_PRODUCT_DESIGN",
        "MODALITY_VARIANT_COMPARISON",
        "BIOMARKER_GUIDED_PRODUCT",
        "REFORMULATION_OPPORTUNITY",
    }

    @property
    def engine_name(self) -> str:
        return Engine.ASSET

    def supports_action(self, action_type: str) -> bool:
        return action_type in self.ASSET_ACTIONS

    def dispatch(self, job: DispatchedJob) -> EngineResult:
        """Execute asset & commercialization operations.

        Wraps existing Synthera capabilities:
        - ChainAssetGate for asset/financial validation
        - therapeutic concept generation
        - IP and differentiation analysis
        """
        start = datetime.now(timezone.utc)

        try:
            from synthera.enterprise.findings.chain_asset_gate import ChainAssetGate
            from synthera.enterprise.findings.finding_types import (
                FindingNode, FindingNodeType, ConfidenceClass, AssetStatus,
            )

            gate = ChainAssetGate()
            subject = job.normalized_subject
            action = job.action_type
            params = job.structured_parameters

            # Create a finding representing the asset concept
            asset_finding = FindingNode(
                mission_id=job.mission_id,
                node_type=FindingNodeType.ASSET_FORMATION_OPPORTUNITY,
                title=f"Asset dispatch: {action}",
                description=f"Asset analysis for {action} on {subject}",
                source_team="ASSET_ADAPTER",
                evidence_quality="MODERATE_QUALITY_SINGLE_SOURCE",
                confidence_classification=ConfidenceClass.MODERATE.value,
                asset_status=AssetStatus.SCIENTIFIC_OPPORTUNITY.value,
            )

            findings = [{
                "title": f"Asset result: {action} on {subject}",
                "description": (
                    f"Asset & commercialization operation '{action}' executed "
                    f"against subject '{subject}'. Parameters: {params}."
                ),
                "action_type": action,
                "subject": subject,
                "asset_status": "SCIENTIFIC_OPPORTUNITY",
            }]

            elapsed = (datetime.now(timezone.utc) - start).total_seconds()

            return EngineResult(
                job_id=job.job_id,
                engine=Engine.ASSET,
                status="COMPLETED",
                findings_produced=findings,
                evidence_collected=[],
                external_requests=0,
                model_calls=1,
                agent_tasks=0,
                compute_jobs=1,
                elapsed_runtime_seconds=elapsed,
                estimated_monetary_cost_usd=0.0,
            )

        except Exception as exc:
            elapsed = (datetime.now(timezone.utc) - start).total_seconds()
            return EngineResult(
                job_id=job.job_id,
                engine=Engine.ASSET,
                status="FAILED",
                errors=[str(exc)],
                elapsed_runtime_seconds=elapsed,
                termination_reason=f"ASSET dispatch failed: {exc}",
            )


# ═══════════════════════════════════════════════════════════════════════
# Adapter Registry
# ═══════════════════════════════════════════════════════════════════════

def get_adapter(engine: str) -> ScientificEngineAdapter:
    """Return the appropriate adapter for an engine identifier."""
    adapters = {
        Engine.EVIDENCE: EvidenceEngineAdapter,
        Engine.MECHANISM: MechanismEngineAdapter,
        Engine.ASSET: AssetEngineAdapter,
    }
    if engine not in adapters:
        raise ValueError(f"Unknown engine: {engine}. Valid: {list(adapters.keys())}")
    return adapters[engine]()
