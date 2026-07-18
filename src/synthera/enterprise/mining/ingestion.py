"""Ingestion Engine — Extended ingestion for mining-specific formats.

Builds on the existing ingestion infrastructure with connectors for:
JSON, CSV, XLSX (CSV fallback), XML, TXT, HTML, PDF, DOCX,
Database records, API responses, Event streams.

Every ingestion:
- Validates source authorization via MiningSourceRegistry
- Detects payload type from content and/or file extension
- Parses formats with appropriate handlers
- Rejects unsupported formats with clear error messages
- Preserves source references for provenance
- Prevents duplicates via SHA-256 content hashing
- Assigns immutable UUID-based ingestion IDs
- Records full audit trail

Follows Synthera patterns: dataclass-based, to_dict(), hash-based
fingerprinting, tenant isolation, version tracking.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json as json_lib
import os
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from typing import Any, BinaryIO
from uuid import uuid4

from synthera.enterprise.mining.mining_types import (
    IngestionRecord,
    IngestionStatus,
    MiningDataSource,
    PayloadType,
)
from synthera.enterprise.mining.source_registry import (
    MiningSourceAuthError,
    MiningSourceRegistry,
)


# ═══════════════════════════════════════════════════════════════════════
# Exceptions
# ═══════════════════════════════════════════════════════════════════════

class IngestionError(Exception):
    """Base error for ingestion operations."""
    pass


class UnsupportedFormatError(IngestionError):
    """Payload format is not supported for ingestion."""
    pass


class IngestionValidationError(IngestionError):
    """Ingestion failed validation checks."""
    pass


class SourceNotAuthorizedError(IngestionError):
    """Source is not authorized for ingestion."""
    pass


# ═══════════════════════════════════════════════════════════════════════
# Format Detection Helpers
# ═══════════════════════════════════════════════════════════════════════

# Maps file extensions to PayloadType
_EXTENSION_MAP: dict[str, PayloadType] = {
    ".json": PayloadType.JSON,
    ".csv": PayloadType.CSV,
    ".xlsx": PayloadType.XLSX,
    ".xls": PayloadType.XLSX,
    ".xml": PayloadType.XML,
    ".txt": PayloadType.TXT,
    ".text": PayloadType.TXT,
    ".html": PayloadType.HTML,
    ".htm": PayloadType.HTML,
    ".pdf": PayloadType.PDF,
    ".docx": PayloadType.DOCX,
    ".doc": PayloadType.DOCX,
    ".log": PayloadType.TXT,
    ".md": PayloadType.TXT,
    ".rst": PayloadType.TXT,
    ".sql": PayloadType.TXT,
    ".yaml": PayloadType.TXT,
    ".yml": PayloadType.TXT,
    ".tsv": PayloadType.CSV,
}

# Content-signature patterns for format detection
_CONTENT_SIGNATURES: list[tuple[bytes, PayloadType, str]] = [
    (b"%PDF-", PayloadType.PDF, "PDF header"),
    (b"PK\x03\x04", PayloadType.DOCX, "ZIP/DOCX header"),
    (b"\x50\x4b\x03\x04", PayloadType.DOCX, "ZIP/DOCX header (alt)"),
    (b"\xd0\xcf\x11\xe0", PayloadType.DOCX, "OLE2/DOC header"),
]

_SUPPORTED_FORMATS = {t for t in PayloadType if t != PayloadType.UNKNOWN}


# ═══════════════════════════════════════════════════════════════════════
# Ingestion Engine
# ═══════════════════════════════════════════════════════════════════════

class IngestionEngine:
    """Extended ingestion module for mining-specific formats.

    Handles detection, parsing, validation, and duplicate prevention
    across all supported payload types. All ingestions are validated
    against the MiningSourceRegistry for authorization.
    """

    def __init__(self, source_registry: MiningSourceRegistry | None = None):
        """Initialize the ingestion engine.

        Args:
            source_registry: Optional MiningSourceRegistry for source
                             authorization checks. If not provided,
                             authorization checks are skipped (useful
                             for testing or ungoverned pipelines).
        """
        self._registry = source_registry
        self._ingestions: dict[str, IngestionRecord] = {}  # ingestion_id → record
        self._hash_index: dict[str, str] = {}  # content_hash → ingestion_id
        self._by_tenant: dict[str, list[str]] = {}  # tenant_id → [ingestion_ids]
        self._by_source: dict[str, list[str]] = {}  # source_id → [ingestion_ids]
        self._by_job: dict[str, list[str]] = {}  # job_id → [ingestion_ids]
        self._audit_log: list[dict] = []

    # ── Source Authorization ────────────────────────────────────────────

    def _check_source_authorization(
        self, source_id: str, operation: str = "ingestion"
    ) -> MiningDataSource:
        """Verify source authorization before ingestion.

        Args:
            source_id: Source identifier
            operation: Operation being attempted ("ingestion", "mining", etc.)

        Returns:
            The authorized MiningDataSource

        Raises:
            SourceNotAuthorizedError: If registry exists and source is not authorized
        """
        if self._registry is None:
            # No registry configured — allow all (development mode)
            return MiningDataSource(source_id=source_id)

        try:
            source = self._registry.get(source_id)
        except Exception as e:
            raise SourceNotAuthorizedError(
                f"Source '{source_id}' not found in registry: {e}"
            ) from e

        try:
            self._registry.check_authorization(source_id, operation)
        except MiningSourceAuthError as e:
            raise SourceNotAuthorizedError(str(e)) from e

        return source

    # ── Payload Type Detection ──────────────────────────────────────────

    def detect_payload_type(
        self,
        content: str | bytes | None = None,
        file_path: str = "",
        mime_type: str = "",
    ) -> PayloadType:
        """Detect the payload type from content, file extension, or MIME type.

        Detection order:
        1. Content-signature inspection (binary headers)
        2. Content-structure heuristics (JSON/XML/HTML pattern matching)
        3. File extension
        4. MIME type
        5. UNKNOWN if nothing matches

        Args:
            content: Raw content bytes or string
            file_path: File path (used for extension detection)
            mime_type: MIME type string

        Returns:
            Detected PayloadType
        """
        if content is not None:
            # Convert to bytes if string
            raw = content if isinstance(content, bytes) else content.encode("utf-8", errors="replace")

            # Binary signature detection
            for signature, ptype, _desc in _CONTENT_SIGNATURES:
                if raw[:len(signature)] == signature:
                    return ptype

            # Content-structure heuristics
            text = raw.decode("utf-8", errors="replace").strip()

            if text.startswith("{") and text.endswith("}"):
                try:
                    json_lib.loads(text)
                    return PayloadType.JSON
                except (json_lib.JSONDecodeError, ValueError):
                    pass

            if text.startswith("[") and text.endswith("]"):
                try:
                    json_lib.loads(text)
                    return PayloadType.JSON
                except (json_lib.JSONDecodeError, ValueError):
                    pass

            if text.startswith("<?xml") or text.startswith("<"):
                if re.match(r"^\s*<[?!]?\w+", text):
                    return PayloadType.XML

            if re.search(r"<!DOCTYPE\s+html|<html|<head|<body", text, re.IGNORECASE):
                return PayloadType.HTML

            # CSV detection: try parsing
            if "," in text or "\t" in text:
                try:
                    sample = text[:4096]
                    sniffer = csv.Sniffer()
                    sniffer.sniff(sample)
                    return PayloadType.CSV
                except Exception:
                    pass

            # Fallback: treat everything else as TXT
            return PayloadType.TXT

        # Extension-based detection
        if file_path:
            ext = os.path.splitext(file_path)[1].lower()
            if ext in _EXTENSION_MAP:
                return _EXTENSION_MAP[ext]

            # XLSX via content detection would have been caught above
            if ext in (".xlsx", ".xls"):
                return PayloadType.XLSX

        # MIME type detection
        if mime_type:
            mime_lower = mime_type.lower()
            if "json" in mime_lower:
                return PayloadType.JSON
            if "csv" in mime_lower:
                return PayloadType.CSV
            if "xml" in mime_lower:
                return PayloadType.XML
            if "html" in mime_lower:
                return PayloadType.HTML
            if "pdf" in mime_lower:
                return PayloadType.PDF
            if "vnd.openxmlformats-officedocument" in mime_lower:
                return PayloadType.DOCX
            if "msword" in mime_lower:
                return PayloadType.DOCX
            if "plain" in mime_lower or "text" in mime_lower:
                return PayloadType.TXT
            if "spreadsheet" in mime_lower or "excel" in mime_lower:
                return PayloadType.XLSX

        return PayloadType.UNKNOWN

    # ── Duplicate Detection ─────────────────────────────────────────────

    def _compute_content_hash(self, content: str | bytes) -> str:
        """Compute SHA-256 hash of content for duplicate detection."""
        if isinstance(content, str):
            content = content.encode("utf-8")
        return hashlib.sha256(content).hexdigest()

    def is_duplicate(self, content: str | bytes) -> tuple[bool, str]:
        """Check if content has already been ingested.

        Args:
            content: Raw content bytes or string

        Returns:
            Tuple of (is_duplicate, existing_ingestion_id or empty string)
        """
        content_hash = self._compute_content_hash(content)
        existing_id = self._hash_index.get(content_hash)
        if existing_id:
            return True, existing_id
        return False, ""

    # ── Validation ──────────────────────────────────────────────────────

    def validate_ingestion(
        self,
        source_id: str,
        tenant_id: str,
        content: str | bytes | None = None,
        payload_type: PayloadType | None = None,
        file_path: str = "",
    ) -> list[str]:
        """Validate pre-ingestion requirements.

        Checks performed:
        1. Source authorization status
        2. Payload type is supported
        3. Content is not empty
        4. Source exists and is active

        Args:
            source_id: Source identifier
            tenant_id: Tenant identifier
            content: Optional content to validate
            payload_type: Optional pre-detected payload type
            file_path: Optional file path for type detection

        Returns:
            List of validation warning/error messages (empty = all good)

        Raises:
            SourceNotAuthorizedError: If source authorization fails
        """
        issues: list[str] = []

        # Source authorization
        try:
            source = self._check_source_authorization(source_id, "ingestion")
            if source.status != "ACTIVE":
                issues.append(f"Source '{source_id}' status is {source.status}, not ACTIVE")
        except SourceNotAuthorizedError as e:
            raise  # Re-raise; caller must handle

        # Tenant validation
        if not tenant_id:
            issues.append("tenant_id is required")

        # Payload type detection and support check
        if payload_type is None and content is not None:
            payload_type = self.detect_payload_type(content=content, file_path=file_path)

        if payload_type is not None and payload_type not in _SUPPORTED_FORMATS:
            issues.append(f"Unsupported payload type: {payload_type.value}")

        if payload_type is None:
            issues.append("Could not detect payload type")

        # Content emptiness check
        if content is not None:
            if isinstance(content, bytes):
                if len(content) == 0:
                    issues.append("Content is empty (0 bytes)")
            elif isinstance(content, str):
                if len(content.strip()) == 0:
                    issues.append("Content is empty or whitespace-only")

        return issues

    # ── Main Ingestion Methods ───────────────────────────────────────────

    def ingest(
        self,
        source_id: str,
        tenant_id: str,
        content: str | bytes,
        payload_type: PayloadType | None = None,
        job_id: str = "",
        original_reference: str = "",
        metadata: dict | None = None,
    ) -> IngestionRecord:
        """Ingest raw content from a data source.

        Full ingestion pipeline:
        1. Validate source authorization
        2. Detect payload type (if not provided)
        3. Check for duplicates via content hash
        4. Validate pre-ingestion requirements
        5. Parse content based on payload type
        6. Create immutable ingestion record
        7. Record in source registry

        Args:
            source_id: Registered source identifier
            tenant_id: Tenant scope
            content: Raw content (bytes or string)
            payload_type: Known payload type (auto-detected if not provided)
            job_id: Optional mining job context
            original_reference: Original file path, URL, or query reference
            metadata: Additional metadata for the ingestion record

        Returns:
            IngestionRecord with immutable ID and status

        Raises:
            SourceNotAuthorizedError: Source not authorized
            UnsupportedFormatError: Payload format not supported
            IngestionValidationError: Validation failed
            IngestionError: Other ingestion failures
        """
        if not source_id:
            raise IngestionError("source_id is required")
        if not tenant_id:
            raise IngestionError("tenant_id is required")

        # Step 1: Source authorization
        self._check_source_authorization(source_id, "ingestion")

        # Step 2: Detect payload type
        if payload_type is None:
            payload_type = self.detect_payload_type(content=content)

        # Step 3: Reject unsupported formats
        if payload_type not in _SUPPORTED_FORMATS:
            raise UnsupportedFormatError(
                f"Unsupported payload type: {payload_type.value}. "
                f"Supported: {[t.value for t in _SUPPORTED_FORMATS]}"
            )

        # Step 4: Duplicate check
        content_hash = self._compute_content_hash(content)
        existing_id = self._hash_index.get(content_hash)
        if existing_id:
            dup_record = self._ingestions[existing_id]
            dup_record.status = IngestionStatus.DUPLICATE
            self._audit("DUPLICATE_DETECTED", existing_id, tenant_id, {
                "source_id": source_id,
                "content_hash": content_hash,
                "original_ingestion": existing_id,
            })
            return dup_record

        # Step 5: Pre-ingestion validation
        validation_issues = self.validate_ingestion(
            source_id, tenant_id, content, payload_type
        )
        if validation_issues:
            self._audit("VALIDATION_ISSUES", "", tenant_id, {
                "source_id": source_id,
                "issues": validation_issues,
            })

        # Step 6: Parse content
        record_count = 0
        parse_errors: list[str] = []
        parse_warnings: list[str] = []

        try:
            record_count, parse_errors, parse_warnings = self._parse_content(
                content, payload_type
            )
        except Exception as e:
            parse_errors.append(f"Parse error: {e}")

        # Step 7: Create immutable ingestion record
        byte_size = len(content) if isinstance(content, bytes) else len(content.encode("utf-8"))
        status = IngestionStatus.COMPLETED if not parse_errors else IngestionStatus.PARTIAL

        record = IngestionRecord(
            source_id=source_id,
            tenant_id=tenant_id,
            job_id=job_id,
            payload_type=payload_type,
            content_hash=content_hash,
            original_reference=original_reference,
            record_count=record_count,
            byte_size=byte_size,
            status=status,
            errors=parse_errors,
            warnings=parse_warnings,
            metadata=dict(metadata or {}),
        )

        # Store
        self._ingestions[record.ingestion_id] = record
        self._hash_index[content_hash] = record.ingestion_id

        # Index by tenant
        self._by_tenant.setdefault(tenant_id, []).append(record.ingestion_id)

        # Index by source
        self._by_source.setdefault(source_id, []).append(record.ingestion_id)

        # Index by job
        if job_id:
            self._by_job.setdefault(job_id, []).append(record.ingestion_id)

        # Step 8: Update source registry
        if self._registry:
            try:
                self._registry.record_ingestion(source_id)
            except Exception:
                pass  # Non-fatal; registry update is best-effort

        self._audit("INGESTION_COMPLETED", record.ingestion_id, tenant_id, {
            "source_id": source_id,
            "payload_type": payload_type.value,
            "record_count": record_count,
            "byte_size": byte_size,
            "status": status.value,
        })

        return record

    def ingest_file(
        self,
        source_id: str,
        tenant_id: str,
        file_path: str,
        job_id: str = "",
        metadata: dict | None = None,
    ) -> IngestionRecord:
        """Ingest content from a file on disk.

        Args:
            source_id: Registered source identifier
            tenant_id: Tenant scope
            file_path: Absolute path to the file
            job_id: Optional mining job context
            metadata: Additional metadata

        Returns:
            IngestionRecord

        Raises:
            IngestionError: File not found or not readable
            SourceNotAuthorizedError: Source not authorized
            UnsupportedFormatError: File format not supported
        """
        if not os.path.isfile(file_path):
            raise IngestionError(f"File not found: {file_path}")

        # Read binary content for binary formats; text for text formats
        ext = os.path.splitext(file_path)[1].lower()
        payload_type = self.detect_payload_type(file_path=file_path)

        if payload_type in (PayloadType.PDF, PayloadType.DOCX, PayloadType.XLSX):
            with open(file_path, "rb") as f:
                content = f.read()
        else:
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()

        return self.ingest(
            source_id=source_id,
            tenant_id=tenant_id,
            content=content,
            payload_type=payload_type,
            job_id=job_id,
            original_reference=file_path,
            metadata=dict(metadata or {}),
        )

    def ingest_json(
        self,
        source_id: str,
        tenant_id: str,
        json_data: str | dict | list,
        job_id: str = "",
        original_reference: str = "",
        metadata: dict | None = None,
    ) -> IngestionRecord:
        """Ingest JSON content.

        Args:
            source_id: Registered source identifier
            tenant_id: Tenant scope
            json_data: JSON string, dict, or list
            job_id: Optional mining job context
            original_reference: Source reference (URL, file path, etc.)
            metadata: Additional metadata

        Returns:
            IngestionRecord
        """
        # Normalize to string
        if isinstance(json_data, (dict, list)):
            content_str = json_lib.dumps(json_data, ensure_ascii=False)
        else:
            content_str = json_data

        # Validate it's parseable JSON
        try:
            json_lib.loads(content_str)
        except json_lib.JSONDecodeError as e:
            raise IngestionError(f"Invalid JSON: {e}") from e

        return self.ingest(
            source_id=source_id,
            tenant_id=tenant_id,
            content=content_str,
            payload_type=PayloadType.JSON,
            job_id=job_id,
            original_reference=original_reference,
            metadata=dict(metadata or {}),
        )

    def ingest_csv(
        self,
        source_id: str,
        tenant_id: str,
        csv_content: str,
        job_id: str = "",
        original_reference: str = "",
        delimiter: str = ",",
        has_header: bool = True,
        metadata: dict | None = None,
    ) -> IngestionRecord:
        """Ingest CSV content.

        Args:
            source_id: Registered source identifier
            tenant_id: Tenant scope
            csv_content: CSV string content
            job_id: Optional mining job context
            original_reference: Source reference
            delimiter: Field delimiter (default comma)
            has_header: Whether the first row is a header
            metadata: Additional metadata

        Returns:
            IngestionRecord
        """
        # Quick validation: try to parse
        try:
            reader = csv.reader(io.StringIO(csv_content), delimiter=delimiter)
            rows = list(reader)
            if len(rows) == 0:
                raise IngestionError("CSV content is empty")
        except csv.Error as e:
            raise IngestionError(f"Invalid CSV: {e}") from e

        meta = dict(metadata or {})
        meta["csv_delimiter"] = delimiter
        meta["csv_has_header"] = has_header
        meta["csv_row_count"] = len(rows)

        if has_header and len(rows) > 0:
            meta["csv_columns"] = rows[0]

        return self.ingest(
            source_id=source_id,
            tenant_id=tenant_id,
            content=csv_content,
            payload_type=PayloadType.CSV,
            job_id=job_id,
            original_reference=original_reference,
            metadata=meta,
        )

    def ingest_text(
        self,
        source_id: str,
        tenant_id: str,
        text_content: str,
        job_id: str = "",
        original_reference: str = "",
        metadata: dict | None = None,
    ) -> IngestionRecord:
        """Ingest plain text content.

        Args:
            source_id: Registered source identifier
            tenant_id: Tenant scope
            text_content: Plain text string
            job_id: Optional mining job context
            original_reference: Source reference
            metadata: Additional metadata

        Returns:
            IngestionRecord
        """
        if not text_content or not text_content.strip():
            raise IngestionError("Text content is empty or whitespace-only")

        meta = dict(metadata or {})
        meta["line_count"] = text_content.count("\n") + 1
        meta["char_count"] = len(text_content)
        meta["word_count"] = len(text_content.split())

        return self.ingest(
            source_id=source_id,
            tenant_id=tenant_id,
            content=text_content,
            payload_type=PayloadType.TXT,
            job_id=job_id,
            original_reference=original_reference,
            metadata=meta,
        )

    # ── Content Parsing ──────────────────────────────────────────────────

    def _parse_content(
        self, content: str | bytes, payload_type: PayloadType
    ) -> tuple[int, list[str], list[str]]:
        """Parse content based on payload type.

        Returns:
            Tuple of (record_count, errors, warnings)
        """
        errors: list[str] = []
        warnings: list[str] = []
        record_count = 0

        # Convert bytes to string for text-based formats
        if isinstance(content, bytes):
            text = content.decode("utf-8", errors="replace")
        else:
            text = content

        if payload_type == PayloadType.JSON:
            try:
                parsed = json_lib.loads(text)
                if isinstance(parsed, list):
                    record_count = len(parsed)
                elif isinstance(parsed, dict):
                    # Count top-level keys as records
                    record_count = len(parsed)
                    if any(isinstance(v, list) for v in parsed.values()):
                        # If any value is a list, count those items instead
                        for v in parsed.values():
                            if isinstance(v, list):
                                record_count = max(record_count, len(v))
                else:
                    record_count = 1
            except json_lib.JSONDecodeError as e:
                errors.append(f"JSON parse error: {e}")

        elif payload_type == PayloadType.CSV:
            try:
                delimiter = self._detect_csv_delimiter(text)
                reader = csv.reader(io.StringIO(text), delimiter=delimiter)
                rows = list(reader)
                record_count = max(0, len(rows) - 1) if rows else 0  # Exclude header
                if record_count == 0 and rows:
                    record_count = len(rows)  # No header
            except Exception as e:
                errors.append(f"CSV parse error: {e}")

        elif payload_type == PayloadType.XML:
            try:
                root = ET.fromstring(text)
                # Count direct children as records
                record_count = len(list(root))
            except ET.ParseError as e:
                errors.append(f"XML parse error: {e}")

        elif payload_type == PayloadType.TXT:
            lines = text.strip().split("\n")
            record_count = len([l for l in lines if l.strip()])

        elif payload_type == PayloadType.HTML:
            # Simple tag-based record counting
            tags = re.findall(r"<(tr|li|p|div|article|section)\b", text, re.IGNORECASE)
            record_count = len(tags) if tags else 1

        elif payload_type in (PayloadType.PDF, PayloadType.DOCX, PayloadType.XLSX):
            warnings.append(
                f"Binary format {payload_type.value}: full parsing requires "
                f"additional libraries (PyPDF2/pdfplumber, python-docx, openpyxl). "
                f"Stored as binary blob."
            )
            # Binary content is stored as-is
            record_count = 1

        elif payload_type in (PayloadType.DATABASE_RECORD, PayloadType.API_RESPONSE):
            # These are typically JSON or structured; try JSON parse
            try:
                parsed = json_lib.loads(text)
                record_count = len(parsed) if isinstance(parsed, (list, dict)) else 1
            except json_lib.JSONDecodeError:
                record_count = 1
                warnings.append(
                    f"Could not parse {payload_type.value} as JSON; "
                    f"stored as text blob."
                )

        elif payload_type == PayloadType.EVENT_STREAM:
            # NDJSON assumption (one JSON object per line)
            lines = [l.strip() for l in text.split("\n") if l.strip()]
            record_count = 0
            for line in lines:
                try:
                    json_lib.loads(line)
                    record_count += 1
                except json_lib.JSONDecodeError:
                    pass
            if record_count == 0:
                record_count = len(lines)
                warnings.append(
                    "Event stream: lines could not be parsed as NDJSON; "
                    "counted as raw lines."
                )

        return record_count, errors, warnings

    @staticmethod
    def _detect_csv_delimiter(text: str) -> str:
        """Detect CSV delimiter from content."""
        try:
            sample = text[:4096]
            sniffer = csv.Sniffer()
            dialect = sniffer.sniff(sample)
            return dialect.delimiter
        except Exception:
            # Fallback: count commas vs tabs in first few lines
            lines = text.strip().split("\n")[:5]
            comma_count = sum(line.count(",") for line in lines)
            tab_count = sum(line.count("\t") for line in lines)
            if tab_count > comma_count:
                return "\t"
            return ","

    # ── Retrieval ────────────────────────────────────────────────────────

    def get_ingestion(self, ingestion_id: str) -> IngestionRecord:
        """Retrieve an ingestion record by ID.

        Raises:
            IngestionError: If not found
        """
        record = self._ingestions.get(ingestion_id)
        if record is None:
            raise IngestionError(f"Ingestion '{ingestion_id}' not found")
        return record

    def list_by_tenant(self, tenant_id: str) -> list[IngestionRecord]:
        """List all ingestions for a tenant."""
        ids = self._by_tenant.get(tenant_id, [])
        return [self._ingestions[iid] for iid in ids if iid in self._ingestions]

    def list_by_source(self, source_id: str) -> list[IngestionRecord]:
        """List all ingestions from a specific source."""
        ids = self._by_source.get(source_id, [])
        return [self._ingestions[iid] for iid in ids if iid in self._ingestions]

    def list_by_job(self, job_id: str) -> list[IngestionRecord]:
        """List all ingestions for a mining job."""
        ids = self._by_job.get(job_id, [])
        return [self._ingestions[iid] for iid in ids if iid in self._ingestions]

    def list_all(self) -> list[IngestionRecord]:
        """List all ingestion records."""
        return list(self._ingestions.values())

    def ingestion_count(self) -> int:
        """Total number of ingestions."""
        return len(self._ingestions)

    # ── Status Management ────────────────────────────────────────────────

    def mark_failed(
        self, ingestion_id: str, errors: list[str] | None = None
    ) -> IngestionRecord:
        """Mark an ingestion as FAILED."""
        record = self.get_ingestion(ingestion_id)
        record.status = IngestionStatus.FAILED
        if errors:
            record.errors.extend(errors)
        self._audit("INGESTION_FAILED", ingestion_id, record.tenant_id, {
            "errors": record.errors,
        })
        return record

    def mark_duplicate(
        self, ingestion_id: str, duplicate_of: str
    ) -> IngestionRecord:
        """Mark an ingestion as a DUPLICATE of another."""
        record = self.get_ingestion(ingestion_id)
        record.status = IngestionStatus.DUPLICATE
        record.metadata["duplicate_of"] = duplicate_of
        self._audit("INGESTION_MARKED_DUPLICATE", ingestion_id, record.tenant_id, {
            "duplicate_of": duplicate_of,
        })
        return record

    # ── Audit ────────────────────────────────────────────────────────────

    def _audit(self, event: str, entity_id: str, tenant_id: str,
               detail: dict) -> None:
        self._audit_log.append({
            "event": event,
            "entity_id": entity_id,
            "tenant_id": tenant_id,
            "detail": detail,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

    def get_audit_log(self, tenant_id: str = "") -> list[dict]:
        """Get the audit log, optionally filtered by tenant."""
        if tenant_id:
            return [e for e in self._audit_log if e["tenant_id"] == tenant_id]
        return list(self._audit_log)

    # ── Cleanup ──────────────────────────────────────────────────────────

    def clear_tenant(self, tenant_id: str) -> int:
        """Remove all ingestions for a given tenant.

        Returns:
            Number of ingestions removed
        """
        ids = self._by_tenant.pop(tenant_id, [])
        count = 0
        for iid in ids:
            if iid in self._ingestions:
                record = self._ingestions[iid]
                # Remove from hash index
                if record.content_hash in self._hash_index:
                    del self._hash_index[record.content_hash]
                # Remove from source index
                if record.source_id in self._by_source:
                    self._by_source[record.source_id] = [
                        x for x in self._by_source[record.source_id] if x != iid
                    ]
                # Remove from job index
                if record.job_id and record.job_id in self._by_job:
                    self._by_job[record.job_id] = [
                        x for x in self._by_job[record.job_id] if x != iid
                    ]
                del self._ingestions[iid]
                count += 1
        self._audit("TENANT_CLEARED", "", tenant_id, {"ingestions_removed": count})
        return count

    def to_dict(self) -> dict:
        """Serialize all ingestions to a dictionary."""
        return {
            "ingestions": [r.to_dict() for r in self._ingestions.values()],
            "total_count": len(self._ingestions),
        }
