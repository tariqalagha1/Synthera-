"""Discovery QA — Domain-level quality checks and structured handoffs.

Implements two upgrades from the Agency Agents integration:
  1. DomainQualityCheck — self-assessment after each discovery domain
  2. DiscoveryHandoff — structured handoff between domains

Enables domain-level retry: when a domain fails its self-check, only that
domain retries (not the entire DISCOVERY stage).

No architecture redesign. No schema modifications. No control plane changes.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


# ── Domain Quality Check ──

@dataclass
class DomainQualityCheck:
    """Self-assessment produced by a discovery domain after execution.

    Each domain evaluates its own output quality before handing off to
    the next domain. If self_assessment is NEEDS_RETRY, the domain
    retries in isolation without re-running upstream domains.
    """

    domain: str
    workflow_id: str

    # Output metrics
    artifacts_produced: int = 0
    artifacts_with_provenance: int = 0
    contradictions_found: int = 0
    negative_evidence_preserved: int = 0

    # Confidence distribution
    confidence_high: int = 0
    confidence_moderate: int = 0
    confidence_low: int = 0
    confidence_unknown: int = 0

    # Self-assessment
    self_assessment: str = "READY"  # READY, NEEDS_RETRY, DEGRADED, SKIPPED

    # Retry tracking
    retry_count: int = 0
    max_retries: int = 3

    # Issues (for NEEDS_RETRY or DEGRADED)
    issues: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    # Timestamps
    started_at: str = ""
    completed_at: str = ""

    @property
    def overall_confidence(self) -> float:
        """Compute overall confidence from distribution."""
        total = (self.confidence_high + self.confidence_moderate +
                 self.confidence_low + self.confidence_unknown)
        if total == 0:
            return 0.0
        weighted = (self.confidence_high * 1.0 + self.confidence_moderate * 0.65 +
                    self.confidence_low * 0.30 + self.confidence_unknown * 0.10)
        return round(weighted / total, 3)

    @property
    def provenance_coverage(self) -> float:
        """Fraction of artifacts with provenance tracking."""
        if self.artifacts_produced == 0:
            return 0.0
        return round(self.artifacts_with_provenance / self.artifacts_produced, 3)

    @property
    def should_retry(self) -> bool:
        """Should this domain be retried?"""
        return (self.self_assessment == "NEEDS_RETRY" and
                self.retry_count < self.max_retries)

    @property
    def is_acceptable(self) -> bool:
        """Is the domain output acceptable to proceed?"""
        return self.self_assessment in ("READY", "DEGRADED")

    def to_dict(self) -> dict[str, Any]:
        return {
            "domain": self.domain,
            "workflow_id": self.workflow_id,
            "artifacts_produced": self.artifacts_produced,
            "artifacts_with_provenance": self.artifacts_with_provenance,
            "provenance_coverage": self.provenance_coverage,
            "contradictions_found": self.contradictions_found,
            "negative_evidence_preserved": self.negative_evidence_preserved,
            "confidence_distribution": {
                "HIGH": self.confidence_high,
                "MODERATE": self.confidence_moderate,
                "LOW": self.confidence_low,
                "UNKNOWN": self.confidence_unknown,
            },
            "overall_confidence": self.overall_confidence,
            "self_assessment": self.self_assessment,
            "retry_count": self.retry_count,
            "issues": self.issues,
            "warnings": self.warnings,
            "should_retry": self.should_retry,
            "is_acceptable": self.is_acceptable,
        }


# ── Discovery Handoff ──

@dataclass
class DiscoveryHandoff:
    """Structured handoff between discovery domains or to the evidence review stage.

    Replaces implicit artifact-based communication with explicit handoff
    documents that carry context, quality self-checks, unresolved issues,
    and constraints for downstream consumers.

    Based on the Agency Agents NEXUS Handoff Template pattern.
    """

    handoff_id: str = ""
    workflow_id: str = ""

    # Source and target
    from_team: str = ""       # e.g., "LiteratureIntelligence"
    to_team: str = ""         # e.g., "EvidenceReview" or "MechanismDiscovery"
    stage: str = ""           # Current lifecycle stage

    # Task reference
    task_reference: str = ""  # e.g., "LIT-0042"
    status: str = ""          # COMPLETE, PARTIAL, BLOCKED

    # Deliverables produced
    deliverables: list[dict[str, Any]] = field(default_factory=list)
    # Each: {"artifact": "evidence_map.json", "hash": "sha256...", "record_count": 47}

    # Quality self-check
    quality_check: DomainQualityCheck | None = None

    # Unresolved issues carried forward
    issues_unresolved: list[str] = field(default_factory=list)
    # e.g., "3 evidence records missing source_uri — tagged with provenance: INCOMPLETE"

    # Constraints for downstream consumers
    constraints_for_next: list[str] = field(default_factory=list)
    # e.g., "Confidence on contradictions: LOW (0.31) — treat as hypothesis-generating"

    # Reference materials
    reference_artifacts: list[str] = field(default_factory=list)
    # Paths to artifacts the next team should read

    # Timestamps
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return {
            "handoff_id": self.handoff_id,
            "workflow_id": self.workflow_id,
            "from_team": self.from_team,
            "to_team": self.to_team,
            "stage": self.stage,
            "task_reference": self.task_reference,
            "status": self.status,
            "deliverables": self.deliverables,
            "quality_check": self.quality_check.to_dict() if self.quality_check else None,
            "issues_unresolved": self.issues_unresolved,
            "constraints_for_next": self.constraints_for_next,
            "reference_artifacts": self.reference_artifacts,
            "created_at": self.created_at,
        }


# ── Domain Quality Report (aggregate across all domains) ──

@dataclass
class DomainQualityReport:
    """Aggregate quality report across all discovery domains.

    Produced before the EVIDENCE_REVIEW stage. Summarizes which domains
    passed, which are degraded, and what the overall discovery health is.
    """

    workflow_id: str
    domain_checks: dict[str, DomainQualityCheck] = field(default_factory=dict)

    @property
    def all_acceptable(self) -> bool:
        """Are all domain outputs acceptable?"""
        return all(qc.is_acceptable for qc in self.domain_checks.values())

    @property
    def domains_needing_retry(self) -> list[str]:
        """Which domains need retry?"""
        return [d for d, qc in self.domain_checks.items() if qc.should_retry]

    @property
    def domains_degraded(self) -> list[str]:
        """Which domains produced degraded (but acceptable) output?"""
        return [d for d, qc in self.domain_checks.items()
                if qc.self_assessment == "DEGRADED"]

    @property
    def overall_confidence(self) -> float:
        """Average confidence across all domains."""
        if not self.domain_checks:
            return 0.0
        confs = [qc.overall_confidence for qc in self.domain_checks.values()]
        return round(sum(confs) / len(confs), 3)

    @property
    def total_artifacts(self) -> int:
        """Total artifacts produced across all domains."""
        return sum(qc.artifacts_produced for qc in self.domain_checks.values())

    @property
    def total_contradictions(self) -> int:
        """Total contradictions found across all domains."""
        return sum(qc.contradictions_found for qc in self.domain_checks.values())

    def add_check(self, check: DomainQualityCheck) -> None:
        """Add a domain quality check to the report."""
        self.domain_checks[check.domain] = check

    def to_dict(self) -> dict[str, Any]:
        return {
            "workflow_id": self.workflow_id,
            "all_acceptable": self.all_acceptable,
            "domains_needing_retry": self.domains_needing_retry,
            "domains_degraded": self.domains_degraded,
            "overall_confidence": self.overall_confidence,
            "total_artifacts": self.total_artifacts,
            "total_contradictions": self.total_contradictions,
            "domain_checks": {
                d: qc.to_dict() for d, qc in self.domain_checks.items()
            },
        }


# ── Helpers for building quality checks from domain output ──

def make_quality_check(
    workflow_id: str,
    domain: str,
    artifacts_produced: int,
    artifacts_with_provenance: int = -1,
    confidence_high: int = 0,
    confidence_moderate: int = 0,
    confidence_low: int = 0,
    confidence_unknown: int = 0,
    contradictions_found: int = 0,
    negative_evidence_preserved: int = 0,
    issues: list[str] | None = None,
    warnings: list[str] | None = None,
) -> DomainQualityCheck:
    """Factory for DomainQualityCheck with sensible defaults.

    Auto-determines self_assessment based on provenance coverage:
      - < 50% provenance → NEEDS_RETRY
      - < 80% provenance → DEGRADED
      - >= 80% provenance → READY
      - 0 artifacts → SKIPPED
    """
    if artifacts_with_provenance < 0:
        artifacts_with_provenance = artifacts_produced

    if artifacts_produced == 0:
        assessment = "SKIPPED"
    elif artifacts_with_provenance < artifacts_produced * 0.5:
        assessment = "NEEDS_RETRY"
    elif artifacts_with_provenance < artifacts_produced * 0.8:
        assessment = "DEGRADED"
    else:
        assessment = "READY"

    return DomainQualityCheck(
        domain=domain,
        workflow_id=workflow_id,
        artifacts_produced=artifacts_produced,
        artifacts_with_provenance=artifacts_with_provenance,
        contradictions_found=contradictions_found,
        negative_evidence_preserved=negative_evidence_preserved,
        confidence_high=confidence_high,
        confidence_moderate=confidence_moderate,
        confidence_low=confidence_low,
        confidence_unknown=confidence_unknown,
        self_assessment=assessment,
        issues=issues or [],
        warnings=warnings or [],
        started_at=datetime.now(timezone.utc).isoformat(),
        completed_at=datetime.now(timezone.utc).isoformat(),
    )
