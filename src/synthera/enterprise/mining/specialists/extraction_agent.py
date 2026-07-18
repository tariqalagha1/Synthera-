"""ExtractionAgent — converts raw content into structured facts and entities.

Domain: MINING_EXTRACTION
Inputs: normalized_records
Outputs: extracted_facts
"""

from __future__ import annotations

from typing import Any

from synthera.enterprise.mining.extraction import InformationExtractor
from synthera.enterprise.mining.mining_types import NormalizedRecord
from synthera.enterprise.orchestration.orchestration_types import (
    SpecialistCapability,
    SpecialistPlugin,
)


class ExtractionAgent(SpecialistPlugin):
    """Converts normalized records into structured ExtractedFact instances."""

    @property
    def capability(self) -> SpecialistCapability:
        return SpecialistCapability(
            name="ExtractionAgent",
            description="Converts raw content into structured facts and entities",
            domain="MINING_EXTRACTION",
            version="1.0.0",
            input_artifacts=["normalized_records"],
            output_artifacts=["extracted_facts"],
        )

    def execute(self, inputs: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
        """Extract structured facts from normalized records.

        Args:
            inputs: Must contain 'normalized_records' — list of dicts.
            context: Execution context (tenant_id, etc.).

        Returns:
            Dict with 'artifacts' (list of fact dicts) and 'metadata'.
        """
        try:
            normalized_dicts = inputs.get("normalized_records", [])
            if not isinstance(normalized_dicts, list):
                normalized_dicts = []

            tenant_id = context.get("tenant_id", "")
            job_id = context.get("job_id", "")

            # Rebuild NormalizedRecord instances
            records: list[NormalizedRecord] = []
            for d in normalized_dicts:
                try:
                    records.append(NormalizedRecord(**d))
                except Exception:
                    continue

            extractor = InformationExtractor(
                tenant_id=tenant_id,
                job_id=job_id,
            )

            all_facts: list[dict] = []
            for rec in records:
                # Extract text from the normalized record
                text = _record_to_text(rec)
                if not text:
                    continue

                try:
                    facts = extractor.extract_entities(
                        text,
                        context={
                            "source_reference": rec.ingestion_id,
                            "source_record_id": rec.record_id,
                        },
                    )
                    all_facts.extend([f.to_dict() for f in facts])
                except Exception:
                    continue

            return {
                "artifacts": all_facts,
                "metadata": {
                    "specialist": self.capability.name,
                    "domain": self.capability.domain,
                    "tenant_id": tenant_id,
                    "job_id": job_id,
                    "total_records_processed": len(records),
                    "total_facts_extracted": len(all_facts),
                },
            }
        except Exception:
            return {
                "artifacts": [],
                "metadata": {
                    "specialist": self.capability.name,
                    "domain": self.capability.domain,
                    "error": "Extraction failed — returning empty facts",
                },
            }


def _record_to_text(rec: NormalizedRecord) -> str:
    """Convert a normalized record to a text blob for extraction."""
    parts: list[str] = []

    # Prioritize normalized_record dict fields
    if isinstance(rec.normalized_record, dict):
        for value in rec.normalized_record.values():
            if isinstance(value, str) and value.strip():
                parts.append(value)

    # Fall back to original if normalized is sparse
    if not parts and isinstance(rec.original_record, dict):
        for value in rec.original_record.values():
            if isinstance(value, str) and value.strip():
                parts.append(value)

    return "\n".join(parts)
