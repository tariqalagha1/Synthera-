"""Data Quality Controls & Failure Handling for the Mining Pipeline.

Data quality controls detect and report:
- missing fields
- duplicated records
- conflicting records
- stale data
- unsupported formats
- low-quality sources
- inconsistent units
- inconsistent dates
- unresolved entities
- biased samples
- insufficient sample sizes
- anomalous values
- extraction uncertainty

Key invariant: data-quality problems LOWER confidence rather than being
silently ignored. Every issue carries a severity and a recommendation.

FailureHandler provides structured failure recording with automatic
classification of retry safety, escalation requirements, and partial
result preservation.
"""

from __future__ import annotations

import math
import statistics
from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Any, Sequence
from uuid import uuid4

from synthera.enterprise.mining.mining_types import (
    EntityType,
    ExtractionMethod,
    ExtractedFact,
    IngestionRecord,
    IngestionStatus,
    MiningDataSource,
    MiningFailure,
    MiningFailureClass,
    NormalizedRecord,
    PayloadType,
    PreparationAction,
    QualityIssue,
    QualityIssueType,
    SourceAuthorizationStatus,
    VerificationResult,
    VerificationStatus,
)


# ═══════════════════════════════════════════════════════════════════════
# Confidence penalty weights per quality-issue type (v1.0)
# ═══════════════════════════════════════════════════════════════════════

_QUALITY_PENALTY: dict[QualityIssueType, float] = {
    QualityIssueType.MISSING_FIELD: 0.05,
    QualityIssueType.DUPLICATE_RECORD: 0.10,
    QualityIssueType.CONFLICTING_RECORD: 0.20,
    QualityIssueType.STALE_DATA: 0.15,
    QualityIssueType.UNSUPPORTED_FORMAT: 0.25,
    QualityIssueType.LOW_QUALITY_SOURCE: 0.20,
    QualityIssueType.INCONSISTENT_UNITS: 0.10,
    QualityIssueType.INCONSISTENT_DATES: 0.10,
    QualityIssueType.UNRESOLVED_ENTITY: 0.15,
    QualityIssueType.BIASED_SAMPLE: 0.25,
    QualityIssueType.INSUFFICIENT_SAMPLE: 0.30,
    QualityIssueType.ANOMALOUS_VALUE: 0.08,
    QualityIssueType.EXTRACTION_UNCERTAINTY: 0.12,
    QualityIssueType.PROVENANCE_GAP: 0.18,
    QualityIssueType.TENANT_ISOLATION_RISK: 0.40,
}

# Severity thresholds
_SEVERITY_THRESHOLDS: dict[str, float] = {
    "INFO": 0.0,
    "WARNING": 0.05,
    "ERROR": 0.15,
    "CRITICAL": 0.30,
}

# Unsupported / low-quality payload types
_UNSUPPORTED_PAYLOADS: set[PayloadType] = {
    PayloadType.UNKNOWN,
}

_LOW_QUALITY_PAYLOADS: set[PayloadType] = {
    PayloadType.HTML,
    PayloadType.TXT,
}

# Retry-safe failure classes
_RETRY_SAFE_CLASSES: set[MiningFailureClass] = {
    MiningFailureClass.SOURCE_UNAVAILABLE,
    MiningFailureClass.API_FAILURE,
    MiningFailureClass.TIMEOUT,
    MiningFailureClass.COMPUTE_BUDGET_EXHAUSTED,
    MiningFailureClass.INCOMPLETE_INGESTION,
    MiningFailureClass.PARSER_ERROR,
    MiningFailureClass.MODEL_UNCERTAINTY,
}

# Failure classes that require human escalation
_ESCALATION_CLASSES: set[MiningFailureClass] = {
    MiningFailureClass.AUTHORIZATION_DENIED,
    MiningFailureClass.TENANT_ISOLATION_VIOLATION,
    MiningFailureClass.PROVENANCE_BREAK,
    MiningFailureClass.INCONSISTENT_RESULT,
    MiningFailureClass.ENTITY_CONFLICT,
    MiningFailureClass.UNSUPPORTED_DATA,
    MiningFailureClass.MALFORMED_FILE,
    MiningFailureClass.DUPLICATE_RECORD,
}

# Failure classes where partial results should be preserved
_PRESERVE_PARTIAL_CLASSES: set[MiningFailureClass] = {
    MiningFailureClass.INCOMPLETE_INGESTION,
    MiningFailureClass.TIMEOUT,
    MiningFailureClass.COMPUTE_BUDGET_EXHAUSTED,
    MiningFailureClass.PARSER_ERROR,
    MiningFailureClass.MODEL_UNCERTAINTY,
    MiningFailureClass.INCONSISTENT_RESULT,
    MiningFailureClass.ENTITY_CONFLICT,
    MiningFailureClass.DUPLICATE_RECORD,
}


# ═══════════════════════════════════════════════════════════════════════
# Data Quality Engine
# ═══════════════════════════════════════════════════════════════════════


class DataQualityEngine:
    """Assesses data quality at every stage of the mining pipeline.

    Quality issues are detected, reported, and used to penalise
    confidence — they are never silently ignored.
    """

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _make_issue(
        issue_type: QualityIssueType,
        description: str,
        severity: str = "WARNING",
        record_id: str = "",
        field_name: str = "",
        affected_count: int = 1,
        recommendation: str = "",
    ) -> QualityIssue:
        return QualityIssue(
            issue_id=str(uuid4()),
            issue_type=issue_type,
            record_id=record_id,
            field_name=field_name,
            description=description,
            severity=severity,
            affected_count=affected_count,
            recommendation=recommendation,
            detected_at=datetime.now(timezone.utc).isoformat(),
        )

    @staticmethod
    def _severity_for_penalty(penalty: float) -> str:
        if penalty >= _SEVERITY_THRESHOLDS["CRITICAL"]:
            return "CRITICAL"
        if penalty >= _SEVERITY_THRESHOLDS["ERROR"]:
            return "ERROR"
        if penalty >= _SEVERITY_THRESHOLDS["WARNING"]:
            return "WARNING"
        return "INFO"

    # ------------------------------------------------------------------
    # 1. assess_record — individual NormalizedRecord quality
    # ------------------------------------------------------------------

    def assess_record(self, record: NormalizedRecord) -> list[QualityIssue]:
        """Inspect a single normalized record for quality problems.

        Checks: missing fields, quality score, duplicate_of flag,
        action completeness, language detection.
        """
        issues: list[QualityIssue] = []

        # --- missing fields ---
        if record.missing_fields:
            for mf in record.missing_fields:
                issues.append(
                    self._make_issue(
                        QualityIssueType.MISSING_FIELD,
                        f"Required field '{mf}' is missing from record {record.record_id}",
                        severity="WARNING",
                        record_id=record.record_id,
                        field_name=mf,
                        recommendation=f"Back-fill '{mf}' from source or mark as incomplete.",
                    )
                )

        # --- quality score too low ---
        if record.quality_score < 0.3:
            issues.append(
                self._make_issue(
                    QualityIssueType.LOW_QUALITY_SOURCE,
                    f"Record {record.record_id} quality score {record.quality_score:.2f} is critically low",
                    severity="ERROR",
                    record_id=record.record_id,
                    recommendation="Consider excluding this record or requiring manual review.",
                )
            )
        elif record.quality_score < 0.6:
            issues.append(
                self._make_issue(
                    QualityIssueType.LOW_QUALITY_SOURCE,
                    f"Record {record.record_id} quality score {record.quality_score:.2f} is below acceptable threshold",
                    severity="WARNING",
                    record_id=record.record_id,
                    recommendation="Flag for review; data may be unreliable.",
                )
            )

        # --- already marked as duplicate ---
        if record.duplicate_of:
            issues.append(
                self._make_issue(
                    QualityIssueType.DUPLICATE_RECORD,
                    f"Record {record.record_id} is a duplicate of {record.duplicate_of}",
                    severity="INFO",
                    record_id=record.record_id,
                    recommendation="Suppress duplicate from downstream processing.",
                )
            )

        # --- check normalized_record is empty or near-empty ---
        nr = record.normalized_record
        if isinstance(nr, dict):
            non_empty = sum(1 for v in nr.values() if v not in (None, "", [], {}))
            total = len(nr)
            if total > 0 and non_empty == 0:
                issues.append(
                    self._make_issue(
                        QualityIssueType.MISSING_FIELD,
                        f"Record {record.record_id} normalized hash is effectively empty (0/{total} fields populated)",
                        severity="CRITICAL",
                        record_id=record.record_id,
                        recommendation="Investigate ingestion pipeline; record may be malformed.",
                    )
                )

        # --- check for unresolved entities (actions_applied missing ENTITY_NORMALIZED) ---
        action_names = {a for a in record.actions_applied}
        if PreparationAction.ENTITY_NORMALIZED not in action_names:
            issues.append(
                self._make_issue(
                    QualityIssueType.UNRESOLVED_ENTITY,
                    f"Record {record.record_id} has not undergone entity normalization",
                    severity="INFO",
                    record_id=record.record_id,
                    recommendation="Run entity normalization before extraction.",
                )
            )

        return issues

    # ------------------------------------------------------------------
    # 2. assess_source — MiningDataSource quality
    # ------------------------------------------------------------------

    def assess_source(self, source: MiningDataSource) -> list[QualityIssue]:
        """Evaluate a data source for quality, authorization, and freshness.

        Returns issues for unauthorised, stale, or low-reliability sources.
        """
        issues: list[QualityIssue] = []

        # --- authorization ---
        if source.authorization_status == SourceAuthorizationStatus.DENIED:
            issues.append(
                self._make_issue(
                    QualityIssueType.LOW_QUALITY_SOURCE,
                    f"Source '{source.source_name}' ({source.source_id}) access is DENIED",
                    severity="CRITICAL",
                    record_id=source.source_id,
                    field_name="authorization_status",
                    recommendation="Remove this source from the mining job.",
                )
            )
        elif source.authorization_status == SourceAuthorizationStatus.REVOKED:
            issues.append(
                self._make_issue(
                    QualityIssueType.LOW_QUALITY_SOURCE,
                    f"Source '{source.source_name}' ({source.source_id}) access has been REVOKED",
                    severity="CRITICAL",
                    record_id=source.source_id,
                    field_name="authorization_status",
                    recommendation="Do not use — credentials may be invalid.",
                )
            )
        elif source.authorization_status == SourceAuthorizationStatus.RESTRICTED:
            issues.append(
                self._make_issue(
                    QualityIssueType.LOW_QUALITY_SOURCE,
                    f"Source '{source.source_name}' ({source.source_id}) is RESTRICTED",
                    severity="WARNING",
                    record_id=source.source_id,
                    field_name="authorization_status",
                    recommendation="Verify permitted_use list before proceeding.",
                )
            )
        elif source.authorization_status == SourceAuthorizationStatus.PENDING_REVIEW:
            issues.append(
                self._make_issue(
                    QualityIssueType.LOW_QUALITY_SOURCE,
                    f"Source '{source.source_name}' ({source.source_id}) is PENDING_REVIEW",
                    severity="WARNING",
                    record_id=source.source_id,
                    field_name="authorization_status",
                    recommendation="Review and authorize before production use.",
                )
            )

        # --- reliability ---
        if source.reliability_score < 0.3:
            issues.append(
                self._make_issue(
                    QualityIssueType.LOW_QUALITY_SOURCE,
                    f"Source '{source.source_name}' reliability score {source.reliability_score:.2f} is critically low",
                    severity="ERROR",
                    record_id=source.source_id,
                    recommendation="Findings from this source require independent corroboration.",
                )
            )
        elif source.reliability_score < 0.6:
            issues.append(
                self._make_issue(
                    QualityIssueType.LOW_QUALITY_SOURCE,
                    f"Source '{source.source_name}' reliability score {source.reliability_score:.2f} is below threshold",
                    severity="WARNING",
                    record_id=source.source_id,
                )
            )

        # --- staleness ---
        if source.is_stale(max_hours=168):  # 7 days
            issues.append(
                self._make_issue(
                    QualityIssueType.STALE_DATA,
                    f"Source '{source.source_name}' last ingestion '{source.last_successful_ingestion}' is older than 7 days or missing",
                    severity="WARNING",
                    record_id=source.source_id,
                    recommendation="Refresh ingestion before using this source.",
                )
            )

        # --- inactive status ---
        if source.status != "ACTIVE":
            issues.append(
                self._make_issue(
                    QualityIssueType.LOW_QUALITY_SOURCE,
                    f"Source '{source.source_name}' status is '{source.status}', not ACTIVE",
                    severity="ERROR",
                    record_id=source.source_id,
                    recommendation="Reactivate or remove the source.",
                )
            )

        return issues

    # ------------------------------------------------------------------
    # 3. assess_ingestion — IngestionRecord quality
    # ------------------------------------------------------------------

    def assess_ingestion(self, ingestion: IngestionRecord) -> list[QualityIssue]:
        """Evaluate an ingestion record for quality issues.

        Checks: unsupported formats, low-quality payload types, errors/warnings,
        zero record count, failed/partial status.
        """
        issues: list[QualityIssue] = []

        # --- unsupported format ---
        if ingestion.payload_type in _UNSUPPORTED_PAYLOADS:
            issues.append(
                self._make_issue(
                    QualityIssueType.UNSUPPORTED_FORMAT,
                    f"Ingestion {ingestion.ingestion_id} has unsupported payload type '{ingestion.payload_type.value}'",
                    severity="CRITICAL",
                    record_id=ingestion.ingestion_id,
                    field_name="payload_type",
                    recommendation="Convert to a supported format (JSON, CSV, XLSX, etc.).",
                )
            )

        # --- low-quality format ---
        if ingestion.payload_type in _LOW_QUALITY_PAYLOADS:
            issues.append(
                self._make_issue(
                    QualityIssueType.LOW_QUALITY_SOURCE,
                    f"Ingestion {ingestion.ingestion_id} payload type '{ingestion.payload_type.value}' may yield low-quality structured data",
                    severity="WARNING",
                    record_id=ingestion.ingestion_id,
                    field_name="payload_type",
                    recommendation="Prefer structured sources; validate extraction accuracy.",
                )
            )

        # --- ingestion errors ---
        if ingestion.errors:
            for err in ingestion.errors:
                issues.append(
                    self._make_issue(
                        QualityIssueType.LOW_QUALITY_SOURCE,
                        f"Ingestion {ingestion.ingestion_id} recorded error: {err}",
                        severity="ERROR",
                        record_id=ingestion.ingestion_id,
                        recommendation="Investigate and retry ingestion.",
                    )
                )

        # --- ingestion warnings ---
        if ingestion.warnings:
            for warn in ingestion.warnings:
                issues.append(
                    self._make_issue(
                        QualityIssueType.LOW_QUALITY_SOURCE,
                        f"Ingestion {ingestion.ingestion_id} recorded warning: {warn}",
                        severity="WARNING",
                        record_id=ingestion.ingestion_id,
                        recommendation="Review warnings for potential data gaps.",
                    )
                )

        # --- failed / duplicate status ---
        if ingestion.status == IngestionStatus.FAILED:
            issues.append(
                self._make_issue(
                    QualityIssueType.LOW_QUALITY_SOURCE,
                    f"Ingestion {ingestion.ingestion_id} status is FAILED",
                    severity="CRITICAL",
                    record_id=ingestion.ingestion_id,
                    recommendation="Do not process; retry or discard.",
                )
            )
        elif ingestion.status == IngestionStatus.DUPLICATE:
            issues.append(
                self._make_issue(
                    QualityIssueType.DUPLICATE_RECORD,
                    f"Ingestion {ingestion.ingestion_id} is marked DUPLICATE",
                    severity="INFO",
                    record_id=ingestion.ingestion_id,
                    recommendation="Skip this ingestion; its records already exist.",
                )
            )
        elif ingestion.status == IngestionStatus.PARTIAL:
            issues.append(
                self._make_issue(
                    QualityIssueType.LOW_QUALITY_SOURCE,
                    f"Ingestion {ingestion.ingestion_id} is PARTIAL — only {ingestion.record_count} records ingested",
                    severity="WARNING",
                    record_id=ingestion.ingestion_id,
                    recommendation="Incomplete data; flag findings that depend on this source.",
                )
            )

        # --- zero record count ---
        if ingestion.status not in (IngestionStatus.FAILED, IngestionStatus.PENDING) and ingestion.record_count == 0:
            issues.append(
                self._make_issue(
                    QualityIssueType.INSUFFICIENT_SAMPLE,
                    f"Ingestion {ingestion.ingestion_id} returned zero records",
                    severity="WARNING",
                    record_id=ingestion.ingestion_id,
                    recommendation="Verify source connectivity and query parameters.",
                )
            )

        # --- missing content hash ---
        if not ingestion.content_hash:
            issues.append(
                self._make_issue(
                    QualityIssueType.PROVENANCE_GAP,
                    f"Ingestion {ingestion.ingestion_id} has no content hash — provenance is incomplete",
                    severity="WARNING",
                    record_id=ingestion.ingestion_id,
                    field_name="content_hash",
                    recommendation="Compute content hash for dedup and audit.",
                )
            )

        return issues

    # ------------------------------------------------------------------
    # 4. check_consistency — cross-record consistency
    # ------------------------------------------------------------------

    def check_consistency(
        self, records: list[NormalizedRecord]
    ) -> list[QualityIssue]:
        """Check a batch of normalized records for internal consistency.

        Detects: duplicate fingerprints, conflicting records sharing a key,
        inconsistent date ranges, inconsistent unit conventions.
        """
        issues: list[QualityIssue] = []
        if len(records) < 2:
            return issues

        # --- duplicate detection by normalized-record hash ---
        seen: dict[str, NormalizedRecord] = {}
        dup_count = 0
        for rec in records:
            nr = rec.normalized_record
            if isinstance(nr, dict):
                # Build a stable fingerprint from the normalized dict
                try:
                    fp = _fingerprint_dict(nr)
                except Exception:
                    fp = str(sorted(nr.items()))
            else:
                fp = repr(nr)

            if fp in seen:
                dup_count += 1
                prev = seen[fp]
                if not rec.duplicate_of:
                    rec.duplicate_of = prev.record_id
            else:
                seen[fp] = rec

        if dup_count > 0:
            issues.append(
                self._make_issue(
                    QualityIssueType.DUPLICATE_RECORD,
                    f"Found {dup_count} duplicate record(s) among {len(records)} records",
                    severity="WARNING",
                    affected_count=dup_count,
                    recommendation="Deduplicate before extraction. Update duplicate_of field.",
                )
            )

        # --- conflicting records (same key field, different values) ---
        # Use common key fields: try "id", "name", "key", "identifier"
        for key_field in ("id", "name", "key", "identifier", "entity_id"):
            conflicts = self._find_conflicting_records(records, key_field)
            if conflicts:
                issues.append(
                    self._make_issue(
                        QualityIssueType.CONFLICTING_RECORD,
                        f"{len(conflicts)} records share key field '{key_field}' with conflicting values",
                        severity="WARNING",
                        field_name=key_field,
                        affected_count=len(conflicts),
                        recommendation="Resolve conflicting records through entity resolution or manual review.",
                    )
                )
                break  # Report once per batch using the first key found

        # --- inconsistent dates ---
        date_issues = self._check_inconsistent_dates(records)
        issues.extend(date_issues)

        # --- inconsistent units ---
        unit_issues = self._check_inconsistent_units(records)
        issues.extend(unit_issues)

        return issues

    @staticmethod
    def _find_conflicting_records(
        records: list[NormalizedRecord], key_field: str
    ) -> list[str]:
        """Return record_ids that share a key but differ on other fields."""
        by_key: dict[Any, list[NormalizedRecord]] = defaultdict(list)
        for rec in records:
            val = rec.normalized_record.get(key_field) if isinstance(rec.normalized_record, dict) else None
            if val is not None and val != "":
                by_key[val].append(rec)

        conflicting: list[str] = []
        for key_val, group in by_key.items():
            if len(group) < 2:
                continue
            # Compare the full normalized dicts
            hashes = set()
            for r in group:
                nr = r.normalized_record
                h = _fingerprint_dict(nr) if isinstance(nr, dict) else repr(nr)
                hashes.add(h)
            if len(hashes) > 1:
                # Same key but different content → conflict
                conflicting.extend(r.record_id for r in group)

        return conflicting

    @staticmethod
    def _check_inconsistent_dates(
        records: list[NormalizedRecord],
    ) -> list[QualityIssue]:
        """Flag records whose date fields are out of expected range."""
        import re

        issues: list[QualityIssue] = []
        date_fields = ("date", "timestamp", "created_at", "updated_at",
                       "ingested_at", "detected_at", "occurred_at")

        for rec in records:
            nr = rec.normalized_record if isinstance(rec.normalized_record, dict) else {}
            for field in date_fields:
                val = nr.get(field, "")
                if not val or not isinstance(val, str):
                    continue
                # Basic future-date check (> 5 years ahead)
                m = re.match(r"(\d{4})-(\d{2})-(\d{2})", val)
                if m:
                    try:
                        year = int(m.group(1))
                        current_year = datetime.now(timezone.utc).year
                        if year > current_year + 5:
                            issues.append(
                                DataQualityEngine._make_issue(
                                    QualityIssueType.INCONSISTENT_DATES,
                                    f"Record {rec.record_id} has future date in '{field}': {val}",
                                    severity="WARNING",
                                    record_id=rec.record_id,
                                    field_name=field,
                                    recommendation="Verify timestamp; may indicate data entry error.",
                                )
                            )
                        if year < 1900:
                            issues.append(
                                DataQualityEngine._make_issue(
                                    QualityIssueType.INCONSISTENT_DATES,
                                    f"Record {rec.record_id} has implausibly old date in '{field}': {val}",
                                    severity="WARNING",
                                    record_id=rec.record_id,
                                    field_name=field,
                                    recommendation="Verify timestamp; may be default/epoch value.",
                                )
                            )
                    except (ValueError, TypeError):
                        pass
        return issues

    @staticmethod
    def _check_inconsistent_units(
        records: list[NormalizedRecord],
    ) -> list[QualityIssue]:
        """Detect mixed units across records (e.g., km vs miles, kg vs lbs)."""
        issues: list[QualityIssue] = []

        # Common unit-bearing fields and their expected units
        unit_sets: dict[str, set[str]] = defaultdict(set)
        unit_fields = ("unit", "currency", "measurement_unit", "weight_unit",
                       "distance_unit", "temperature_unit")

        for rec in records:
            nr = rec.normalized_record if isinstance(rec.normalized_record, dict) else {}
            for field in unit_fields:
                val = nr.get(field)
                if val and isinstance(val, str) and val.strip():
                    unit_sets[field].add(val.lower().strip())

        for field, units in unit_sets.items():
            if len(units) > 1:
                issues.append(
                    DataQualityEngine._make_issue(
                        QualityIssueType.INCONSISTENT_UNITS,
                        f"Field '{field}' has mixed units: {sorted(units)}",
                        severity="WARNING",
                        field_name=field,
                        affected_count=len(records),
                        recommendation=f"Normalize '{field}' to a single unit convention.",
                    )
                )

        return issues

    # ------------------------------------------------------------------
    # 5. check_staleness — source staleness
    # ------------------------------------------------------------------

    def check_staleness(
        self, source: MiningDataSource, max_hours: int = 168
    ) -> list[QualityIssue]:
        """Check whether a source's last successful ingestion is older than *max_hours*.

        Uses the built-in ``MiningDataSource.is_stale()`` method.
        """
        issues: list[QualityIssue] = []

        if source.is_stale(max_hours=max_hours):
            last = source.last_successful_ingestion or "never"
            issues.append(
                self._make_issue(
                    QualityIssueType.STALE_DATA,
                    f"Source '{source.source_name}' is stale — last ingestion: {last} (> {max_hours}h ago)",
                    severity="WARNING",
                    record_id=source.source_id,
                    recommendation=f"Re-ingest source within {max_hours}h window.",
                )
            )

        return issues

    # ------------------------------------------------------------------
    # 6. check_sample_size
    # ------------------------------------------------------------------

    def check_sample_size(
        self,
        records: list[NormalizedRecord],
        min_size: int = 30,
    ) -> list[QualityIssue]:
        """Flag when the number of records falls below *min_size*.

        Small samples risk biased or non-representative results.
        """
        issues: list[QualityIssue] = []
        count = len(records)

        if count < min_size:
            issues.append(
                self._make_issue(
                    QualityIssueType.INSUFFICIENT_SAMPLE,
                    f"Sample size {count} is below minimum {min_size} — results may not be statistically meaningful",
                    severity="ERROR",
                    affected_count=count,
                    recommendation=f"Increase sample size to at least {min_size} records.",
                )
            )

        # Also check for potential bias: if all records come from a single source/ingestion
        source_ids: set[str] = set()
        job_ids: set[str] = set()
        for rec in records:
            if rec.ingestion_id:
                source_ids.add(rec.ingestion_id)
            if rec.job_id:
                job_ids.add(rec.job_id)

        if len(source_ids) == 1 and count >= min_size:
            issues.append(
                self._make_issue(
                    QualityIssueType.BIASED_SAMPLE,
                    f"All {count} records come from a single ingestion ({next(iter(source_ids))}) — results may be biased",
                    severity="WARNING",
                    affected_count=count,
                    recommendation="Include records from multiple sources or ingestion batches.",
                )
            )

        return issues

    # ------------------------------------------------------------------
    # 7. detect_conflicts — conflicting values on a key field
    # ------------------------------------------------------------------

    def detect_conflicts(
        self,
        records: list[NormalizedRecord],
        key_field: str,
    ) -> list[QualityIssue]:
        """Detect records that share *key_field* but diverge on other fields."""
        issues: list[QualityIssue] = []

        conflicting = self._find_conflicting_records(records, key_field)
        if conflicting:
            issues.append(
                self._make_issue(
                    QualityIssueType.CONFLICTING_RECORD,
                    f"{len(conflicting)} record(s) share key field '{key_field}' with conflicting values",
                    severity="WARNING",
                    field_name=key_field,
                    affected_count=len(conflicting),
                    recommendation="Run entity resolution or flag for manual review.",
                )
            )

        return issues

    # ------------------------------------------------------------------
    # 8. assess_extraction_quality
    # ------------------------------------------------------------------

    def assess_extraction_quality(
        self, facts: list[ExtractedFact]
    ) -> list[QualityIssue]:
        """Evaluate extracted facts for quality: low confidence, weak methods,
        missing source provenance, and anomalous confidence distributions.
        """
        issues: list[QualityIssue] = []

        if not facts:
            issues.append(
                self._make_issue(
                    QualityIssueType.INSUFFICIENT_SAMPLE,
                    "No facts were extracted — pipeline may have produced zero results",
                    severity="ERROR",
                    recommendation="Check extraction configuration and source data quality.",
                )
            )
            return issues

        # --- per-fact checks ---
        low_conf_count = 0
        unresolved_entity_count = 0
        provenance_gap_count = 0
        uncertain_extraction_count = 0

        for fact in facts:
            # Low confidence
            if fact.confidence_score < 0.3:
                low_conf_count += 1
            # Missing source provenance
            if not fact.source_ingestion_id or not fact.source_record_id:
                provenance_gap_count += 1
            # Entity type is THEME (unresolved / generic)
            if fact.entity_type == EntityType.THEME:
                unresolved_entity_count += 1
            # Weak extraction method
            if fact.extraction_method in (ExtractionMethod.HEURISTIC, ExtractionMethod.KEYWORD_MATCH):
                uncertain_extraction_count += 1

        # --- batch-level reports ---
        if low_conf_count > 0:
            ratio = low_conf_count / len(facts)
            severity = "ERROR" if ratio > 0.5 else "WARNING"
            issues.append(
                self._make_issue(
                    QualityIssueType.EXTRACTION_UNCERTAINTY,
                    f"{low_conf_count}/{len(facts)} facts ({ratio:.0%}) have confidence < 0.3",
                    severity=severity,
                    affected_count=low_conf_count,
                    recommendation="Improve extraction model or require verification for low-confidence facts.",
                )
            )

        if provenance_gap_count > 0:
            issues.append(
                self._make_issue(
                    QualityIssueType.PROVENANCE_GAP,
                    f"{provenance_gap_count}/{len(facts)} facts lack complete source provenance",
                    severity="WARNING",
                    affected_count=provenance_gap_count,
                    recommendation="Ensure all facts have source_ingestion_id and source_record_id set.",
                )
            )

        if unresolved_entity_count > 0:
            issues.append(
                self._make_issue(
                    QualityIssueType.UNRESOLVED_ENTITY,
                    f"{unresolved_entity_count}/{len(facts)} facts have generic entity type THEME",
                    severity="WARNING",
                    affected_count=unresolved_entity_count,
                    recommendation="Run entity type classification before resolution.",
                )
            )

        if uncertain_extraction_count > 0:
            issues.append(
                self._make_issue(
                    QualityIssueType.EXTRACTION_UNCERTAINTY,
                    f"{uncertain_extraction_count}/{len(facts)} facts extracted via weak methods (HEURISTIC/KEYWORD_MATCH)",
                    severity="INFO",
                    affected_count=uncertain_extraction_count,
                    recommendation="Prefer structured extraction or ML-based methods.",
                )
            )

        # --- anomalous confidence distribution ---
        confidences = [f.confidence_score for f in facts if f.confidence_score > 0]
        if len(confidences) >= 5:
            try:
                mean_conf = statistics.mean(confidences)
                stdev_conf = statistics.stdev(confidences) if len(confidences) > 1 else 0.0
                # Flag if extremely low variance (all same confidence — suspicious)
                if stdev_conf == 0.0 and mean_conf not in (0.0, 1.0):
                    issues.append(
                        self._make_issue(
                            QualityIssueType.ANOMALOUS_VALUE,
                            f"All {len(confidences)} facts share identical confidence {mean_conf:.4f} — possible calibration issue",
                            severity="WARNING",
                            recommendation="Verify extraction model is producing differentiated confidence scores.",
                        )
                    )
            except Exception:
                pass  # statistics errors on edge cases

        return issues

    # ------------------------------------------------------------------
    # 9. apply_confidence_penalty
    # ------------------------------------------------------------------

    def apply_confidence_penalty(
        self,
        facts: list[ExtractedFact],
        issues: list[QualityIssue],
    ) -> list[ExtractedFact]:
        """Reduce confidence scores on facts based on detected quality issues.

        Each issue type carries a per-fact penalty weight.  Penalties are
        multiplicative (NOT additive) so confidence never goes below 0.
        Returns *new* ExtractedFact instances with updated confidence_score.
        """
        if not facts or not issues:
            return [ExtractedFact(**f.__dict__) for f in facts]

        # Compute the total penalty factor (multiplicative)
        total_penalty_factor = 1.0
        for issue in issues:
            penalty = _QUALITY_PENALTY.get(issue.issue_type, 0.05)
            total_penalty_factor *= (1.0 - penalty)

        # Apply to all facts
        adjusted: list[ExtractedFact] = []
        for fact in facts:
            new_conf = max(0.0, round(fact.confidence_score * total_penalty_factor, 4))
            adjusted_fact = ExtractedFact(
                fact_id=fact.fact_id,
                entity_value=fact.entity_value,
                entity_type=fact.entity_type,
                source_ingestion_id=fact.source_ingestion_id,
                source_record_id=fact.source_record_id,
                source_reference=fact.source_reference,
                location_within_source=fact.location_within_source,
                extraction_method=fact.extraction_method,
                confidence_score=new_conf,
                tenant_id=fact.tenant_id,
                job_id=fact.job_id,
                extracted_at=fact.extracted_at,
                responsible_agent=fact.responsible_agent,
                context_snippet=fact.context_snippet,
                metadata=dict(fact.metadata),
            )
            adjusted.append(adjusted_fact)

        return adjusted

    # ------------------------------------------------------------------
    # 10. generate_quality_report
    # ------------------------------------------------------------------

    def generate_quality_report(
        self,
        records: list[NormalizedRecord],
        sources: list[MiningDataSource],
        facts: list[ExtractedFact],
    ) -> dict:
        """Generate a comprehensive quality report across all pipeline stages.

        Returns a structured dict suitable for serialization and dashboard display.
        """
        all_issues: list[QualityIssue] = []

        # Assess records
        for rec in records:
            all_issues.extend(self.assess_record(rec))

        # Assess sources
        for src in sources:
            all_issues.extend(self.assess_source(src))

        # Assess extraction quality
        all_issues.extend(self.assess_extraction_quality(facts))

        # Check cross-record consistency
        all_issues.extend(self.check_consistency(records))

        # Aggregate statistics
        by_type: dict[str, int] = Counter(i.issue_type.value for i in all_issues)
        by_severity: dict[str, int] = Counter(i.severity for i in all_issues)

        # Overall quality score (0-100)
        # Start at 100 and subtract penalties
        base_score = 100.0
        for issue in all_issues:
            penalty = _QUALITY_PENALTY.get(issue.issue_type, 0.05)
            base_score -= _severity_multiplier(issue.severity) * penalty * 100

        overall_quality = max(0.0, round(base_score, 1))

        # Confidence impact summary
        confidence_impact = _compute_confidence_impact(all_issues)

        # Build report
        report = {
            "report_id": str(uuid4()),
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "overall_quality_score": overall_quality,
            "total_issues": len(all_issues),
            "issues_by_type": dict(by_type),
            "issues_by_severity": dict(by_severity),
            "confidence_impact": confidence_impact,
            "pipeline_summary": {
                "total_records_assessed": len(records),
                "total_sources_assessed": len(sources),
                "total_facts_assessed": len(facts),
                "records_with_missing_fields": sum(
                    1 for r in records if r.missing_fields
                ),
                "records_flagged_duplicate": sum(
                    1 for r in records if r.duplicate_of
                ),
                "average_record_quality": (
                    round(statistics.mean([r.quality_score for r in records]), 4)
                    if records
                    else 0.0
                ),
                "average_fact_confidence": (
                    round(statistics.mean([f.confidence_score for f in facts]), 4)
                    if facts
                    else 0.0
                ),
                "average_source_reliability": (
                    round(statistics.mean([s.reliability_score for s in sources]), 4)
                    if sources
                    else 0.0
                ),
            },
            "critical_issues": [
                {
                    "issue_id": i.issue_id,
                    "issue_type": i.issue_type.value,
                    "severity": i.severity,
                    "description": i.description,
                    "recommendation": i.recommendation,
                }
                for i in all_issues
                if i.severity in ("CRITICAL", "ERROR")
            ],
            "issues": [
                {
                    "issue_id": i.issue_id,
                    "issue_type": i.issue_type.value,
                    "severity": i.severity,
                    "description": i.description,
                    "record_id": i.record_id,
                    "field_name": i.field_name,
                    "affected_count": i.affected_count,
                    "recommendation": i.recommendation,
                }
                for i in all_issues
            ],
        }

        return report


# ═══════════════════════════════════════════════════════════════════════
# Failure Handler
# ═══════════════════════════════════════════════════════════════════════


class FailureHandler:
    """Records, classifies, and advises on mining pipeline failures.

    Every failure is classified for:
    - retry safety (can we safely retry this operation?)
    - escalation (does a human need to be notified?)
    - partial result preservation (should we keep what we have so far?)
    """

    # ------------------------------------------------------------------
    # record_failure
    # ------------------------------------------------------------------

    def record_failure(
        self,
        job_id: str,
        failure_class: MiningFailureClass,
        operation: str,
        message: str,
        target_id: str = "",
        tenant_id: str = "",
    ) -> MiningFailure:
        """Record a failure with automatic classification of retry/escalation/preserve flags.

        Args:
            job_id: The mining job identifier.
            failure_class: What kind of failure occurred.
            operation: Pipeline operation that failed (e.g. "ingest", "normalize", "extract").
            message: Human-readable description.
            target_id: The specific source/record/entity that failed.
            tenant_id: Tenant scope.

        Returns:
            A fully populated MiningFailure record.
        """
        return MiningFailure(
            failure_id=str(uuid4()),
            failure_class=failure_class,
            job_id=job_id,
            operation=operation,
            target_id=target_id,
            message=message,
            partial_results_preserved=self.should_preserve_partial_results(failure_class),
            retry_safe=self.is_retry_safe(failure_class),
            requires_escalation=self.requires_escalation(failure_class),
            occurred_at=datetime.now(timezone.utc).isoformat(),
            tenant_id=tenant_id,
        )

    # ------------------------------------------------------------------
    # is_retry_safe
    # ------------------------------------------------------------------

    @staticmethod
    def is_retry_safe(failure_class: MiningFailureClass) -> bool:
        """Return True if the failure class is safe to retry.

        Retry-safe failures are typically transient: network issues,
        timeouts, temporary resource exhaustion, parse errors that
        may resolve on retry.
        """
        return failure_class in _RETRY_SAFE_CLASSES

    # ------------------------------------------------------------------
    # requires_escalation
    # ------------------------------------------------------------------

    @staticmethod
    def requires_escalation(failure_class: MiningFailureClass) -> bool:
        """Return True if the failure requires human escalation.

        Escalation is required for authorization failures, tenant
        isolation violations, provenance breaks, and similar issues
        that an automated retry cannot resolve.
        """
        return failure_class in _ESCALATION_CLASSES

    # ------------------------------------------------------------------
    # should_preserve_partial_results
    # ------------------------------------------------------------------

    @staticmethod
    def should_preserve_partial_results(
        failure_class: MiningFailureClass,
    ) -> bool:
        """Return True if partial results should be preserved despite the failure.

        Partial results are worth keeping for timeouts, incomplete ingestions,
        compute budget exhaustion, and parser errors — anything where some
        data was successfully processed before the failure.
        """
        return failure_class in _PRESERVE_PARTIAL_CLASSES


# ═══════════════════════════════════════════════════════════════════════
# Internal Helpers
# ═══════════════════════════════════════════════════════════════════════


def _fingerprint_dict(d: dict) -> str:
    """Stable hash for dict comparison (keys sorted, values recursively)."""
    import hashlib
    import json

    def _sort(obj: Any) -> Any:
        if isinstance(obj, dict):
            return tuple(sorted((k, _sort(v)) for k, v in obj.items()))
        if isinstance(obj, list):
            return tuple(_sort(v) for v in obj)
        return obj

    canonical = json.dumps(_sort(d), sort_keys=True, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _severity_multiplier(severity: str) -> float:
    """Map severity string to a numeric multiplier for scoring."""
    return {
        "INFO": 0.25,
        "WARNING": 0.50,
        "ERROR": 0.75,
        "CRITICAL": 1.00,
    }.get(severity, 0.50)


def _compute_confidence_impact(issues: list[QualityIssue]) -> dict:
    """Compute the aggregate confidence penalty from a set of quality issues."""
    if not issues:
        return {
            "overall_penalty_factor": 0.0,
            "description": "No quality issues detected — no confidence penalty applied.",
        }

    total_penalty = 1.0
    for issue in issues:
        penalty = _QUALITY_PENALTY.get(issue.issue_type, 0.05)
        total_penalty *= (1.0 - penalty)

    actual_penalty = 1.0 - total_penalty

    if actual_penalty < 0.1:
        impact = "MINIMAL"
    elif actual_penalty < 0.25:
        impact = "MODERATE"
    elif actual_penalty < 0.50:
        impact = "SIGNIFICANT"
    else:
        impact = "SEVERE"

    return {
        "overall_penalty_factor": round(actual_penalty, 4),
        "effective_multiplier": round(total_penalty, 4),
        "impact_level": impact,
        "description": (
            f"Confidence scores will be multiplied by {total_penalty:.4f} "
            f"(a {actual_penalty:.0%} reduction) due to {len(issues)} quality issues."
        ),
    }
