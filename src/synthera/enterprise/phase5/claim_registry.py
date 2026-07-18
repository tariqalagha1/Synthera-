"""Phase 5B: Claim Registry — claim store with queries.

Supports registration, lookup (by ID, class, subject, evidence, status,
validation classification), contradicted-claim query, parent/child lineage,
superseded-claim query, deterministic ordering, duplicate rejection,
test isolation, and explicit controlled update operations.
"""

from __future__ import annotations

from collections import OrderedDict
from typing import Any

from .claim_errors import (
    ClaimDuplicateError,
    ClaimNotFoundError,
)
from .claim_rules import ClaimRuleEngine
from .claim_types import (
    ClaimClass,
    ClaimRecord,
    ClaimStatus,
    ContradictionRecord,
    EvidenceLink,
    EvidenceRelationship,
)


class ClaimRegistry:
    """Registry for claim records with deterministic ordering and queries.

    Each instance is isolated — no global state, no import side effects.
    """

    def __init__(self, rule_engine: ClaimRuleEngine | None = None):
        self._claims: OrderedDict[str, ClaimRecord] = OrderedDict()
        self._rule_engine = rule_engine or ClaimRuleEngine()

    # ── Registration ──────────────────────────────────────────────────

    def register(self, claim: ClaimRecord) -> ClaimRecord:
        """Register a claim. Rejects duplicate IDs.

        Runs hard rule enforcement before registration.
        """
        if not claim.claim_id:
            raise ValueError("Claim must have a non-empty claim_id")

        if claim.claim_id in self._claims:
            raise ClaimDuplicateError(
                f"Claim '{claim.claim_id}' is already registered."
            )

        # Derive validation classification FIRST
        self._rule_engine.apply_validation_classification(claim)

        # Enforce hard rules (requires correct classification)
        self._rule_engine.enforce_all_rules(claim)

        claim.recalculate_fingerprints()
        self._claims[claim.claim_id] = claim
        return claim

    def update(self, claim: ClaimRecord) -> ClaimRecord:
        """Update an existing claim. Must already be registered.

        Runs hard rule enforcement.
        """
        if claim.claim_id not in self._claims:
            raise ClaimNotFoundError(
                f"Claim '{claim.claim_id}' not found. Register it first."
            )

        self._rule_engine.apply_validation_classification(claim)
        self._rule_engine.enforce_all_rules(claim)
        claim.recalculate_fingerprints()
        self._claims[claim.claim_id] = claim
        return claim

    # ── Lookup ────────────────────────────────────────────────────────

    def get(self, claim_id: str) -> ClaimRecord:
        """Look up a claim by ID."""
        if claim_id not in self._claims:
            raise ClaimNotFoundError(f"Claim '{claim_id}' not found.")
        return self._claims[claim_id]

    def list_all(self) -> list[ClaimRecord]:
        """All claims in registration order."""
        return list(self._claims.values())

    def list_by_class(self, claim_class: str) -> list[ClaimRecord]:
        """Claims matching a primary claim class."""
        return [
            c for c in self._claims.values()
            if c.claim_class == claim_class
        ]

    def list_by_subject(self, entity_name: str) -> list[ClaimRecord]:
        """Claims whose subject entity name matches (case-insensitive)."""
        name_lower = entity_name.lower()
        return [
            c for c in self._claims.values()
            if name_lower in c.subject.entity_name.lower()
        ]

    def list_by_evidence(self, evidence_id: str) -> list[ClaimRecord]:
        """Claims linked to a specific evidence ID."""
        return [
            c for c in self._claims.values()
            if any(l.evidence_id == evidence_id for l in c.evidence_links)
        ]

    def list_by_status(self, status: str) -> list[ClaimRecord]:
        """Claims in a specific status."""
        return [
            c for c in self._claims.values()
            if c.status == status
        ]

    def list_by_validation(self, classification: str) -> list[ClaimRecord]:
        """Claims with a specific validation classification."""
        return [
            c for c in self._claims.values()
            if c.validation_classification == classification
        ]

    def list_contradicted(self) -> list[ClaimRecord]:
        """Claims that have both supporting and opposing evidence."""
        return [
            c for c in self._claims.values()
            if c.status in (ClaimStatus.CONTESTED.value, ClaimStatus.UNRESOLVED.value)
        ]

    def list_mock_only(self) -> list[ClaimRecord]:
        """Claims backed only by mock evidence."""
        result = []
        for c in self._claims.values():
            classification = self._rule_engine.derive_validation_classification(c)
            if classification in ("MOCK_ONLY", "CONTESTED_MOCK_ONLY"):
                result.append(c)
        return result

    # ── Lineage ───────────────────────────────────────────────────────

    def get_children(self, claim_id: str) -> list[ClaimRecord]:
        """Claims derived from the given parent."""
        return [
            c for c in self._claims.values()
            if claim_id in c.parent_claim_ids
        ]

    def get_parents(self, claim_id: str) -> list[ClaimRecord]:
        """Parent claims of the given claim."""
        claim = self.get(claim_id)
        parents = []
        for pid in claim.parent_claim_ids:
            try:
                parents.append(self.get(pid))
            except ClaimNotFoundError:
                pass
        return parents

    def get_lineage_chain(self, claim_id: str) -> list[ClaimRecord]:
        """Full lineage chain from root to this claim (inclusive)."""
        chain = []
        visited: set[str] = set()
        current_ids = [claim_id]

        while current_ids:
            cid = current_ids.pop(0)
            if cid in visited:
                continue
            visited.add(cid)
            try:
                claim = self.get(cid)
                chain.append(claim)
                current_ids.extend(claim.parent_claim_ids)
            except ClaimNotFoundError:
                pass

        return chain

    def get_superseded(self, claim_id: str) -> list[ClaimRecord]:
        """Claims superseded by the given claim."""
        return [
            c for c in self._claims.values()
            if c.superseded_claim_id == claim_id
        ]

    def get_superseding(self, claim_id: str) -> ClaimRecord | None:
        """The claim that supersedes the given claim, if any."""
        claim = self.get(claim_id)
        if claim.superseded_claim_id:
            try:
                return self.get(claim.superseded_claim_id)
            except ClaimNotFoundError:
                pass
        return None

    # ── Evidence operations ───────────────────────────────────────────

    def attach_evidence(
        self,
        claim_id: str,
        evidence_id: str,
        relationship: str = EvidenceRelationship.SUPPORTS.value,
        rationale: str = "",
        evidence_mode: str = "MOCK",
        connector_id: str = "",
        actor: str = "system",
    ) -> EvidenceLink:
        """Attach evidence to a claim with a typed relationship.

        Does NOT treat all evidence as supporting — relationship must be explicit.
        """
        claim = self.get(claim_id)

        # Check for duplicate link
        for existing in claim.evidence_links:
            if existing.evidence_id == evidence_id and existing.relationship == relationship:
                from .claim_errors import ClaimEvidenceDuplicateError
                raise ClaimEvidenceDuplicateError(
                    f"Evidence '{evidence_id}' already linked to claim '{claim_id}' "
                    f"with relationship '{relationship}'."
                )

        # Check for conflicting relationship
        opposing = {
            EvidenceRelationship.SUPPORTS.value: EvidenceRelationship.OPPOSES.value,
            EvidenceRelationship.OPPOSES.value: EvidenceRelationship.SUPPORTS.value,
        }
        if relationship in opposing:
            for existing in claim.evidence_links:
                if existing.evidence_id == evidence_id and existing.relationship == opposing[relationship]:
                    from .claim_errors import ClaimEvidenceConflictError
                    raise ClaimEvidenceConflictError(
                        f"Evidence '{evidence_id}' already linked as '{opposing[relationship]}'. "
                        f"Cannot add conflicting '{relationship}' relationship."
                    )

        link = EvidenceLink(
            claim_id=claim_id,
            evidence_id=evidence_id,
            relationship=relationship,
            rationale=rationale,
            actor=actor,
            evidence_mode=evidence_mode,
            connector_id=connector_id,
        )

        claim.evidence_links.append(link)
        self._rule_engine.apply_validation_classification(claim)
        claim.recalculate_fingerprints()

        # Auto-update status if appropriate
        if claim.status == ClaimStatus.PROPOSED.value:
            claim.status = ClaimStatus.EVIDENCE_ATTACHED.value
            claim.last_transition_at = link.created_at

        # Detect contradictions and auto-transition
        contradictions = self._rule_engine.detect_contradictions(claim)
        if contradictions:
            claim.status = ClaimStatus.CONTESTED.value
            claim.last_transition_at = link.created_at
            claim.warnings.append(
                f"Contradiction detected: {len(contradictions)} contradiction(s) created"
            )

        self._claims[claim_id] = claim
        return link

    # ── Inspection ────────────────────────────────────────────────────

    def count(self) -> int:
        return len(self._claims)

    def count_by_class(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for c in self._claims.values():
            cls = c.claim_class
            counts[cls] = counts.get(cls, 0) + 1
        return counts

    def count_by_status(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for c in self._claims.values():
            s = c.status
            counts[s] = counts.get(s, 0) + 1
        return counts

    def count_by_validation(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for c in self._claims.values():
            v = c.validation_classification
            counts[v] = counts.get(v, 0) + 1
        return counts

    def claim_ids(self) -> list[str]:
        return list(self._claims.keys())

    # ── Clear (test isolation) ────────────────────────────────────────

    def clear(self) -> None:
        self._claims.clear()

    def __len__(self) -> int:
        return len(self._claims)

    def __contains__(self, claim_id: str) -> bool:
        return claim_id in self._claims
