"""SourceDiscoveryAgent — finds relevant approved data sources for a mining job.

Domain: MINING_SOURCE_DISCOVERY
Inputs: mining_context, job_config
Outputs: registered_sources, source_inventory
"""

from __future__ import annotations

from typing import Any

from synthera.enterprise.mining.source_registry import MiningSourceRegistry
from synthera.enterprise.orchestration.orchestration_types import (
    SpecialistCapability,
    SpecialistPlugin,
)


class SourceDiscoveryAgent(SpecialistPlugin):
    """Discovers and filters approved data sources for a mining job."""

    @property
    def capability(self) -> SpecialistCapability:
        return SpecialistCapability(
            name="SourceDiscoveryAgent",
            description="Finds relevant approved data sources for a mining job",
            domain="MINING_SOURCE_DISCOVERY",
            version="1.0.0",
            input_artifacts=["mining_context", "job_config"],
            output_artifacts=["registered_sources", "source_inventory"],
        )

    def execute(self, inputs: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
        """Discover authorised sources matching the job configuration.

        Args:
            inputs: Must contain 'mining_context' and 'job_config'.
            context: Execution context (tenant_id, job_id, etc.).

        Returns:
            Dict with 'artifacts' and 'metadata'.
        """
        try:
            mining_context = inputs.get("mining_context", {})
            job_config = inputs.get("job_config", {})

            tenant_id = context.get("tenant_id", mining_context.get("tenant_id", ""))
            source_ids = _extract_source_ids(mining_context, job_config)

            registry = MiningSourceRegistry()

            registered_sources: list[dict] = []
            for sid in source_ids:
                try:
                    source = registry.get(sid)
                    registered_sources.append(source.to_dict())
                except Exception:
                    # Source not found — skip gracefully
                    continue

            return {
                "artifacts": registered_sources,
                "metadata": {
                    "specialist": self.capability.name,
                    "domain": self.capability.domain,
                    "tenant_id": tenant_id,
                    "total_sources_found": len(registered_sources),
                    "requested_source_ids": source_ids,
                },
            }
        except Exception:
            return {
                "artifacts": [],
                "metadata": {
                    "specialist": self.capability.name,
                    "domain": self.capability.domain,
                    "error": "Source discovery failed — returning empty inventory",
                },
            }


def _extract_source_ids(
    mining_context: dict[str, Any], job_config: dict[str, Any]
) -> list[str]:
    """Pull source IDs from mining context or job configuration."""
    source_ids: list[str] = []

    # From mining_context directly
    if isinstance(mining_context.get("source_ids"), list):
        source_ids.extend(mining_context["source_ids"])

    # From job_config
    if isinstance(job_config.get("source_ids"), list):
        source_ids.extend(job_config["source_ids"])

    # Deduplicate while preserving order
    seen: set[str] = set()
    result: list[str] = []
    for sid in source_ids:
        if sid not in seen:
            seen.add(sid)
            result.append(sid)

    return result
