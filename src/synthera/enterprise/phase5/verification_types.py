"""Phase 5C: Verification Types — verdicts, records, independence, bundles."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4


# ═══════════════════════════════════════════════════════════════════════
# Verification Verdicts
# ═══════════════════════════════════════════════════════════════════════


class VerificationVerdict(str, Enum):
    """Outcome of a verification pass."""
    CONFIRMED = "CONFIRMED"
    PROVISIONALLY_SUPPORTED = "PROVISIONALLY_SUPPORTED"
    REFUTED = "REFUTED"
    CONTESTED = "CONTESTED"
    UNRESOLVED = "UNRESOLVED"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    INVALID_FOR_VERIFICATION = "INVALID_FOR_VERIFICATION"


# ═══════════════════════════════════════════════════════════════════════
# Evidence Disposition
# ═══════════════════════════════════════════════════════════════════════


class EvidenceDisposition(str, Enum):
    """How a piece of evidence was treated during verification."""
    ACCEPTED = "ACCEPTED"
    EXCLUDED = "EXCLUDED"
    DEFERRED = "DEFERRED"
    DUPLICATE = "DUPLICATE"
    OUT_OF_SCOPE = "OUT_OF_SCOPE"
    INVALID = "INVALID"


# ═══════════════════════════════════════════════════════════════════════
# Independence Classification
# ═══════════════════════════════════════════════════════════════════════


class IndependenceClassification(str, Enum):
    """How independent the secondary verifier was."""
    FULL_MODEL_INDEPENDENCE = "FULL_MODEL_INDEPENDENCE"
    SEPARATE_MODEL_SAME_PROVIDER = "SEPARATE_MODEL_SAME_PROVIDER"
    SAME_MODEL_SEPARATE_CONTEXT = "SAME_MODEL_SEPARATE_CONTEXT"
    RULE_ENGINE_ONLY = "RULE_ENGINE_ONLY"
    NOT_INDEPENDENT = "NOT_INDEPENDENT"


# ═══════════════════════════════════════════════════════════════════════
# Contradiction Categories
# ═══════════════════════════════════════════════════════════════════════


class ContradictionCategory(str, Enum):
    """Typed contradiction categories for adjudication."""
    DIRECT_FACTUAL = "DIRECT_FACTUAL"
    POPULATION_MISMATCH = "POPULATION_MISMATCH"
    DOSE_MISMATCH = "DOSE_MISMATCH"
    ENDPOINT_MISMATCH = "ENDPOINT_MISMATCH"
    TEMPORAL_MISMATCH = "TEMPORAL_MISMATCH"
    GEOGRAPHY_MISMATCH = "GEOGRAPHY_MISMATCH"
    INTERVENTION_MISMATCH = "INTERVENTION_MISMATCH"
    MECHANISM_VS_OUTCOME = "MECHANISM_VS_OUTCOME"
    SOURCE_VERSION_CONFLICT = "SOURCE_VERSION_CONFLICT"
    REGULATORY_VS_CLINICAL = "REGULATORY_VS_CLINICAL"
    CLINICAL_VS_COMMERCIAL = "CLINICAL_VS_COMMERCIAL"
    PATENT_SCOPE_CONFLICT = "PATENT_SCOPE_CONFLICT"
    EVIDENCE_QUALITY_CONFLICT = "EVIDENCE_QUALITY_CONFLICT"
    MOCK_VS_LIVE_CONFLICT = "MOCK_VS_LIVE_CONFLICT"
    SCOPE_RESOLVED = "SCOPE_RESOLVED"
    UNRESOLVABLE = "UNRESOLVABLE"


class AdjudicationOutcome(str, Enum):
    """Resolution of a specific contradiction."""
    RESOLVED_BY_SCOPE = "RESOLVED_BY_SCOPE"
    RESOLVED_BY_VERSION = "RESOLVED_BY_VERSION"
    RESOLVED_BY_TEMPORAL_ORDER = "RESOLVED_BY_TEMPORAL_ORDER"
    RESOLVED_BY_SOURCE_AUTHORITY = "RESOLVED_BY_SOURCE_AUTHORITY"
    MATERIAL_AND_UNRESOLVED = "MATERIAL_AND_UNRESOLVED"
    NON_MATERIAL = "NON_MATERIAL"
    DEFERRED_TO_HUMAN_REVIEW = "DEFERRED_TO_HUMAN_REVIEW"
    INVALID_CONTRADICTION = "INVALID_CONTRADICTION"


# ═══════════════════════════════════════════════════════════════════════
# Escalation Triggers
# ═══════════════════════════════════════════════════════════════════════


class EscalationTrigger(str, Enum):
    """Triggers for human-review escalation."""
    MATERIAL_UNRESOLVED_CONTRADICTION = "MATERIAL_UNRESOLVED_CONTRADICTION"
    VERIFIER_DISAGREEMENT = "VERIFIER_DISAGREEMENT"
    REGULATORY_SAFETY_CONFLICT = "REGULATORY_SAFETY_CONFLICT"
    HIGH_IMPACT_CLINICAL = "HIGH_IMPACT_CLINICAL"
    HIGH_VALUE_COMMERCIAL = "HIGH_VALUE_COMMERCIAL"
    PATENT_OWNERSHIP_CONFLICT = "PATENT_OWNERSHIP_CONFLICT"
    INSUFFICIENT_INDEPENDENCE = "INSUFFICIENT_INDEPENDENCE"
    PROVENANCE_IRREGULARITY = "PROVENANCE_IRREGULARITY"
    POLICY_EXCEPTION = "POLICY_EXCEPTION"
    OUTSIDE_AUTOMATED_SCOPE = "OUTSIDE_AUTOMATED_SCOPE"


# ═══════════════════════════════════════════════════════════════════════
# Evidence Disposition Record
# ═══════════════════════════════════════════════════════════════════════


@dataclass
class EvidenceDispositionRecord:
    """How a specific evidence item was treated."""
    evidence_id: str = ""
    disposition: str = EvidenceDisposition.ACCEPTED.value
    reason: str = ""
    relationship: str = ""  # SUPPORTS, OPPOSES, etc.


# ═══════════════════════════════════════════════════════════════════════
# Primary Verification Record
# ═══════════════════════════════════════════════════════════════════════


@dataclass
class PrimaryVerificationRecord:
    """Output of the primary verification pass."""

    record_id: str = field(default_factory=lambda: str(uuid4()))
    claim_id: str = ""
    claim_version: int = 1
    verifier_id: str = "primary-verifier"

    # Evidence
    input_evidence_ids: list[str] = field(default_factory=list)
    evidence_dispositions: list[EvidenceDispositionRecord] = field(default_factory=list)

    # Verdict
    verdict: str = ""
    rationale: str = ""
    rule_results: dict[str, bool] = field(default_factory=dict)

    # Scope
    scope_interpretation: str = ""
    unresolved_issues: list[str] = field(default_factory=list)

    # Limitations
    limitations: list[str] = field(default_factory=list)
    evidence_mode: str = "MOCK"

    # Metadata
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    fingerprint: str = ""
    policy_version: str = "1.0.0"

    def __post_init__(self):
        if not self.fingerprint:
            self.fingerprint = self._compute_fingerprint()

    def _compute_fingerprint(self) -> str:
        components = [
            self.record_id, self.claim_id, self.verdict,
            str(sorted(self.input_evidence_ids)), self.timestamp,
        ]
        return hashlib.sha256("|".join(components).encode()).hexdigest()[:32]

    def to_dict(self) -> dict:
        return {
            "record_id": self.record_id,
            "claim_id": self.claim_id,
            "claim_version": self.claim_version,
            "verifier_id": self.verifier_id,
            "input_evidence_ids": self.input_evidence_ids,
            "evidence_dispositions": [
                {"evidence_id": d.evidence_id, "disposition": d.disposition, "reason": d.reason}
                for d in self.evidence_dispositions
            ],
            "verdict": self.verdict,
            "rationale": self.rationale,
            "rule_results": self.rule_results,
            "scope_interpretation": self.scope_interpretation,
            "unresolved_issues": self.unresolved_issues,
            "limitations": self.limitations,
            "evidence_mode": self.evidence_mode,
            "timestamp": self.timestamp,
            "fingerprint": self.fingerprint,
            "policy_version": self.policy_version,
        }


# ═══════════════════════════════════════════════════════════════════════
# Independent Verification Record
# ═══════════════════════════════════════════════════════════════════════


@dataclass
class IndependentVerificationRecord:
    """Output of the independent reassessment pass."""

    record_id: str = field(default_factory=lambda: str(uuid4()))
    claim_id: str = ""
    claim_version: int = 1
    verifier_id: str = "independent-verifier"

    # Independence
    independence_classification: str = IndependenceClassification.SAME_MODEL_SEPARATE_CONTEXT.value
    isolation_controls: list[str] = field(default_factory=list)
    same_model_used: bool = True
    different_prompt_template: bool = True
    evidence_order_reversed: bool = False
    same_execution_process: bool = True
    independence_limitations: list[str] = field(default_factory=list)

    # Context
    context_fingerprint: str = ""

    # Evidence
    input_evidence_ids: list[str] = field(default_factory=list)
    evidence_dispositions: list[EvidenceDispositionRecord] = field(default_factory=list)

    # Verdict
    verdict: str = ""
    rationale: str = ""
    rule_results: dict[str, bool] = field(default_factory=dict)

    # Scope
    scope_interpretation: str = ""
    contradictions_identified: list[str] = field(default_factory=list)
    missing_evidence: list[str] = field(default_factory=list)

    # Limitations
    limitations: list[str] = field(default_factory=list)
    evidence_mode: str = "MOCK"

    # Metadata
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    fingerprint: str = ""

    def __post_init__(self):
        if not self.fingerprint:
            self.fingerprint = self._compute_fingerprint()

    def _compute_fingerprint(self) -> str:
        components = [
            self.record_id, self.claim_id, self.verdict,
            self.independence_classification,
            str(sorted(self.input_evidence_ids)), self.timestamp,
        ]
        return hashlib.sha256("|".join(components).encode()).hexdigest()[:32]

    def to_dict(self) -> dict:
        return {
            "record_id": self.record_id,
            "claim_id": self.claim_id,
            "claim_version": self.claim_version,
            "verifier_id": self.verifier_id,
            "independence_classification": self.independence_classification,
            "isolation_controls": self.isolation_controls,
            "same_model_used": self.same_model_used,
            "different_prompt_template": self.different_prompt_template,
            "evidence_order_reversed": self.evidence_order_reversed,
            "same_execution_process": self.same_execution_process,
            "independence_limitations": self.independence_limitations,
            "context_fingerprint": self.context_fingerprint,
            "input_evidence_ids": self.input_evidence_ids,
            "verdict": self.verdict,
            "rationale": self.rationale,
            "rule_results": self.rule_results,
            "scope_interpretation": self.scope_interpretation,
            "contradictions_identified": self.contradictions_identified,
            "missing_evidence": self.missing_evidence,
            "limitations": self.limitations,
            "evidence_mode": self.evidence_mode,
            "timestamp": self.timestamp,
            "fingerprint": self.fingerprint,
        }


# ═══════════════════════════════════════════════════════════════════════
# Contradiction Adjudication Entry
# ═══════════════════════════════════════════════════════════════════════


@dataclass
class ContradictionAdjudicationEntry:
    """Resolution entry for a single contradiction."""
    contradiction_id: str = ""
    category: str = ""
    outcome: str = AdjudicationOutcome.MATERIAL_AND_UNRESOLVED.value
    rationale: str = ""
    scope_fields: dict[str, str] = field(default_factory=dict)


# ═══════════════════════════════════════════════════════════════════════
# Adjudication Record
# ═══════════════════════════════════════════════════════════════════════


@dataclass
class AdjudicationRecord:
    """Output of the contradiction adjudication pass."""

    adjudication_id: str = field(default_factory=lambda: str(uuid4()))
    claim_id: str = ""
    primary_record_id: str = ""
    independent_record_id: str = ""

    # Agreement
    verdicts_agree: bool = False
    primary_verdict: str = ""
    independent_verdict: str = ""

    # Contradictions
    contradiction_entries: list[ContradictionAdjudicationEntry] = field(default_factory=list)
    unresolved_material_contradictions: list[str] = field(default_factory=list)

    # Final
    final_verdict: str = ""
    claim_transition_decision: str = ""
    requires_human_review: bool = False
    escalation_triggers: list[str] = field(default_factory=list)

    # Evidence modes
    evidence_mode: str = "MOCK"
    limitations: list[str] = field(default_factory=list)

    # Metadata
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    fingerprint: str = ""
    policy_version: str = "1.0.0"

    def __post_init__(self):
        if not self.fingerprint:
            self.fingerprint = self._compute_fingerprint()

    def _compute_fingerprint(self) -> str:
        components = [
            self.adjudication_id, self.claim_id, self.final_verdict,
            self.primary_verdict, self.independent_verdict, self.timestamp,
        ]
        return hashlib.sha256("|".join(components).encode()).hexdigest()[:32]

    def to_dict(self) -> dict:
        return {
            "adjudication_id": self.adjudication_id,
            "claim_id": self.claim_id,
            "primary_record_id": self.primary_record_id,
            "independent_record_id": self.independent_record_id,
            "verdicts_agree": self.verdicts_agree,
            "primary_verdict": self.primary_verdict,
            "independent_verdict": self.independent_verdict,
            "contradiction_entries": [
                {"contradiction_id": e.contradiction_id, "category": e.category,
                 "outcome": e.outcome, "rationale": e.rationale}
                for e in self.contradiction_entries
            ],
            "unresolved_material_contradictions": self.unresolved_material_contradictions,
            "final_verdict": self.final_verdict,
            "claim_transition_decision": self.claim_transition_decision,
            "requires_human_review": self.requires_human_review,
            "escalation_triggers": self.escalation_triggers,
            "evidence_mode": self.evidence_mode,
            "limitations": self.limitations,
            "timestamp": self.timestamp,
            "fingerprint": self.fingerprint,
            "policy_version": self.policy_version,
        }


# ═══════════════════════════════════════════════════════════════════════
# Verification Bundle
# ═══════════════════════════════════════════════════════════════════════


@dataclass
class VerificationBundle:
    """Complete verification result linking all three passes."""

    bundle_id: str = field(default_factory=lambda: str(uuid4()))
    claim_id: str = ""
    primary: PrimaryVerificationRecord | None = None
    independent: IndependentVerificationRecord | None = None
    adjudication: AdjudicationRecord | None = None

    # Status
    primary_completed: bool = False
    independent_completed: bool = False
    adjudication_completed: bool = False
    claim_transitioned: bool = False

    # Metadata
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    fingerprint: str = ""

    def __post_init__(self):
        if not self.fingerprint:
            self.fingerprint = self._compute_fingerprint()

    def _compute_fingerprint(self) -> str:
        components = [
            self.bundle_id, self.claim_id,
            self.primary.fingerprint if self.primary else "",
            self.independent.fingerprint if self.independent else "",
            self.adjudication.fingerprint if self.adjudication else "",
        ]
        return hashlib.sha256("|".join(components).encode()).hexdigest()[:32]

    def to_dict(self) -> dict:
        return {
            "bundle_id": self.bundle_id,
            "claim_id": self.claim_id,
            "primary": self.primary.to_dict() if self.primary else None,
            "independent": self.independent.to_dict() if self.independent else None,
            "adjudication": self.adjudication.to_dict() if self.adjudication else None,
            "primary_completed": self.primary_completed,
            "independent_completed": self.independent_completed,
            "adjudication_completed": self.adjudication_completed,
            "claim_transitioned": self.claim_transitioned,
            "timestamp": self.timestamp,
            "fingerprint": self.fingerprint,
        }


# ═══════════════════════════════════════════════════════════════════════
# Verification Context (for independent pass)
# ═══════════════════════════════════════════════════════════════════════


@dataclass
class VerificationContext:
    """Clean verification packet for independent reassessment.

    Deliberately excludes: primary verdict, primary rationale,
    primary evidence ranking, target claim status.
    """

    claim_id: str = ""
    claim_statement: str = ""
    claim_class: str = ""
    claim_status: str = ""
    claim_fingerprint: str = ""

    # Scope
    scope: dict[str, str] = field(default_factory=dict)

    # Evidence — all relationships preserved but not ordered by primary
    evidence_items: list[dict] = field(default_factory=list)

    # Policy
    policy_version: str = "1.0.0"

    context_fingerprint: str = ""

    def __post_init__(self):
        if not self.context_fingerprint:
            self.context_fingerprint = self._compute_fingerprint()

    def _compute_fingerprint(self) -> str:
        evidence_str = "|".join(
            f"{e.get('evidence_id', '')}:{e.get('relationship', '')}"
            for e in sorted(self.evidence_items, key=lambda x: x.get('evidence_id', ''))
        )
        components = [
            self.claim_id, self.claim_class,
            str(sorted(self.scope.items())), evidence_str, self.policy_version,
        ]
        return hashlib.sha256("|".join(components).encode()).hexdigest()[:32]
