"""IngestionAgent — retrieves and validates authorized data from registered sources.

Domain: MINING_INGESTION
Inputs: registered_sources
Outputs: ingestion_records
"""

from __future__ import annotations

from typing import Any

from synthera.enterprise.mining.ingestion import IngestionEngine
from synthera.enterprise.mining.source_registry import MiningSourceRegistry
from synthera.enterprise.orchestration.orchestration_types import (
    SpecialistCapability,
    SpecialistPlugin,
)


class IngestionAgent(SpecialistPlugin):
    """Retrieves and validates authorized data from registered sources."""

    @property
    def capability(self) -> SpecialistCapability:
        return SpecialistCapability(
            name="IngestionAgent",
            description="Retrieves and validates authorized data from registered sources",
            domain="MINING_INGESTION",
            version="1.0.0",
            input_artifacts=["registered_sources"],
            output_artifacts=["ingestion_records"],
        )

    def execute(self, inputs: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
        """Ingest data from registered sources.

        Args:
            inputs: Must contain 'registered_sources' — list of source dicts.
            context: Execution context (tenant_id, job_id, etc.).

        Returns:
            Dict with 'artifacts' and 'metadata'.
        """
        try:
            registered_sources = inputs.get("registered_sources", [])
            if not isinstance(registered_sources, list):
                registered_sources = []

            tenant_id = context.get("tenant_id", "")
            job_id = context.get("job_id", "")

            registry = MiningSourceRegistry()
            engine = IngestionEngine(source_registry=registry)

            records: list[dict] = []
            for src in registered_sources:
                source_id = src.get("source_id", "")
                if not source_id:
                    continue

                # Check if the source has raw content to ingest
                content = src.get("content") or src.get("payload", "")
                if not content:
                    continue

                try:
                    record = engine.ingest(
                        source_id=source_id,
                        tenant_id=tenant_id,
                        content=str(content),
                        job_id=job_id,
                        original_reference=src.get("reference", ""),
                        metadata=src.get("metadata"),
                    )
                    records.append(record.to_dict())
                except Exception:
                    # Individual source failure is non-fatal
                    continue

            return {
                "artifacts": records,
                "metadata": {
                    "specialist": self.capability.name,
                    "domain": self.capability.domain,
                    "tenant_id": tenant_id,
                    "job_id": job_id,
                    "total_sources_processed": len(registered_sources),
                    "total_records_ingested": len(records),
                },
            }
        except Exception:
            return {
                "artifacts": [],
                "metadata": {
                    "specialist": self.capability.name,
                    "domain": self.capability.domain,
                    "error": "Ingestion failed — returning empty records",
                },
            }
