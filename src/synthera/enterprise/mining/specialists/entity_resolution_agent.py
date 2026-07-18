"""EntityResolutionAgent — links records referring to the same entity.

Domain: MINING_ENTITY_RESOLUTION
Inputs: extracted_facts
Outputs: resolved_entities, merge_records
"""

from __future__ import annotations

from typing import Any

from synthera.enterprise.mining.entity_resolution import EntityResolutionEngine
from synthera.enterprise.mining.mining_types import ExtractedFact
from synthera.enterprise.orchestration.orchestration_types import (
    SpecialistCapability,
    SpecialistPlugin,
)


class EntityResolutionAgent(SpecialistPlugin):
    """Resolves extracted facts into consolidated entities via matching and merging."""

    @property
    def capability(self) -> SpecialistCapability:
        return SpecialistCapability(
            name="EntityResolutionAgent",
            description="Links records referring to the same entity via multi-strategy matching",
            domain="MINING_ENTITY_RESOLUTION",
            version="1.0.0",
            input_artifacts=["extracted_facts"],
            output_artifacts=["resolved_entities", "merge_records"],
        )

    def execute(self, inputs: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
        """Resolve extracted facts into consolidated entities.

        Args:
            inputs: Must contain 'extracted_facts' — list of fact dicts.
            context: Execution context (tenant_id, job_id, etc.).

        Returns:
            Dict with 'artifacts' (resolved_entities + merge_records) and 'metadata'.
        """
        try:
            fact_dicts = inputs.get("extracted_facts", [])
            if not isinstance(fact_dicts, list):
                fact_dicts = []

            tenant_id = context.get("tenant_id", "")
            job_id = context.get("job_id", "")

            # Rebuild ExtractedFact instances
            facts: list[ExtractedFact] = []
            for d in fact_dicts:
                try:
                    facts.append(ExtractedFact(**d))
                except Exception:
                    continue

            engine = EntityResolutionEngine(
                tenant_id=tenant_id,
                job_id=job_id,
            )

            resolved_entities = engine.resolve(facts)

            entity_dicts = [e.to_dict() for e in resolved_entities]

            # Collect merge records from the engine's internal registry
            merge_records = [
                mr.to_dict()
                for mr in getattr(engine, "_merge_registry", {}).values()
            ]

            return {
                "artifacts": entity_dicts,
                "metadata": {
                    "specialist": self.capability.name,
                    "domain": self.capability.domain,
                    "tenant_id": tenant_id,
                    "job_id": job_id,
                    "total_facts_resolved": len(facts),
                    "total_resolved_entities": len(resolved_entities),
                    "merge_records": merge_records,
                },
            }
        except Exception:
            return {
                "artifacts": [],
                "metadata": {
                    "specialist": self.capability.name,
                    "domain": self.capability.domain,
                    "merge_records": [],
                    "error": "Entity resolution failed — returning empty entities",
                },
            }
