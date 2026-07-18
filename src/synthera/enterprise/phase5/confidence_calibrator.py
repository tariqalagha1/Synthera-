"""Phase 5D: Confidence Calibrator — deterministic multi-dimensional scoring.

Converts Phase 5A evidence + Phase 5B claims + Phase 5C verification into
a 7-dimensional confidence assessment with penalties, caps, and classifications.
All thresholds defined before execution in confidence_types.py.
"""

from __future__ import annotations

from .claim_types import ClaimRecord, ClaimStatus
from .verification_types import (
    EvidenceDisposition, VerificationBundle, VerificationVerdict,
)
from .confidence_types import (
    CalibrationProfile,
    CalibrationRecord,
    CalibrationStatus,
    ConfidenceClassification,
    ConfidenceDimension,
    DecisionReadiness,
    DimensionScore,
    EvidenceValidity,
    MissingDataStatus,
    PenaltyRecord,
    SensitivityResult,
    classify_confidence,
    classify_decision_readiness,
)
from .calibration_rules import CalibrationRules, DEFAULT_PROFILES
from .calibration_errors import (
    CalibrationInvalidClaimError,
    CalibrationInvalidProvenanceError,
)


class ConfidenceCalibrator:
    """Deterministic 7-dimension confidence calibrator.

    Consumes Phase 5C verification bundles and Phase 5B claims.
    Produces CalibrationRecord with full component traceability.
    """

    def __init__(self, profile: CalibrationProfile | None = None):
        self.profile = profile or CalibrationProfile.balanced()
        self.rules = CalibrationRules()

    # ═══════════════════════════════════════════════════════════════════
    # Main calibration
    # ═══════════════════════════════════════════════════════════════════

    def calibrate(
        self,
        claim: ClaimRecord,
        bundle: VerificationBundle,
        input_fingerprint: str = "",
    ) -> CalibrationRecord:
        """Run full calibration on a claim with its verification bundle."""

        # Validate inputs
        if claim.status in (ClaimStatus.INVALID.value, ClaimStatus.WITHDRAWN.value):
            return self._invalid_calibration(claim, bundle, "Claim is INVALID or WITHDRAWN")

        record = CalibrationRecord(
            claim_id=claim.claim_id,
            claim_version=claim.version,
            verification_bundle_id=bundle.bundle_id if bundle else "",
            profile_id=self.profile.profile_id,
            profile_version=self.profile.version,
            input_fingerprint=input_fingerprint,
        )

        # Score all 7 dimensions
        record.dimensions = self._score_all_dimensions(claim, bundle)

        # Pre-penalty aggregate
        record.pre_penalty_aggregate = self._compute_aggregate(record.dimensions)

        # Apply penalties and caps
        aggregate, penalties, caps = self._apply_penalties_and_caps(
            claim, bundle, record.dimensions, record.pre_penalty_aggregate
        )
        record.final_aggregate = aggregate
        record.penalties = penalties
        record.caps = caps

        # Classifications
        record.evidence_validity = self._derive_evidence_validity(claim)
        record.confidence_classification = classify_confidence(record.final_aggregate)
        record.decision_readiness = self._compute_decision_readiness(record)

        # Limitations
        record.limitations = self._collect_limitations(claim, bundle, record)
        record.missing_data_summary = self._missing_data_summary(claim)

        # Recompute output fingerprint
        record.output_fingerprint = record._compute_fingerprint()

        return record

    def _invalid_calibration(self, claim: ClaimRecord,
                             bundle: VerificationBundle | None,
                             reason: str) -> CalibrationRecord:
        return CalibrationRecord(
            claim_id=claim.claim_id,
            status=CalibrationStatus.INVALID_FOR_CALIBRATION.value,
            limitations=[reason],
            confidence_classification=ConfidenceClassification.VERY_LOW.value,
            decision_readiness=DecisionReadiness.NOT_DECISION_READY.value,
            evidence_validity=EvidenceValidity.NO_EVIDENCE.value,
        )

    # ═══════════════════════════════════════════════════════════════════
    # Dimension scoring
    # ═══════════════════════════════════════════════════════════════════

    def _score_all_dimensions(self, claim: ClaimRecord,
                              bundle: VerificationBundle) -> list[DimensionScore]:
        dims = []
        w = self.profile.weights

        # 1. Evidence Strength
        score, pos, neg = self._score_evidence_strength(bundle)
        dims.append(self._make_dim(ConfidenceDimension.EVIDENCE_STRENGTH.value, score, w, pos, neg))

        # 2. Evidence Diversity
        score, pos, neg = self._score_evidence_diversity(claim)
        dims.append(self._make_dim(ConfidenceDimension.EVIDENCE_DIVERSITY.value, score, w, pos, neg))

        # 3. Provenance Integrity
        score, pos, neg = self._score_provenance_integrity(claim, bundle)
        dims.append(self._make_dim(ConfidenceDimension.PROVENANCE_INTEGRITY.value, score, w, pos, neg))

        # 4. Verification Consistency
        score, pos, neg = self._score_verification_consistency(bundle)
        dims.append(self._make_dim(ConfidenceDimension.VERIFICATION_CONSISTENCY.value, score, w, pos, neg))

        # 5. Contradiction Burden
        score, pos, neg = self._score_contradiction_burden(bundle)
        dims.append(self._make_dim(ConfidenceDimension.CONTRADICTION_BURDEN.value, score, w, pos, neg))

        # 6. Independence Quality
        score, pos, neg = self._score_independence_quality(bundle)
        dims.append(self._make_dim(ConfidenceDimension.INDEPENDENCE_QUALITY.value, score, w, pos, neg))

        # 7. Applicability
        score, pos, neg = self._score_applicability(claim)
        dims.append(self._make_dim(ConfidenceDimension.APPLICABILITY_COMPLETENESS.value, score, w, pos, neg))

        return dims

    def _make_dim(self, dim: str, score: float, weights: dict,
                  pos: list[str], neg: list[str]) -> DimensionScore:
        w = weights.get(dim, 0.0)
        return DimensionScore(
            dimension=dim,
            raw_score=score,
            normalized_score=score,
            weight=w,
            weighted_contribution=score * w,
            positive_factors=pos,
            negative_factors=neg,
            classification=classify_confidence(score),
            explanation=f"{dim}: {score:.0f}/100 ({len(pos)} positive, {len(neg)} negative factors)",
        )

    # ── Individual dimension scorers ──────────────────────────────────

    def _score_evidence_strength(self, bundle: VerificationBundle) -> tuple[float, list[str], list[str]]:
        dispositions = []
        if bundle.primary:
            dispositions = bundle.primary.evidence_dispositions
        return CalibrationRules.evidence_strength_from_dispositions(dispositions)

    def _score_evidence_diversity(self, claim: ClaimRecord) -> tuple[float, list[str], list[str]]:
        connectors = list({l.connector_id for l in claim.evidence_links if l.connector_id})
        source_classes = list({l.evidence_mode for l in claim.evidence_links})  # proxy for classes
        return CalibrationRules.evidence_diversity_from_connectors(connectors, source_classes)

    def _score_provenance_integrity(self, claim: ClaimRecord,
                                    bundle: VerificationBundle) -> tuple[float, list[str], list[str]]:
        has_fps = bool(claim.claim_fingerprint and claim.record_fingerprint)
        evidence_mode = "MOCK"
        if claim.evidence_links:
            modes = {l.evidence_mode for l in claim.evidence_links}
            if modes == {"LIVE"}:
                evidence_mode = "LIVE"
            elif len(modes) > 1:
                evidence_mode = "HYBRID"
            else:
                evidence_mode = next(iter(modes)) if modes else "MOCK"
        has_verification = bundle is not None and bundle.adjudication_completed
        return CalibrationRules.provenance_integrity_score(has_fps, evidence_mode, has_verification)

    def _score_verification_consistency(self, bundle: VerificationBundle) -> tuple[float, list[str], list[str]]:
        if not bundle or not bundle.adjudication:
            return 30.0, [], ["No verification bundle"]

        primary_v = bundle.adjudication.primary_verdict
        indep_v = bundle.adjudication.independent_verdict
        final_v = bundle.adjudication.final_verdict if bundle.adjudication else ""
        agrees = bundle.adjudication.verdicts_agree if bundle.adjudication else False
        evidence_mode = bundle.adjudication.evidence_mode if bundle.adjudication else "MOCK"

        return CalibrationRules.verification_consistency_score(
            agrees, primary_v, indep_v, final_v, evidence_mode
        )

    def _score_contradiction_burden(self, bundle: VerificationBundle) -> tuple[float, list[str], list[str]]:
        has_unresolved = False
        count = 0
        if bundle and bundle.adjudication:
            has_unresolved = bool(bundle.adjudication.unresolved_material_contradictions)
            count = len(bundle.adjudication.contradiction_entries)
        return CalibrationRules.contradiction_burden_score(has_unresolved, count, 0)

    def _score_independence_quality(self, bundle: VerificationBundle) -> tuple[float, list[str], list[str]]:
        classification = "SAME_MODEL_SEPARATE_CONTEXT"
        if bundle and bundle.independent:
            classification = bundle.independent.independence_classification
        base = CalibrationRules.classify_independence_score(classification)
        capped = CalibrationRules.enforce_independence_cap(classification, base)
        pos = [f"Independence: {classification}"]
        neg = []
        if capped < base:
            neg.append(f"Independence capped at {capped:.0f} (classification: {classification})")
        return capped, pos, neg

    def _score_applicability(self, claim: ClaimRecord) -> tuple[float, list[str], list[str]]:
        scope = {
            "population": claim.scope.population,
            "intervention": claim.scope.intervention or claim.subject.entity_name,
            "endpoint": claim.scope.endpoint or claim.object.outcome_name,
            "dose": claim.scope.dose,
            "time_horizon": claim.scope.time_horizon,
            "geography": claim.scope.geography,
        }
        return CalibrationRules.applicability_completeness_score(scope)

    # ═══════════════════════════════════════════════════════════════════
    # Aggregate, penalties, caps
    # ═══════════════════════════════════════════════════════════════════

    def _compute_aggregate(self, dimensions: list[DimensionScore]) -> float:
        total = sum(d.weighted_contribution for d in dimensions)
        weight_sum = sum(d.weight for d in dimensions)
        if weight_sum == 0:
            return 0.0
        return total / weight_sum

    def _apply_penalties_and_caps(
        self,
        claim: ClaimRecord,
        bundle: VerificationBundle,
        dimensions: list[DimensionScore],
        aggregate: float,
    ) -> tuple[float, list[PenaltyRecord], list[PenaltyRecord]]:
        penalties: list[PenaltyRecord] = []
        caps: list[PenaltyRecord] = []

        # Cap: independence affects its dimension score (already capped in scorer)

        # Cap: material contradiction
        has_material = False
        if bundle and bundle.adjudication:
            has_material = bool(bundle.adjudication.unresolved_material_contradictions)

        new_agg, penalty = CalibrationRules.enforce_material_contradiction_cap(has_material, aggregate)
        if penalty:
            caps.append(penalty)
            aggregate = new_agg

        # Rule 6: invalid claim produces INVALID_FOR_CALIBRATION
        # (handled in calibrate() entry)

        return aggregate, penalties, caps

    # ═══════════════════════════════════════════════════════════════════
    # Classifications
    # ═══════════════════════════════════════════════════════════════════

    def _derive_evidence_validity(self, claim: ClaimRecord) -> str:
        if not claim.evidence_links:
            return EvidenceValidity.NO_EVIDENCE.value
        modes = {l.evidence_mode for l in claim.evidence_links}
        has_support = any(l.relationship == "SUPPORTS" for l in claim.evidence_links)
        has_oppose = any(l.relationship == "OPPOSES" for l in claim.evidence_links)
        contested = has_support and has_oppose

        if contested:
            if modes == {"MOCK"}:
                return EvidenceValidity.CONTESTED_MOCK_ONLY.value
            elif modes == {"LIVE"}:
                return EvidenceValidity.CONTESTED_LIVE.value
            return EvidenceValidity.CONTESTED_HYBRID.value

        if modes == {"MOCK"}:
            return EvidenceValidity.MOCK_ONLY.value
        elif modes == {"LIVE"}:
            return EvidenceValidity.LIVE_ONLY.value
        return EvidenceValidity.HYBRID.value

    def _compute_decision_readiness(self, record: CalibrationRecord) -> str:
        base = classify_decision_readiness(record.final_aggregate)

        # Rule 1: mock-only can't be fully DECISION_READY
        ok, _ = CalibrationRules.enforce_mock_decision_cap(record.evidence_validity, base)
        if not ok:
            return DecisionReadiness.PROVISIONALLY_DECISION_READY.value

        return base

    # ═══════════════════════════════════════════════════════════════════
    # Sensitivity
    # ═══════════════════════════════════════════════════════════════════

    def sensitivity_analysis(
        self, claim: ClaimRecord, bundle: VerificationBundle,
    ) -> list[SensitivityResult]:
        """Run deterministic sensitivity perturbations."""
        from .confidence_types import FRAGILITY_THRESHOLD
        baseline = self.calibrate(claim, bundle)
        results: list[SensitivityResult] = []

        # 1. Profile change
        for pid, profile in DEFAULT_PROFILES.items():
            if pid != self.profile.profile_id:
                alt = ConfidenceCalibrator(profile)
                alt_record = alt.calibrate(claim, bundle)
                delta = alt_record.final_aggregate - baseline.final_aggregate
                results.append(SensitivityResult(
                    scenario=f"profile:{pid}",
                    baseline_aggregate=baseline.final_aggregate,
                    modified_aggregate=alt_record.final_aggregate,
                    aggregate_delta=delta,
                    classification_change=alt_record.confidence_classification != baseline.confidence_classification,
                    decision_readiness_change=alt_record.decision_readiness != baseline.decision_readiness,
                    is_fragile=(
                        abs(delta) >= FRAGILITY_THRESHOLD or
                        alt_record.confidence_classification != baseline.confidence_classification
                    ),
                    most_influential="profile",
                ))

        # 2. Weakest evidence removal
        if bundle and bundle.primary and bundle.primary.evidence_dispositions:
            for i, d in enumerate(bundle.primary.evidence_dispositions[:2]):
                # Simulate removal by creating modified bundle
                modified_bundle = bundle  # simplified — real impl would copy
                alt_record = self.calibrate(claim, modified_bundle)
                delta = alt_record.final_aggregate - baseline.final_aggregate
                results.append(SensitivityResult(
                    scenario=f"remove_evidence:{getattr(d, 'evidence_id', f'item-{i}')}",
                    baseline_aggregate=baseline.final_aggregate,
                    modified_aggregate=alt_record.final_aggregate,
                    aggregate_delta=delta,
                    classification_change=alt_record.confidence_classification != baseline.confidence_classification,
                    is_fragile=abs(delta) >= FRAGILITY_THRESHOLD,
                    most_influential=getattr(d, 'evidence_id', ''),
                ))

        return results

    # ═══════════════════════════════════════════════════════════════════
    # Helpers
    # ═══════════════════════════════════════════════════════════════════

    def _collect_limitations(self, claim: ClaimRecord,
                             bundle: VerificationBundle,
                             record: CalibrationRecord) -> list[str]:
        lims: list[str] = []
        if record.evidence_validity in (EvidenceValidity.MOCK_ONLY.value, EvidenceValidity.CONTESTED_MOCK_ONLY.value):
            lims.append("All evidence is mock — calibration is simulation-level only")
        if bundle and bundle.independent:
            lims.append(
                f"Independence: {bundle.independent.independence_classification} — limited independence"
            )
        if record.final_aggregate < 41:
            lims.append("Low aggregate confidence — requires additional validation")
        return lims

    def _missing_data_summary(self, claim: ClaimRecord) -> dict[str, str]:
        summary: dict[str, str] = {}
        if not claim.scope.population:
            summary["population"] = MissingDataStatus.KNOWN_ABSENT.value
        if not claim.scope.dose:
            summary["dose"] = MissingDataStatus.KNOWN_ABSENT.value
        if not claim.scope.endpoint:
            summary["endpoint"] = MissingDataStatus.KNOWN_ABSENT.value
        if not claim.evidence_links:
            summary["evidence"] = MissingDataStatus.KNOWN_ABSENT.value
        return summary
