"""EvidenceAgent — links findings to supporting and contradicting sources.

Domain: MINING_EVIDENCE
Inputs: extracted_facts, mined_patterns, resolved_entities
Outputs: enriched_findings, evidence_references
"""

from __future__ import annotations

from typing import Any

from synthera.enterprise.mining.finding_enrichment import FindingEnrichmentEngine
from synthera.enterprise.mining.mining_types import (
    ExtractedFact,
    MinedPattern,
    ResolvedEntity,
)
from synthera.enterprise.orchestration.orchestration_types import (
    SpecialistCapability,
    SpecialistPlugin,
)


class EvidenceAgent(SpecialistPlugin):
    """Enriches findings with supporting/contradicting evidence from mining pipeline data."""

    @property
    def capability(self) -> SpecialistCapability:
        return SpecialistCapability(
            name="EvidenceAgent",
            description="Links findings to supporting and contradicting sources with full provenance",
            domain="MINING_EVIDENCE",
            version="1.0.0",
            input_artifacts=["extracted_facts", "mined_patterns", "resolved_entities"],
            output_artifacts=["enriched_findings", "evidence_references"],
        )

    def execute(self, inputs: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
        """Enrich findings with evidence from facts, patterns, and entities.

        Args:
            inputs: 'extracted_facts', 'mined_patterns', 'resolved_entities'
                    (lists of dicts).
            context: Execution context (tenant_id, finding_id, etc.).

        Returns:
            Dict with 'artifacts' (enriched findings) and 'metadata'.
        """
        try:
            fact_dicts = inputs.get("extracted_facts", [])
            pattern_dicts = inputs.get("mined_patterns", [])
            entity_dicts = inputs.get("resolved_entities", [])

            if not isinstance(fact_dicts, list):
                fact_dicts = []
            if not isinstance(pattern_dicts, list):
                pattern_dicts = []
            if not isinstance(entity_dicts, list):
                entity_dicts = []

            tenant_id = context.get("tenant_id", "")
            finding_id = context.get("finding_id", "FIND-001")

            # Rebuild domain objects
            facts: list[ExtractedFact] = [
                ExtractedFact(**d) for d in fact_dicts
                if isinstance(d, dict)
            ]
            patterns: list[MinedPattern] = [
                MinedPattern(**d) for d in pattern_dicts
                if isinstance(d, dict)
            ]
            entities: list[ResolvedEntity] = [
                ResolvedEntity(**d) for d in entity_dicts
                if isinstance(d, dict)
            ]

            engine = FindingEnrichmentEngine()
            enriched = engine.enrich_finding(
                finding_id=finding_id,
                facts=facts,
                patterns=patterns,
                entities=entities,
                job_context={
                    "tenant_id": tenant_id,
                    "finding_description": context.get("finding_description", finding_id),
                },
            )

            enriched_dict = enriched.to_dict()

            # Extract evidence references
            evidence_refs: list[dict] = []
            for ref in enriched.supporting_evidence:
                evidence_refs.append(_ref_to_dict(ref, "SUPPORTING"))
            for ref in enriched.contradicting_evidence:
                evidence_refs.append(_ref_to_dict(ref, "CONTRADICTING"))

            return {
                "artifacts": enriched_dict,
                "metadata": {
                    "specialist": self.capability.name,
                    "domain": self.capability.domain,
                    "tenant_id": tenant_id,
                    "finding_id": finding_id,
                    "total_supporting": len(enriched.supporting_evidence),
                    "total_contradicting": len(enriched.contradicting_evidence),
                    "evidence_references": evidence_refs,
                    "priority_score": enriched.scores.priority_score if enriched.scores else 0,
                },
            }
        except Exception:
            return {
                "artifacts": {},
                "metadata": {
                    "specialist": self.capability.name,
                    "domain": self.capability.domain,
                    "evidence_references": [],
                    "error": "Evidence enrichment failed",
                },
            }


def _ref_to_dict(ref: Any, direction: str) -> dict:
    """Convert an EvidenceReference to a plain dict with a direction label."""
    try:
        d = ref.to_dict()
        d["direction"] = direction
        return d
    except Exception:
        return {
            "evidence_id": getattr(ref, "evidence_id", ""),
            "source_ref": getattr(ref, "source_ref", ""),
            "direction": direction,
        }
