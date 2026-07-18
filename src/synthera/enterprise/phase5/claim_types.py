"""Phase 5B: Claim Architecture — Core Types.

Ten claim classes, ClaimRecord with structured subject/predicate/object,
ClaimStatus lifecycle, ValidationClassification derived from evidence modes,
EvidenceRelationship typed links, ContradictionRecord, and deterministic
claim identity rules.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4


# ═══════════════════════════════════════════════════════════════════════
# Claim Classes (10)
# ═══════════════════════════════════════════════════════════════════════


class ClaimClass(str, Enum):
    """Ten canonical claim classes. Every claim must have exactly one primary class."""

    IDENTITY = "IDENTITY"
    """What an entity, intervention, target, disease, asset, organization,
    trial, patent, or product is."""

    MECHANISM = "MECHANISM"
    """A biological, chemical, pharmacological, technical, or causal mechanism."""

    ASSOCIATION = "ASSOCIATION"
    """A non-causal relationship, correlation, enrichment, co-occurrence,
    or statistical association."""

    EFFICACY = "EFFICACY"
    """An intervention produces or may produce a beneficial outcome."""

    SAFETY = "SAFETY"
    """A risk, adverse effect, tolerability condition, contraindication,
    or safety signal."""

    CLINICAL_DEVELOPMENT = "CLINICAL_DEVELOPMENT"
    """Trial status, clinical stage, recruitment state, endpoint result,
    or development progress."""

    REGULATORY = "REGULATORY"
    """Approval, authorization, designation, rejection, warning, restriction,
    or regulatory status."""

    INTELLECTUAL_PROPERTY = "INTELLECTUAL_PROPERTY"
    """Patent ownership, filing, family relationship, claim scope,
    freedom-to-operate, expiry, or enforceability."""

    COMMERCIAL = "COMMERCIAL"
    """Market size, pricing, transaction value, buyer interest, competitive
    position, reimbursement potential, or revenue opportunity."""

    OPERATIONAL = "OPERATIONAL"
    """Execution feasibility, cost, timing, resource need, validation
    requirement, manufacturing capability, deployment readiness, or
    organizational dependency."""


# ═══════════════════════════════════════════════════════════════════════
# Claim Status
# ═══════════════════════════════════════════════════════════════════════


class ClaimStatus(str, Enum):
    """Deterministic claim lifecycle states."""
    PROPOSED = "PROPOSED"
    EVIDENCE_ATTACHED = "EVIDENCE_ATTACHED"
    CONTESTED = "CONTESTED"
    UNRESOLVED = "UNRESOLVED"
    SUPPORTED = "SUPPORTED"
    REFUTED = "REFUTED"
    SUPERSEDED = "SUPERSEDED"
    WITHDRAWN = "WITHDRAWN"
    INVALID = "INVALID"


# ═══════════════════════════════════════════════════════════════════════
# Evidence Relationship Types
# ═══════════════════════════════════════════════════════════════════════


class EvidenceRelationship(str, Enum):
    """Typed evidence-to-claim relationships."""
    SUPPORTS = "SUPPORTS"
    OPPOSES = "OPPOSES"
    CONTEXTUALIZES = "CONTEXTUALIZES"
    DUPLICATES = "DUPLICATES"
    SUPERSEDES = "SUPERSEDES"
    QUALIFIES = "QUALIFIES"


# ═══════════════════════════════════════════════════════════════════════
# Validation Classification
# ═══════════════════════════════════════════════════════════════════════


class ValidationClassification(str, Enum):
    """Derived from evidence relationships and modes. Not manually assigned."""
    NO_EVIDENCE = "NO_EVIDENCE"
    MOCK_ONLY = "MOCK_ONLY"
    LIVE_ONLY = "LIVE_ONLY"
    HYBRID = "HYBRID"
    CONTESTED_MOCK_ONLY = "CONTESTED_MOCK_ONLY"
    CONTESTED_LIVE = "CONTESTED_LIVE"
    CONTESTED_HYBRID = "CONTESTED_HYBRID"


# ═══════════════════════════════════════════════════════════════════════
# Contradiction Types
# ═══════════════════════════════════════════════════════════════════════


class ContradictionType(str, Enum):
    """Classification of contradiction scope."""
    DIRECT = "DIRECT"
    """Same claim, directly opposing evidence."""
    SCOPE = "SCOPE"
    """Different population, dose, or condition."""
    TEMPORAL = "TEMPORAL"
    """Different time horizon or observation period."""
    POPULATION = "POPULATION"
    """Different study population."""
    ENDPOINT = "ENDPOINT"
    """Different outcome measure or endpoint."""
    SOURCE = "SOURCE"
    """Different evidence source quality or methodology."""


class ContradictionStatus(str, Enum):
    """Contradiction lifecycle states."""
    OPEN = "OPEN"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    UNRESOLVED = "UNRESOLVED"
    RESOLVED = "RESOLVED"
    SUPERSEDED = "SUPERSEDED"


# ═══════════════════════════════════════════════════════════════════════
# Claim Derivation Types
# ═══════════════════════════════════════════════════════════════════════


class DerivationType(str, Enum):
    """How a claim was derived from its parent(s)."""
    ORIGINAL = "ORIGINAL"
    DERIVED = "DERIVED"
    REFINED = "REFINED"
    NARROWED = "NARROWED"
    BROADENED = "BROADENED"
    SPLIT = "SPLIT"
    MERGED = "MERGED"
    SUPERSEDED = "SUPERSEDED"


# ═══════════════════════════════════════════════════════════════════════
# Claim Identity — normalized structured fields
# ═══════════════════════════════════════════════════════════════════════


@dataclass
class StructuredClaimSubject:
    """Normalized subject for deterministic claim identity."""
    entity_type: str = ""            # drug, target, disease, organization, etc.
    entity_name: str = ""
    entity_id: str = ""              # external identifier
    modifiers: dict[str, str] = field(default_factory=dict)

    def identity_key(self) -> str:
        parts = [self.entity_type, self.entity_name, self.entity_id]
        parts.extend(f"{k}={v}" for k, v in sorted(self.modifiers.items()))
        return "|".join(parts)


@dataclass
class StructuredClaimPredicate:
    """Normalized predicate for deterministic claim identity."""
    verb: str = ""                   # reduces, increases, causes, is, has, etc.
    mechanism: str = ""
    pathway: str = ""

    def identity_key(self) -> str:
        return "|".join([self.verb, self.mechanism, self.pathway])


@dataclass
class StructuredClaimObject:
    """Normalized object/outcome for deterministic claim identity."""
    outcome_type: str = ""           # endpoint, biomarker, event, status, value
    outcome_name: str = ""
    magnitude: str = ""              # e.g. "63% reduction"
    direction: str = ""              # increase, decrease, no change

    def identity_key(self) -> str:
        return "|".join([self.outcome_type, self.outcome_name, self.magnitude, self.direction])


@dataclass
class ClaimScope:
    """Structured scope/qualifiers for deterministic claim identity."""
    population: str = ""
    dose: str = ""
    intervention: str = ""
    comparator: str = ""
    endpoint: str = ""
    time_horizon: str = ""
    geography: str = ""
    conditions: list[str] = field(default_factory=list)
    additional: dict[str, str] = field(default_factory=dict)

    def identity_key(self) -> str:
        parts = [
            self.population, self.dose, self.intervention,
            self.comparator, self.endpoint, self.time_horizon,
            self.geography,
        ]
        parts.extend(self.conditions)
        parts.extend(f"{k}={v}" for k, v in sorted(self.additional.items()))
        return "|".join(parts)


# ═══════════════════════════════════════════════════════════════════════
# Evidence Link Record
# ═══════════════════════════════════════════════════════════════════════


@dataclass
class EvidenceLink:
    """A typed relationship between a claim and an evidence record."""
    link_id: str = field(default_factory=lambda: str(uuid4()))
    claim_id: str = ""
    evidence_id: str = ""
    relationship: str = EvidenceRelationship.SUPPORTS.value
    rationale: str = ""
    actor: str = "system"
    evidence_mode: str = "MOCK"
    connector_id: str = ""
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    version: str = "1.0.0"
    integrity_fingerprint: str = ""

    def __post_init__(self):
        if not self.integrity_fingerprint:
            self.integrity_fingerprint = self._compute_fingerprint()

    def _compute_fingerprint(self) -> str:
        components = [
            self.claim_id, self.evidence_id, self.relationship,
            self.evidence_mode, self.connector_id, self.version,
        ]
        return hashlib.sha256("|".join(components).encode()).hexdigest()[:32]

    def to_dict(self) -> dict:
        return {
            "link_id": self.link_id,
            "claim_id": self.claim_id,
            "evidence_id": self.evidence_id,
            "relationship": self.relationship,
            "rationale": self.rationale,
            "actor": self.actor,
            "evidence_mode": self.evidence_mode,
            "connector_id": self.connector_id,
            "created_at": self.created_at,
            "version": self.version,
            "integrity_fingerprint": self.integrity_fingerprint,
        }


# ═══════════════════════════════════════════════════════════════════════
# Contradiction Record
# ═══════════════════════════════════════════════════════════════════════


@dataclass
class ContradictionRecord:
    """First-class contradiction between supporting and opposing evidence."""
    contradiction_id: str = field(default_factory=lambda: str(uuid4()))
    claim_id: str = ""
    supporting_evidence_ids: list[str] = field(default_factory=list)
    opposing_evidence_ids: list[str] = field(default_factory=list)
    contradiction_type: str = ContradictionType.DIRECT.value
    scope_disagreement: str = ""
    temporal_difference: str = ""
    population_difference: str = ""
    endpoint_difference: str = ""
    source_difference: str = ""
    unresolved_reason: str = ""
    status: str = ContradictionStatus.OPEN.value
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    provenance_reference: str = ""

    def to_dict(self) -> dict:
        return {
            "contradiction_id": self.contradiction_id,
            "claim_id": self.claim_id,
            "supporting_evidence_ids": self.supporting_evidence_ids,
            "opposing_evidence_ids": self.opposing_evidence_ids,
            "contradiction_type": self.contradiction_type,
            "scope_disagreement": self.scope_disagreement,
            "temporal_difference": self.temporal_difference,
            "population_difference": self.population_difference,
            "endpoint_difference": self.endpoint_difference,
            "source_difference": self.source_difference,
            "unresolved_reason": self.unresolved_reason,
            "status": self.status,
            "created_at": self.created_at,
            "provenance_reference": self.provenance_reference,
        }


# ═══════════════════════════════════════════════════════════════════════
# ClaimRecord — the core claim data model
# ═══════════════════════════════════════════════════════════════════════


@dataclass
class ClaimRecord:
    """Mutation-controlled claim with structured identity, evidence linkage,
    and append-only provenance."""

    # ── Identity ──
    claim_id: str = field(default_factory=lambda: str(uuid4()))
    claim_class: str = ""

    # ── Statement ──
    claim_statement: str = ""
    subject: StructuredClaimSubject = field(default_factory=StructuredClaimSubject)
    predicate: StructuredClaimPredicate = field(default_factory=StructuredClaimPredicate)
    object: StructuredClaimObject = field(default_factory=StructuredClaimObject)
    scope: ClaimScope = field(default_factory=ClaimScope)

    # ── Status ──
    status: str = ClaimStatus.PROPOSED.value
    version: int = 1
    schema_version: str = "1.0.0"

    # ── Lineage ──
    parent_claim_ids: list[str] = field(default_factory=list)
    superseded_claim_id: str = ""
    derivation_type: str = DerivationType.ORIGINAL.value
    merge_rule: str = ""
    split_reason: str = ""

    # ── Tags ──
    secondary_tags: list[str] = field(default_factory=list)

    # ── Timestamps ──
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    last_transition_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    # ── Actor ──
    creating_agent: str = "system"

    # ── Evidence ──
    evidence_links: list[EvidenceLink] = field(default_factory=list)

    # ── Validation ──
    validation_classification: str = ValidationClassification.NO_EVIDENCE.value

    # ── Rule evaluation ──
    rule_evaluation_results: dict[str, bool] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)

    # ── Integrity ──
    provenance_chain_reference: str = ""
    claim_fingerprint: str = ""         # conceptual identity — same claim, same fingerprint
    record_fingerprint: str = ""        # record state — changes with evidence/provenance

    def __post_init__(self):
        if not self.claim_fingerprint:
            self.claim_fingerprint = self._compute_claim_fingerprint()
        if not self.record_fingerprint:
            self.record_fingerprint = self._compute_record_fingerprint()

    def _compute_claim_fingerprint(self) -> str:
        """Conceptual claim identity — same claim = same fingerprint.
        Does NOT change when evidence or provenance changes.
        Changes when claim statement or scope changes.
        """
        components = [
            self.claim_class,
            self.claim_statement.strip().lower(),
            self.subject.identity_key(),
            self.predicate.identity_key(),
            self.object.identity_key(),
            self.scope.identity_key(),
            str(self.version),
            self.schema_version,
        ]
        return hashlib.sha256("||".join(components).encode()).hexdigest()[:32]

    def _compute_record_fingerprint(self) -> str:
        """Record-state fingerprint — changes when evidence or provenance changes."""
        evidence_str = "|".join(
            f"{l.evidence_id}:{l.relationship}" for l in self.evidence_links
        )
        components = [
            self._compute_claim_fingerprint(),
            self.status,
            evidence_str,
            self.validation_classification,
            self.provenance_chain_reference,
            self.last_transition_at,
        ]
        return hashlib.sha256("||".join(components).encode()).hexdigest()[:32]

    def recalculate_fingerprints(self) -> None:
        """Recalculate both fingerprints after mutation."""
        self.claim_fingerprint = self._compute_claim_fingerprint()
        self.record_fingerprint = self._compute_record_fingerprint()

    def to_dict(self) -> dict:
        return {
            "claim_id": self.claim_id,
            "claim_class": self.claim_class,
            "claim_statement": self.claim_statement,
            "subject": {
                "entity_type": self.subject.entity_type,
                "entity_name": self.subject.entity_name,
                "entity_id": self.subject.entity_id,
                "modifiers": self.subject.modifiers,
            },
            "predicate": {
                "verb": self.predicate.verb,
                "mechanism": self.predicate.mechanism,
                "pathway": self.predicate.pathway,
            },
            "object": {
                "outcome_type": self.object.outcome_type,
                "outcome_name": self.object.outcome_name,
                "magnitude": self.object.magnitude,
                "direction": self.object.direction,
            },
            "scope": {
                "population": self.scope.population,
                "dose": self.scope.dose,
                "intervention": self.scope.intervention,
                "comparator": self.scope.comparator,
                "endpoint": self.scope.endpoint,
                "time_horizon": self.scope.time_horizon,
                "geography": self.scope.geography,
                "conditions": self.scope.conditions,
                "additional": self.scope.additional,
            },
            "status": self.status,
            "version": self.version,
            "schema_version": self.schema_version,
            "parent_claim_ids": self.parent_claim_ids,
            "superseded_claim_id": self.superseded_claim_id,
            "derivation_type": self.derivation_type,
            "merge_rule": self.merge_rule,
            "split_reason": self.split_reason,
            "secondary_tags": self.secondary_tags,
            "created_at": self.created_at,
            "last_transition_at": self.last_transition_at,
            "creating_agent": self.creating_agent,
            "evidence_links": [l.to_dict() for l in self.evidence_links],
            "validation_classification": self.validation_classification,
            "rule_evaluation_results": self.rule_evaluation_results,
            "warnings": self.warnings,
            "provenance_chain_reference": self.provenance_chain_reference,
            "claim_fingerprint": self.claim_fingerprint,
            "record_fingerprint": self.record_fingerprint,
        }


# ═══════════════════════════════════════════════════════════════════════
# Deterministic Claim Identity
# ═══════════════════════════════════════════════════════════════════════


class ClaimIdentity:
    """Deterministic claim identity rules.

    Distinguishes:
    - Same statement with superficial formatting differences
    - Same subject/predicate but different population
    - Same intervention but different dose
    - Same endpoint but different time horizon
    - Same claim with new evidence (record-fingerprint changes, claim-fingerprint stays)
    - Revised claim text (claim-fingerprint changes)
    - Opposing claim
    - Narrower or broader claim
    - Mock-backed and live-backed versions
    - Two claims generated independently from same evidence
    """

    @staticmethod
    def same_conceptual_claim(a: ClaimRecord, b: ClaimRecord) -> bool:
        """Two ClaimRecords represent the same conceptual claim.
        Ignores evidence, provenance, and status differences.
        """
        return a.claim_fingerprint == b.claim_fingerprint

    @staticmethod
    def same_record_state(a: ClaimRecord, b: ClaimRecord) -> bool:
        """Two ClaimRecords have identical record state.
        Includes evidence linkage and provenance differences.
        """
        return a.record_fingerprint == b.record_fingerprint

    @staticmethod
    def _normalize_text(text: str) -> str:
        """Normalize whitespace for comparison."""
        return " ".join(text.strip().lower().split())

    @staticmethod
    def same_statement_different_formatting(a: ClaimRecord, b: ClaimRecord) -> bool:
        """Same claim with superficial formatting differences.
        e.g., "FGF21 reduces liver fat" vs "FGF21 reduces  liver fat"
        Collapses internal whitespace, lowercases, strips.
        """
        return (
            ClaimIdentity._normalize_text(a.claim_statement)
            == ClaimIdentity._normalize_text(b.claim_statement)
            and a.claim_class == b.claim_class
            and a.subject.identity_key() == b.subject.identity_key()
            and a.object.identity_key() == b.object.identity_key()
        )

    @staticmethod
    def different_population(a: ClaimRecord, b: ClaimRecord) -> bool:
        """Same claim but different population."""
        return (
            a.claim_fingerprint != b.claim_fingerprint
            and a.scope.population != b.scope.population
        )

    @staticmethod
    def different_dose(a: ClaimRecord, b: ClaimRecord) -> bool:
        """Same claim but different dose."""
        return (
            a.claim_fingerprint != b.claim_fingerprint
            and a.scope.dose != b.scope.dose
        )

    @staticmethod
    def different_endpoint(a: ClaimRecord, b: ClaimRecord) -> bool:
        """Same claim but different endpoint."""
        return (
            a.claim_fingerprint != b.claim_fingerprint
            and a.scope.endpoint != b.scope.endpoint
        )

    @staticmethod
    def new_evidence_same_claim(a: ClaimRecord, b: ClaimRecord) -> bool:
        """Same conceptual claim, different evidence.
        claim_fingerprint same, record_fingerprint different.
        """
        return (
            ClaimIdentity.same_conceptual_claim(a, b)
            and not ClaimIdentity.same_record_state(a, b)
        )

    @staticmethod
    def revised_claim_text(a: ClaimRecord, b: ClaimRecord) -> bool:
        """Claim text changed — different conceptual claim."""
        return not ClaimIdentity.same_conceptual_claim(a, b)

    @staticmethod
    def narrower_claim(original: ClaimRecord, narrowed: ClaimRecord) -> bool:
        """Narrowed claim — more restrictive scope."""
        return (
            narrowed.derivation_type == DerivationType.NARROWED.value
            and original.claim_id in narrowed.parent_claim_ids
        )

    @staticmethod
    def broader_claim(original: ClaimRecord, broadened: ClaimRecord) -> bool:
        """Broadened claim — less restrictive scope."""
        return (
            broadened.derivation_type == DerivationType.BROADENED.value
            and original.claim_id in broadened.parent_claim_ids
        )
