"""Phase 5C: Contradiction Adjudicator — typed contradiction analysis.

Deterministic categorization and resolution of contradictions between
supporting and opposing evidence. Appends adjudication records without
erasing original contradiction records.
"""

from __future__ import annotations

from .claim_types import (
    ClaimRecord, ContradictionRecord, ContradictionStatus,
    EvidenceLink, EvidenceRelationship,
)
from .verification_types import (
    AdjudicationOutcome,
    ContradictionAdjudicationEntry,
    ContradictionCategory,
)


class ContradictionAdjudicator:
    """Analyzes and categorizes contradictions between evidence items.

    Produces deterministic resolution outcomes without erasing
    the original contradiction records. Appends adjudication records.
    """

    def categorize_contradiction(
        self,
        support_link: EvidenceLink,
        oppose_link: EvidenceLink,
        claim: ClaimRecord,
    ) -> str:
        """Categorize the type of contradiction between two evidence links."""
        # Check scope differences
        if support_link.connector_id != oppose_link.connector_id:
            # Different sources — check if it's a source-quality conflict
            return ContradictionCategory.EVIDENCE_QUALITY_CONFLICT.value

        # Mock vs live
        if (support_link.evidence_mode == "MOCK" and oppose_link.evidence_mode == "LIVE") or \
           (support_link.evidence_mode == "LIVE" and oppose_link.evidence_mode == "MOCK"):
            return ContradictionCategory.MOCK_VS_LIVE_CONFLICT.value

        # Default: direct factual contradiction
        return ContradictionCategory.DIRECT_FACTUAL.value

    def resolve_contradiction(
        self,
        contradiction: ContradictionRecord,
        claim: ClaimRecord,
        support_links: list[EvidenceLink],
        oppose_links: list[EvidenceLink],
    ) -> ContradictionAdjudicationEntry:
        """Determine the resolution outcome for a contradiction.

        Preserves the original contradiction record. Returns an
        adjudication entry that is appended, not a replacement.
        """

        entry = ContradictionAdjudicationEntry(
            contradiction_id=contradiction.contradiction_id,
        )

        # Categorize
        if support_links and oppose_links:
            entry.category = self.categorize_contradiction(
                support_links[0], oppose_links[0], claim
            )
        else:
            entry.category = ContradictionCategory.DIRECT_FACTUAL.value

        # Determine outcome
        entry.outcome = self._determine_outcome(contradiction, claim, support_links, oppose_links)
        entry.rationale = self._build_rationale(entry, support_links, oppose_links)

        if entry.outcome == AdjudicationOutcome.RESOLVED_BY_SCOPE.value:
            entry.scope_fields = {
                "population": claim.scope.population,
                "dose": claim.scope.dose,
                "endpoint": claim.scope.endpoint,
            }

        return entry

    def _determine_outcome(
        self,
        contradiction: ContradictionRecord,
        claim: ClaimRecord,
        support_links: list[EvidenceLink],
        oppose_links: list[EvidenceLink],
    ) -> str:
        """Determine resolution outcome for the contradiction."""

        # Scope-based resolution
        if contradiction.contradiction_type == ContradictionRecord.__dataclass_fields__[
            "contradiction_type"
        ].default:
            # Check if scope fields explain the contradiction
            if claim.scope.population and contradiction.population_difference:
                return AdjudicationOutcome.RESOLVED_BY_SCOPE.value
            if claim.scope.dose and "dose" in (contradiction.scope_disagreement or "").lower():
                return AdjudicationOutcome.RESOLVED_BY_SCOPE.value

        # Source authority
        if contradiction.contradiction_type == "SOURCE":
            return AdjudicationOutcome.RESOLVED_BY_SOURCE_AUTHORITY.value

        # Version conflict
        if contradiction.contradiction_type == "SOURCE_VERSION":
            return AdjudicationOutcome.RESOLVED_BY_VERSION.value

        # Temporal
        if contradiction.contradiction_type == "TEMPORAL":
            return AdjudicationOutcome.RESOLVED_BY_TEMPORAL_ORDER.value

        # Default: material and unresolved
        return AdjudicationOutcome.MATERIAL_AND_UNRESOLVED.value

    def _build_rationale(
        self,
        entry: ContradictionAdjudicationEntry,
        support_links: list[EvidenceLink],
        oppose_links: list[EvidenceLink],
    ) -> str:
        n_support = len(support_links)
        n_oppose = len(oppose_links)
        return (
            f"Contradiction ({entry.category}): {n_support} supporting vs {n_oppose} opposing. "
            f"Resolution: {entry.outcome}."
        )
