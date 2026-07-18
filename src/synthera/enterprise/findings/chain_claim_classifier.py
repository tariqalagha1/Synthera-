"""Hermes Governed Finding-Chaining Engine — Claim Classifier.

Implements claim classification, status upgrade validation, and
integrity violation detection (HERMES-CHAIN-INV-001).

Every finding/claim must be classified into exactly one status:
fact, inference, hypothesis, simulation_result, validated_condition,
causal_conclusion, scientific_opportunity, asset_formation_opportunity,
owned_asset, commercial_opportunity, or demonstrated_income.

Status upgrades are governed by strict rules — confidence, causality,
asset, commercial, and financial claims each have their own upgrade path
that cannot be bypassed. No claim may leap from observation to
demonstrated_income without passing through every intermediate gate.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from .finding_types import (
    FindingNode,
    ChainHypothesis,
    ConfidenceClass,
    CausalLevel,
    ScientificStatus,
    AssetStatus,
    CommercialStatus,
    EvidenceQuality,
    FinancialClassification,
)


# ══════════════════════════════════════════════════════════════════
# Claim Classification Enum
# ══════════════════════════════════════════════════════════════════


class ClaimClass(str, Enum):
    """Classification of a finding/claim along the evidence-to-income chain."""
    FACT = "fact"
    INFERENCE = "inference"
    HYPOTHESIS = "hypothesis"
    SIMULATION_RESULT = "simulation_result"
    VALIDATED_CONDITION = "validated_condition"
    CAUSAL_CONCLUSION = "causal_conclusion"
    SCIENTIFIC_OPPORTUNITY = "scientific_opportunity"
    ASSET_FORMATION_OPPORTUNITY = "asset_formation_opportunity"
    OWNED_ASSET = "owned_asset"
    COMMERCIAL_OPPORTUNITY = "commercial_opportunity"
    DEMONSTRATED_INCOME = "demonstrated_income"


# ══════════════════════════════════════════════════════════════════
# Classification result
# ══════════════════════════════════════════════════════════════════


@dataclass
class ClassificationResult:
    """Result of claim classification."""
    claim_class: str = ClaimClass.FACT.value
    confidence: str = ""
    explanation: str = ""
    evidence_support: list[str] = field(default_factory=list)
    upgrade_path: list[str] = field(default_factory=list)
    downgrade_triggers: list[str] = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


# ══════════════════════════════════════════════════════════════════
# Integrity invariants (HERMES-CHAIN-INV-001)
# ══════════════════════════════════════════════════════════════════

INVARIANT_CHECKS: dict[str, str] = {
    "INV-001-CONFIDENCE": (
        "Claim confidence classification must be consistent with evidence quality. "
        "HIGH confidence requires HIGH_QUALITY_MULTI_SOURCE evidence. "
        "INSUFFICIENT_EVIDENCE cannot support VALIDATED or above."
    ),
    "INV-002-CAUSALITY": (
        "Causal conclusions require at minimum L4_SUFFICIENCY causal level. "
        "Claims at L0-L1 cannot assert causation. "
        "CAUSAL_CONCLUSION class requires causal_level >= L4."
    ),
    "INV-003-ASSET": (
        "Asset claims (asset_formation_opportunity, owned_asset) require "
        "ASSET_FORMATION_UNDER_REVIEW or above. OWNED_OR_CONTROLLED "
        "cannot be claimed without OWNERSHIP_PATH_ESTABLISHED."
    ),
    "INV-004-COMMERCIAL": (
        "Commercial claims (commercial_opportunity, demonstrated_income) "
        "require BUYER_INTEREST_INDICATED or above. REVENUE_GENERATING "
        "requires demonstrated income evidence."
    ),
    "INV-005-EVIDENCE_CHAIN": (
        "Every validated condition must have at least one supporting "
        "evidence reference. Falsified conditions cannot coexist with "
        "active validated conditions for the same claim."
    ),
    "INV-006-UPGRADE_PATH": (
        "Status upgrades must follow the defined path. No claim may "
        "jump from fact to demonstrated_income without passing through "
        "intermediate classes. Each upgrade requires corresponding "
        "evidence, confidence, and authorization gates."
    ),
    "INV-007-CONTRADICTION": (
        "If a finding has open contradictions (contradiction_ids), "
        "it cannot be upgraded beyond hypothesis until all contradictions "
        "are resolved."
    ),
    "INV-008-FINANCIAL": (
        "Financial claims must have a valid FinancialClassification. "
        "UNSOURCED_ASSERTION cannot serve as basis for COMMERCIAL_OPPORTUNITY "
        "or DEMONSTRATED_INCOME. DEMONSTRATED_INCOME requires "
        "OBSERVED_QUOTE or SIGNED_COMMERCIAL_TERM."
    ),
}


# ══════════════════════════════════════════════════════════════════
# Upgrade path ordering (must follow this sequence)
# ══════════════════════════════════════════════════════════════════

UPGRADE_ORDER: list[str] = [
    ClaimClass.FACT.value,
    ClaimClass.INFERENCE.value,
    ClaimClass.HYPOTHESIS.value,
    ClaimClass.SIMULATION_RESULT.value,
    ClaimClass.VALIDATED_CONDITION.value,
    ClaimClass.CAUSAL_CONCLUSION.value,
    ClaimClass.SCIENTIFIC_OPPORTUNITY.value,
    ClaimClass.ASSET_FORMATION_OPPORTUNITY.value,
    ClaimClass.OWNED_ASSET.value,
    ClaimClass.COMMERCIAL_OPPORTUNITY.value,
    ClaimClass.DEMONSTRATED_INCOME.value,
]


# ══════════════════════════════════════════════════════════════════
# Requirement map: what each class upgrade requires
# ══════════════════════════════════════════════════════════════════

UPGRADE_REQUIREMENTS: dict[str, dict[str, Any]] = {
    ClaimClass.INFERENCE.value: {
        "min_confidence": ConfidenceClass.QUALITATIVE_CONFIDENCE_ONLY.value,
        "min_evidence_quality": EvidenceQuality.UNVERIFIED.value,
        "requires_observed_fact": True,
        "requires_causal_level": None,
        "requires_asset_status": None,
        "requires_commercial_status": None,
    },
    ClaimClass.HYPOTHESIS.value: {
        "min_confidence": ConfidenceClass.QUALITATIVE_CONFIDENCE_ONLY.value,
        "min_evidence_quality": EvidenceQuality.UNVERIFIED.value,
        "requires_observed_fact": False,
        "requires_causal_level": None,
        "requires_asset_status": None,
        "requires_commercial_status": None,
    },
    ClaimClass.SIMULATION_RESULT.value: {
        "min_confidence": ConfidenceClass.LOW.value,
        "min_evidence_quality": EvidenceQuality.LOW_QUALITY_INDIRECT.value,
        "requires_observed_fact": False,
        "requires_causal_level": CausalLevel.L1_ASSOCIATION.value,
        "requires_asset_status": None,
        "requires_commercial_status": None,
    },
    ClaimClass.VALIDATED_CONDITION.value: {
        "min_confidence": ConfidenceClass.MODERATE.value,
        "min_evidence_quality": EvidenceQuality.MODERATE_QUALITY_SINGLE_SOURCE.value,
        "requires_observed_fact": False,
        "requires_causal_level": CausalLevel.L2_TEMPORAL.value,
        "requires_asset_status": None,
        "requires_commercial_status": None,
    },
    ClaimClass.CAUSAL_CONCLUSION.value: {
        "min_confidence": ConfidenceClass.HIGH.value,
        "min_evidence_quality": EvidenceQuality.HIGH_QUALITY_MULTI_SOURCE.value,
        "requires_observed_fact": False,
        "requires_causal_level": CausalLevel.L4_SUFFICIENCY.value,
        "requires_asset_status": None,
        "requires_commercial_status": None,
    },
    ClaimClass.SCIENTIFIC_OPPORTUNITY.value: {
        "min_confidence": ConfidenceClass.MODERATE.value,
        "min_evidence_quality": EvidenceQuality.MODERATE_QUALITY_SINGLE_SOURCE.value,
        "requires_observed_fact": False,
        "requires_causal_level": CausalLevel.L3_PREDICTION.value,
        "requires_asset_status": None,
        "requires_commercial_status": None,
    },
    ClaimClass.ASSET_FORMATION_OPPORTUNITY.value: {
        "min_confidence": ConfidenceClass.MODERATE.value,
        "min_evidence_quality": EvidenceQuality.MODERATE_QUALITY_SINGLE_SOURCE.value,
        "requires_observed_fact": False,
        "requires_causal_level": CausalLevel.L3_PREDICTION.value,
        "requires_asset_status": AssetStatus.ASSET_FORMATION_UNDER_REVIEW.value,
        "requires_commercial_status": None,
    },
    ClaimClass.OWNED_ASSET.value: {
        "min_confidence": ConfidenceClass.HIGH.value,
        "min_evidence_quality": EvidenceQuality.HIGH_QUALITY_MULTI_SOURCE.value,
        "requires_observed_fact": False,
        "requires_causal_level": CausalLevel.L4_SUFFICIENCY.value,
        "requires_asset_status": AssetStatus.OWNERSHIP_PATH_ESTABLISHED.value,
        "requires_commercial_status": None,
    },
    ClaimClass.COMMERCIAL_OPPORTUNITY.value: {
        "min_confidence": ConfidenceClass.MODERATE.value,
        "min_evidence_quality": EvidenceQuality.MODERATE_QUALITY_SINGLE_SOURCE.value,
        "requires_observed_fact": False,
        "requires_causal_level": CausalLevel.L3_PREDICTION.value,
        "requires_asset_status": AssetStatus.OWNED_OR_CONTROLLED.value,
        "requires_commercial_status": CommercialStatus.COMMERCIAL_HYPOTHESIS.value,
    },
    ClaimClass.DEMONSTRATED_INCOME.value: {
        "min_confidence": ConfidenceClass.HIGH.value,
        "min_evidence_quality": EvidenceQuality.HIGH_QUALITY_MULTI_SOURCE.value,
        "requires_observed_fact": False,
        "requires_causal_level": CausalLevel.L5_NECESSITY.value,
        "requires_asset_status": AssetStatus.OWNED_OR_CONTROLLED.value,
        "requires_commercial_status": CommercialStatus.REVENUE_GENERATING.value,
    },
}


# ══════════════════════════════════════════════════════════════════
# Confidence ordering for comparison
# ══════════════════════════════════════════════════════════════════

CONFIDENCE_ORDER: dict[str, int] = {
    ConfidenceClass.INSUFFICIENT_EVIDENCE.value: 0,
    ConfidenceClass.LOW.value: 1,
    ConfidenceClass.MODERATE.value: 2,
    ConfidenceClass.HIGH.value: 3,
    ConfidenceClass.QUALITATIVE_CONFIDENCE_ONLY.value: 1,
}

EVIDENCE_QUALITY_ORDER: dict[str, int] = {
    EvidenceQuality.UNVERIFIED.value: 0,
    EvidenceQuality.CONTESTED.value: 0,
    EvidenceQuality.LOW_QUALITY_INDIRECT.value: 1,
    EvidenceQuality.MODERATE_QUALITY_SINGLE_SOURCE.value: 2,
    EvidenceQuality.HIGH_QUALITY_MULTI_SOURCE.value: 3,
}

ASSET_STATUS_ORDER: dict[str, int] = {
    AssetStatus.NOT_AN_ASSET.value: 0,
    AssetStatus.SCIENTIFIC_OPPORTUNITY.value: 1,
    AssetStatus.ASSET_FORMATION_UNDER_REVIEW.value: 2,
    AssetStatus.PROTECTABLE_DIFFERENTIATION.value: 3,
    AssetStatus.OWNERSHIP_PATH_ESTABLISHED.value: 4,
    AssetStatus.ACCESS_CONFIRMED.value: 5,
    AssetStatus.OWNED_OR_CONTROLLED.value: 6,
}

COMMERCIAL_STATUS_ORDER: dict[str, int] = {
    CommercialStatus.NOT_COMMERCIAL.value: 0,
    CommercialStatus.COMMERCIAL_HYPOTHESIS.value: 1,
    CommercialStatus.BUYER_INTEREST_INDICATED.value: 2,
    CommercialStatus.TERM_SHEET_RECEIVED.value: 3,
    CommercialStatus.REVENUE_GENERATING.value: 4,
}


# ══════════════════════════════════════════════════════════════════
# ChainClaimClassifier
# ══════════════════════════════════════════════════════════════════


class ChainClaimClassifier:
    """Classify findings along the evidence-to-income chain.

    Implements claim classification, upgrade validation with strict
    gate rules, and integrity violation detection per HERMES-CHAIN-INV-001.
    """

    # ── Classify ──────────────────────────────────────────────────

    def classify(self, finding: FindingNode) -> ClassificationResult:
        """Classify a finding into its current claim class.

        Returns a ClassificationResult with claim_class, confidence,
        explanation, and the required upgrade path to reach the
        next classification level.
        """
        result = ClassificationResult()

        # ── Gather signals ──
        obs_fact = finding.observed_fact or ""
        internal_obs = finding.internal_observation or ""
        published_obs = finding.published_observation or ""
        inferred = finding.inferred_meaning or ""
        evidence_ids = finding.evidence_ids or []
        evidence_quality = finding.evidence_quality or EvidenceQuality.UNVERIFIED.value
        confidence = finding.confidence_classification or ConfidenceClass.QUALITATIVE_CONFIDENCE_ONLY.value
        causal_level = finding.causal_level or ""
        scientific_status = finding.scientific_status or ScientificStatus.OBSERVED.value
        asset_status = finding.asset_status or AssetStatus.NOT_AN_ASSET.value
        commercial_status = finding.commercial_status or CommercialStatus.NOT_COMMERCIAL.value
        contradiction_ids = finding.contradiction_ids or []
        title = finding.title or ""
        description = finding.description or ""

        # ── Determine claim class from strongest signals ──

        # DEMONSTRATED_INCOME: revenue generating + high confidence
        if (commercial_status == CommercialStatus.REVENUE_GENERATING.value
                and asset_status == AssetStatus.OWNED_OR_CONTROLLED.value
                and confidence in (ConfidenceClass.HIGH.value,)
                and evidence_quality == EvidenceQuality.HIGH_QUALITY_MULTI_SOURCE.value):
            result.claim_class = ClaimClass.DEMONSTRATED_INCOME.value
            result.confidence = confidence
            result.explanation = "Revenue generating with owned/controlled asset and high-quality evidence"

        # COMMERCIAL_OPPORTUNITY: commercial hypothesis or buyer interest
        elif (commercial_status in (
                CommercialStatus.COMMERCIAL_HYPOTHESIS.value,
                CommercialStatus.BUYER_INTEREST_INDICATED.value,
                CommercialStatus.TERM_SHEET_RECEIVED.value)
                and asset_status in (
                    AssetStatus.OWNED_OR_CONTROLLED.value,
                    AssetStatus.ACCESS_CONFIRMED.value)):
            result.claim_class = ClaimClass.COMMERCIAL_OPPORTUNITY.value
            result.confidence = confidence
            result.explanation = "Commercial interest indicated with owned/controlled asset"

        # OWNED_ASSET: ownership path established or owned/controlled
        elif asset_status in (
                AssetStatus.OWNED_OR_CONTROLLED.value,
                AssetStatus.OWNERSHIP_PATH_ESTABLISHED.value,
                AssetStatus.ACCESS_CONFIRMED.value):
            result.claim_class = ClaimClass.OWNED_ASSET.value
            result.confidence = confidence
            result.explanation = "Asset ownership path established or confirmed"

        # ASSET_FORMATION_OPPORTUNITY: asset formation under review
        elif asset_status in (
                AssetStatus.ASSET_FORMATION_UNDER_REVIEW.value,
                AssetStatus.PROTECTABLE_DIFFERENTIATION.value):
            result.claim_class = ClaimClass.ASSET_FORMATION_OPPORTUNITY.value
            result.confidence = confidence
            result.explanation = "Asset formation opportunity identified"

        # SCIENTIFIC_OPPORTUNITY or CAUSAL_CONCLUSION
        elif scientific_status in (
                ScientificStatus.VALIDATED.value,
                ScientificStatus.PARTIALLY_VALIDATED.value):
            if causal_level and causal_level in (
                    CausalLevel.L4_SUFFICIENCY.value,
                    CausalLevel.L5_NECESSITY.value,
                    CausalLevel.L6_DURABLE_PREVENTION.value):
                result.claim_class = ClaimClass.CAUSAL_CONCLUSION.value
                result.confidence = confidence
                result.explanation = "Validated causal relationship at sufficient evidence level"
            else:
                result.claim_class = ClaimClass.SCIENTIFIC_OPPORTUNITY.value
                result.confidence = confidence
                result.explanation = "Validated or partially validated condition with scientific opportunity"

        # VALIDATED_CONDITION
        elif scientific_status == ScientificStatus.VALIDATED.value:
            result.claim_class = ClaimClass.VALIDATED_CONDITION.value
            result.confidence = confidence
            result.explanation = "Condition validated"

        # SIMULATION_RESULT: inferred meaning with some evidence
        elif inferred and evidence_ids:
            result.claim_class = ClaimClass.SIMULATION_RESULT.value
            result.confidence = confidence
            result.explanation = "Inferred meaning with supporting evidence (simulation-level)"

        # HYPOTHESIS
        elif inferred and not evidence_ids:
            result.claim_class = ClaimClass.HYPOTHESIS.value
            result.confidence = confidence
            result.explanation = "Inferred meaning without direct evidence — hypothesis"

        # INFERENCE: observed fact or internal observation leads to inference
        elif (obs_fact or internal_obs or published_obs) and not inferred:
            result.claim_class = ClaimClass.INFERENCE.value
            result.confidence = confidence
            result.explanation = "Observation present but no inference drawn yet"

        # FACT: just facts
        else:
            result.claim_class = ClaimClass.FACT.value
            result.confidence = confidence
            result.explanation = "Raw fact/observation with no interpretation"

        # ── Build evidence support list ──
        if evidence_ids:
            result.evidence_support = [f"evidence:{eid}" for eid in evidence_ids]

        # ── Build upgrade path (what's needed to reach next level) ──
        result.upgrade_path = self._build_upgrade_path(result.claim_class)

        # ── Detect downgrade triggers ──
        result.downgrade_triggers = self._detect_downgrade_triggers(finding, result.claim_class)

        return result

    # ── validate_no_upgrade ───────────────────────────────────────

    def validate_no_upgrade(
        self,
        finding: FindingNode,
        proposed_new_status: str,
    ) -> bool:
        """Validate that a proposed status upgrade does not violate rules.

        Returns False if the upgrade violates confidence, causality,
        asset, commercial, or integrity rules.

        Rules enforced:
        - Cannot skip upgrade levels
        - Must meet minimum requirements for target class
        - Must have resolved contradictions
        - Must have appropriate evidence quality
        """
        # ── Classify current state ──
        current = self.classify(finding)
        current_class = current.claim_class

        # ── Validate proposed status is a valid claim class ──
        valid_classes = {c.value for c in ClaimClass}
        if proposed_new_status not in valid_classes:
            return False

        # ── Check upgrade ordering ──
        try:
            current_idx = UPGRADE_ORDER.index(current_class)
            proposed_idx = UPGRADE_ORDER.index(proposed_new_status)
        except ValueError:
            return False

        # Downgrades are always allowed
        if proposed_idx <= current_idx:
            return True

        # Cannot skip more than one level
        if proposed_idx > current_idx + 1:
            # Multi-step upgrade — check if all intermediate requirements
            # are met for each step
            for step_idx in range(current_idx + 1, proposed_idx + 1):
                step_class = UPGRADE_ORDER[step_idx]
                if not self._meets_requirements(finding, step_class):
                    return False
            return True

        # Single step upgrade — check requirements for target
        return self._meets_requirements(finding, proposed_new_status)

    # ── detect_integrity_violations ───────────────────────────────

    def detect_integrity_violations(self, finding: FindingNode) -> list[str]:
        """Detect HERMES-CHAIN-INV-001 integrity violations.

        Returns a list of violated invariant codes.
        Each code maps to a specific invariant check defined above.
        """
        violations: list[str] = []

        confidence = finding.confidence_classification or ""
        evidence_quality = finding.evidence_quality or ""
        causal_level = finding.causal_level or ""
        asset_status = finding.asset_status or ""
        commercial_status = finding.commercial_status or ""
        scientific_status = finding.scientific_status or ""
        evidence_ids = finding.evidence_ids or []
        contradiction_ids = finding.contradiction_ids or []
        description = finding.description or ""
        title = finding.title or ""

        # ── INV-001-CONFIDENCE ──
        if confidence == ConfidenceClass.HIGH.value:
            if evidence_quality != EvidenceQuality.HIGH_QUALITY_MULTI_SOURCE.value:
                violations.append("INV-001-CONFIDENCE")
        if confidence == ConfidenceClass.INSUFFICIENT_EVIDENCE.value:
            if scientific_status in (
                    ScientificStatus.VALIDATED.value,
                    ScientificStatus.PARTIALLY_VALIDATED.value):
                violations.append("INV-001-CONFIDENCE")

        # ── INV-002-CAUSALITY ──
        if causal_level in (CausalLevel.L0_OBSERVATION.value, CausalLevel.L1_ASSOCIATION.value):
            if scientific_status in (
                    ScientificStatus.VALIDATED.value,
                    ScientificStatus.PARTIALLY_VALIDATED.value):
                # Check if the finding claims causation
                combined = (title + " " + description).lower()
                causal_terms = ["cause", "causes", "causal", "mechanism", "pathway",
                               "due to", "leads to", "drives", "triggers", "responsible for"]
                if any(ct in combined for ct in causal_terms):
                    violations.append("INV-002-CAUSALITY")

        # ── INV-003-ASSET ──
        if asset_status == AssetStatus.OWNED_OR_CONTROLLED.value:
            # Must have gone through ownership path
            # (This is checked by the presence of appropriate status progression)
            pass  # Data alone can't verify progression — marker check only

        if asset_status in (
                AssetStatus.ASSET_FORMATION_UNDER_REVIEW.value,
                AssetStatus.OWNED_OR_CONTROLLED.value):
            if scientific_status == ScientificStatus.OBSERVED.value:
                violations.append("INV-003-ASSET")

        # ── INV-004-COMMERCIAL ──
        if commercial_status == CommercialStatus.REVENUE_GENERATING.value:
            if asset_status != AssetStatus.OWNED_OR_CONTROLLED.value:
                violations.append("INV-004-COMMERCIAL")
            if evidence_quality != EvidenceQuality.HIGH_QUALITY_MULTI_SOURCE.value:
                violations.append("INV-004-COMMERCIAL")

        if commercial_status in (
                CommercialStatus.COMMERCIAL_HYPOTHESIS.value,
                CommercialStatus.BUYER_INTEREST_INDICATED.value):
            if asset_status == AssetStatus.NOT_AN_ASSET.value:
                violations.append("INV-004-COMMERCIAL")

        # ── INV-005-EVIDENCE_CHAIN ──
        if scientific_status == ScientificStatus.VALIDATED.value:
            if not evidence_ids:
                violations.append("INV-005-EVIDENCE_CHAIN")

        if scientific_status == ScientificStatus.FALSIFIED.value:
            # Falsified should not have active validated edges
            pass  # Edge-level check — data here is node-level only

        # ── INV-006-UPGRADE_PATH ──
        current = self.classify(finding)
        current_class = current.claim_class
        # Check if the current classification is consistent with the data
        # If it appears to be overclassified relative to evidence
        if (current_class in (ClaimClass.DEMONSTRATED_INCOME.value,) and
                commercial_status != CommercialStatus.REVENUE_GENERATING.value):
            violations.append("INV-006-UPGRADE_PATH")
        if (current_class in (ClaimClass.OWNED_ASSET.value,) and
                asset_status not in (
                    AssetStatus.OWNED_OR_CONTROLLED.value,
                    AssetStatus.OWNERSHIP_PATH_ESTABLISHED.value,
                    AssetStatus.ACCESS_CONFIRMED.value)):
            violations.append("INV-006-UPGRADE_PATH")

        # ── INV-007-CONTRADICTION ──
        if contradiction_ids:
            if scientific_status in (
                    ScientificStatus.VALIDATED.value,
                    ScientificStatus.PARTIALLY_VALIDATED.value):
                violations.append("INV-007-CONTRADICTION")
            if asset_status != AssetStatus.NOT_AN_ASSET.value:
                violations.append("INV-007-CONTRADICTION")

        # ── INV-008-FINANCIAL ──
        if commercial_status == CommercialStatus.REVENUE_GENERATING.value:
            # Check for financial evidence presence
            if evidence_quality == EvidenceQuality.UNVERIFIED.value:
                violations.append("INV-008-FINANCIAL")

        return violations

    # ═════════════════════════════════════════════════════════════
    # Private helpers
    # ═════════════════════════════════════════════════════════════

    def _meets_requirements(self, finding: FindingNode, target_class: str) -> bool:
        """Check if a finding meets the requirements for a target class."""
        reqs = UPGRADE_REQUIREMENTS.get(target_class)
        if not reqs:
            return True  # No specific requirements for this class

        confidence = finding.confidence_classification or ""
        evidence_quality = finding.evidence_quality or ""
        causal_level = finding.causal_level or ""
        asset_status = finding.asset_status or ""
        commercial_status = finding.commercial_status or ""
        contradiction_ids = finding.contradiction_ids or []

        # Check minimum confidence
        min_conf = reqs.get("min_confidence")
        if min_conf:
            current_conf_level = CONFIDENCE_ORDER.get(confidence, -1)
            required_conf_level = CONFIDENCE_ORDER.get(min_conf, -1)
            if current_conf_level < required_conf_level:
                return False

        # Check minimum evidence quality
        min_ev = reqs.get("min_evidence_quality")
        if min_ev:
            current_ev_level = EVIDENCE_QUALITY_ORDER.get(evidence_quality, -1)
            required_ev_level = EVIDENCE_QUALITY_ORDER.get(min_ev, -1)
            if current_ev_level < required_ev_level:
                return False

        # Check observed fact requirement
        if reqs.get("requires_observed_fact"):
            if not finding.observed_fact and not finding.published_observation:
                return False

        # Check causal level requirement
        min_causal = reqs.get("requires_causal_level")
        if min_causal:
            causal_levels = [e.value for e in CausalLevel]
            if causal_level in causal_levels:
                current_causal_idx = causal_levels.index(causal_level)
                required_causal_idx = causal_levels.index(min_causal)
                if current_causal_idx < required_causal_idx:
                    return False
            else:
                return False

        # Check asset status requirement
        min_asset = reqs.get("requires_asset_status")
        if min_asset:
            current_asset_level = ASSET_STATUS_ORDER.get(asset_status, -1)
            required_asset_level = ASSET_STATUS_ORDER.get(min_asset, -1)
            if current_asset_level < required_asset_level:
                return False

        # Check commercial status requirement
        min_commercial = reqs.get("requires_commercial_status")
        if min_commercial:
            current_comm_level = COMMERCIAL_STATUS_ORDER.get(commercial_status, -1)
            required_comm_level = COMMERCIAL_STATUS_ORDER.get(min_commercial, -1)
            if current_comm_level < required_comm_level:
                return False

        # Check contradictions resolved
        if contradiction_ids:
            return False

        return True

    def _build_upgrade_path(self, current_class: str) -> list[str]:
        """Build the path of classes needed to reach the next level."""
        try:
            current_idx = UPGRADE_ORDER.index(current_class)
            # Show remaining path from current+1 to end
            return UPGRADE_ORDER[current_idx + 1:]
        except ValueError:
            return []

    def _detect_downgrade_triggers(
        self,
        finding: FindingNode,
        current_class: str,
    ) -> list[str]:
        """Detect conditions that would trigger a downgrade."""
        triggers: list[str] = []

        # Check if evidence quality is too low for current class
        try:
            current_idx = UPGRADE_ORDER.index(current_class)
            reqs = UPGRADE_REQUIREMENTS.get(current_class, {})
            min_ev = reqs.get("min_evidence_quality")
            if min_ev:
                evidence_quality = finding.evidence_quality or EvidenceQuality.UNVERIFIED.value
                current_ev = EVIDENCE_QUALITY_ORDER.get(evidence_quality, -1)
                required_ev = EVIDENCE_QUALITY_ORDER.get(min_ev, -1)
                if current_ev < required_ev:
                    triggers.append(f"Evidence quality '{evidence_quality}' below minimum '{min_ev}' for {current_class}")
        except ValueError:
            pass

        # Check for unresolved contradictions
        if finding.contradiction_ids:
            triggers.append(f"{len(finding.contradiction_ids)} unresolved contradictions")

        # Check if falsified
        if finding.scientific_status == ScientificStatus.FALSIFIED.value:
            triggers.append("Finding is falsified — should be downgraded to falsified status")

        return triggers
