"""Phase 5D: Calibration Rules — 10 hard rules and penalty/cap logic.

Hard rules that ordinary weighting cannot bypass.
All thresholds defined BEFORE any mission execution.
"""

from __future__ import annotations

from .confidence_types import (
    ConfidenceClassification,
    ConfidenceDimension,
    DecisionReadiness,
    EvidenceValidity,
    PenaltyRecord,
    classify_confidence,
    classify_decision_readiness,
)
from .calibration_errors import (
    CalibrationContradictionCapError,
    CalibrationIndependenceError,
    CalibrationInvalidClaimError,
    CalibrationInvalidProvenanceError,
    CalibrationMockDecisionError,
)


class CalibrationRules:
    """10 hard calibration rules + penalty/cap engine."""

    RULES = [
        "CAL-RULE-01-MOCK-DECISION-CAP",
        "CAL-RULE-02-MATERIAL-CONTRADICTION-CAP",
        "CAL-RULE-03-INVALID-PROVENANCE-BLOCK",
        "CAL-RULE-04-INSUFFICIENT-INDEPENDENCE-CAP",
        "CAL-RULE-05-INSUFFICIENT-EVIDENCE-CAP",
        "CAL-RULE-06-INVALID-CLAIM-BLOCK",
        "CAL-RULE-07-NO-MISSING-DIMENSION-COLLAPSE",
        "CAL-RULE-08-SOURCE-COUNT-INFLATION-BLOCKED",
        "CAL-RULE-09-ADMIN-STATUS-NOT-VERIFICATION",
        "CAL-RULE-10-CONFIDENCE-IS-NOT-PROBABILITY",
    ]

    # ── Rule enforcement ──────────────────────────────────────────────

    @staticmethod
    def enforce_mock_decision_cap(
        evidence_validity: str,
        decision_readiness: str,
    ) -> tuple[bool, str]:
        """Rule 1: Mock-only cannot be fully DECISION_READY."""
        if evidence_validity in (EvidenceValidity.MOCK_ONLY.value, EvidenceValidity.CONTESTED_MOCK_ONLY.value):
            if decision_readiness == DecisionReadiness.DECISION_READY.value:
                return False, "Mock-only evidence cannot be DECISION_READY"
        return True, ""

    @staticmethod
    def enforce_material_contradiction_cap(
        has_material_unresolved: bool,
        aggregate: float,
    ) -> tuple[float, PenaltyRecord | None]:
        """Rule 2: Material contradiction caps aggregate at 60."""
        if has_material_unresolved:
            if aggregate > 60:
                penalty = PenaltyRecord(
                    rule_id="CAL-RULE-02",
                    input_condition="material_unresolved_contradiction",
                    original_score=aggregate,
                    modified_score=60.0,
                    reason="Material unresolved contradiction — capped at 60",
                    severity="HIGH",
                    affected_aggregate=True,
                )
                return 60.0, penalty
        return aggregate, None

    @staticmethod
    def enforce_independence_cap(
        independence_classification: str,
        independence_score: float,
    ) -> float:
        """Rule 4: Independence classification caps dimension score."""
        caps = {
            "FULL_MODEL_INDEPENDENCE": 100.0,
            "SEPARATE_MODEL_SAME_PROVIDER": 80.0,
            "SAME_MODEL_SEPARATE_CONTEXT": 50.0,
            "RULE_ENGINE_ONLY": 30.0,
            "NOT_INDEPENDENT": 10.0,
        }
        cap = caps.get(independence_classification, 50.0)
        return min(independence_score, cap)

    @staticmethod
    def classify_independence_score(classification: str) -> float:
        """Base score for independence classification (0-100)."""
        scores = {
            "FULL_MODEL_INDEPENDENCE": 90.0,
            "SEPARATE_MODEL_SAME_PROVIDER": 70.0,
            "SAME_MODEL_SEPARATE_CONTEXT": 45.0,
            "RULE_ENGINE_ONLY": 25.0,
            "NOT_INDEPENDENT": 5.0,
        }
        return scores.get(classification, 45.0)

    @staticmethod
    def evidence_strength_from_dispositions(dispositions: list) -> tuple[float, list[str], list[str]]:
        """Calculate evidence strength from Phase 5C dispositions."""
        positive: list[str] = []
        negative: list[str] = []
        score = 50.0

        supports = 0
        opposes = 0
        contexts = 0

        for d in dispositions:
            rel = d.relationship if hasattr(d, 'relationship') else d.get('relationship', '')
            disp = d.disposition if hasattr(d, 'disposition') else d.get('disposition', '')

            if disp == "ACCEPTED":
                if rel == "SUPPORTS":
                    supports += 1
                elif rel == "OPPOSES":
                    opposes += 1
                elif rel == "CONTEXTUALIZES":
                    contexts += 1

        if supports > 0:
            score += min(supports * 10, 30)
            positive.append(f"{supports} supporting evidence item(s)")
        if opposes > 0:
            score -= min(opposes * 10, 30)
            negative.append(f"{opposes} opposing evidence item(s)")
        if contexts > 0:
            positive.append(f"{contexts} contextual evidence item(s)")
            # Context adds small bonus but doesn't count as direct

        if supports == 0 and opposes == 0:
            score = 10.0
            negative.append("No direct supporting or opposing evidence")

        return max(0, min(100, score)), positive, negative

    @staticmethod
    def evidence_diversity_from_connectors(connector_ids: list[str], source_classes: list[str]) -> tuple[float, list[str], list[str]]:
        """Calculate evidence diversity."""
        positive: list[str] = []
        negative: list[str] = []
        unique_connectors = len(set(connector_ids))
        unique_classes = len(set(source_classes))

        score = unique_classes * 15.0 + unique_connectors * 5.0
        score = min(score, 100.0)

        if unique_classes >= 3:
            positive.append(f"{unique_classes} distinct source classes")
        if unique_connectors >= 2:
            positive.append(f"{unique_connectors} distinct connectors")
        if unique_classes <= 1:
            negative.append("Single source class — limited diversity")
            score = min(score, 40.0)

        return max(0, min(100, score)), positive, negative

    @staticmethod
    def provenance_integrity_score(has_valid_fingerprints: bool, evidence_mode: str,
                                   has_verification: bool) -> tuple[float, list[str], list[str]]:
        """Score provenance integrity."""
        positive: list[str] = []
        negative: list[str] = []
        score = 70.0

        if has_valid_fingerprints:
            score += 20
            positive.append("Valid integrity fingerprints")
        else:
            score = 10.0
            negative.append("Missing or invalid fingerprints")

        if evidence_mode in ("MOCK", "LIVE", "HYBRID"):
            positive.append(f"Evidence mode explicitly classified: {evidence_mode}")

        if has_verification:
            positive.append("Verification bundle present")

        return max(0, min(100, score)), positive, negative

    @staticmethod
    def verification_consistency_score(verdicts_agree: bool, primary_verdict: str,
                                       independent_verdict: str, final_verdict: str,
                                       evidence_mode: str) -> tuple[float, list[str], list[str]]:
        """Score verification consistency."""
        positive: list[str] = []
        negative: list[str] = []
        score = 60.0

        if verdicts_agree:
            score += 20
            positive.append("Primary and independent verdicts agree")
        else:
            score -= 20
            negative.append("Primary and independent verdicts disagree")

        if evidence_mode == "MOCK":
            score = min(score, 60.0)
            negative.append("Mock evidence limits verification consistency score")

        if final_verdict in ("INSUFFICIENT_EVIDENCE", "INVALID_FOR_VERIFICATION"):
            score = min(score, 30.0)
            negative.append(f"Insufficient or invalid verification: {final_verdict}")

        return max(0, min(100, score)), positive, negative

    @staticmethod
    def contradiction_burden_score(has_material_unresolved: bool, contradiction_count: int,
                                   resolved_count: int) -> tuple[float, list[str], list[str]]:
        """Score contradiction burden (higher burden = lower score)."""
        positive: list[str] = []
        negative: list[str] = []
        score = 100.0

        if has_material_unresolved:
            score -= 40
            negative.append("Material unresolved contradiction — high burden")
        if contradiction_count > 0 and resolved_count == 0:
            score -= 30
            negative.append(f"{contradiction_count} contradiction(s) unresolved")
        if contradiction_count == 0:
            positive.append("No contradictions detected")
        if resolved_count > 0:
            score += min(resolved_count * 10, 20)
            positive.append(f"{resolved_count} contradiction(s) resolved")

        return max(0, min(100, score)), positive, negative

    @staticmethod
    def applicability_completeness_score(scope: dict) -> tuple[float, list[str], list[str]]:
        """Score applicability and completeness from claim scope."""
        positive: list[str] = []
        negative: list[str] = []
        score = 50.0
        required = ["population", "intervention", "endpoint"]
        optional = ["dose", "time_horizon", "geography"]

        for field in required:
            if scope.get(field):
                score += 10
                positive.append(f"{field}: {scope[field]}")
            else:
                score -= 10
                negative.append(f"Missing: {field}")

        for field in optional:
            if scope.get(field):
                score += 5
                positive.append(f"{field}: {scope[field]}")

        return max(0, min(100, score)), positive, negative


# ═══════════════════════════════════════════════════════════════════════
# Default profiles registry
# ═══════════════════════════════════════════════════════════════════════

from .confidence_types import CalibrationProfile

DEFAULT_PROFILES: dict[str, CalibrationProfile] = {
    "balanced-scientific": CalibrationProfile.balanced(),
    "safety-sensitive": CalibrationProfile.safety_sensitive(),
    "regulatory-sensitive": CalibrationProfile.regulatory_sensitive(),
    "commercial-screening": CalibrationProfile.commercial_screening(),
    "operational-readiness": CalibrationProfile.operational_readiness(),
}
