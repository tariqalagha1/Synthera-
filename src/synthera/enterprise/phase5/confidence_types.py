"""Phase 5D: Confidence Types — dimensions, scores, classifications, thresholds.

Seven independent confidence dimensions, aggregate scoring, confidence and
decision-readiness classifications, evidence-validity classification,
penalty/cap records, calibration profiles, and sensitivity results.

ALL THRESHOLDS DEFINED BEFORE ANY SCORING EXECUTION.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4


# ═══════════════════════════════════════════════════════════════════════
# Thresholds — DEFINED BEFORE EXECUTION (Section 19 requirement)
# ═══════════════════════════════════════════════════════════════════════

# Confidence classification thresholds (0-100)
CONFIDENCE_THRESHOLDS = {
    "VERY_LOW": (0, 20),
    "LOW": (21, 40),
    "MODERATE": (41, 60),
    "HIGH": (61, 80),
    "VERY_HIGH": (81, 100),
}

# Decision-readiness thresholds (0-100)
DECISION_READINESS_THRESHOLDS = {
    "NOT_DECISION_READY": (0, 25),
    "EXPLORATORY_ONLY": (26, 45),
    "REQUIRES_ADDITIONAL_VALIDATION": (46, 65),
    "PROVISIONALLY_DECISION_READY": (66, 85),
    "DECISION_READY": (86, 100),
}

# Fragility: classification change from single perturbation
FRAGILITY_THRESHOLD = 10  # score delta >= 10 = fragile
FRAGILITY_CLASSIFICATION_CHANGE = True  # any classification change = fragile


# ═══════════════════════════════════════════════════════════════════════
# Confidence Classifications
# ═══════════════════════════════════════════════════════════════════════


class ConfidenceClassification(str, Enum):
    VERY_LOW = "VERY_LOW"
    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"
    VERY_HIGH = "VERY_HIGH"


class DecisionReadiness(str, Enum):
    NOT_DECISION_READY = "NOT_DECISION_READY"
    EXPLORATORY_ONLY = "EXPLORATORY_ONLY"
    REQUIRES_ADDITIONAL_VALIDATION = "REQUIRES_ADDITIONAL_VALIDATION"
    PROVISIONALLY_DECISION_READY = "PROVISIONALLY_DECISION_READY"
    DECISION_READY = "DECISION_READY"


class EvidenceValidity(str, Enum):
    NO_EVIDENCE = "NO_EVIDENCE"
    MOCK_ONLY = "MOCK_ONLY"
    LIVE_ONLY = "LIVE_ONLY"
    HYBRID = "HYBRID"
    CONTESTED_MOCK_ONLY = "CONTESTED_MOCK_ONLY"
    CONTESTED_LIVE = "CONTESTED_LIVE"
    CONTESTED_HYBRID = "CONTESTED_HYBRID"


class MissingDataStatus(str, Enum):
    UNKNOWN = "UNKNOWN"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    KNOWN_ABSENT = "KNOWN_ABSENT"
    NOT_COLLECTED = "NOT_COLLECTED"
    INVALID = "INVALID"


class CalibrationStatus(str, Enum):
    VALID = "VALID"
    INVALID_FOR_CALIBRATION = "INVALID_FOR_CALIBRATION"
    CAPPED = "CAPPED"
    BLOCKED = "BLOCKED"


# ═══════════════════════════════════════════════════════════════════════
# Confidence Dimensions (7)
# ═══════════════════════════════════════════════════════════════════════


class ConfidenceDimension(str, Enum):
    EVIDENCE_STRENGTH = "EVIDENCE_STRENGTH"
    EVIDENCE_DIVERSITY = "EVIDENCE_DIVERSITY"
    PROVENANCE_INTEGRITY = "PROVENANCE_INTEGRITY"
    VERIFICATION_CONSISTENCY = "VERIFICATION_CONSISTENCY"
    CONTRADICTION_BURDEN = "CONTRADICTION_BURDEN"
    INDEPENDENCE_QUALITY = "INDEPENDENCE_QUALITY"
    APPLICABILITY_COMPLETENESS = "APPLICABILITY_COMPLETENESS"


# ═══════════════════════════════════════════════════════════════════════
# Calibration Profiles
# ═══════════════════════════════════════════════════════════════════════


@dataclass
class CalibrationProfile:
    """Versioned calibration profile with dimension weights."""

    profile_id: str = ""
    profile_name: str = ""
    version: str = "1.0.0"

    # Weights (must sum to ~1.0)
    weights: dict[str, float] = field(default_factory=dict)

    # Behavior
    is_default: bool = False
    description: str = ""

    @classmethod
    def balanced(cls) -> CalibrationProfile:
        """Balanced scientific profile — equal-ish weights."""
        return cls(
            profile_id="balanced-scientific",
            profile_name="Balanced Scientific",
            version="1.0.0",
            weights={
                ConfidenceDimension.EVIDENCE_STRENGTH.value: 0.20,
                ConfidenceDimension.EVIDENCE_DIVERSITY.value: 0.15,
                ConfidenceDimension.PROVENANCE_INTEGRITY.value: 0.15,
                ConfidenceDimension.VERIFICATION_CONSISTENCY.value: 0.15,
                ConfidenceDimension.CONTRADICTION_BURDEN.value: 0.15,
                ConfidenceDimension.INDEPENDENCE_QUALITY.value: 0.10,
                ConfidenceDimension.APPLICABILITY_COMPLETENESS.value: 0.10,
            },
            is_default=True,
            description="Balanced weights for general scientific assessment",
        )

    @classmethod
    def safety_sensitive(cls) -> CalibrationProfile:
        return cls(
            profile_id="safety-sensitive",
            profile_name="Safety-Sensitive",
            version="1.0.0",
            weights={
                ConfidenceDimension.EVIDENCE_STRENGTH.value: 0.15,
                ConfidenceDimension.EVIDENCE_DIVERSITY.value: 0.10,
                ConfidenceDimension.PROVENANCE_INTEGRITY.value: 0.20,
                ConfidenceDimension.VERIFICATION_CONSISTENCY.value: 0.20,
                ConfidenceDimension.CONTRADICTION_BURDEN.value: 0.20,
                ConfidenceDimension.INDEPENDENCE_QUALITY.value: 0.05,
                ConfidenceDimension.APPLICABILITY_COMPLETENESS.value: 0.10,
            },
        )

    @classmethod
    def regulatory_sensitive(cls) -> CalibrationProfile:
        return cls(
            profile_id="regulatory-sensitive",
            profile_name="Regulatory-Sensitive",
            version="1.0.0",
            weights={
                ConfidenceDimension.EVIDENCE_STRENGTH.value: 0.20,
                ConfidenceDimension.EVIDENCE_DIVERSITY.value: 0.10,
                ConfidenceDimension.PROVENANCE_INTEGRITY.value: 0.20,
                ConfidenceDimension.VERIFICATION_CONSISTENCY.value: 0.15,
                ConfidenceDimension.CONTRADICTION_BURDEN.value: 0.20,
                ConfidenceDimension.INDEPENDENCE_QUALITY.value: 0.05,
                ConfidenceDimension.APPLICABILITY_COMPLETENESS.value: 0.10,
            },
        )

    @classmethod
    def commercial_screening(cls) -> CalibrationProfile:
        return cls(
            profile_id="commercial-screening",
            profile_name="Commercial Screening",
            version="1.0.0",
            weights={
                ConfidenceDimension.EVIDENCE_STRENGTH.value: 0.15,
                ConfidenceDimension.EVIDENCE_DIVERSITY.value: 0.10,
                ConfidenceDimension.PROVENANCE_INTEGRITY.value: 0.10,
                ConfidenceDimension.VERIFICATION_CONSISTENCY.value: 0.10,
                ConfidenceDimension.CONTRADICTION_BURDEN.value: 0.10,
                ConfidenceDimension.INDEPENDENCE_QUALITY.value: 0.10,
                ConfidenceDimension.APPLICABILITY_COMPLETENESS.value: 0.35,
            },
        )

    @classmethod
    def operational_readiness(cls) -> CalibrationProfile:
        return cls(
            profile_id="operational-readiness",
            profile_name="Operational Readiness",
            version="1.0.0",
            weights={
                ConfidenceDimension.EVIDENCE_STRENGTH.value: 0.10,
                ConfidenceDimension.EVIDENCE_DIVERSITY.value: 0.05,
                ConfidenceDimension.PROVENANCE_INTEGRITY.value: 0.15,
                ConfidenceDimension.VERIFICATION_CONSISTENCY.value: 0.10,
                ConfidenceDimension.CONTRADICTION_BURDEN.value: 0.10,
                ConfidenceDimension.INDEPENDENCE_QUALITY.value: 0.10,
                ConfidenceDimension.APPLICABILITY_COMPLETENESS.value: 0.40,
            },
        )

    def to_dict(self) -> dict:
        return {
            "profile_id": self.profile_id,
            "profile_name": self.profile_name,
            "version": self.version,
            "weights": self.weights,
            "is_default": self.is_default,
            "description": self.description,
        }


# ═══════════════════════════════════════════════════════════════════════
# Dimension Score Record
# ═══════════════════════════════════════════════════════════════════════


@dataclass
class DimensionScore:
    """Score for a single confidence dimension."""

    dimension: str = ""
    raw_score: float = 0.0
    normalized_score: float = 0.0
    range_min: float = 0.0
    range_max: float = 100.0
    weight: float = 0.0
    weighted_contribution: float = 0.0

    # Factors
    positive_factors: list[str] = field(default_factory=list)
    negative_factors: list[str] = field(default_factory=list)
    missing_factors: list[str] = field(default_factory=list)

    # Rules
    rule_caps: list[dict] = field(default_factory=list)
    rule_floors: list[dict] = field(default_factory=list)

    # Trace
    calculation_trace: str = ""
    classification: str = ""
    explanation: str = ""
    limitations: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "dimension": self.dimension,
            "raw_score": self.raw_score,
            "normalized_score": self.normalized_score,
            "range_min": self.range_min,
            "range_max": self.range_max,
            "weight": self.weight,
            "weighted_contribution": self.weighted_contribution,
            "positive_factors": self.positive_factors,
            "negative_factors": self.negative_factors,
            "missing_factors": self.missing_factors,
            "rule_caps": self.rule_caps,
            "rule_floors": self.rule_floors,
            "calculation_trace": self.calculation_trace,
            "classification": self.classification,
            "explanation": self.explanation,
            "limitations": self.limitations,
        }


# ═══════════════════════════════════════════════════════════════════════
# Penalty/Cap Record
# ═══════════════════════════════════════════════════════════════════════


@dataclass
class PenaltyRecord:
    """Traceable penalty or cap applied during calibration."""

    rule_id: str = ""
    input_condition: str = ""
    original_score: float = 0.0
    modified_score: float = 0.0
    reason: str = ""
    severity: str = ""
    affected_dimension: str = ""
    affected_aggregate: bool = False
    calculation_fingerprint: str = ""

    def to_dict(self) -> dict:
        return {
            "rule_id": self.rule_id,
            "input_condition": self.input_condition,
            "original_score": self.original_score,
            "modified_score": self.modified_score,
            "reason": self.reason,
            "severity": self.severity,
            "affected_dimension": self.affected_dimension,
            "affected_aggregate": self.affected_aggregate,
            "calculation_fingerprint": self.calculation_fingerprint,
        }


# ═══════════════════════════════════════════════════════════════════════
# Calibration Record
# ═══════════════════════════════════════════════════════════════════════


@dataclass
class CalibrationRecord:
    """Complete calibration result — immutable after creation."""

    calibration_id: str = field(default_factory=lambda: str(uuid4()))
    claim_id: str = ""
    claim_version: int = 1
    verification_bundle_id: str = ""

    # Profile
    profile_id: str = ""
    profile_version: str = "1.0.0"

    # Dimensions
    dimensions: list[DimensionScore] = field(default_factory=list)

    # Aggregate
    pre_penalty_aggregate: float = 0.0
    penalties: list[PenaltyRecord] = field(default_factory=list)
    caps: list[PenaltyRecord] = field(default_factory=list)
    final_aggregate: float = 0.0

    # Classifications
    confidence_classification: str = ""
    decision_readiness: str = ""
    evidence_validity: str = ""

    # Missing data
    missing_data_summary: dict[str, str] = field(default_factory=dict)

    # Sensitivity
    sensitivity_summary: dict[str, Any] = field(default_factory=dict)
    is_fragile: bool = False

    # Limitations
    limitations: list[str] = field(default_factory=list)
    status: str = CalibrationStatus.VALID.value

    # Metadata
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    calibrator_identity: str = "phase5d-calibrator"
    schema_version: str = "1.0.0"
    input_fingerprint: str = ""
    output_fingerprint: str = ""

    def __post_init__(self):
        if not self.output_fingerprint:
            self.output_fingerprint = self._compute_fingerprint()

    def _compute_fingerprint(self) -> str:
        dims = "|".join(
            f"{d.dimension}:{d.normalized_score:.0f}" for d in self.dimensions
        )
        components = [
            self.calibration_id, self.claim_id, self.profile_id,
            str(self.final_aggregate), dims, self.confidence_classification,
            self.decision_readiness,
        ]
        return hashlib.sha256("|".join(components).encode()).hexdigest()[:32]

    def to_dict(self) -> dict:
        return {
            "calibration_id": self.calibration_id,
            "claim_id": self.claim_id,
            "claim_version": self.claim_version,
            "verification_bundle_id": self.verification_bundle_id,
            "profile_id": self.profile_id,
            "profile_version": self.profile_version,
            "dimensions": [d.to_dict() for d in self.dimensions],
            "pre_penalty_aggregate": self.pre_penalty_aggregate,
            "penalties": [p.to_dict() for p in self.penalties],
            "caps": [c.to_dict() for c in self.caps],
            "final_aggregate": self.final_aggregate,
            "confidence_classification": self.confidence_classification,
            "decision_readiness": self.decision_readiness,
            "evidence_validity": self.evidence_validity,
            "missing_data_summary": self.missing_data_summary,
            "sensitivity_summary": self.sensitivity_summary,
            "is_fragile": self.is_fragile,
            "limitations": self.limitations,
            "status": self.status,
            "created_at": self.created_at,
            "calibrator_identity": self.calibrator_identity,
            "schema_version": self.schema_version,
            "input_fingerprint": self.input_fingerprint,
            "output_fingerprint": self.output_fingerprint,
        }


# ═══════════════════════════════════════════════════════════════════════
# Sensitivity Result
# ═══════════════════════════════════════════════════════════════════════


@dataclass
class SensitivityResult:
    """Result of a sensitivity perturbation."""

    scenario: str = ""
    baseline_aggregate: float = 0.0
    modified_aggregate: float = 0.0
    aggregate_delta: float = 0.0
    dimension_deltas: dict[str, float] = field(default_factory=dict)
    classification_change: bool = False
    decision_readiness_change: bool = False
    is_fragile: bool = False
    most_influential: str = ""

    def to_dict(self) -> dict:
        return {
            "scenario": self.scenario,
            "baseline_aggregate": self.baseline_aggregate,
            "modified_aggregate": self.modified_aggregate,
            "aggregate_delta": self.aggregate_delta,
            "dimension_deltas": self.dimension_deltas,
            "classification_change": self.classification_change,
            "decision_readiness_change": self.decision_readiness_change,
            "is_fragile": self.is_fragile,
            "most_influential": self.most_influential,
        }


# ═══════════════════════════════════════════════════════════════════════
# Classification helpers (thresholds defined at module level)
# ═══════════════════════════════════════════════════════════════════════


def classify_confidence(score: float) -> str:
    """Map score to confidence classification using pre-defined thresholds."""
    for cls_name, (lo, hi) in CONFIDENCE_THRESHOLDS.items():
        if lo <= score <= hi:
            return cls_name
    if score > 100:
        return "VERY_HIGH"
    return "VERY_LOW"


def classify_decision_readiness(score: float) -> str:
    """Map score to decision-readiness using pre-defined thresholds."""
    for cls_name, (lo, hi) in DECISION_READINESS_THRESHOLDS.items():
        if lo <= score <= hi:
            return cls_name
    if score > 100:
        return "DECISION_READY"
    return "NOT_DECISION_READY"
