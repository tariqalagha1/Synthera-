"""DataQualityAgent — checks completeness, consistency, duplicates, and reliability.

Domain: MINING_DATA_QUALITY
Inputs: ingestion_records, normalized_records
Outputs: quality_report, quality_issues
"""

from __future__ import annotations

from typing import Any

from synthera.enterprise.mining.mining_types import (
    IngestionRecord,
    MiningDataSource,
    NormalizedRecord,
)
from synthera.enterprise.mining.quality_controls import DataQualityEngine
from synthera.enterprise.orchestration.orchestration_types import (
    SpecialistCapability,
    SpecialistPlugin,
)


class DataQualityAgent(SpecialistPlugin):
    """Assesses data quality across ingestion and normalization stages."""

    @property
    def capability(self) -> SpecialistCapability:
        return SpecialistCapability(
            name="DataQualityAgent",
            description="Checks completeness, consistency, duplicates, and reliability of mined data",
            domain="MINING_DATA_QUALITY",
            version="1.0.0",
            input_artifacts=["ingestion_records", "normalized_records"],
            output_artifacts=["quality_report", "quality_issues"],
        )

    def execute(self, inputs: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
        """Run quality checks across ingestion records and normalized records.

        Args:
            inputs: 'ingestion_records' (list of dicts) and 'normalized_records'
                    (list of dicts).
            context: Execution context (tenant_id, etc.).

        Returns:
            Dict with 'artifacts' (quality_report) and 'metadata'.
        """
        try:
            ingestion_dicts = inputs.get("ingestion_records", [])
            normalized_dicts = inputs.get("normalized_records", [])

            if not isinstance(ingestion_dicts, list):
                ingestion_dicts = []
            if not isinstance(normalized_dicts, list):
                normalized_dicts = []

            engine = DataQualityEngine()

            # Reconstruct ingestion records
            ingestion_records = _rebuild_ingestion_records(ingestion_dicts)

            # Reconstruct normalized records and extract source info
            normalized_records = _rebuild_normalized_records(normalized_dicts)
            sources = _extract_sources(ingestion_records)

            all_issues: list[dict] = []

            # Assess each ingestion record
            for ing in ingestion_records:
                issues = engine.assess_ingestion(ing)
                all_issues.extend([_issue_to_dict(i) for i in issues])

            # Assess each normalized record
            for rec in normalized_records:
                issues = engine.assess_record(rec)
                all_issues.extend([_issue_to_dict(i) for i in issues])

            # Assess sources
            for src in sources:
                issues = engine.assess_source(src)
                all_issues.extend([_issue_to_dict(i) for i in issues])

            # Cross-record consistency
            consistency_issues = engine.check_consistency(normalized_records)
            all_issues.extend([_issue_to_dict(i) for i in consistency_issues])

            quality_report = {
                "total_issues": len(all_issues),
                "ingestions_assessed": len(ingestion_records),
                "records_assessed": len(normalized_records),
                "sources_assessed": len(sources),
                "critical_count": sum(1 for i in all_issues if i.get("severity") == "CRITICAL"),
                "error_count": sum(1 for i in all_issues if i.get("severity") == "ERROR"),
                "warning_count": sum(1 for i in all_issues if i.get("severity") == "WARNING"),
                "info_count": sum(1 for i in all_issues if i.get("severity") == "INFO"),
            }

            return {
                "artifacts": quality_report,
                "metadata": {
                    "specialist": self.capability.name,
                    "domain": self.capability.domain,
                    "quality_issues": all_issues,
                },
            }
        except Exception:
            return {
                "artifacts": {
                    "total_issues": 0,
                    "ingestions_assessed": 0,
                    "records_assessed": 0,
                    "sources_assessed": 0,
                },
                "metadata": {
                    "specialist": self.capability.name,
                    "domain": self.capability.domain,
                    "quality_issues": [],
                    "error": "Data quality assessment failed",
                },
            }


def _rebuild_ingestion_records(dicts: list[dict]) -> list[IngestionRecord]:
    """Rebuild IngestionRecord instances from dicts."""
    records: list[IngestionRecord] = []
    for d in dicts:
        try:
            records.append(IngestionRecord(**d))
        except Exception:
            continue
    return records


def _rebuild_normalized_records(dicts: list[dict]) -> list[NormalizedRecord]:
    """Rebuild NormalizedRecord instances from dicts."""
    records: list[NormalizedRecord] = []
    for d in dicts:
        try:
            records.append(NormalizedRecord(**d))
        except Exception:
            continue
    return records


def _extract_sources(
    ingestion_records: list[IngestionRecord],
) -> list[MiningDataSource]:
    """Derive MiningDataSource references from ingestion records."""
    sources: list[MiningDataSource] = []
    seen: set[str] = set()
    for ing in ingestion_records:
        if ing.source_id and ing.source_id not in seen:
            seen.add(ing.source_id)
            sources.append(MiningDataSource(source_id=ing.source_id))
    return sources


def _issue_to_dict(issue: Any) -> dict:
    """Convert a QualityIssue to a plain dict."""
    try:
        return issue.to_dict()
    except Exception:
        return {
            "issue_id": getattr(issue, "issue_id", ""),
            "issue_type": getattr(issue, "issue_type", ""),
            "severity": getattr(issue, "severity", "WARNING"),
            "description": getattr(issue, "description", ""),
            "recommendation": getattr(issue, "recommendation", ""),
        }
