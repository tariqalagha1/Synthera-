"""VerificationAgent — challenges mined conclusions and checks reproducibility.

Domain: MINING_VERIFICATION
Inputs: enriched_findings, evidence_references
Outputs: verification_results
"""

from __future__ import annotations

from typing import Any

from synthera.enterprise.mining.quality_controls import FailureHandler
from synthera.enterprise.mining.mining_types import (
    QualityIssue,
    QualityIssueType,
    VerificationResult,
    VerificationStatus,
)
from synthera.enterprise.orchestration.orchestration_types import (
    SpecialistCapability,
    SpecialistPlugin,
)


class VerificationAgent(SpecialistPlugin):
    """Challenges mined conclusions, checks reproducibility, and verifies evidence integrity."""

    @property
    def capability(self) -> SpecialistCapability:
        return SpecialistCapability(
            name="VerificationAgent",
            description="Challenges mined conclusions, checks reproducibility, and verifies integrity",
            domain="MINING_VERIFICATION",
            version="1.0.0",
            input_artifacts=["enriched_findings", "evidence_references"],
            output_artifacts=["verification_results"],
        )

    def execute(self, inputs: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
        """Verify findings by challenging evidence and checking reproducibility.

        Args:
            inputs: 'enriched_findings' (dict) and 'evidence_references' (list of dicts).
            context: Execution context (tenant_id, job_id, finding_id).

        Returns:
            Dict with 'artifacts' (verification results) and 'metadata'.
        """
        try:
            enriched = inputs.get("enriched_findings", {})
            if not isinstance(enriched, dict):
                enriched = {}

            evidence_refs = inputs.get("evidence_references", [])
            if not isinstance(evidence_refs, list):
                evidence_refs = []

            tenant_id = context.get("tenant_id", "")
            job_id = context.get("job_id", "")
            finding_id = context.get("finding_id", enriched.get("finding_id", ""))

            verifications: list[dict] = []
            all_passed = True

            # Check 1: Evidence sufficiency
            supporting_count = _count_direction(evidence_refs, "SUPPORTING")
            contradicting_count = _count_direction(evidence_refs, "CONTRADICTING")
            total_evidence = len(evidence_refs)

            if total_evidence == 0:
                verifications.append(
                    _make_verification(
                        "finding",
                        finding_id,
                        VerificationStatus.FAILED,
                        "No evidence references found — findings are unsubstantiated",
                    ).to_dict()
                )
                all_passed = False
            elif supporting_count == 0:
                verifications.append(
                    _make_verification(
                        "finding",
                        finding_id,
                        VerificationStatus.FAILED,
                        "No supporting evidence found for findings",
                    ).to_dict()
                )
                all_passed = False
            elif supporting_count < 2:
                verifications.append(
                    _make_verification(
                        "finding",
                        finding_id,
                        VerificationStatus.CONDITIONAL_PASS,
                        f"Only {supporting_count} supporting evidence items — weak substantiation",
                    ).to_dict()
                )
            else:
                verifications.append(
                    _make_verification(
                        "finding",
                        finding_id,
                        VerificationStatus.PASSED,
                        f"{supporting_count} supporting items found",
                    ).to_dict()
                )

            # Check 2: Contradiction balance
            if contradicting_count > supporting_count:
                verifications.append(
                    _make_verification(
                        "finding",
                        finding_id,
                        VerificationStatus.FAILED,
                        f"More contradicting ({contradicting_count}) than supporting "
                        f"({supporting_count}) evidence",
                    ).to_dict()
                )
                all_passed = False
            elif contradicting_count > 0:
                verifications.append(
                    _make_verification(
                        "finding",
                        finding_id,
                        VerificationStatus.REQUIRES_REVIEW,
                        f"{contradicting_count} contradicting evidence items require review",
                    ).to_dict()
                )
            else:
                verifications.append(
                    _make_verification(
                        "finding",
                        finding_id,
                        VerificationStatus.PASSED,
                        "No contradicting evidence found",
                    ).to_dict()
                )

            # Check 3: Score thresholds
            priority_score = enriched.get("scores", {}).get("priority_score", 0)
            confidence_score = enriched.get("scores", {}).get("confidence_score", 0)

            if isinstance(priority_score, (int, float)) and priority_score < 0.3:
                verifications.append(
                    _make_verification(
                        "finding",
                        finding_id,
                        VerificationStatus.FAILED,
                        f"Priority score {priority_score:.2f} below threshold (0.3)",
                    ).to_dict()
                )
                all_passed = False
            elif isinstance(confidence_score, (int, float)) and confidence_score < 0.4:
                verifications.append(
                    _make_verification(
                        "finding",
                        finding_id,
                        VerificationStatus.REQUIRES_REVIEW,
                        f"Confidence score {confidence_score:.2f} below threshold (0.4)",
                    ).to_dict()
                )

            # Check 4: Reproducibility (provenance chain)
            provenance_intact = _check_provenance(evidence_refs)
            verifications.append(
                _make_verification(
                    "finding",
                    finding_id,
                    VerificationStatus.PASSED if provenance_intact else VerificationStatus.REQUIRES_REVIEW,
                    "Provenance chain intact" if provenance_intact
                    else "Some evidence references have incomplete provenance",
                    source_valid=provenance_intact,
                ).to_dict()
            )

            overall_status = VerificationStatus.PASSED if all_passed else VerificationStatus.CONDITIONAL_PASS
            if not all_passed and any(
                v.get("status") == "FAILED" for v in verifications
            ):
                overall_status = VerificationStatus.FAILED

            return {
                "artifacts": verifications,
                "metadata": {
                    "specialist": self.capability.name,
                    "domain": self.capability.domain,
                    "tenant_id": tenant_id,
                    "job_id": job_id,
                    "finding_id": finding_id,
                    "overall_status": overall_status.value,
                    "total_checks": len(verifications),
                    "checks_passed": sum(1 for v in verifications if v.get("status") == "PASSED"),
                    "checks_conditional": sum(1 for v in verifications if v.get("status") == "CONDITIONAL_PASS"),
                    "checks_review": sum(1 for v in verifications if v.get("status") == "REQUIRES_REVIEW"),
                    "checks_failed": sum(1 for v in verifications if v.get("status") == "FAILED"),
                },
            }
        except Exception:
            return {
                "artifacts": [],
                "metadata": {
                    "specialist": self.capability.name,
                    "domain": self.capability.domain,
                    "error": "Verification failed",
                },
            }


def _count_direction(refs: list[dict], direction: str) -> int:
    """Count evidence references matching a given direction."""
    return sum(
        1 for r in refs
        if isinstance(r, dict) and r.get("direction", "").upper() == direction.upper()
    )


def _make_verification(
    target_type: str,
    target_id: str,
    status: VerificationStatus,
    description: str,
    source_valid: bool = True,
) -> VerificationResult:
    """Create a VerificationResult with a descriptive quality issue."""
    issue = QualityIssue(
        issue_type=QualityIssueType.PROVENANCE_GAP if not source_valid else QualityIssueType.LOW_QUALITY_SOURCE,
        description=description,
        severity="WARNING" if status == VerificationStatus.CONDITIONAL_PASS else "ERROR",
        record_id=target_id,
        field_name=target_type,
    )
    return VerificationResult(
        target_type=target_type,
        target_id=target_id,
        status=status,
        issues_found=[issue],
        source_valid=source_valid,
    )


def _check_provenance(evidence_refs: list[dict]) -> bool:
    """Check that evidence references have adequate provenance chains."""
    if not evidence_refs:
        return False
    for ref in evidence_refs:
        if not isinstance(ref, dict):
            continue
        has_source = bool(
            ref.get("source_ref")
            or ref.get("source_ingestion_id")
            or ref.get("source_id")
        )
        if not has_source:
            return False
    return True
