"""Phase 5: Production Readiness — Evidence Types.

Immutable or mutation-controlled evidence records, source classification,
connector modes, and failure semantics. All evidence preserves full
provenance including mock/live distinction.

Phase 5A scope: evidence ingestion boundary. No claim classes, confidence
scoring, verification, or reporting logic.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4


# ═══════════════════════════════════════════════════════════════════════
# Source Classes
# ═══════════════════════════════════════════════════════════════════════


class SourceClass(str, Enum):
    """Canonical evidence source classes."""
    SCIENTIFIC_LITERATURE = "SCIENTIFIC_LITERATURE"
    CLINICAL_TRIALS = "CLINICAL_TRIALS"
    PATENTS_IP = "PATENTS_IP"
    REGULATORY = "REGULATORY"
    COMMERCIAL_MARKET = "COMMERCIAL_MARKET"


# ═══════════════════════════════════════════════════════════════════════
# Connector Operating Mode
# ═══════════════════════════════════════════════════════════════════════


class ConnectorMode(str, Enum):
    """How this connector retrieves evidence."""
    MOCK = "MOCK"
    LIVE = "LIVE"
    HYBRID = "HYBRID"


# ═══════════════════════════════════════════════════════════════════════
# Connector Health
# ═══════════════════════════════════════════════════════════════════════


class ConnectorHealth(str, Enum):
    """Current health state of a connector."""
    HEALTHY = "HEALTHY"
    DEGRADED = "DEGRADED"
    UNAVAILABLE = "UNAVAILABLE"
    RATE_LIMITED = "RATE_LIMITED"
    AUTH_FAILURE = "AUTH_FAILURE"
    UNKNOWN = "UNKNOWN"


# ═══════════════════════════════════════════════════════════════════════
# Failure Categories
# ═══════════════════════════════════════════════════════════════════════


class FailureCategory(str, Enum):
    """Typed, deterministic failure categories for connector operations."""
    AUTHENTICATION_FAILURE = "AUTHENTICATION_FAILURE"
    AUTHORIZATION_FAILURE = "AUTHORIZATION_FAILURE"
    INVALID_QUERY = "INVALID_QUERY"
    UNSUPPORTED_CAPABILITY = "UNSUPPORTED_CAPABILITY"
    TIMEOUT = "TIMEOUT"
    RATE_LIMITED = "RATE_LIMITED"
    UPSTREAM_UNAVAILABLE = "UPSTREAM_UNAVAILABLE"
    MALFORMED_RESPONSE = "MALFORMED_RESPONSE"
    SCHEMA_INCOMPATIBILITY = "SCHEMA_INCOMPATIBILITY"
    RECORD_NOT_FOUND = "RECORD_NOT_FOUND"
    PARTIAL_RETRIEVAL = "PARTIAL_RETRIEVAL"
    INTERNAL_CONNECTOR_FAILURE = "INTERNAL_CONNECTOR_FAILURE"


# ═══════════════════════════════════════════════════════════════════════
# Evidence Availability Status
# ═══════════════════════════════════════════════════════════════════════


class AvailabilityStatus(str, Enum):
    """Status of an evidence record's availability."""
    AVAILABLE = "AVAILABLE"
    RETRACTED = "RETRACTED"
    CORRECTED = "CORRECTED"
    SUPERSEDED = "SUPERSEDED"
    STALE = "STALE"
    WITHDRAWN = "WITHDRAWN"
    UNAVAILABLE = "UNAVAILABLE"


# ═══════════════════════════════════════════════════════════════════════
# Connector Capability
# ═══════════════════════════════════════════════════════════════════════


class ConnectorCapability(str, Enum):
    """Capabilities a connector may advertise."""
    SEARCH = "SEARCH"
    FETCH_BY_ID = "FETCH_BY_ID"
    FETCH_BY_CITATION = "FETCH_BY_CITATION"
    PAGINATE = "PAGINATE"
    FULL_TEXT = "FULL_TEXT"
    ABSTRACT_ONLY = "ABSTRACT_ONLY"
    STRUCTURED_DATA = "STRUCTURED_DATA"
    CITATION_EXPORT = "CITATION_EXPORT"


# ═══════════════════════════════════════════════════════════════════════
# Connector Metadata
# ═══════════════════════════════════════════════════════════════════════


@dataclass
class ConnectorMetadata:
    """Declared properties for a connector instance."""
    connector_id: str = ""
    display_name: str = ""
    source_class: str = ""
    version: str = "1.0.0"
    mode: str = ConnectorMode.MOCK.value
    requires_authentication: bool = False
    capabilities: list[str] = field(default_factory=list)
    supported_identifier_types: list[str] = field(default_factory=list)
    pagination_supported: bool = False
    pagination_page_size: int = 0
    rate_limit_requests_per_second: float = 0.0
    rate_limit_burst: int = 0
    timeout_seconds: float = 30.0
    max_retries: int = 3
    retry_backoff_seconds: float = 1.0
    data_license: str = ""
    usage_notes: str = ""
    health: str = ConnectorHealth.UNKNOWN.value

    def to_dict(self) -> dict:
        return {
            "connector_id": self.connector_id,
            "display_name": self.display_name,
            "source_class": self.source_class,
            "version": self.version,
            "mode": self.mode,
            "requires_authentication": self.requires_authentication,
            "capabilities": self.capabilities,
            "supported_identifier_types": self.supported_identifier_types,
            "pagination_supported": self.pagination_supported,
            "pagination_page_size": self.pagination_page_size,
            "rate_limit_requests_per_second": self.rate_limit_requests_per_second,
            "rate_limit_burst": self.rate_limit_burst,
            "timeout_seconds": self.timeout_seconds,
            "max_retries": self.max_retries,
            "retry_backoff_seconds": self.retry_backoff_seconds,
            "data_license": self.data_license,
            "usage_notes": self.usage_notes,
            "health": self.health,
        }


# ═══════════════════════════════════════════════════════════════════════
# Evidence Query
# ═══════════════════════════════════════════════════════════════════════


@dataclass
class EvidenceQuery:
    """A query submitted to an evidence connector."""
    query_id: str = field(default_factory=lambda: str(uuid4()))
    query_text: str = ""
    source_classes: list[str] = field(default_factory=list)
    connector_ids: list[str] = field(default_factory=list)
    max_results: int = 50
    page: int = 1
    page_size: int = 20
    filters: dict[str, Any] = field(default_factory=dict)
    mission_id: str = ""
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict:
        return {
            "query_id": self.query_id,
            "query_text": self.query_text,
            "source_classes": self.source_classes,
            "connector_ids": self.connector_ids,
            "max_results": self.max_results,
            "page": self.page,
            "page_size": self.page_size,
            "filters": self.filters,
            "mission_id": self.mission_id,
            "created_at": self.created_at,
        }


# ═══════════════════════════════════════════════════════════════════════
# Evidence Record — the core evidence data model
# ═══════════════════════════════════════════════════════════════════════


@dataclass
class EvidenceRecord:
    """Immutable or mutation-controlled evidence record.

    Every retrieved evidence item preserves full provenance including
    source identity, retrieval metadata, content integrity, and
    mock/live distinction.
    """
    # ── Identity ──
    evidence_id: str = field(default_factory=lambda: str(uuid4()))
    connector_id: str = ""
    source_class: str = ""

    # ── External reference ──
    external_id: str = ""
    external_uri: str = ""

    # ── Content ──
    title: str = ""
    description: str = ""
    payload: dict[str, Any] = field(default_factory=dict)
    content_hash: str = ""

    # ── Authorship / origin ──
    authors: list[str] = field(default_factory=list)
    organization: str = ""

    # ── Dates ──
    publication_date: str = ""
    registration_date: str = ""
    filing_date: str = ""
    approval_date: str = ""
    observation_date: str = ""
    retrieval_timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    # ── Retrieval mode ──
    retrieval_mode: str = ConnectorMode.MOCK.value

    # ── Classification ──
    peer_review_status: str = ""
    availability_status: str = AvailabilityStatus.AVAILABLE.value

    # ── Provenance ──
    query_text: str = ""
    query_id: str = ""
    connector_version: str = ""
    schema_version: str = "1.0.0"
    retrieval_metadata: dict[str, Any] = field(default_factory=dict)

    # ── Citation ──
    citation_text: str = ""
    citation_metadata: dict[str, Any] = field(default_factory=dict)

    # ── Licensing ──
    licensing_restrictions: str = ""
    data_license: str = ""

    # ── Integrity ──
    integrity_fingerprint: str = ""

    # ── Warnings / errors ──
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    # ── Raw preservation ──
    raw_source_metadata: dict[str, Any] = field(default_factory=dict)
    raw_payload_reference: str = ""

    def __post_init__(self):
        """Compute content hash and integrity fingerprint on creation."""
        if not self.content_hash:
            self.content_hash = self._compute_content_hash()
        if not self.integrity_fingerprint:
            self.integrity_fingerprint = self._compute_integrity_fingerprint()

    def _compute_content_hash(self) -> str:
        """SHA-256 hash of payload for content deduplication."""
        payload_str = str(sorted(str(v) for v in self.payload.values()))
        return hashlib.sha256(payload_str.encode()).hexdigest()[:16]

    def _compute_integrity_fingerprint(self) -> str:
        """Deterministic integrity fingerprint covering identity + content."""
        components = [
            self.connector_id,
            self.source_class,
            self.external_id,
            self.title,
            self.content_hash,
            self.retrieval_mode,
            self.retrieval_timestamp,
            self.connector_version,
            self.query_id,
        ]
        joined = "|".join(str(c) for c in components)
        return hashlib.sha256(joined.encode()).hexdigest()[:32]

    def to_dict(self) -> dict:
        return {
            "evidence_id": self.evidence_id,
            "connector_id": self.connector_id,
            "source_class": self.source_class,
            "external_id": self.external_id,
            "external_uri": self.external_uri,
            "title": self.title,
            "description": self.description,
            "payload": self.payload,
            "content_hash": self.content_hash,
            "authors": self.authors,
            "organization": self.organization,
            "publication_date": self.publication_date,
            "registration_date": self.registration_date,
            "filing_date": self.filing_date,
            "approval_date": self.approval_date,
            "observation_date": self.observation_date,
            "retrieval_timestamp": self.retrieval_timestamp,
            "retrieval_mode": self.retrieval_mode,
            "peer_review_status": self.peer_review_status,
            "availability_status": self.availability_status,
            "query_text": self.query_text,
            "query_id": self.query_id,
            "connector_version": self.connector_version,
            "schema_version": self.schema_version,
            "retrieval_metadata": self.retrieval_metadata,
            "citation_text": self.citation_text,
            "citation_metadata": self.citation_metadata,
            "licensing_restrictions": self.licensing_restrictions,
            "data_license": self.data_license,
            "integrity_fingerprint": self.integrity_fingerprint,
            "warnings": self.warnings,
            "errors": self.errors,
            "raw_source_metadata": self.raw_source_metadata,
            "raw_payload_reference": self.raw_payload_reference,
        }


# ═══════════════════════════════════════════════════════════════════════
# Search Result
# ═══════════════════════════════════════════════════════════════════════


@dataclass
class EvidenceSearchResult:
    """Result of a connector search operation with full provenance."""
    query: EvidenceQuery = field(default_factory=EvidenceQuery)
    records: list[EvidenceRecord] = field(default_factory=list)
    total_found: int = 0
    page: int = 1
    page_size: int = 20
    has_more: bool = False
    connector_id: str = ""
    connector_version: str = ""
    connector_mode: str = ConnectorMode.MOCK.value
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    failure_category: str = ""
    retries_attempted: int = 0
    cache_used: bool = False
    elapsed_seconds: float = 0.0
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    integrity_fingerprint: str = ""

    def to_dict(self) -> dict:
        return {
            "query": self.query.to_dict(),
            "records": [r.to_dict() for r in self.records],
            "total_found": self.total_found,
            "page": self.page,
            "page_size": self.page_size,
            "has_more": self.has_more,
            "connector_id": self.connector_id,
            "connector_version": self.connector_version,
            "connector_mode": self.connector_mode,
            "warnings": self.warnings,
            "errors": self.errors,
            "failure_category": self.failure_category,
            "retries_attempted": self.retries_attempted,
            "cache_used": self.cache_used,
            "elapsed_seconds": self.elapsed_seconds,
            "created_at": self.created_at,
            "integrity_fingerprint": self.integrity_fingerprint,
        }


# ═══════════════════════════════════════════════════════════════════════
# Fetch Result
# ═══════════════════════════════════════════════════════════════════════


@dataclass
class EvidenceFetchResult:
    """Result of a connector fetch-by-ID operation."""
    record: EvidenceRecord | None = None
    found: bool = False
    connector_id: str = ""
    connector_version: str = ""
    connector_mode: str = ConnectorMode.MOCK.value
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    failure_category: str = ""
    retries_attempted: int = 0
    cache_used: bool = False
    elapsed_seconds: float = 0.0
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict:
        return {
            "record": self.record.to_dict() if self.record else None,
            "found": self.found,
            "connector_id": self.connector_id,
            "connector_version": self.connector_version,
            "connector_mode": self.connector_mode,
            "warnings": self.warnings,
            "errors": self.errors,
            "failure_category": self.failure_category,
            "retries_attempted": self.retries_attempted,
            "cache_used": self.cache_used,
            "elapsed_seconds": self.elapsed_seconds,
            "created_at": self.created_at,
        }


# ═══════════════════════════════════════════════════════════════════════
# Health Check Result
# ═══════════════════════════════════════════════════════════════════════


@dataclass
class HealthCheckResult:
    """Result of a connector health check."""
    connector_id: str = ""
    healthy: bool = True
    health: str = ConnectorHealth.UNKNOWN.value
    mode: str = ConnectorMode.MOCK.value
    capabilities: list[str] = field(default_factory=list)
    latency_seconds: float = 0.0
    message: str = ""
    errors: list[str] = field(default_factory=list)
    checked_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict:
        return {
            "connector_id": self.connector_id,
            "healthy": self.healthy,
            "health": self.health,
            "mode": self.mode,
            "capabilities": self.capabilities,
            "latency_seconds": self.latency_seconds,
            "message": self.message,
            "errors": self.errors,
            "checked_at": self.checked_at,
        }


# ═══════════════════════════════════════════════════════════════════════
# Connector Description
# ═══════════════════════════════════════════════════════════════════════


@dataclass
class ConnectorDescription:
    """Full description of a connector for capability reporting."""
    metadata: ConnectorMetadata = field(default_factory=ConnectorMetadata)
    health: HealthCheckResult = field(default_factory=HealthCheckResult)

    def to_dict(self) -> dict:
        return {
            "metadata": self.metadata.to_dict(),
            "health": self.health.to_dict(),
        }


# ═══════════════════════════════════════════════════════════════════════
# Evidence Identity Helpers
# ═══════════════════════════════════════════════════════════════════════


class EvidenceIdentity:
    """Deterministic evidence identity rules.

    Distinguishes between:
    - Two connectors returning the same external item
    - Two versions of the same source item
    - Two genuinely different records with similar titles
    - Repeated retrieval of the same record
    - Mock and live versions of conceptually similar evidence
    """

    @staticmethod
    def same_external_item(a: EvidenceRecord, b: EvidenceRecord) -> bool:
        """Two records refer to the same external item (different connectors)."""
        return (
            a.external_id == b.external_id
            and a.source_class == b.source_class
            and a.connector_id != b.connector_id
        )

    @staticmethod
    def same_version(a: EvidenceRecord, b: EvidenceRecord) -> bool:
        """Two records are the same version (same connector, same external ID, same hash)."""
        return (
            a.connector_id == b.connector_id
            and a.external_id == b.external_id
            and a.content_hash == b.content_hash
        )

    @staticmethod
    def different_version(a: EvidenceRecord, b: EvidenceRecord) -> bool:
        """Two records are different versions of the same source item."""
        return (
            a.connector_id == b.connector_id
            and a.external_id == b.external_id
            and a.content_hash != b.content_hash
        )

    @staticmethod
    def genuinely_different(a: EvidenceRecord, b: EvidenceRecord) -> bool:
        """Two records are genuinely different despite similar titles."""
        return a.external_id != b.external_id or a.source_class != b.source_class

    @staticmethod
    def repeated_retrieval(a: EvidenceRecord, b: EvidenceRecord) -> bool:
        """Two records are from repeated retrieval of the same record."""
        return EvidenceIdentity.same_version(a, b)

    @staticmethod
    def mock_vs_live(mock: EvidenceRecord, live: EvidenceRecord) -> bool:
        """One is mock, the other is live — same conceptual evidence."""
        return (
            mock.external_id == live.external_id
            and mock.source_class == live.source_class
            and mock.retrieval_mode == ConnectorMode.MOCK.value
            and live.retrieval_mode == ConnectorMode.LIVE.value
        )
