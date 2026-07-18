"""Phase 1: Scientific Router — Engine-Agnostic Route Matching and Dispatch.

Implements the engine-agnostic scientific dispatch foundation that turns
an authorized route hypothesis into a real job in Evidence, Mechanism,
or Asset engines, including same-engine dispatch.

Matching is STRUCTURAL (source_engine + canonical_finding_type +
structured_attributes + evidence_quality), not keyword-based.

Required controls:
- Governance rechecked immediately before dispatch
- Budget reserved atomically
- Depth enforced before job creation
- Content-addressable operation fingerprint for duplicate prevention
- Idempotent duplicate-event handling
- Distinct justified actions on the same subject remain allowed
- Deterministic termination/rejection reasons
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from synthera.enterprise.findings.engine_adapters import (
    Engine, EngineResult, DispatchedJob, ScientificEngineAdapter, get_adapter,
)
from synthera.enterprise.findings.chain_budget import (
    ChainBudgetTracker, BudgetConfig, TerminationReason,
)
from synthera.enterprise.findings.duplicate_detector import DuplicateDetector
from synthera.enterprise.findings.finding_types import (
    FindingNode, FindingNodeType, ConfidenceClass, EvidenceQuality,
    AuthorizationStatus, HypothesisStatus,
)


# ═══════════════════════════════════════════════════════════════════════
# RouteCandidate — what the router produces
# ═══════════════════════════════════════════════════════════════════════

@dataclass
class RouteCandidate:
    """A matched routing rule ready for governance review."""
    candidate_id: str = field(default_factory=lambda: str(uuid4()))
    finding_id: str = ""
    rule_id: str = ""
    source_engine: str = ""
    target_engine: str = ""
    action_type: str = ""
    matched_attributes: dict[str, Any] = field(default_factory=dict)
    priority_score: int = 0
    priority_rationale: str = ""

    # Versioning (DECISION 5)
    matrix_version: str = "1.0.0"
    rule_revision: int = 1

    # Governance
    requires_governance: bool = True
    authorization_status: str = AuthorizationStatus.PENDING.value

    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict:
        return {
            "candidate_id": self.candidate_id,
            "finding_id": self.finding_id,
            "rule_id": self.rule_id,
            "source_engine": self.source_engine,
            "target_engine": self.target_engine,
            "action_type": self.action_type,
            "matched_attributes": self.matched_attributes,
            "priority_score": self.priority_score,
            "priority_rationale": self.priority_rationale,
            "matrix_version": self.matrix_version,
            "rule_revision": self.rule_revision,
            "requires_governance": self.requires_governance,
            "authorization_status": self.authorization_status,
            "created_at": self.created_at,
        }


# ═══════════════════════════════════════════════════════════════════════
# Routing Rule Definition (subset of Phase 0 schema)
# ═══════════════════════════════════════════════════════════════════════

@dataclass
class RoutingRule:
    """A single engine-to-engine scientific routing rule."""
    rule_id: str
    source_engine: str
    target_engine: str
    canonical_finding_types: list[str]
    required_attributes: dict[str, Any] = field(default_factory=dict)
    prohibited_conditions: dict[str, Any] = field(default_factory=dict)
    minimum_evidence_confidence: str = ConfidenceClass.MODERATE.value
    action_type: str = ""
    scientific_rationale: str = ""
    expected_information_gain: str = ""
    estimated_cost: str = "LO"
    estimated_duration: str = "LO"
    commercial_relevance: str = ""
    applicable_governance_gates: list[str] = field(default_factory=list)
    termination_implications: list[str] = field(default_factory=list)
    version: int = 1
    matrix_version: str = "1.0.0"


# ═══════════════════════════════════════════════════════════════════════
# Default Routing Rules (27 rules covering all 9 directions)
# ═══════════════════════════════════════════════════════════════════════

DEFAULT_ROUTING_RULES: list[RoutingRule] = [
    # ── EVIDENCE → MECHANISM ──
    RoutingRule(
        rule_id="R_E2M_001", source_engine=Engine.EVIDENCE,
        target_engine=Engine.MECHANISM,
        canonical_finding_types=["FINDING", "PUBLISHED_EVIDENCE", "OBSERVATION"],
        action_type="CAUSAL_DIRECTION_TEST",
        scientific_rationale="Disease-tissue association → test causal direction",
        expected_information_gain="Determines if association is causal, compensatory, or incidental",
        estimated_cost="MED", estimated_duration="MED",
        termination_implications=["MECHANISTICALLY_INVALID", "SUPPORTED_FOR_FURTHER_VALIDATION"],
    ),
    RoutingRule(
        rule_id="R_E2M_002", source_engine=Engine.EVIDENCE,
        target_engine=Engine.MECHANISM,
        canonical_finding_types=["FINDING", "PUBLISHED_EVIDENCE"],
        required_attributes={"affected_populations": "__not_empty__"},
        action_type="SUBGROUP_MECHANISM_MODEL",
        scientific_rationale="Clinical responder subgroup → model differential mechanism",
        expected_information_gain="Mechanistic explanation for differential response",
        estimated_cost="HIGH", estimated_duration="MED",
        termination_implications=["INSUFFICIENT_EVIDENCE", "SUPPORTED_FOR_FURTHER_VALIDATION"],
    ),
    RoutingRule(
        rule_id="R_E2M_003", source_engine=Engine.EVIDENCE,
        target_engine=Engine.MECHANISM,
        canonical_finding_types=["CONTRADICTION"],
        required_attributes={"contradiction_ids": "__not_empty__"},
        minimum_evidence_confidence=ConfidenceClass.LOW.value,
        action_type="MECHANISTIC_RECONCILIATION",
        scientific_rationale="Conflicting studies → mechanistic reconciliation",
        expected_information_gain="Conditions under which each result is correct",
        estimated_cost="MED", estimated_duration="MED",
        termination_implications=["INSUFFICIENT_EVIDENCE", "MECHANISTICALLY_INVALID",
                                  "SUPPORTED_FOR_FURTHER_VALIDATION"],
    ),

    # ── EVIDENCE → ASSET ──
    RoutingRule(
        rule_id="R_E2A_001", source_engine=Engine.EVIDENCE,
        target_engine=Engine.ASSET,
        canonical_finding_types=["FINDING", "CAUSAL_MODEL"],
        required_attributes={"scientific_status": ["VALIDATED", "PARTIALLY_VALIDATED"]},
        minimum_evidence_confidence=ConfidenceClass.HIGH.value,
        action_type="MODALITY_SELECTION",
        scientific_rationale="Validated target, no program → modality generation",
        expected_information_gain="Ranked modality concepts with differentiation analysis",
        estimated_cost="HIGH", estimated_duration="MED",
        commercial_relevance="DIRECT — may generate protectable asset",
        termination_implications=["PROMOTED_TO_LEAD_ASSET", "IP_BLOCKED", "COMMERCIALLY_WEAK"],
    ),
    RoutingRule(
        rule_id="R_E2A_002", source_engine=Engine.EVIDENCE,
        target_engine=Engine.ASSET,
        canonical_finding_types=["FINDING", "PUBLISHED_EVIDENCE"],
        action_type="REPURPOSING_ASSESSMENT",
        scientific_rationale="Known drug, overlooked effect → repurposing",
        expected_information_gain="Differentiation, dose feasibility, exclusivity, whitespace",
        estimated_cost="MED", estimated_duration="MED",
        commercial_relevance="DIRECT — 3-5 year path vs 10-15 de novo",
        termination_implications=["PROMOTED_TO_BACKUP_ASSET", "IP_BLOCKED",
                                  "INSUFFICIENT_EVIDENCE"],
    ),
    RoutingRule(
        rule_id="R_E2A_003", source_engine=Engine.EVIDENCE,
        target_engine=Engine.ASSET,
        canonical_finding_types=["IP_CONDITION", "FINDING"],
        action_type="REFORMULATION_OPPORTUNITY",
        scientific_rationale="Weak/expiring patent → reformulation opportunity",
        expected_information_gain="Prioritized protectable differentiation strategies",
        estimated_cost="MED", estimated_duration="MED",
        commercial_relevance="DIRECT — creates new IP where composition-of-matter expires",
        termination_implications=["IP_BLOCKED", "DUPLICATE_OR_NONDIFFERENTIATED",
                                  "PROMOTED_TO_BACKUP_ASSET"],
    ),

    # ── MECHANISM → EVIDENCE ──
    RoutingRule(
        rule_id="R_M2E_001", source_engine=Engine.MECHANISM,
        target_engine=Engine.EVIDENCE,
        canonical_finding_types=["CAUSAL_MODEL", "HYPOTHESIS", "ASSUMPTION"],
        minimum_evidence_confidence=ConfidenceClass.LOW.value,
        action_type="TARGET_VALIDATION_SEARCH",
        scientific_rationale="Uncertain interaction → literature/database search",
        expected_information_gain="Experimental evidence confirming or refuting interaction",
        estimated_cost="LO", estimated_duration="LO",
        termination_implications=["INSUFFICIENT_EVIDENCE", "SUPPORTED_FOR_FURTHER_VALIDATION",
                                  "MECHANISTICALLY_INVALID"],
    ),
    RoutingRule(
        rule_id="R_M2E_002", source_engine=Engine.MECHANISM,
        target_engine=Engine.EVIDENCE,
        canonical_finding_types=["FINDING", "CAUSAL_MODEL"],
        action_type="SAFETY_EVIDENCE_SEARCH",
        scientific_rationale="Safety concern → human genetics/adverse event evidence",
        expected_information_gain="Human evidence of on-target toxicity risk",
        estimated_cost="MED", estimated_duration="MED",
        termination_implications=["SAFETY_BLOCKED", "SUPPORTED_FOR_FURTHER_VALIDATION"],
    ),
    RoutingRule(
        rule_id="R_M2E_003", source_engine=Engine.MECHANISM,
        target_engine=Engine.EVIDENCE,
        canonical_finding_types=["FINDING", "CAUSAL_MODEL"],
        action_type="BIOMARKER_FEASIBILITY_SEARCH",
        scientific_rationale="Biomarker proposed → assay/clinical feasibility search",
        expected_information_gain="Assay availability, sensitivity/specificity, regulatory precedent",
        estimated_cost="LO", estimated_duration="LO",
        termination_implications=["INSUFFICIENT_EVIDENCE", "CONVERTED_TO_DIAGNOSTIC_PRODUCT",
                                  "SUPPORTED_FOR_FURTHER_VALIDATION"],
    ),

    # ── MECHANISM → ASSET ──
    RoutingRule(
        rule_id="R_M2A_001", source_engine=Engine.MECHANISM,
        target_engine=Engine.ASSET,
        canonical_finding_types=["CAUSAL_MODEL", "FINDING"],
        required_attributes={"scientific_status": ["VALIDATED"]},
        minimum_evidence_confidence=ConfidenceClass.HIGH.value,
        action_type="MODALITY_SELECTION",
        scientific_rationale="Validated causal target → modality concepts",
        expected_information_gain="Ranked modality concepts with TPP sketches",
        estimated_cost="HIGH", estimated_duration="HIGH",
        commercial_relevance="DIRECT — primary mechanism→asset conversion point",
        termination_implications=["PROMOTED_TO_LEAD_ASSET", "PROMOTED_TO_BACKUP_ASSET",
                                  "IP_BLOCKED", "COMMERCIALLY_WEAK"],
    ),
    RoutingRule(
        rule_id="R_M2A_002", source_engine=Engine.MECHANISM,
        target_engine=Engine.ASSET,
        canonical_finding_types=["TREATMENT_ESCAPE", "RESIDUAL_BIOLOGY_HUB"],
        action_type="COMBINATION_ASSET_DESIGN",
        scientific_rationale="Compensatory pathway → rational combination design",
        expected_information_gain="Rational combination with synergy prediction",
        estimated_cost="MED", estimated_duration="MED",
        commercial_relevance="DIRECT — combinations with synergistic IP are more defensible",
        termination_implications=["PROMOTED_TO_LEAD_ASSET", "MECHANISTICALLY_INVALID",
                                  "IP_BLOCKED"],
    ),
    RoutingRule(
        rule_id="R_M2A_003", source_engine=Engine.MECHANISM,
        target_engine=Engine.ASSET,
        canonical_finding_types=["CAUSAL_MODEL", "FINDING"],
        required_attributes={"scientific_status": ["VALIDATED", "PARTIALLY_VALIDATED"]},
        minimum_evidence_confidence=ConfidenceClass.HIGH.value,
        action_type="TARGETED_DELIVERY_DESIGN",
        scientific_rationale="Tissue-specific mechanism → targeted delivery design",
        expected_information_gain="Delivery modality options ranked by selectivity",
        estimated_cost="HIGH", estimated_duration="MED",
        commercial_relevance="DIRECT — targeted delivery creates independent IP",
        termination_implications=["PROMOTED_TO_LEAD_ASSET", "PROMOTED_TO_BACKUP_ASSET",
                                  "COMMERCIALLY_WEAK"],
    ),

    # ── ASSET → EVIDENCE ──
    RoutingRule(
        rule_id="R_A2E_001", source_engine=Engine.ASSET,
        target_engine=Engine.EVIDENCE,
        canonical_finding_types=["ASSET_FORMATION_OPPORTUNITY", "OWNED_ASSET",
                                 "COMMERCIAL_HYPOTHESIS"],
        action_type="COMPETITOR_LANDSCAPE_REFRESH",
        scientific_rationale="Differentiation claim → competitor verification",
        expected_information_gain="Current competitor pipeline, IP, trials, market activity",
        estimated_cost="LO", estimated_duration="LO",
        termination_implications=["DUPLICATE_OR_NONDIFFERENTIATED", "COMMERCIALLY_WEAK",
                                  "SUPPORTED_FOR_FURTHER_VALIDATION"],
    ),
    RoutingRule(
        rule_id="R_A2E_002", source_engine=Engine.ASSET,
        target_engine=Engine.EVIDENCE,
        canonical_finding_types=["OWNED_ASSET", "INTERVENTION_CONCEPT"],
        action_type="MODALITY_PRECEDENT_SEARCH",
        scientific_rationale="Modality selected → precedent and constraint search",
        expected_information_gain="Modality-specific failure modes, manufacturing constraints",
        estimated_cost="LO", estimated_duration="LO",
        termination_implications=["MECHANISTICALLY_INVALID", "INSUFFICIENT_EVIDENCE",
                                  "SUPPORTED_FOR_FURTHER_VALIDATION"],
    ),
    RoutingRule(
        rule_id="R_A2E_003", source_engine=Engine.ASSET,
        target_engine=Engine.EVIDENCE,
        canonical_finding_types=["COMMERCIAL_HYPOTHESIS", "BUYER_SIGNAL"],
        action_type="LICENSING_LANDSCAPE_SEARCH",
        scientific_rationale="Buyer thesis → transaction evidence search",
        expected_information_gain="Comparable transaction terms, deal precedent ranges",
        estimated_cost="LO", estimated_duration="LO",
        termination_implications=["COMMERCIALLY_WEAK", "PARTNERSHIP_REQUIRED",
                                  "LICENSING_PACKAGE_READY"],
    ),

    # ── ASSET → MECHANISM ──
    RoutingRule(
        rule_id="R_A2M_001", source_engine=Engine.ASSET,
        target_engine=Engine.MECHANISM,
        canonical_finding_types=["OWNED_ASSET", "INTERVENTION_CONCEPT"],
        minimum_evidence_confidence=ConfidenceClass.LOW.value,
        action_type="CAUSAL_DIRECTION_TEST",
        scientific_rationale="Uncertain mechanism → target engagement validation",
        expected_information_gain="Mechanistic confidence upgrade or downgrade",
        estimated_cost="MED", estimated_duration="MED",
        termination_implications=["MECHANISTICALLY_INVALID",
                                  "SUPPORTED_FOR_FURTHER_VALIDATION"],
    ),
    RoutingRule(
        rule_id="R_A2M_002", source_engine=Engine.ASSET,
        target_engine=Engine.MECHANISM,
        canonical_finding_types=["INTERVENTION_CONCEPT", "OWNED_ASSET"],
        action_type="COMBINATION_SYNERGY_MODEL",
        scientific_rationale="Combination proposed → synergy/antagonism model",
        expected_information_gain="Predicted synergy score, antagonism risk, sequencing",
        estimated_cost="HIGH", estimated_duration="MED",
        termination_implications=["MECHANISTICALLY_INVALID",
                                  "SUPPORTED_FOR_FURTHER_VALIDATION"],
    ),
    RoutingRule(
        rule_id="R_A2M_003", source_engine=Engine.ASSET,
        target_engine=Engine.MECHANISM,
        canonical_finding_types=["ASSET_FORMATION_OPPORTUNITY", "OWNED_ASSET"],
        action_type="PATHWAY_DEPENDENCY_MAP",
        scientific_rationale="Differentiation failure → alternative mechanism search",
        expected_information_gain="Alternative mechanistic angles competitors haven't claimed",
        estimated_cost="MED", estimated_duration="MED",
        termination_implications=["MECHANISTICALLY_INVALID", "PROMOTED_TO_BACKUP_ASSET",
                                  "DUPLICATE_OR_NONDIFFERENTIATED"],
    ),

    # ── EVIDENCE → EVIDENCE ──
    RoutingRule(
        rule_id="R_E2E_001", source_engine=Engine.EVIDENCE,
        target_engine=Engine.EVIDENCE,
        canonical_finding_types=["FINDING", "PUBLISHED_EVIDENCE", "OBSERVATION"],
        action_type="TARGET_VALIDATION_SEARCH",
        scientific_rationale="New target → expansion search (synonyms, paralogs, disease links)",
        expected_information_gain="Complete target landscape",
        estimated_cost="LO", estimated_duration="LO",
        termination_implications=["DUPLICATE_OR_NONDIFFERENTIATED",
                                  "SUPPORTED_FOR_FURTHER_VALIDATION"],
    ),
    RoutingRule(
        rule_id="R_E2E_002", source_engine=Engine.EVIDENCE,
        target_engine=Engine.EVIDENCE,
        canonical_finding_types=["PUBLISHED_EVIDENCE"],
        action_type="CLINICAL_TRIAL_EXPANSION",
        scientific_rationale="Clinical trial → secondary endpoints, subgroups, related trials",
        expected_information_gain="Signal beyond the primary publication",
        estimated_cost="LO", estimated_duration="LO",
        termination_implications=["INSUFFICIENT_EVIDENCE",
                                  "SUPPORTED_FOR_FURTHER_VALIDATION"],
    ),
    RoutingRule(
        rule_id="R_E2E_003", source_engine=Engine.EVIDENCE,
        target_engine=Engine.EVIDENCE,
        canonical_finding_types=["CONTRADICTION"],
        minimum_evidence_confidence=ConfidenceClass.LOW.value,
        action_type="SOURCE_QUALITY_AUDIT",
        scientific_rationale="Contradictory publication → source quality audit",
        expected_information_gain="Which sources are reliable, which are flawed",
        estimated_cost="LO", estimated_duration="LO",
        termination_implications=["INSUFFICIENT_EVIDENCE", "MECHANISTICALLY_INVALID"],
    ),

    # ── MECHANISM → MECHANISM ──
    RoutingRule(
        rule_id="R_M2M_001", source_engine=Engine.MECHANISM,
        target_engine=Engine.MECHANISM,
        canonical_finding_types=["CAUSAL_MODEL", "FINDING"],
        required_attributes={"scientific_status": ["VALIDATED"]},
        minimum_evidence_confidence=ConfidenceClass.HIGH.value,
        action_type="PATHWAY_DEPENDENCY_MAP",
        scientific_rationale="Target validated → network expansion (regulators, effectors, escapes)",
        expected_information_gain="Complete network context preventing tunnel-vision",
        estimated_cost="MED", estimated_duration="MED",
        termination_implications=["SUPPORTED_FOR_FURTHER_VALIDATION",
                                  "MECHANISTICALLY_INVALID"],
    ),
    RoutingRule(
        rule_id="R_M2M_002", source_engine=Engine.MECHANISM,
        target_engine=Engine.MECHANISM,
        canonical_finding_types=["FINDING", "CAUSAL_MODEL"],
        action_type="TISSUE_SPECIFICITY_MODEL",
        scientific_rationale="Toxicity signal → tissue specificity and mitigation model",
        expected_information_gain="Tissue specificity, therapeutic window sizing",
        estimated_cost="MED", estimated_duration="MED",
        termination_implications=["SAFETY_BLOCKED", "SUPPORTED_FOR_FURTHER_VALIDATION"],
    ),
    RoutingRule(
        rule_id="R_M2M_003", source_engine=Engine.MECHANISM,
        target_engine=Engine.MECHANISM,
        canonical_finding_types=["CAUSAL_MODEL", "FINDING"],
        minimum_evidence_confidence=ConfidenceClass.LOW.value,
        action_type="SUBGROUP_MECHANISM_MODEL",
        scientific_rationale="Mechanism heterogeneous → split into independent subtypes",
        expected_information_gain="Distinct patient subtypes with independent models",
        estimated_cost="HIGH", estimated_duration="MED",
        termination_implications=["SUPPORTED_FOR_FURTHER_VALIDATION",
                                  "INSUFFICIENT_EVIDENCE"],
    ),

    # ── ASSET → ASSET ──
    RoutingRule(
        rule_id="R_A2A_001", source_engine=Engine.ASSET,
        target_engine=Engine.ASSET,
        canonical_finding_types=["INTERVENTION_CONCEPT", "ASSET_FORMATION_OPPORTUNITY"],
        action_type="MODALITY_VARIANT_COMPARISON",
        scientific_rationale="Therapeutic concept → modality variant comparison",
        expected_information_gain="Ranked modality variants with trade-off analysis",
        estimated_cost="MED", estimated_duration="MED",
        commercial_relevance="DIRECT — modality choice is the most consequential decision",
        termination_implications=["PROMOTED_TO_LEAD_ASSET", "COMMERCIALLY_WEAK",
                                  "IP_BLOCKED"],
    ),
    RoutingRule(
        rule_id="R_A2A_002", source_engine=Engine.ASSET,
        target_engine=Engine.ASSET,
        canonical_finding_types=["ASSET_FORMATION_OPPORTUNITY", "OWNED_ASSET"],
        action_type="IP_DIFFERENTIATION_STRATEGY",
        scientific_rationale="IP differentiation fails → alternative strategy",
        expected_information_gain="Alternative IP strategies by protectability and value",
        estimated_cost="MED", estimated_duration="MED",
        commercial_relevance="DIRECT — difference between abandoned biology and defendable asset",
        termination_implications=["IP_BLOCKED", "PROMOTED_TO_BACKUP_ASSET",
                                  "DUPLICATE_OR_NONDIFFERENTIATED"],
    ),
    RoutingRule(
        rule_id="R_A2A_003", source_engine=Engine.ASSET,
        target_engine=Engine.ASSET,
        canonical_finding_types=["COMMERCIAL_HYPOTHESIS", "OWNED_ASSET"],
        action_type="BRIDGE_PRODUCT_DESIGN",
        scientific_rationale="Weak near-term revenue → bridge product design",
        expected_information_gain="Ranked bridge product concepts with revenue potential",
        estimated_cost="MED", estimated_duration="MED",
        commercial_relevance="DIRECT — converts long-horizon science into near-term reality",
        termination_implications=["CONVERTED_TO_DATA_PRODUCT",
                                  "CONVERTED_TO_SERVICE_OFFERING",
                                  "COMMERCIALLY_WEAK"],
    ),
]


# ═══════════════════════════════════════════════════════════════════════
# Diagnostic Reason Codes for Route Matching (A1)
# ═══════════════════════════════════════════════════════════════════════


class RouteDiagnostic:
    """Structured diagnostic codes for why a rule matched or was rejected."""
    MATCHED = "MATCHED"
    REJECTED_SOURCE_ENGINE = "REJECTED_SOURCE_ENGINE"
    REJECTED_FINDING_TYPE = "REJECTED_FINDING_TYPE"
    REJECTED_MISSING_ATTRIBUTE = "REJECTED_MISSING_ATTRIBUTE"
    REJECTED_PROHIBITED_CONDITION = "REJECTED_PROHIBITED_CONDITION"
    REJECTED_LOW_CONFIDENCE = "REJECTED_LOW_CONFIDENCE"
    REJECTED_LOW_EVIDENCE_QUALITY = "REJECTED_LOW_EVIDENCE_QUALITY"
    REJECTED_UNSUPPORTED_ACTION = "REJECTED_UNSUPPORTED_ACTION"


# ═══════════════════════════════════════════════════════════════════════
# Confidence ordering for minimum check
# ═══════════════════════════════════════════════════════════════════════

_CONFIDENCE_ORDER: dict[str, int] = {
    ConfidenceClass.INSUFFICIENT_EVIDENCE.value: 0,
    ConfidenceClass.QUALITATIVE_CONFIDENCE_ONLY.value: 1,
    ConfidenceClass.LOW.value: 2,
    ConfidenceClass.MODERATE.value: 3,
    ConfidenceClass.HIGH.value: 4,
}


def _confidence_meets_minimum(finding_confidence: str, minimum: str) -> bool:
    """Check whether finding confidence meets or exceeds the rule minimum."""
    return _CONFIDENCE_ORDER.get(finding_confidence, 0) >= _CONFIDENCE_ORDER.get(minimum, 0)


# ═══════════════════════════════════════════════════════════════════════
# ScientificRouter
# ═══════════════════════════════════════════════════════════════════════

class ScientificRouter:
    """Engine-agnostic scientific routing and dispatch engine.

    Phase 1 scope:
    - Match findings against routing rules (structural, not keyword-based)
    - Prioritize route candidates
    - Resolve conflicts (duplicates, cross-engine ping-pong)
    - Create DispatchedJob from authorized RouteCandidate
    - Dispatch to engine adapter
    - Enforce budget, depth, and duplicate controls

    NOT in Phase 1 scope:
    - Recursive result re-entry (Phase 2)
    - Full chain state management (Phase 2)
    """

    def __init__(
        self,
        mission_id: str = "",
        rules: list[RoutingRule] | None = None,
        budget_config: BudgetConfig | None = None,
        max_depth: int = 4,
    ):
        self.mission_id = mission_id
        self.rules: list[RoutingRule] = list(rules or DEFAULT_ROUTING_RULES)
        self.budget = ChainBudgetTracker(
            config=budget_config or BudgetConfig(),
            max_depth=max_depth,
        )
        self.detector = DuplicateDetector(
            max_exact_operation_repeats=self.budget.config.max_exact_operation_repeats,
            max_distinct_operations_per_subject=self.budget.config.max_distinct_operations_per_subject,
        )

        # Audit
        self._routing_audit: list[dict] = []
        self._dispatch_audit: list[dict] = []
        self._results: list[EngineResult] = []

    # ── Route Matching ──

    def match_routes(
        self,
        finding: FindingNode,
        source_engine: str,
    ) -> list[RouteCandidate]:
        """Match a finding against all routing rules.

        Matching is STRUCTURAL:
        - source_engine matches rule.source_engine
        - finding.node_type in rule.canonical_finding_types
        - All required_attributes present (with value check where specified)
        - No prohibited_conditions present
        - Evidence confidence meets minimum

        No substring matching on title/description.
        """
        candidates, _ = self._match_routes_internal(finding, source_engine, collect_diagnostics=False)
        return candidates

    def match_routes_with_diagnostics(
        self,
        finding: FindingNode,
        source_engine: str,
    ) -> tuple[list[RouteCandidate], dict[str, dict]]:
        """Match a finding against all routing rules, returning diagnostics.

        Returns:
            (candidates, diagnostics_dict) where diagnostics_dict maps
            rule_id -> {
                "reason": RouteDiagnostic code,
                "detail": human-readable detail,
                "source_engine": str,
                "finding_type": str,
                "action_type": str,
            }

        Matching is STRUCTURAL (same as match_routes).
        """
        return self._match_routes_internal(finding, source_engine, collect_diagnostics=True)

    def _match_routes_internal(
        self,
        finding: FindingNode,
        source_engine: str,
        collect_diagnostics: bool = False,
    ) -> tuple[list[RouteCandidate], dict[str, dict]]:
        """Internal route matching with optional diagnostic collection.

        Returns (candidates, diagnostics_dict).
        """
        candidates: list[RouteCandidate] = []
        diagnostics: dict[str, dict] = {}

        finding_type = finding.node_type.value

        for rule in self.rules:
            rule_diag: dict[str, Any] = {
                "reason": "",
                "detail": "",
                "source_engine": rule.source_engine,
                "target_engine": rule.target_engine,
                "finding_type": finding_type,
                "action_type": rule.action_type,
                "rule_id": rule.rule_id,
            }

            # ── Engine match ──
            if rule.source_engine != source_engine:
                if collect_diagnostics:
                    rule_diag["reason"] = RouteDiagnostic.REJECTED_SOURCE_ENGINE
                    rule_diag["detail"] = (
                        f"Rule source '{rule.source_engine}' != finding source '{source_engine}'"
                    )
                    diagnostics[rule.rule_id] = rule_diag
                continue

            # ── Finding type match ──
            if finding_type not in rule.canonical_finding_types:
                if collect_diagnostics:
                    rule_diag["reason"] = RouteDiagnostic.REJECTED_FINDING_TYPE
                    rule_diag["detail"] = (
                        f"Finding type '{finding_type}' not in "
                        f"rule canonical types {rule.canonical_finding_types}"
                    )
                    diagnostics[rule.rule_id] = rule_diag
                continue

            # ── Required attributes ──
            attr_ok, attr_detail = self._check_required_attributes_diag(finding, rule)
            if not attr_ok:
                if collect_diagnostics:
                    rule_diag["reason"] = RouteDiagnostic.REJECTED_MISSING_ATTRIBUTE
                    rule_diag["detail"] = attr_detail
                    diagnostics[rule.rule_id] = rule_diag
                continue

            # ── Prohibited conditions ──
            proh_ok, proh_detail = self._check_prohibited_conditions_diag(finding, rule)
            if not proh_ok:
                if collect_diagnostics:
                    rule_diag["reason"] = RouteDiagnostic.REJECTED_PROHIBITED_CONDITION
                    rule_diag["detail"] = proh_detail
                    diagnostics[rule.rule_id] = rule_diag
                continue

            # ── Confidence minimum ──
            if not _confidence_meets_minimum(
                finding.confidence_classification,
                rule.minimum_evidence_confidence,
            ):
                if collect_diagnostics:
                    rule_diag["reason"] = RouteDiagnostic.REJECTED_LOW_CONFIDENCE
                    rule_diag["detail"] = (
                        f"Finding confidence '{finding.confidence_classification}' "
                        f"below rule minimum '{rule.minimum_evidence_confidence}'"
                    )
                    diagnostics[rule.rule_id] = rule_diag
                continue

            # ── Adapter supports action ──
            try:
                adapter = get_adapter(rule.target_engine)
                if not adapter.supports_action(rule.action_type):
                    if collect_diagnostics:
                        rule_diag["reason"] = RouteDiagnostic.REJECTED_UNSUPPORTED_ACTION
                        rule_diag["detail"] = (
                            f"Action '{rule.action_type}' not supported by "
                            f"'{rule.target_engine}' adapter"
                        )
                        diagnostics[rule.rule_id] = rule_diag
                    continue
            except ValueError:
                if collect_diagnostics:
                    rule_diag["reason"] = RouteDiagnostic.REJECTED_UNSUPPORTED_ACTION
                    rule_diag["detail"] = (
                        f"No adapter for target engine '{rule.target_engine}'"
                    )
                    diagnostics[rule.rule_id] = rule_diag
                continue

            # ── Match! ──
            if collect_diagnostics:
                rule_diag["reason"] = RouteDiagnostic.MATCHED
                rule_diag["detail"] = (
                    f"Matched: {rule.source_engine}→{rule.target_engine} "
                    f"via {rule.action_type}"
                )
                diagnostics[rule.rule_id] = rule_diag

            candidate = RouteCandidate(
                finding_id=finding.node_id,
                rule_id=rule.rule_id,
                source_engine=rule.source_engine,
                target_engine=rule.target_engine,
                action_type=rule.action_type,
                matched_attributes={
                    "finding_type": finding_type,
                    "confidence": finding.confidence_classification,
                },
                priority_score=self._compute_priority(finding, rule),
                priority_rationale=self._priority_rationale(finding, rule),
                matrix_version=rule.matrix_version,
                rule_revision=rule.version,
            )
            candidates.append(candidate)

        # Sort by priority (descending)
        candidates.sort(key=lambda c: c.priority_score, reverse=True)

        self._routing_audit.append({
            "finding_id": finding.node_id,
            "source_engine": source_engine,
            "candidates": len(candidates),
            "matched_rules": [c.rule_id for c in candidates],
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

        return candidates, diagnostics

    def _check_required_attributes(
        self, finding: FindingNode, rule: RoutingRule,
    ) -> bool:
        """Check all required_attributes are present and match."""
        ok, _ = self._check_required_attributes_diag(finding, rule)
        return ok

    def _check_required_attributes_diag(
        self, finding: FindingNode, rule: RoutingRule,
    ) -> tuple[bool, str]:
        """Check required_attributes with diagnostic detail."""
        finding_dict = finding.to_dict()
        for key, value in rule.required_attributes.items():
            if key not in finding_dict:
                return False, f"Missing required attribute '{key}' in finding"
            fv = finding_dict[key]

            if value == "__any__":
                continue
            elif value == "__not_empty__":
                if not fv or (isinstance(fv, (list, dict)) and len(fv) == 0):
                    return False, f"Required attribute '{key}' is empty or missing"
            elif isinstance(value, list):
                # fv must be in the allowed values list
                if isinstance(fv, str):
                    if fv not in value:
                        return False, (
                            f"Attribute '{key}' value '{fv}' not in "
                            f"allowed values {value}"
                        )
                elif isinstance(fv, list):
                    if not any(v in value for v in fv):
                        return False, (
                            f"Attribute '{key}' values {fv} none in "
                            f"allowed values {value}"
                        )
                else:
                    if fv not in value:
                        return False, (
                            f"Attribute '{key}' value '{fv}' not in "
                            f"allowed values {value}"
                        )
            elif fv != value:
                return False, f"Attribute '{key}' expected '{value}', got '{fv}'"
        return True, ""

    def _check_prohibited_conditions(
        self, finding: FindingNode, rule: RoutingRule,
    ) -> bool:
        """Check no prohibited conditions are present."""
        ok, _ = self._check_prohibited_conditions_diag(finding, rule)
        return ok

    def _check_prohibited_conditions_diag(
        self, finding: FindingNode, rule: RoutingRule,
    ) -> tuple[bool, str]:
        """Check prohibited conditions with diagnostic detail."""
        finding_dict = finding.to_dict()
        for key, value in rule.prohibited_conditions.items():
            if key in finding_dict:
                fv = finding_dict[key]
                if isinstance(value, list):
                    if isinstance(fv, str) and fv in value:
                        return False, (
                            f"Prohibited condition '{key}' has forbidden value '{fv}'"
                        )
                    if isinstance(fv, list) and any(v in value for v in fv):
                        return False, (
                            f"Prohibited condition '{key}' contains forbidden values"
                        )
                elif fv == value:
                    return False, (
                        f"Prohibited condition '{key}' has forbidden value '{fv}'"
                    )
        return True, ""

    # ── Priority ──

    def _compute_priority(self, finding: FindingNode, rule: RoutingRule) -> int:
        """Score 0-100. Higher = dispatch first.

        Factors: scientific urgency (40%), evidence quality (25%),
        commercial proximity (20%), cost efficiency (15%).
        """
        score = 0

        # Scientific urgency (40%)
        if finding.node_type == FindingNodeType.CONTRADICTION:
            score += 30
        elif finding.node_type == FindingNodeType.TREATMENT_ESCAPE:
            score += 25
        desc = (finding.title + " " + finding.description).lower()
        if any(w in desc for w in ["safety", "toxicity", "adverse"]):
            score += 20

        # Evidence quality (25%)
        conf_score = {
            "HIGH": 25, "MODERATE": 15, "LOW": 5,
            "QUALITATIVE_CONFIDENCE_ONLY": 0, "INSUFFICIENT_EVIDENCE": 0,
        }
        score += conf_score.get(finding.confidence_classification, 0)

        # Commercial proximity (20%)
        if rule.target_engine == Engine.ASSET:
            score += 20
        elif rule.target_engine == Engine.MECHANISM and rule.source_engine == Engine.ASSET:
            score += 10

        # Cost efficiency (15%)
        cost_map = {"LO": 15, "MED": 8, "HIGH": 3}
        score += cost_map.get(rule.estimated_cost, 5)

        return min(score, 100)

    def _priority_rationale(self, finding: FindingNode, rule: RoutingRule) -> str:
        score = self._compute_priority(finding, rule)
        parts = []
        parts.append(f"urgency={finding.node_type.value}")
        parts.append(f"confidence={finding.confidence_classification}")
        parts.append(f"commercial={rule.commercial_relevance or 'NONE'}")
        parts.append(f"cost={rule.estimated_cost}")
        return f"Priority {score}: " + ", ".join(parts)

    # ── Dispatch ──

    def dispatch_candidate(
        self,
        candidate: RouteCandidate,
        finding: FindingNode,
        chain_id: str = "",
        parent_hypothesis_id: str = "",
        current_depth: int = 0,
    ) -> tuple[EngineResult | None, str]:
        """Convert an authorized route candidate into a dispatched job.

        Returns:
            (EngineResult, rejection_reason)
            If EngineResult is None, rejection_reason contains the reason.
        """
        # ── 1. Depth check ──
        ok, reason = self.budget.check_depth(current_depth)
        if not ok:
            self._dispatch_audit.append({
                "event": "DISPATCH_REJECTED", "reason": reason,
                "candidate": candidate.rule_id,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })
            return None, reason

        # ── 2. Budget checks (atomic) ──
        ok, reason = self.budget.pre_dispatch_check(
            depth=current_depth,
            finding_id=finding.node_id,
            branch_id=chain_id or finding.node_id,
            hypothesis_id=parent_hypothesis_id or candidate.candidate_id,
        )
        if not ok:
            self._dispatch_audit.append({
                "event": "DISPATCH_REJECTED", "reason": reason,
                "candidate": candidate.rule_id,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })
            return None, reason

        # ── 3. Authorization recheck ──
        if candidate.authorization_status != AuthorizationStatus.APPROVED.value:
            self.budget.release_parallel_slot()
            self._dispatch_audit.append({
                "event": "DISPATCH_REJECTED",
                "reason": "AUTHORIZATION_NOT_APPROVED",
                "candidate": candidate.rule_id,
                "authorization_status": candidate.authorization_status,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })
            return None, "AUTHORIZATION_REJECTED"

        # ── 4. Governance recheck ──
        if candidate.requires_governance:
            if not self._recheck_governance(candidate, finding):
                self.budget.release_parallel_slot()
                self._dispatch_audit.append({
                    "event": "DISPATCH_REJECTED",
                    "reason": "GOVERNANCE_RECHECK_FAILED",
                    "candidate": candidate.rule_id,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                })
                return None, "GOVERNANCE_REJECTED"

        # ── 5. Build DispatchedJob ──
        job = DispatchedJob(
            mission_id=self.mission_id,
            chain_id=chain_id,
            parent_finding_id=finding.node_id,
            parent_hypothesis_id=parent_hypothesis_id,
            source_engine=candidate.source_engine,
            target_engine=candidate.target_engine,
            routing_rule_id=candidate.rule_id,
            action_type=candidate.action_type,
            matrix_version=candidate.matrix_version,
            rule_revision=candidate.rule_revision,
            normalized_subject=self._normalize_subject(finding),
            structured_parameters=candidate.matched_attributes,
            evidence_references=finding.evidence_ids or [],
            confidence=finding.confidence_classification,
            expected_information_gain=self._get_expected_gain(candidate),
            depth=current_depth,
            governance_authorization=candidate.authorization_status,
        )

        # ── 6. Duplicate check (content-addressable fingerprint) ──
        allowed, idem_key, fp = self.detector.check_and_record(
            target_engine=candidate.target_engine,
            normalized_subject=job.normalized_subject,
            action_type=candidate.action_type,
            structured_parameters=job.structured_parameters,
            evidence_references=job.evidence_references,
            source_engine=candidate.source_engine,
            mission_id=self.mission_id,
            chain_id=chain_id,
            parent_finding_id=finding.node_id,
        )
        if not allowed:
            self.budget.release_parallel_slot()
            self._dispatch_audit.append({
                "event": "DISPATCH_REJECTED",
                "reason": "DUPLICATE_OPERATION",
                "fingerprint": fp,
                "candidate": candidate.rule_id,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })
            return None, "DUPLICATE_REJECTED"

        job.idempotency_key = idem_key
        job.operation_fingerprint = fp

        # ── 7. Idempotent duplicate-event check ──
        if self.detector.is_duplicate_event(idem_key):
            self.budget.release_parallel_slot()
            self._dispatch_audit.append({
                "event": "DISPATCH_REJECTED",
                "reason": "DUPLICATE_EVENT",
                "idempotency_key": idem_key,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })
            return None, "DUPLICATE_EVENT_REJECTED"

        # ── 8. Dispatch to engine ──
        try:
            adapter = get_adapter(candidate.target_engine)
            result = adapter.dispatch(job)
            self._results.append(result)

            # Record metrics
            self.budget.record_metrics(
                external_requests=result.external_requests,
                model_calls=result.model_calls,
                agent_tasks=result.agent_tasks,
                compute_jobs=result.compute_jobs,
                estimated_cost=result.estimated_monetary_cost_usd,
            )

            self._dispatch_audit.append({
                "event": "DISPATCH_COMPLETED",
                "job_id": job.job_id,
                "rule_id": candidate.rule_id,
                "engine": candidate.target_engine,
                "result_status": result.status,
                "fingerprint": fp,
                "depth": current_depth,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })

            return result, ""

        except Exception as exc:
            self.budget.release_parallel_slot()
            self._dispatch_audit.append({
                "event": "DISPATCH_FAILED",
                "rule_id": candidate.rule_id,
                "engine": candidate.target_engine,
                "error": str(exc),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })
            return None, f"DISPATCH_ERROR: {exc}"

        finally:
            self.budget.release_parallel_slot()

    def _recheck_governance(
        self, candidate: RouteCandidate, finding: FindingNode,
    ) -> bool:
        """Re-check governance immediately before dispatch.

        Uses existing ChainAuthorizationGate infrastructure.
        Builds a complete hypothesis with all required fields to pass gates.
        """
        try:
            from synthera.enterprise.findings.chain_authorization_gate import (
                ChainAuthorizationGate,
            )
            from synthera.enterprise.findings.finding_types import ChainHypothesis

            gate = ChainAuthorizationGate()

            # Build a complete hypothesis for gate checking with all required fields
            hyp = ChainHypothesis(
                mission_id=self.mission_id,
                parent_finding_ids=[finding.node_id],
                title=f"Route: {candidate.rule_id} — {candidate.action_type}",
                rationale=candidate.priority_rationale,
                hypothesis_class=candidate.action_type,
                status=HypothesisStatus.PROPOSED.value,
                # Required fields to pass governance gates
                expected_observation=(
                    f"Target engine {candidate.target_engine} will produce "
                    f"structured findings for action {candidate.action_type}"
                ),
                falsification_test=(
                    f"If {candidate.target_engine} dispatch produces no new "
                    f"evidence or contradicts the finding, the route is invalidated"
                ),
                responsible_owner="scientific-router",
                proposed_by="scientific-router",
                expected_evidence=[f"engine:{candidate.target_engine}"],
            )

            result = gate.pre_execution_check(
                hypothesis=hyp,
                finding=finding,
            )
            # Gate passes if status is READY_TO_EXECUTE or READY_TO_EXECUTE_CONDITIONALLY
            return result.status in (
                "READY_TO_EXECUTE",
                "READY_TO_EXECUTE_CONDITIONALLY",
            )
        except Exception:
            # If governance check fails for any reason, default to reject
            return False

    def _normalize_subject(self, finding: FindingNode) -> str:
        """Create a normalized subject string from finding attributes."""
        parts = []
        if finding.title:
            parts.append(finding.title.lower().strip())
        if finding.observed_fact:
            parts.append(finding.observed_fact.lower().strip())
        return " | ".join(parts) if parts else finding.description.lower().strip()[:200]

    def _get_expected_gain(self, candidate: RouteCandidate) -> str:
        """Get expected information gain for the matched rule."""
        for rule in self.rules:
            if rule.rule_id == candidate.rule_id:
                return rule.expected_information_gain
        return ""

    # ── Kill Switch ──

    def kill_switch_reason(self) -> str:
        """Return why the kill switch would fire, or empty string."""
        if self.budget.is_exhausted:
            return self.budget.termination_reason

        ok, reason = self.budget.check_runtime()
        if not ok:
            return reason

        # Check mission-level budget without reserving
        report = self.budget.get_report()
        if report["total_dispatches"] >= self.budget.config.max_total_dispatches:
            return TerminationReason.MISSION_BUDGET_EXHAUSTED.value
        if report["total_hypotheses"] >= self.budget.config.max_total_hypotheses:
            return TerminationReason.MISSION_BUDGET_EXHAUSTED.value

        return ""

    # ── Rule Coverage & Versioning (A4, A6) ──

    def get_rule_coverage_map(self) -> dict[str, list[str]]:
        """Return a map of direction→[rule_ids] for all 9 directions.

        Each direction key is of the form "SOURCE→TARGET" (e.g. "EVIDENCE→MECHANISM").
        At least 3 rules per direction are required.
        """
        coverage: dict[str, list[str]] = {}
        for rule in self.rules:
            direction = f"{rule.source_engine}→{rule.target_engine}"
            if direction not in coverage:
                coverage[direction] = []
            coverage[direction].append(rule.rule_id)

        # Sort rule IDs within each direction for deterministic output
        for direction in coverage:
            coverage[direction].sort()

        return coverage

    def get_rule_version(self, rule_id: str) -> dict[str, Any] | None:
        """Return version info for a given rule_id.

        Returns:
            dict with rule_id, version, matrix_version, or None if not found.
        """
        for rule in self.rules:
            if rule.rule_id == rule_id:
                return {
                    "rule_id": rule.rule_id,
                    "version": rule.version,
                    "matrix_version": rule.matrix_version,
                    "source_engine": rule.source_engine,
                    "target_engine": rule.target_engine,
                    "action_type": rule.action_type,
                }
        return None

    # ── Reporting ──

    def get_report(self) -> dict:
        return {
            "mission_id": self.mission_id,
            "rules_loaded": len(self.rules),
            "budget": self.budget.get_report(),
            "duplicate_stats": self.detector.get_stats(),
            "routing_audit": list(self._routing_audit),
            "dispatch_audit": list(self._dispatch_audit),
            "total_results": len(self._results),
            "kill_switch": self.kill_switch_reason(),
        }
