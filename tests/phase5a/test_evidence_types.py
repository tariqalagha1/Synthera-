"""Phase 5A: Test Suite — Evidence Types.

Covers: SourceClass, ConnectorMode, ConnectorHealth, FailureCategory,
AvailabilityStatus, ConnectorCapability, ConnectorMetadata, EvidenceQuery,
EvidenceRecord, EvidenceSearchResult, EvidenceFetchResult, HealthCheckResult,
EvidenceIdentity, and deterministic integrity hashing.
"""

import pytest
from datetime import datetime

from synthera.enterprise.phase5 import (
    AvailabilityStatus,
    ConnectorCapability,
    ConnectorHealth,
    ConnectorMetadata,
    ConnectorMode,
    EvidenceFetchResult,
    EvidenceIdentity,
    EvidenceQuery,
    EvidenceRecord,
    EvidenceSearchResult,
    FailureCategory,
    HealthCheckResult,
    SourceClass,
)


# ═══════════════════════════════════════════════════════════════════════
# Source classes
# ═══════════════════════════════════════════════════════════════════════

def test_source_class_values():
    assert SourceClass.SCIENTIFIC_LITERATURE.value == "SCIENTIFIC_LITERATURE"
    assert SourceClass.CLINICAL_TRIALS.value == "CLINICAL_TRIALS"
    assert SourceClass.PATENTS_IP.value == "PATENTS_IP"
    assert SourceClass.REGULATORY.value == "REGULATORY"
    assert SourceClass.COMMERCIAL_MARKET.value == "COMMERCIAL_MARKET"
    assert len(SourceClass) == 5


def test_connector_mode_values():
    assert ConnectorMode.MOCK.value == "MOCK"
    assert ConnectorMode.LIVE.value == "LIVE"
    assert ConnectorMode.HYBRID.value == "HYBRID"


def test_failure_categories_complete():
    cats = {c.value for c in FailureCategory}
    required = {
        "AUTHENTICATION_FAILURE", "AUTHORIZATION_FAILURE",
        "INVALID_QUERY", "UNSUPPORTED_CAPABILITY", "TIMEOUT",
        "RATE_LIMITED", "UPSTREAM_UNAVAILABLE", "MALFORMED_RESPONSE",
        "SCHEMA_INCOMPATIBILITY", "RECORD_NOT_FOUND", "PARTIAL_RETRIEVAL",
        "INTERNAL_CONNECTOR_FAILURE",
    }
    assert required.issubset(cats)
    assert len(cats) >= 12


def test_availability_status_values():
    assert AvailabilityStatus.RETRACTED.value == "RETRACTED"
    assert AvailabilityStatus.CORRECTED.value == "CORRECTED"
    assert AvailabilityStatus.STALE.value == "STALE"
    assert AvailabilityStatus.AVAILABLE.value == "AVAILABLE"


# ═══════════════════════════════════════════════════════════════════════
# ConnectorMetadata
# ═══════════════════════════════════════════════════════════════════════

def test_connector_metadata_defaults():
    meta = ConnectorMetadata()
    assert meta.mode == ConnectorMode.MOCK.value
    assert meta.health == ConnectorHealth.UNKNOWN.value
    assert meta.version == "1.0.0"
    assert meta.capabilities == []
    assert meta.requires_authentication is False


def test_connector_metadata_serialization():
    meta = ConnectorMetadata(
        connector_id="test-001",
        display_name="Test Connector",
        source_class=SourceClass.SCIENTIFIC_LITERATURE.value,
    )
    d = meta.to_dict()
    assert d["connector_id"] == "test-001"
    assert d["source_class"] == "SCIENTIFIC_LITERATURE"
    assert d["mode"] == "MOCK"


def test_connector_metadata_preserves_all_fields():
    meta = ConnectorMetadata(
        connector_id="x", display_name="x", source_class="x",
        version="2.0", capabilities=["SEARCH", "FETCH_BY_ID"],
        rate_limit_requests_per_second=5.0, timeout_seconds=10.0,
        max_retries=5, data_license="CC-BY-4.0",
    )
    d = meta.to_dict()
    assert d["rate_limit_requests_per_second"] == 5.0
    assert d["timeout_seconds"] == 10.0
    assert d["max_retries"] == 5
    assert d["data_license"] == "CC-BY-4.0"
    assert "SEARCH" in d["capabilities"]


# ═══════════════════════════════════════════════════════════════════════
# EvidenceQuery
# ═══════════════════════════════════════════════════════════════════════

def test_evidence_query_defaults():
    q = EvidenceQuery()
    assert q.query_text == ""
    assert q.max_results == 50
    assert q.page == 1
    assert q.page_size == 20


def test_evidence_query_serialization():
    q = EvidenceQuery(query_text="FGF21 MASH", max_results=10)
    d = q.to_dict()
    assert d["query_text"] == "FGF21 MASH"
    assert d["max_results"] == 10


def test_evidence_query_unique_ids():
    q1 = EvidenceQuery()
    q2 = EvidenceQuery()
    assert q1.query_id != q2.query_id


# ═══════════════════════════════════════════════════════════════════════
# EvidenceRecord — identity and integrity
# ═══════════════════════════════════════════════════════════════════════

def test_evidence_record_has_integrity_fingerprint():
    rec = EvidenceRecord(
        connector_id="test", source_class="LIT",
        external_id="PMID:123", title="Test",
    )
    assert rec.integrity_fingerprint
    assert len(rec.integrity_fingerprint) == 32


def test_evidence_record_content_hash_deterministic():
    rec1 = EvidenceRecord(payload={"key": "value"})
    rec2 = EvidenceRecord(payload={"key": "value"})
    assert rec1.content_hash == rec2.content_hash


def test_evidence_record_content_hash_different():
    rec1 = EvidenceRecord(payload={"key": "a"})
    rec2 = EvidenceRecord(payload={"key": "b"})
    assert rec1.content_hash != rec2.content_hash


def test_evidence_record_mock_mode_default():
    rec = EvidenceRecord()
    assert rec.retrieval_mode == ConnectorMode.MOCK.value


def test_evidence_record_serialization():
    rec = EvidenceRecord(
        connector_id="test-001",
        source_class=SourceClass.SCIENTIFIC_LITERATURE.value,
        external_id="PMID:123",
        title="Test Title",
        retrieval_mode=ConnectorMode.MOCK.value,
    )
    d = rec.to_dict()
    assert d["evidence_id"] == rec.evidence_id
    assert d["connector_id"] == "test-001"
    assert d["external_id"] == "PMID:123"
    assert d["title"] == "Test Title"
    assert d["retrieval_mode"] == "MOCK"
    assert d["integrity_fingerprint"] == rec.integrity_fingerprint


def test_evidence_record_preserves_unknown_metadata():
    rec = EvidenceRecord(
        raw_source_metadata={"custom_field": "custom_value", "nested": {"deep": True}},
    )
    assert rec.raw_source_metadata["custom_field"] == "custom_value"
    assert rec.raw_source_metadata["nested"]["deep"] is True


def test_evidence_record_missing_optional_fields():
    """Records with missing optional fields should still be valid."""
    rec = EvidenceRecord(
        external_id="minimal",
        authors=[],  # empty list
        organization="",  # empty string
        publication_date="",  # empty string
        licensing_restrictions="",
    )
    assert rec.external_id == "minimal"
    assert rec.content_hash  # Still has content hash
    assert rec.integrity_fingerprint


def test_evidence_record_versioned_distinction():
    """Two records same external_id different hash = different versions."""
    rec1 = EvidenceRecord(
        connector_id="same", external_id="PMID:1",
        payload={"version": "1"},
    )
    rec2 = EvidenceRecord(
        connector_id="same", external_id="PMID:1",
        payload={"version": "2"},
    )
    assert EvidenceIdentity.different_version(rec1, rec2)
    assert not EvidenceIdentity.same_version(rec1, rec2)


# ═══════════════════════════════════════════════════════════════════════
# EvidenceIdentity
# ═══════════════════════════════════════════════════════════════════════

def test_identity_same_external_item():
    a = EvidenceRecord(connector_id="c1", external_id="PMID:1", source_class="LIT")
    b = EvidenceRecord(connector_id="c2", external_id="PMID:1", source_class="LIT")
    assert EvidenceIdentity.same_external_item(a, b)


def test_identity_genuinely_different():
    a = EvidenceRecord(external_id="PMID:1")
    b = EvidenceRecord(external_id="PMID:2")
    assert EvidenceIdentity.genuinely_different(a, b)


def test_identity_mock_vs_live():
    mock = EvidenceRecord(
        connector_id="c1", external_id="PMID:1", source_class="LIT",
        retrieval_mode=ConnectorMode.MOCK.value,
    )
    live = EvidenceRecord(
        connector_id="c1", external_id="PMID:1", source_class="LIT",
        retrieval_mode=ConnectorMode.LIVE.value,
    )
    assert EvidenceIdentity.mock_vs_live(mock, live)


def test_identity_repeated_retrieval():
    a = EvidenceRecord(connector_id="c1", external_id="PMID:1", payload={"x": 1})
    b = EvidenceRecord(connector_id="c1", external_id="PMID:1", payload={"x": 1})
    assert EvidenceIdentity.repeated_retrieval(a, b)


def test_identity_similar_title_not_same():
    """Similar titles don't mean same record."""
    a = EvidenceRecord(external_id="PMID:1", title="FGF21 Study")
    b = EvidenceRecord(external_id="PMID:2", title="FGF21 Study in MASH")
    assert EvidenceIdentity.genuinely_different(a, b)


# ═══════════════════════════════════════════════════════════════════════
# EvidenceSearchResult
# ═══════════════════════════════════════════════════════════════════════

def test_search_result_empty():
    sr = EvidenceSearchResult()
    assert sr.records == []
    assert sr.total_found == 0
    assert sr.connector_mode == ConnectorMode.MOCK.value


def test_search_result_with_records():
    r = EvidenceRecord(external_id="PMID:1", title="Test")
    sr = EvidenceSearchResult(
        records=[r], total_found=1, connector_id="test",
    )
    assert len(sr.records) == 1
    assert sr.total_found == 1
    assert sr.connector_id == "test"


def test_search_result_failure_metadata():
    sr = EvidenceSearchResult(
        failure_category=FailureCategory.TIMEOUT.value,
        errors=["Connection timed out after 5s"],
        retries_attempted=2,
    )
    assert sr.failure_category == "TIMEOUT"
    assert len(sr.errors) == 1
    assert sr.retries_attempted == 2


def test_search_result_serialization():
    r = EvidenceRecord(external_id="PMID:1")
    sr = EvidenceSearchResult(records=[r], total_found=1)
    d = sr.to_dict()
    assert len(d["records"]) == 1
    assert d["records"][0]["external_id"] == "PMID:1"
    assert d["total_found"] == 1


# ═══════════════════════════════════════════════════════════════════════
# EvidenceFetchResult
# ═══════════════════════════════════════════════════════════════════════

def test_fetch_result_found():
    r = EvidenceRecord(external_id="PMID:1")
    fr = EvidenceFetchResult(record=r, found=True, connector_id="test")
    assert fr.found is True
    assert fr.record is not None
    assert fr.record.external_id == "PMID:1"


def test_fetch_result_not_found():
    fr = EvidenceFetchResult(
        found=False,
        failure_category=FailureCategory.RECORD_NOT_FOUND.value,
        errors=["Not found"],
    )
    assert fr.found is False
    assert fr.record is None
    assert fr.failure_category == "RECORD_NOT_FOUND"


# ═══════════════════════════════════════════════════════════════════════
# HealthCheckResult
# ═══════════════════════════════════════════════════════════════════════

def test_health_check_healthy():
    h = HealthCheckResult(
        connector_id="test", healthy=True,
        health=ConnectorHealth.HEALTHY.value,
    )
    assert h.healthy
    assert h.health == "HEALTHY"


def test_health_check_degraded():
    h = HealthCheckResult(
        connector_id="test", healthy=False,
        health=ConnectorHealth.DEGRADED.value,
        errors=["High latency detected"],
    )
    assert not h.healthy
    assert len(h.errors) == 1
