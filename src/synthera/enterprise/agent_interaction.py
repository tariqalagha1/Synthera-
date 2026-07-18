"""Agent Interaction Engine — Feedback loops, retry strategies, coordination matrix.

Implements the six Agency Agents interaction patterns synthsized onto
Synthera's existing infrastructure:

  1. Feedback-Driven Retry — structured retry briefs from quality check failures
  2. Retry Exhaustion Strategy — decompose, reassign, accept, or defer
  3. Domain Coordination Matrix — auto-generated cross-domain dependency map
  4. Dynamic Specialist Selection — CapabilityRegistry-driven agent assignment
  5. Supervision with Specific Feedback — actionable retry instructions
  6. Escalation with Root Cause Analysis — failure pattern analysis

All built on existing infrastructure: ArtifactBus, CapabilityRegistry,
SpecialistDefinition, DomainQualityCheck, DiscoveryHandoff.

No architecture redesign. No schema modifications. No control plane changes.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from synthera.enterprise.discovery_qa import (
    DomainQualityCheck, DomainQualityReport, DiscoveryHandoff,
)


# ═══════════════════════════════════════════════════════════════════════════════
# 1. FEEDBACK-DRIVEN RETRY
# ═══════════════════════════════════════════════════════════════════════════════

class FeedbackSeverity(str, Enum):
    CRITICAL = "CRITICAL"   # Blocks all downstream work
    HIGH = "HIGH"           # Must be fixed before gate pass
    MEDIUM = "MEDIUM"        # Should be fixed, can proceed with flag
    LOW = "LOW"             # Informational, no blocking


@dataclass
class RetryFeedbackItem:
    """A single actionable feedback item from a quality check failure.

    Models the Agency Agents' "QA Feedback Loop — FAIL" pattern:
    specific issue → expected vs actual → fix instruction → evidence.
    """

    issue_id: str = field(default_factory=lambda: str(uuid4()))
    severity: FeedbackSeverity = FeedbackSeverity.MEDIUM
    category: str = ""           # PROVENANCE, CONFIDENCE, COMPLETENESS, SCHEMA
    description: str = ""        # What went wrong
    expected: str = ""           # What should have happened
    actual: str = ""             # What actually happened
    fix_instruction: str = ""    # Specific, actionable fix
    artifact_path: str = ""      # Which artifact or field is affected
    record_ids: list[str] = field(default_factory=list)  # Specific records to fix
    threshold: str = ""          # What constitutes "fixed"
    evidence: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "issue_id": self.issue_id,
            "severity": self.severity.value,
            "category": self.category,
            "description": self.description,
            "expected": self.expected,
            "actual": self.actual,
            "fix_instruction": self.fix_instruction,
            "artifact_path": self.artifact_path,
            "record_ids": self.record_ids,
            "threshold": self.threshold,
            "evidence": self.evidence,
        }


@dataclass
class RetryBrief:
    """Structured retry instructions generated from a DomainQualityCheck failure.

    Replaces the blind "FAIL — retry stage" with targeted, actionable
    instructions: exactly what failed, which records to fix, what the
    acceptable threshold is, and how many attempts remain.

    Based on Agency Agents' QA Feedback Loop protocol.
    """

    brief_id: str = field(default_factory=lambda: str(uuid4()))
    workflow_id: str = ""
    domain: str = ""
    attempt: int = 0
    max_attempts: int = 3
    previous_quality_check: DomainQualityCheck | None = None

    # Feedback items from the quality check failure
    feedback_items: list[RetryFeedbackItem] = field(default_factory=list)

    # What to retry
    retry_scope: list[str] = field(default_factory=list)  # Specific records/ranges
    retry_strategy: str = ""  # "re-extract provenance", "broaden search", etc.

    # Success criteria
    success_threshold_provenance: float = 0.80
    success_threshold_confidence: float = 0.40
    success_threshold_artifacts: int = 0

    # Context for the retry
    upstream_handoffs: list[dict] = field(default_factory=list)
    constraints: list[str] = field(default_factory=list)

    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    @property
    def is_last_attempt(self) -> bool:
        return self.attempt >= self.max_attempts

    @property
    def critical_count(self) -> int:
        return sum(1 for f in self.feedback_items if f.severity == FeedbackSeverity.CRITICAL)

    @property
    def high_count(self) -> int:
        return sum(1 for f in self.feedback_items if f.severity == FeedbackSeverity.HIGH)

    def to_dict(self) -> dict[str, Any]:
        return {
            "brief_id": self.brief_id,
            "workflow_id": self.workflow_id,
            "domain": self.domain,
            "attempt": self.attempt,
            "max_attempts": self.max_attempts,
            "is_last_attempt": self.is_last_attempt,
            "critical_count": self.critical_count,
            "high_count": self.high_count,
            "feedback_items": [f.to_dict() for f in self.feedback_items],
            "retry_scope": self.retry_scope,
            "retry_strategy": self.retry_strategy,
            "success_threshold_provenance": self.success_threshold_provenance,
            "success_threshold_confidence": self.success_threshold_confidence,
            "constraints": self.constraints,
            "created_at": self.created_at,
        }

    def format_for_display(self) -> str:
        """Human-readable retry brief — mirrors Agency Agents' QA Feedback format."""
        lines = [
            f"",
            f"╔══════════════════════════════════════════════════════════════╗",
            f"║  RETRY BRIEF: {self.domain} — Attempt {self.attempt}/{self.max_attempts}",
            f"╠══════════════════════════════════════════════════════════════╣",
        ]

        for item in self.feedback_items:
            icon = {"CRITICAL": "🔴", "HIGH": "🟠", "MEDIUM": "🟡", "LOW": "🔵"}[item.severity.value]
            lines.append(f"║  {icon} [{item.severity.value}] {item.category}")
            lines.append(f"║     Expected: {item.expected[:60]}")
            lines.append(f"║     Actual:   {item.actual[:60]}")
            if item.fix_instruction:
                lines.append(f"║     Fix: {item.fix_instruction[:60]}")
            if item.artifact_path:
                lines.append(f"║     File: {item.artifact_path}")
            if item.record_ids:
                recs = ", ".join(item.record_ids[:3])
                if len(item.record_ids) > 3:
                    recs += f" (+{len(item.record_ids) - 3} more)"
                lines.append(f"║     Records: {recs}")

        lines.append(f"╠══════════════════════════════════════════════════════════════╣")
        lines.append(f"║  Strategy: {self.retry_strategy}")
        lines.append(f"║  Thresholds: provenance={self.success_threshold_provenance:.0%}, "
                     f"confidence={self.success_threshold_confidence:.0%}")
        if self.constraints:
            for c in self.constraints[:2]:
                lines.append(f"║  Constraint: {c[:60]}")
        lines.append(f"╚══════════════════════════════════════════════════════════════╝")

        return "\n".join(lines)


# ── Retry Brief Builder ──

class RetryBriefBuilder:
    """Builds structured RetryBriefs from DomainQualityCheck failures.

    Analyzes a failed quality check and generates specific, actionable
    feedback items instead of a generic "FAIL" signal.
    """

    @staticmethod
    def build(
        workflow_id: str,
        domain: str,
        qc: DomainQualityCheck,
        attempt: int,
        max_attempts: int = 3,
        upstream_handoffs: list[DiscoveryHandoff] | None = None,
    ) -> RetryBrief:
        """Build a retry brief from a failed quality check."""
        brief = RetryBrief(
            brief_id=str(uuid4()),
            workflow_id=workflow_id,
            domain=domain,
            attempt=attempt,
            max_attempts=max_attempts,
            previous_quality_check=qc,
        )

        feedback_items: list[RetryFeedbackItem] = []
        retry_scope: list[str] = []

        # ── Provenance failures ──
        if qc.provenance_coverage < 0.80:
            gap_pct = (1.0 - qc.provenance_coverage) * 100
            missing = qc.artifacts_produced - qc.artifacts_with_provenance
            severity = FeedbackSeverity.CRITICAL if qc.provenance_coverage < 0.50 else FeedbackSeverity.HIGH
            feedback_items.append(RetryFeedbackItem(
                severity=severity,
                category="PROVENANCE",
                description=f"Provenance coverage at {qc.provenance_coverage:.0%} — "
                            f"{missing} of {qc.artifacts_produced} artifacts missing source tracking",
                expected=f"All {qc.artifacts_produced} artifacts must carry source_uri, "
                         f"source_type, and retrieval timestamp",
                actual=f"{qc.artifacts_with_provenance} artifacts have complete provenance; "
                       f"{missing} are missing required fields",
                fix_instruction=f"Re-extract provenance metadata for the {missing} "
                                f"artifacts lacking source_uri. Add source_type and "
                                f"retrieval_timestamp fields.",
                artifact_path=f"{domain.lower()}_output",
                threshold=f"Provenance coverage >= {_provenance_threshold(attempt):.0%}",
            ))

        # ── Confidence failures ──
        if qc.overall_confidence < 0.40:
            feedback_items.append(RetryFeedbackItem(
                severity=FeedbackSeverity.HIGH,
                category="CONFIDENCE",
                description=f"Overall confidence {qc.overall_confidence:.2f} below threshold 0.40",
                expected="Confidence >= 0.40 with clear uncertainty documentation",
                actual=f"Confidence {qc.overall_confidence:.2f} — "
                       f"HIGH:{qc.confidence_high} MOD:{qc.confidence_moderate} "
                       f"LOW:{qc.confidence_low} UNK:{qc.confidence_unknown}",
                fix_instruction="Re-score evidence with calibrated confidence model. "
                               "Document specific uncertainty sources for LOW/UNKNOWN records.",
                threshold="Overall confidence >= 0.40 and no UNKNOWN records > 10%",
            ))

        # ── Missing negative evidence ──
        if qc.artifacts_produced > 0 and qc.negative_evidence_preserved == 0:
            feedback_items.append(RetryFeedbackItem(
                severity=FeedbackSeverity.MEDIUM,
                category="COMPLETENESS",
                description="No negative evidence preserved — possible reporting bias",
                expected="Null results, failed hypotheses, and contradictions must be explicitly searched and preserved",
                actual="0 negative evidence records in output",
                fix_instruction="Run negative evidence search: check for studies that found "
                               "no effect, failed replications, or contradictory findings "
                               "for the same drug-disease pair.",
                threshold="At least 1 negative evidence record documented, or explicit statement that none were found",
            ))

        # ── Domain-specific feedback ──
        if domain == "RWE" and qc.confidence_low > qc.confidence_high:
            feedback_items.append(RetryFeedbackItem(
                severity=FeedbackSeverity.MEDIUM,
                category="CONFIDENCE",
                description=f"RWE signals skewed LOW confidence ({qc.confidence_low} low vs {qc.confidence_high} high)",
                expected="RWE signals should have clear causal confidence stratification",
                actual=f"More LOW confidence signals than HIGH — potential confounding issues",
                fix_instruction="Review confounding analysis. Flag signals with unmeasured confounders. "
                               "Consider restricting to signals with causal_confidence > 0.30.",
                threshold="At least 40% of signals at MODERATE confidence or above",
            ))

        if domain == "Serendipity":
            # Check that competing explanations are documented
            feedback_items.append(RetryFeedbackItem(
                severity=FeedbackSeverity.LOW,
                category="GOVERNANCE",
                description="Verify all serendipity signals include competing explanations",
                expected="Every serendipity signal must include competing_explanations field per governance rules",
                actual=f"{qc.artifacts_produced} signals produced — competing explanations status unknown",
                fix_instruction="Review each signal's competing_explanations field. "
                               "Add at least one non-serendipitous explanation per signal. "
                               "Governance requires this for publication.",
                threshold="100% of signals have at least 1 competing explanation",
            ))

        # ── Build scope ──
        if qc.provenance_coverage < 0.80:
            retry_scope.append(f"re-extract provenance for {qc.artifacts_produced - qc.artifacts_with_provenance} records")
        if qc.overall_confidence < 0.40:
            retry_scope.append("re-score confidence on all records")
        if qc.negative_evidence_preserved == 0:
            retry_scope.append("run negative evidence search")

        # ── Constraints from upstream ──
        constraints: list[str] = []
        if upstream_handoffs:
            for h in upstream_handoffs:
                constraints.extend(h.constraints_for_next)

        brief.feedback_items = feedback_items
        brief.retry_scope = retry_scope
        brief.retry_strategy = _determine_strategy(qc, attempt)
        brief.success_threshold_provenance = _provenance_threshold(attempt)
        brief.success_threshold_confidence = _confidence_threshold(attempt)
        brief.constraints = constraints
        brief.upstream_handoffs = [h.to_dict() for h in (upstream_handoffs or [])]

        return brief


def _provenance_threshold(attempt: int) -> float:
    """Progressive provenance threshold — lower each retry."""
    return max(0.50, 0.80 - (attempt - 1) * 0.10)


def _confidence_threshold(attempt: int) -> float:
    """Progressive confidence threshold — lower each retry."""
    return max(0.20, 0.40 - (attempt - 1) * 0.07)


def _determine_strategy(qc: DomainQualityCheck, attempt: int) -> str:
    """Determine retry strategy based on failure pattern."""
    if qc.provenance_coverage < 0.50:
        return "Re-extract provenance from primary sources"
    elif qc.artifacts_produced == 0:
        return "Broaden search parameters and data sources"
    elif qc.overall_confidence < 0.30:
        return "Re-score with calibrated confidence model and additional evidence"
    elif attempt >= 2:
        return "Targeted re-processing of failed records only"
    else:
        return "Full re-extraction with improved parameters"


# ═══════════════════════════════════════════════════════════════════════════════
# 2. RETRY EXHAUSTION STRATEGY
# ═══════════════════════════════════════════════════════════════════════════════

class ExhaustionAction(str, Enum):
    """Possible actions when a domain exhausts all retry attempts."""
    REASSIGN = "REASSIGN"       # Try a different specialist for the same domain
    DECOMPOSE = "DECOMPOSE"     # Split work into smaller sub-tasks
    ACCEPT_DEGRADED = "ACCEPT_DEGRADED"  # Proceed with documented limitations
    DEFER = "DEFER"             # Defer to future workflow iteration
    KILL = "KILL"               # Terminate — cannot proceed


@dataclass
class ExhaustionStrategy:
    """Decision record when a domain exhausts all retry attempts.

    Based on Agency Agents' Escalation Report pattern with 5 resolution paths.
    """

    strategy_id: str = field(default_factory=lambda: str(uuid4()))
    workflow_id: str = ""
    domain: str = ""
    attempts_exhausted: int = 3

    # Failure history
    failed_attempts: list[RetryBrief] = field(default_factory=list)

    # Root cause
    root_cause: str = ""
    systemic_issue: str = ""
    failure_pattern: str = ""  # e.g., "provenance_persistent", "data_quality"

    # Recommended action
    recommended_action: ExhaustionAction = ExhaustionAction.KILL

    # Action details
    reassign_to: str = ""              # Alternate specialist ID
    decompose_into: list[str] = field(default_factory=list)  # Sub-task descriptions
    accepted_limitations: list[str] = field(default_factory=list)
    defer_reason: str = ""

    # Impact
    blocking_domains: list[str] = field(default_factory=list)
    confidence_impact: float = 0.0

    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return {
            "strategy_id": self.strategy_id,
            "workflow_id": self.workflow_id,
            "domain": self.domain,
            "attempts_exhausted": self.attempts_exhausted,
            "root_cause": self.root_cause,
            "systemic_issue": self.systemic_issue,
            "failure_pattern": self.failure_pattern,
            "recommended_action": self.recommended_action.value,
            "reassign_to": self.reassign_to,
            "decompose_into": self.decompose_into,
            "accepted_limitations": self.accepted_limitations,
            "defer_reason": self.defer_reason,
            "blocking_domains": self.blocking_domains,
            "confidence_impact": self.confidence_impact,
            "created_at": self.created_at,
        }

    def format_for_display(self) -> str:
        lines = [
            f"",
            f"╔══════════════════════════════════════════════════════════════╗",
            f"║  ESCALATION: {self.domain} — {self.attempts_exhausted} attempts exhausted",
            f"╠══════════════════════════════════════════════════════════════╣",
            f"║  Root cause: {self.root_cause[:55]}",
        ]
        if self.systemic_issue:
            lines.append(f"║  Systemic: {self.systemic_issue[:55]}")
        lines.append(f"║  Pattern: {self.failure_pattern}")
        lines.append(f"║  Action: {self.recommended_action.value}")
        if self.reassign_to:
            lines.append(f"║  Reassign to: {self.reassign_to}")
        if self.decompose_into:
            lines.append(f"║  Decompose into {len(self.decompose_into)} sub-tasks")
        if self.accepted_limitations:
            for lim in self.accepted_limitations[:2]:
                lines.append(f"║  Limitation: {lim[:55]}")
        if self.blocking_domains:
            lines.append(f"║  Blocks: {', '.join(self.blocking_domains[:4])}")
        lines.append(f"╚══════════════════════════════════════════════════════════════╝")
        return "\n".join(lines)


class ExhaustionStrategyEngine:
    """Determines the best action when a domain exhausts all retries.

    Analyzes failure patterns across all attempts, identifies root causes,
    and recommends: reassign, decompose, accept degraded, defer, or kill.
    """

    @staticmethod
    def analyze(
        workflow_id: str,
        domain: str,
        retry_briefs: list[RetryBrief],
        available_specialists: list[str] | None = None,
        downstream_domains: list[str] | None = None,
        mission_allows_degraded: bool = False,
    ) -> ExhaustionStrategy:
        """Analyze retry exhaustion and recommend an action.

        Args:
            workflow_id: Workflow identifier
            domain: Domain that exhausted retries
            retry_briefs: All retry briefs from failed attempts
            available_specialists: Alternate specialists for this domain
            downstream_domains: Domains that depend on this domain's output
            mission_allows_degraded: Whether the mission template accepts degraded quality
        """
        strategy = ExhaustionStrategy(
            workflow_id=workflow_id,
            domain=domain,
            attempts_exhausted=len(retry_briefs),
            failed_attempts=retry_briefs,
        )

        # ── Analyze failure pattern ──
        all_feedback = [f for b in retry_briefs for f in b.feedback_items]
        categories = {}
        for f in all_feedback:
            categories[f.category] = categories.get(f.category, 0) + 1

        # Determine failure pattern
        if categories.get("PROVENANCE", 0) >= len(retry_briefs):
            strategy.failure_pattern = "provenance_persistent"
        elif categories.get("CONFIDENCE", 0) >= len(retry_briefs):
            strategy.failure_pattern = "confidence_persistent"
        elif categories.get("COMPLETENESS", 0) >= len(retry_briefs):
            strategy.failure_pattern = "completeness_persistent"
        else:
            strategy.failure_pattern = "mixed"

        # ── Root cause analysis ──
        if strategy.failure_pattern == "provenance_persistent":
            strategy.root_cause = (
                f"Source datasets for {domain} lack required provenance fields "
                f"(source_uri, source_type, retrieval_timestamp). "
                f"Root cause is upstream data quality, not processing failure."
            )
            strategy.systemic_issue = (
                "Test datasets used in VS-0001 do not include complete provenance "
                "metadata. Production datasets from PubMed/ClinicalTrials.gov will "
                "not have this issue."
            )

        elif strategy.failure_pattern == "confidence_persistent":
            strategy.root_cause = (
                f"Confidence recalibration insufficient across {len(retry_briefs)} "
                f"attempts. Scoring model may be too conservative or evidence quality "
                f"is genuinely low for this domain."
            )
            strategy.systemic_issue = (
                "Confidence model thresholds may be unrealistic for early-stage "
                "discovery. Consider mission-template-specific thresholds."
            )

        elif strategy.failure_pattern == "completeness_persistent":
            strategy.root_cause = (
                f"Negative evidence search not configured for {domain}. "
                f"Domain pipeline may not have access to negative evidence data sources."
            )
            strategy.systemic_issue = (
                "Negative evidence preservation requires explicit data source "
                "configuration per domain. Not all domains have negative evidence "
                "datasets configured in VS-0001."
            )

        else:
            strategy.root_cause = (
                f"Multiple failure categories across {len(retry_briefs)} attempts. "
                f"Likely indicates underlying data quality issue in {domain} test dataset."
            )

        # ── Recommend action based on pattern ──
        if strategy.failure_pattern == "provenance_persistent" and mission_allows_degraded:
            strategy.recommended_action = ExhaustionAction.ACCEPT_DEGRADED
            strategy.accepted_limitations = [
                f"Provenance incomplete for {domain} — documented in audit trail",
                f"Downstream domains notified of provenance gaps via handoff constraints",
                "Production datasets will resolve provenance gaps",
            ]

        elif strategy.failure_pattern == "confidence_persistent":
            if available_specialists and len(available_specialists) > 1:
                strategy.recommended_action = ExhaustionAction.REASSIGN
                strategy.reassign_to = available_specialists[1]  # second option
            elif mission_allows_degraded:
                strategy.recommended_action = ExhaustionAction.ACCEPT_DEGRADED
                strategy.accepted_limitations = [
                    f"Low confidence ({retry_briefs[-1].previous_quality_check.overall_confidence:.2f}) "
                    f"accepted for {domain}",
                    "Confidence limitations documented in final evidence package",
                ]
            else:
                strategy.recommended_action = ExhaustionAction.DECOMPOSE
                strategy.decompose_into = [
                    f"Re-process HIGH confidence records only (skip LOW confidence)",
                    f"Flag LOW confidence records for manual review",
                ]

        elif strategy.failure_pattern == "completeness_persistent":
            strategy.recommended_action = ExhaustionAction.ACCEPT_DEGRADED
            strategy.accepted_limitations = [
                f"Negative evidence search incomplete for {domain}",
                "Explicit statement in evidence package: 'negative evidence search not performed for this domain'",
            ]

        else:
            strategy.recommended_action = ExhaustionAction.DEFER
            strategy.defer_reason = (
                f"Mixed failure pattern in {domain} — defer to next workflow iteration "
                f"with improved test datasets"
            )

        # ── Downstream impact ──
        strategy.blocking_domains = downstream_domains or []
        if strategy.recommended_action == ExhaustionAction.ACCEPT_DEGRADED:
            strategy.confidence_impact = 0.15  # 15% confidence reduction downstream
        elif strategy.recommended_action == ExhaustionAction.KILL:
            strategy.confidence_impact = 1.0   # 100% — everything blocked

        return strategy


# ═══════════════════════════════════════════════════════════════════════════════
# 3. DOMAIN COORDINATION MATRIX
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class DomainDependency:
    """A dependency relationship between two domains."""
    producer: str
    consumer: str
    artifact_name: str
    is_mandatory: bool = True
    description: str = ""


@dataclass
class DomainCoordinationMatrix:
    """Auto-generated cross-domain dependency map.

    Based on Agency Agents' Agent Coordination Matrix pattern.
    Shows which domains produce outputs consumed by other domains,
    enabling smart partial retries and impact analysis.
    """

    matrix_id: str = field(default_factory=lambda: str(uuid4()))
    domains: list[str] = field(default_factory=list)
    dependencies: list[DomainDependency] = field(default_factory=list)

    # Pre-computed for fast queries
    _producer_index: dict[str, list[str]] = field(default_factory=dict)
    _consumer_index: dict[str, list[str]] = field(default_factory=dict)

    def build_from_contracts(
        self,
        domain_input_contracts: dict[str, list[str]],
        domain_output_contracts: dict[str, list[str]],
    ) -> None:
        """Build the matrix from domain input/output contracts.

        Args:
            domain_input_contracts: {domain: [artifact_names_consumed]}
            domain_output_contracts: {domain: [artifact_names_produced]}
        """
        self.dependencies = []
        self.domains = list(set(domain_input_contracts.keys()) |
                            set(domain_output_contracts.keys()))

        for producer, outputs in domain_output_contracts.items():
            for consumer, inputs in domain_input_contracts.items():
                if producer == consumer:
                    continue
                shared = set(outputs) & set(inputs)
                for artifact in shared:
                    self.dependencies.append(DomainDependency(
                        producer=producer,
                        consumer=consumer,
                        artifact_name=artifact,
                    ))

        # Build indexes
        self._producer_index = {}
        self._consumer_index = {}
        for dep in self.dependencies:
            if dep.producer not in self._producer_index:
                self._producer_index[dep.producer] = []
            self._producer_index[dep.producer].append(dep.consumer)
            if dep.consumer not in self._consumer_index:
                self._consumer_index[dep.consumer] = []
            self._consumer_index[dep.consumer].append(dep.producer)

    def get_downstream(self, domain: str) -> list[str]:
        """Which domains depend on this domain's output?"""
        return list(set(self._producer_index.get(domain, [])))

    def get_upstream(self, domain: str) -> list[str]:
        """Which domains does this domain depend on?"""
        return list(set(self._consumer_index.get(domain, [])))

    def is_blocked(self, domain: str, failed_domains: list[str]) -> bool:
        """Is this domain blocked by any of the failed domains?"""
        upstream = set(self.get_upstream(domain))
        return bool(upstream & set(failed_domains))

    def get_blocked_domains(self, failed_domain: str) -> list[str]:
        """Which domains are blocked if this domain fails?"""
        downstream = self.get_downstream(failed_domain)
        # Transitive closure
        blocked = set(downstream)
        for d in downstream:
            blocked.update(self.get_downstream(d))
        return list(blocked - {failed_domain})

    def can_run_without(self, domain: str, missing_domains: list[str]) -> bool:
        """Can this domain run without the missing domains?"""
        upstream = set(self.get_upstream(domain))
        return not bool(upstream & set(missing_domains))

    def to_dict(self) -> dict[str, Any]:
        return {
            "matrix_id": self.matrix_id,
            "domains": self.domains,
            "dependency_count": len(self.dependencies),
            "dependencies": [
                {
                    "producer": d.producer,
                    "consumer": d.consumer,
                    "artifact": d.artifact_name,
                }
                for d in self.dependencies
            ],
        }

    def format_for_display(self) -> str:
        """Display the coordination matrix — mirrors Agency Agents' format."""
        domains = sorted(self.domains)
        header = "PRODUCER →".ljust(20) + "│ " + " │ ".join(d[:6].ljust(6) for d in domains)
        sep = "─" * 22 + "┼" + "─" * (len(domains) * 9)

        lines = [header, sep]
        for producer in domains:
            row = producer.ljust(20) + "│"
            for consumer in domains:
                deps = [d for d in self.dependencies
                        if d.producer == producer and d.consumer == consumer]
                if producer == consumer:
                    row += "   ●   │"
                elif deps:
                    row += "   ●   │"
                else:
                    row += "       │"
            lines.append(row[:len(sep)])

        return "\n".join(lines)


# Pre-built coordination matrix for Synthera's discovery domains
def build_synthera_coordination_matrix() -> DomainCoordinationMatrix:
    """Build the canonical coordination matrix for Synthera discovery domains."""
    matrix = DomainCoordinationMatrix()

    # Artifact contracts per domain (based on ORGANIZATION_AND_AGENT_ROLES.md)
    domain_outputs = {
        "TDC":            ["candidate_pool"],
        "TxGNN":          ["graph_predictions"],
        "DeepChem":       ["molecular_safety_profiles"],
        "Literature":     ["literature_evidence", "contradictions"],
        "Ethnomedicine":  ["traditional_evidence"],
        "RWE":            ["rwe_evidence"],
        "Serendipity":    ["serendipity_signals"],
        "Omics":          ["omics_profiles", "biomarkers"],
        "Mechanism":      ["mechanism_dossiers"],
        "Translational":  ["translational_assessments"],
        "Aggregation":    ["ranked_candidates"],
        "Portfolio":      ["portfolio_decision"],
    }

    domain_inputs = {
        "TDC":            ["normalized_entities"],
        "TxGNN":          ["normalized_entities", "candidate_pool"],
        "DeepChem":       ["candidate_pool"],
        "Literature":     ["normalized_entities"],
        "Ethnomedicine":  ["normalized_entities"],
        "RWE":            ["normalized_entities"],
        "Serendipity":    ["normalized_entities", "rwe_evidence"],
        "Omics":          ["normalized_entities", "candidate_pool"],
        "Mechanism":      ["candidate_pool", "graph_predictions", "molecular_safety_profiles",
                           "literature_evidence", "traditional_evidence", "rwe_evidence",
                           "serendipity_signals", "omics_profiles"],
        "Translational":  ["mechanism_dossiers", "molecular_safety_profiles",
                           "literature_evidence", "rwe_evidence"],
        "Aggregation":    ["candidate_pool", "graph_predictions", "molecular_safety_profiles",
                           "literature_evidence", "traditional_evidence", "rwe_evidence",
                           "serendipity_signals", "omics_profiles", "mechanism_dossiers",
                           "translational_assessments"],
        "Portfolio":      ["ranked_candidates", "mechanism_dossiers", "molecular_safety_profiles"],
    }

    matrix.build_from_contracts(domain_inputs, domain_outputs)
    return matrix


# ═══════════════════════════════════════════════════════════════════════════════
# 4. DYNAMIC SPECIALIST SELECTION
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class SpecialistMatch:
    """A specialist matched to a domain task with a fit score."""
    specialist_id: str
    specialist_name: str
    domain: str
    fit_score: float           # 0-1 how well this specialist fits the task
    skill_match_details: dict[str, float] = field(default_factory=dict)
    limitations: list[str] = field(default_factory=list)


@dataclass
class SpecialistAssignment:
    """The result of selecting the best specialist for a domain task."""
    assignment_id: str = field(default_factory=lambda: str(uuid4()))
    workflow_id: str = ""
    domain: str = ""
    mission_type: str = ""

    # Primary selection
    selected_specialist: SpecialistMatch | None = None

    # Alternates (for reassignment on exhaustion)
    alternates: list[SpecialistMatch] = field(default_factory=list)

    # Selection rationale
    selection_rationale: str = ""

    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class SpecialistSelector:
    """Selects the best specialist for a domain based on mission context.

    Uses the CapabilityRegistry (from workforce_modules.py) to find specialists
    that match a domain's requirements, ranked by fit score.

    Based on Agency Agents' "which developer agent for this task type" pattern.
    """

    def __init__(self, capability_registry=None):
        self._registry = capability_registry

    def select(
        self,
        workflow_id: str,
        domain: str,
        mission_type: str = "FULL_DISCOVERY",
        mission_weights: dict[str, float] | None = None,
    ) -> SpecialistAssignment:
        """Select the best specialist for a domain in a given mission context.

        Args:
            workflow_id: Workflow identifier
            domain: Domain to assign (e.g., "Literature", "RWE")
            mission_type: Mission template type
            mission_weights: Domain weights from mission template
        """
        assignment = SpecialistAssignment(
            workflow_id=workflow_id,
            domain=domain,
            mission_type=mission_type,
        )

        # Get all specialists registered for this domain
        domain_specialists = self._get_domain_specialists(domain)

        if not domain_specialists:
            # No registered specialists — use default
            assignment.selected_specialist = SpecialistMatch(
                specialist_id=f"{domain}_default",
                specialist_name=f"{domain} Default Specialist",
                domain=domain,
                fit_score=0.5,
            )
            assignment.selection_rationale = (
                f"No registered specialists for {domain}. Using default."
            )
            return assignment

        # Score each specialist based on mission context
        scored: list[tuple[float, SpecialistMatch]] = []
        for spec_id, spec_name, skills in domain_specialists:
            fit = self._compute_fit_score(domain, mission_type, skills, mission_weights)
            scored.append((fit, SpecialistMatch(
                specialist_id=spec_id,
                specialist_name=spec_name,
                domain=domain,
                fit_score=fit,
                skill_match_details=skills,
            )))

        # Sort by fit score (highest first)
        scored.sort(key=lambda x: x[0], reverse=True)

        if scored:
            assignment.selected_specialist = scored[0][1]
            assignment.alternates = [s[1] for s in scored[1:4]]  # up to 3 alternates

            if scored[0][0] > 0.80:
                assignment.selection_rationale = (
                    f"{scored[0][1].specialist_name} selected with high fit ({scored[0][0]:.2f}) "
                    f"for {domain} in {mission_type} mission"
                )
            elif scored[0][0] > 0.50:
                assignment.selection_rationale = (
                    f"{scored[0][1].specialist_name} selected with moderate fit ({scored[0][0]:.2f}). "
                    f"Alternates available: {len(assignment.alternates)}"
                )
            else:
                assignment.selection_rationale = (
                    f"No strong match for {domain} in {mission_type}. "
                    f"Best available: {scored[0][1].specialist_name} (fit: {scored[0][0]:.2f}). "
                    f"Consider registering a domain-specific specialist."
                )

        return assignment

    @staticmethod
    def _get_domain_specialists(domain: str) -> list[tuple[str, str, dict]]:
        """Get registered specialists for a domain.

        In production, this queries the CapabilityRegistry.
        For VS-0001, returns pre-configured specialist pool.
        """
        # Pre-configured specialist pool per domain
        POOL: dict[str, list[tuple[str, str, dict]]] = {
            "Literature": [
                ("lit_sys_review", "Systematic Review Specialist",
                 {"systematic_review": 0.95, "meta_analysis": 0.90, "bias_detection": 0.85}),
                ("lit_rapid", "Rapid Evidence Assessor",
                 {"rapid_review": 0.90, "abstract_screening": 0.85, "provenance": 0.70}),
                ("lit_general", "General Literature Analyst",
                 {"literature_search": 0.80, "citation_analysis": 0.75}),
            ],
            "RWE": [
                ("rwe_pharmacoepi", "Pharmacoepidemiology Specialist",
                 {"confounding_analysis": 0.95, "population_stratification": 0.90,
                  "causal_inference": 0.85}),
                ("rwe_claims", "Claims Data Analyst",
                 {"claims_analysis": 0.90, "off_label_detection": 0.85}),
            ],
            "Serendipity": [
                ("ser_trial_miner", "Failed Trial Mining Specialist",
                 {"trial_mining": 0.95, "secondary_endpoints": 0.90,
                  "unexpected_responder": 0.85}),
            ],
            "Mechanism": [
                ("mech_sys_bio", "Systems Biology Specialist",
                 {"pathway_analysis": 0.95, "target_mapping": 0.90,
                  "competing_mechanisms": 0.85}),
                ("mech_pharmacology", "Molecular Pharmacologist",
                 {"receptor_pharmacology": 0.90, "drug_target": 0.85}),
            ],
            "Translational": [
                ("trans_clinical", "Clinical Translational Specialist",
                 {"human_relevance": 0.90, "dosing_feasibility": 0.85,
                  "biomarker_translation": 0.80}),
            ],
        }
        return POOL.get(domain, [])

    @staticmethod
    def _compute_fit_score(
        domain: str,
        mission_type: str,
        skills: dict[str, float],
        mission_weights: dict[str, float] | None,
    ) -> float:
        """Compute how well a specialist fits the domain + mission context."""
        base_score = sum(skills.values()) / max(len(skills), 1)

        # Adjust for mission type
        mission_bonus = 0.0
        weights = mission_weights or {}

        if mission_type == "CARDIOVASCULAR_REPURPOSING":
            if domain == "RWE" and "confounding_analysis" in skills:
                mission_bonus = 0.10
            if domain == "Literature" and "systematic_review" in skills:
                mission_bonus = 0.08
        elif mission_type == "ONCOLOGY_TARGET_DISCOVERY":
            if domain == "Mechanism" and "pathway_analysis" in skills:
                mission_bonus = 0.12
            if domain == "Omics":
                mission_bonus = 0.10
        elif mission_type == "ETHNOPHARMACOLOGY_AUDIT":
            if domain == "Ethnomedicine":
                mission_bonus = 0.15
        elif mission_type == "ADVERSE_EVENT_MINING":
            if domain == "RWE" and "off_label_detection" in skills:
                mission_bonus = 0.12
            if domain == "Serendipity" and "trial_mining" in skills:
                mission_bonus = 0.10

        # Domain weight bonus
        domain_weight = weights.get(domain, 1.0)
        weight_bonus = (domain_weight - 1.0) * 0.05  # up to ±0.05 for weight deviation

        return min(1.0, base_score + mission_bonus + weight_bonus)


# ═══════════════════════════════════════════════════════════════════════════════
# 5. SUPERVISION FEEDBACK — Extended Decision
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class FeedbackDecision:
    """A supervision decision with structured, actionable feedback.

    Extends the binary PASS/FAIL model with specific instructions that
    tell the domain agent exactly what to fix, not just that it failed.

    Based on Agency Agents' QA Verdict (PASS/FAIL) pattern.
    """

    decision_id: str = field(default_factory=lambda: str(uuid4()))
    workflow_id: str = ""
    domain: str = ""

    # Decision
    verdict: str = "PASS"     # PASS, FAIL, DEGRADED_PASS
    attempt: int = 0
    max_attempts: int = 3

    # If FAIL: structured feedback
    feedback_items: list[RetryFeedbackItem] = field(default_factory=list)
    retry_brief: RetryBrief | None = None

    # If DEGRADED_PASS: accepted limitations
    accepted_limitations: list[str] = field(default_factory=list)

    # Quality evidence
    quality_check: DomainQualityCheck | None = None
    previous_attempts: list[dict] = field(default_factory=list)

    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return {
            "decision_id": self.decision_id,
            "workflow_id": self.workflow_id,
            "domain": self.domain,
            "verdict": self.verdict,
            "attempt": self.attempt,
            "max_attempts": self.max_attempts,
            "feedback_items": [f.to_dict() for f in self.feedback_items],
            "retry_brief": self.retry_brief.to_dict() if self.retry_brief else None,
            "accepted_limitations": self.accepted_limitations,
            "quality_check": self.quality_check.to_dict() if self.quality_check else None,
            "created_at": self.created_at,
        }

    def format_for_display(self) -> str:
        """Human-readable feedback decision — mirrors Agency Agents' QA Verdict format."""
        if self.verdict == "PASS":
            return (
                f"✅ PASS — {self.domain} (attempt {self.attempt}/{self.max_attempts})\n"
                f"   Artifacts: {self.quality_check.artifacts_produced if self.quality_check else '?'}, "
                f"Confidence: {self.quality_check.overall_confidence if self.quality_check else 0.0:.2f}"
            )
        elif self.verdict == "DEGRADED_PASS":
            lims = "; ".join(self.accepted_limitations[:2])
            return (
                f"⚠️ DEGRADED PASS — {self.domain}\n"
                f"   Limitations: {lims}"
            )
        else:
            return self.retry_brief.format_for_display() if self.retry_brief else f"❌ FAIL — {self.domain}"


# ═══════════════════════════════════════════════════════════════════════════════
# 6. ROOT CAUSE ANALYSIS FOR ESCALATION
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class EscalationReport:
    """Structured escalation report with root cause analysis.

    Based on Agency Agents' Escalation Report + Incident Handoff templates.
    Produced when a domain exhausts all retries and cannot proceed.

    Includes: timeline, failure history, root cause, systemic analysis,
    recommended resolution, and impact assessment.
    """

    report_id: str = field(default_factory=lambda: str(uuid4()))
    workflow_id: str = ""
    domain: str = ""
    severity: str = "HIGH"     # CRITICAL, HIGH, MEDIUM

    # What happened
    description: str = ""
    timeline: list[dict] = field(default_factory=list)

    # Failure analysis
    attempts_exhausted: int = 3
    failure_summary: str = ""
    root_cause: str = ""
    systemic_issue: str = ""
    contributing_factors: list[str] = field(default_factory=list)

    # Resolution
    recommended_resolution: str = ""
    resolution_options: list[dict] = field(default_factory=list)
    decision_required: str = ""
    decision_deadline: str = ""

    # Impact
    blocking_domains: list[str] = field(default_factory=list)
    confidence_impact: str = ""
    timeline_impact: str = ""

    # Learning
    lessons_learned: list[str] = field(default_factory=list)
    registry_tags: list[str] = field(default_factory=list)  # for failure pattern database

    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return {
            "report_id": self.report_id,
            "workflow_id": self.workflow_id,
            "domain": self.domain,
            "severity": self.severity,
            "description": self.description,
            "attempts_exhausted": self.attempts_exhausted,
            "failure_summary": self.failure_summary,
            "root_cause": self.root_cause,
            "systemic_issue": self.systemic_issue,
            "contributing_factors": self.contributing_factors,
            "recommended_resolution": self.recommended_resolution,
            "resolution_options": self.resolution_options,
            "blocking_domains": self.blocking_domains,
            "lessons_learned": self.lessons_learned,
            "registry_tags": self.registry_tags,
            "created_at": self.created_at,
        }

    def format_for_display(self) -> str:
        lines = [
            f"",
            f"╔══════════════════════════════════════════════════════════════╗",
            f"║  ESCALATION REPORT — {self.domain} [{self.severity}]",
            f"╠══════════════════════════════════════════════════════════════╣",
            f"║  {self.description[:55]}",
            f"║",
            f"║  Root cause: {self.root_cause[:55]}",
        ]
        if self.systemic_issue:
            lines.append(f"║  Systemic: {self.systemic_issue[:55]}")
        lines.append(f"║  Attempts: {self.attempts_exhausted}")
        lines.append(f"║  Resolution: {self.recommended_resolution[:55]}")
        if self.blocking_domains:
            lines.append(f"║  Blocks: {', '.join(self.blocking_domains[:4])}")
        if self.lessons_learned:
            lines.append(f"║  Learned: {self.lessons_learned[0][:55]}")
        lines.append(f"╚══════════════════════════════════════════════════════════════╝")
        return "\n".join(lines)


class EscalationReportBuilder:
    """Builds structured escalation reports from retry exhaustion data.

    Transforms the raw failure data (retry briefs, quality checks) into
    a decision-ready escalation report with root cause analysis.
    """

    @staticmethod
    def build(
        workflow_id: str,
        domain: str,
        exhaustion_strategy: ExhaustionStrategy,
        coordination_matrix: DomainCoordinationMatrix | None = None,
    ) -> EscalationReport:
        """Build an escalation report from an exhaustion strategy."""
        report = EscalationReport(
            workflow_id=workflow_id,
            domain=domain,
            severity="CRITICAL" if exhaustion_strategy.recommended_action == ExhaustionAction.KILL
                       else "HIGH",
            description=f"{domain} exhausted {exhaustion_strategy.attempts_exhausted} retry attempts. "
                       f"Failure pattern: {exhaustion_strategy.failure_pattern}.",
            attempts_exhausted=exhaustion_strategy.attempts_exhausted,
            failure_summary=exhaustion_strategy.failure_pattern,
            root_cause=exhaustion_strategy.root_cause,
            systemic_issue=exhaustion_strategy.systemic_issue,
            recommended_resolution=exhaustion_strategy.recommended_action.value,
        )

        # Build timeline from failed attempts
        for i, brief in enumerate(exhaustion_strategy.failed_attempts):
            report.timeline.append({
                "attempt": i + 1,
                "timestamp": brief.created_at,
                "critical_issues": brief.critical_count,
                "high_issues": brief.high_count,
                "strategy": brief.retry_strategy,
            })

        # Contributing factors
        all_categories = set()
        for brief in exhaustion_strategy.failed_attempts:
            for item in brief.feedback_items:
                all_categories.add(item.category)
        report.contributing_factors = sorted(all_categories)

        # Resolution options
        report.resolution_options = [
            {
                "option": exhaustion_strategy.recommended_action.value,
                "detail": exhaustion_strategy.root_cause[:120],
                "confidence_impact": exhaustion_strategy.confidence_impact,
            }
        ]
        if exhaustion_strategy.reassign_to:
            report.resolution_options.append({
                "option": "REASSIGN",
                "detail": f"Reassign to {exhaustion_strategy.reassign_to}",
                "confidence_impact": 0.10,
            })
        if exhaustion_strategy.decompose_into:
            report.resolution_options.append({
                "option": "DECOMPOSE",
                "detail": f"Split into {len(exhaustion_strategy.decompose_into)} sub-tasks",
                "confidence_impact": 0.05,
            })

        # Blocking impact
        if coordination_matrix:
            report.blocking_domains = coordination_matrix.get_blocked_domains(domain)
        else:
            report.blocking_domains = exhaustion_strategy.blocking_domains

        if report.blocking_domains:
            report.confidence_impact = (
                f"{len(report.blocking_domains)} downstream domains affected. "
                f"Estimated confidence reduction: {exhaustion_strategy.confidence_impact:.0%}"
            )
            report.timeline_impact = (
                f"All downstream domains ({', '.join(report.blocking_domains[:3])}) "
                f"will receive DEGRADED or BLOCKED input"
            )

        # Decision
        report.decision_required = (
            f"Supervisor must decide: {exhaustion_strategy.recommended_action.value} "
            f"for {domain} in workflow {workflow_id}"
        )

        # Lessons learned
        report.lessons_learned = [
            f"Failure pattern '{exhaustion_strategy.failure_pattern}' in {domain} "
            f"suggests {exhaustion_strategy.root_cause[:80]}",
        ]
        if exhaustion_strategy.systemic_issue:
            report.lessons_learned.append(
                f"Systemic: {exhaustion_strategy.systemic_issue[:100]}"
            )

        # Registry tags for failure pattern database
        report.registry_tags = [
            f"retry_exhaustion:{domain}",
            f"pattern:{exhaustion_strategy.failure_pattern}",
            f"action:{exhaustion_strategy.recommended_action.value}",
            f"attempts:{exhaustion_strategy.attempts_exhausted}",
        ]

        return report
