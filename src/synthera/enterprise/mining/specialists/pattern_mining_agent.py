"""PatternMiningAgent — detects trends, clusters, sequences, and anomalies.

Domain: MINING_PATTERN_MINING
Inputs: extracted_facts, normalized_records
Outputs: mined_patterns
"""

from __future__ import annotations

from typing import Any

from synthera.enterprise.mining.mining_types import ExtractedFact, NormalizedRecord
from synthera.enterprise.mining.pattern_mining import PatternMiningEngine
from synthera.enterprise.orchestration.orchestration_types import (
    SpecialistCapability,
    SpecialistPlugin,
)


class PatternMiningAgent(SpecialistPlugin):
    """Runs all applicable pattern mining methods on extracted facts and records."""

    @property
    def capability(self) -> SpecialistCapability:
        return SpecialistCapability(
            name="PatternMiningAgent",
            description="Detects trends, clusters, sequences, and anomalies in mined data",
            domain="MINING_PATTERN_MINING",
            version="1.0.0",
            input_artifacts=["extracted_facts", "normalized_records"],
            output_artifacts=["mined_patterns"],
        )

    def execute(self, inputs: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
        """Mine patterns from extracted facts and normalized records.

        Args:
            inputs: 'extracted_facts' (list of dicts) and 'normalized_records'
                    (list of dicts).
            context: Execution context (tenant_id, job_id, etc.).

        Returns:
            Dict with 'artifacts' (list of pattern dicts) and 'metadata'.
        """
        try:
            fact_dicts = inputs.get("extracted_facts", [])
            record_dicts = inputs.get("normalized_records", [])

            if not isinstance(fact_dicts, list):
                fact_dicts = []
            if not isinstance(record_dicts, list):
                record_dicts = []

            tenant_id = context.get("tenant_id", "")
            job_id = context.get("job_id", "")

            # Rebuild facts
            facts: list[ExtractedFact] = []
            for d in fact_dicts:
                try:
                    facts.append(ExtractedFact(**d))
                except Exception:
                    continue

            # Rebuild records
            records: list[NormalizedRecord] = []
            for d in record_dicts:
                try:
                    records.append(NormalizedRecord(**d))
                except Exception:
                    continue

            engine = PatternMiningEngine()
            config = {
                "tenant_id": tenant_id,
                "job_id": job_id,
            }

            patterns = engine.mine_all(facts=facts, records=records, config=config)
            pattern_dicts = [p.to_dict() for p in patterns]

            # Categorise by pattern type
            type_counts: dict[str, int] = {}
            for p in patterns:
                key = p.pattern_type.value if hasattr(p.pattern_type, "value") else str(p.pattern_type)
                type_counts[key] = type_counts.get(key, 0) + 1

            return {
                "artifacts": pattern_dicts,
                "metadata": {
                    "specialist": self.capability.name,
                    "domain": self.capability.domain,
                    "tenant_id": tenant_id,
                    "job_id": job_id,
                    "total_patterns": len(patterns),
                    "patterns_by_type": type_counts,
                },
            }
        except Exception:
            return {
                "artifacts": [],
                "metadata": {
                    "specialist": self.capability.name,
                    "domain": self.capability.domain,
                    "error": "Pattern mining failed — returning empty patterns",
                },
            }
