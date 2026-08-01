"""
Synthesis Models — absorbed from TDTE native runtime into canonical production.

R3: All models are native Synthera-2. No TDTE imports. No parallel runtime.

CausalLevel follows the TDTE L0-L6 evidence ladder:
  L0 — Presence / unsourced claim → flag INV-006
  L1 — In vitro / animal / preclinical
  L2 — Exploratory human / case report
  L3 — Correlational + mechanistic support
  L4 — Controlled clinical / observational
  L5 — Causal human / RCT
  L6 — Multiple independent confirmations
"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from uuid import uuid4
import hashlib
import json


# ── Causal Level Ladder ──

class CausalLevel(str, Enum):
    L0_PRESENCE = "L0"
    L1_ASSOCIATION = "L1"
    L2_TEMPORAL = "L2"
    L3_PREDICTION = "L3"
    L4_SUFFICIENCY = "L4"
    L5_NECESSITY = "L5"
    L6_REVERSAL = "L6"


# ── Verification Status ──

class VerificationStatus(str, Enum):
    UNVERIFIED = "UNVERIFIED"
    VERIFIED_PRIMARY_SOURCE = "VERIFIED_PRIMARY_SOURCE"
    VERIFIED_REGULATORY_SOURCE = "VERIFIED_REGULATORY_SOURCE"
    INTERNAL_KNOWLEDGE_ONLY = "INTERNAL_KNOWLEDGE_ONLY"
    UNSOURCED = "UNSOURCED"
    RETRIEVED_NOT_VERIFIED = "RETRIEVED_NOT_VERIFIED"
    INVALID = "INVALID"
    IRRELEVANT = "IRRELEVANT"
    RETRACTED = "RETRACTED"


ELIGIBLE_ADVANCEMENT_STATUSES = {
    VerificationStatus.VERIFIED_PRIMARY_SOURCE,
    VerificationStatus.VERIFIED_REGULATORY_SOURCE,
}

INELIGIBLE_ADVANCEMENT_STATUSES = {
    VerificationStatus.INTERNAL_KNOWLEDGE_ONLY,
    VerificationStatus.UNSOURCED,
    VerificationStatus.RETRIEVED_NOT_VERIFIED,
    VerificationStatus.INVALID,
    VerificationStatus.IRRELEVANT,
    VerificationStatus.RETRACTED,
}


# ── Scientific Claim ──

@dataclass
class ScientificClaim:
    """Durable claim with provenance tracked against persisted evidence."""
    claim_id: str = field(default_factory=lambda: str(uuid4()))
    mission_id: str = ""
    evidence_id: str = ""        # FK → RuntimeStore.evidence_records
    candidate_id: str = ""
    claim_text: str = ""
    claim_type: str = ""         # efficacy, safety, mechanism, biomarker, etc.
    source_uri: str = ""
    PMID: str = ""
    DOI: str = ""
    publication_type: str = ""
    study_design: str = ""
    species: str = ""
    population: str = ""
    causal_level: str = ""       # L0-L6
    effect_direction: str = ""   # positive, negative, neutral
    verification_status: str = "UNVERIFIED"
    supporting: bool = True      # True = supports hypothesis, False = opposes
    confidence: float = 0.0
    provenance_hash: str = ""

    def compute_hash(self) -> str:
        raw = json.dumps({
            k: v for k, v in self.__dict__.items()
            if k not in ('provenance_hash',)
        }, sort_keys=True, default=str)
        return hashlib.sha256(raw.encode()).hexdigest()[:16]

    def is_eligible_for_advancement(self) -> bool:
        try:
            vs = VerificationStatus(self.verification_status)
            return vs in ELIGIBLE_ADVANCEMENT_STATUSES
        except ValueError:
            return False

    @property
    def is_internal_knowledge(self) -> bool:
        return self.verification_status == "INTERNAL_KNOWLEDGE_ONLY"


# ── Contradiction ──

@dataclass
class Contradiction:
    """Weighted contradiction between two claims."""
    contradiction_id: str = field(default_factory=lambda: str(uuid4()))
    claim_a_id: str = ""
    claim_b_id: str = ""
    source_a: str = ""
    source_b: str = ""
    causal_level_a: str = ""
    causal_level_b: str = ""
    weight: float = 0.0          # clinical > preclinical > in vitro
    decision_impact: str = ""    # HIGH, MODERATE, LOW
    resolved: bool = False
    resolution_note: str = ""


# ── Evidence Group ──

@dataclass
class EvidenceGroup:
    """Group of evidence records sharing a theme, mechanism, or target."""
    group_id: str = field(default_factory=lambda: str(uuid4()))
    theme: str = ""              # mechanism, target, pathway, population
    theme_value: str = ""        # the specific value (e.g., "AMPK", "TNF-alpha")
    claim_ids: list[str] = field(default_factory=list)
    supporting_count: int = 0
    opposing_count: int = 0
    neutral_count: int = 0
    highest_causal_level: str = "L0"
    aggregate_confidence: float = 0.0


# ── Synthesis Result ──

@dataclass
class SynthesisResult:
    """Complete synthesis output consumed by ranking and governance."""
    mission_id: str = ""
    claims: list[ScientificClaim] = field(default_factory=list)
    contradictions: list[Contradiction] = field(default_factory=list)
    evidence_groups: list[EvidenceGroup] = field(default_factory=list)
    total_evidence: int = 0
    total_claims: int = 0
    claims_with_provenance: int = 0
    internal_knowledge_claims: int = 0
    highest_causal_level: str = "L0"
    degradation_events: list[dict] = field(default_factory=list)

    @property
    def has_viable_claims(self) -> bool:
        """At least one claim at L2 or above from primary source."""
        viable = [c for c in self.claims
                  if c.is_eligible_for_advancement()
                  and c.causal_level in ("L2", "L3", "L4", "L5", "L6")]
        return len(viable) > 0
