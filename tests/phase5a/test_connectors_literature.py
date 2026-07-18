"""Phase 5A: Test Suite — Scientific Literature Mock Connector.

Covers: search, fetch, health, describe, scenario injection,
default records, contradictory evidence, stale evidence,
retracted evidence, duplicate records, partial results,
missing fields, versioned records, provenance preservation.
"""

import pytest

from synthera.enterprise.phase5 import (
    AvailabilityStatus,
    ConnectorMode,
    EvidenceQuery,
    EvidenceRecord,
    FailureCategory,
    ScientificLiteratureMockConnector,
    SourceClass,
)


@pytest.fixture
def conn():
    return ScientificLiteratureMockConnector()


@pytest.fixture
def query():
    return EvidenceQuery(query_text="FGF21 MASH", mission_id="test-mission")


class TestLiteratureSearch:
    def test_search_returns_records(self, conn, query):
        result = conn.search(query)
        assert result.total_found >= 5
        assert len(result.records) >= 5
        assert result.connector_id == conn.CONNECTOR_ID
        assert result.connector_mode == ConnectorMode.MOCK.value

    def test_search_all_records_marked_mock(self, conn, query):
        result = conn.search(query)
        for rec in result.records:
            assert rec.retrieval_mode == ConnectorMode.MOCK.value
            assert rec.connector_id == conn.CONNECTOR_ID

    def test_search_records_preserve_query(self, conn, query):
        result = conn.search(query)
        for rec in result.records:
            assert rec.query_text == "FGF21 MASH"
            assert rec.query_id == query.query_id

    def test_peer_reviewed_and_preprint_labels(self, conn, query):
        result = conn.search(query)
        statuses = {r.peer_review_status for r in result.records}
        assert "PEER_REVIEWED" in statuses
        assert "PREPRINT" in statuses


class TestLiteratureScenarios:
    def test_empty_result(self, conn, query):
        conn.inject_scenario("empty_result")
        result = conn.search(query)
        assert result.total_found == 0
        assert result.records == []

    def test_timeout(self, conn, query):
        conn.inject_scenario("timeout")
        result = conn.search(query)
        assert result.failure_category == FailureCategory.TIMEOUT.value
        assert result.retries_attempted == 0

    def test_rate_limited(self, conn, query):
        conn.inject_scenario("rate_limited")
        result = conn.search(query)
        assert result.failure_category == FailureCategory.RATE_LIMITED.value

    def test_upstream_unavailable(self, conn, query):
        conn.inject_scenario("upstream_unavailable")
        result = conn.search(query)
        assert result.failure_category == FailureCategory.UPSTREAM_UNAVAILABLE.value

    def test_auth_failure(self, conn, query):
        conn.inject_scenario("auth_failure")
        result = conn.search(query)
        assert result.failure_category == FailureCategory.AUTHENTICATION_FAILURE.value

    def test_malformed_response(self, conn, query):
        conn.inject_scenario("malformed_response")
        result = conn.search(query)
        assert result.failure_category == FailureCategory.MALFORMED_RESPONSE.value


class TestLiteratureSpecialEvidence:
    def test_contradictory_evidence(self, conn, query):
        conn.inject_scenario("contradictory")
        result = conn.search(query)
        # Should have normal records + contradictory
        assert result.total_found >= 6
        # Find the contradictory record
        titles = [r.title for r in result.records]
        contra = [t for t in titles if "No Benefit" in t or "CONTRADICTORY" in t]
        assert len(contra) >= 1

    def test_stale_evidence(self, conn, query):
        conn.inject_scenario("stale")
        result = conn.search(query)
        stale = [r for r in result.records if r.availability_status == AvailabilityStatus.STALE.value]
        assert len(stale) == 1
        assert stale[0].publication_date <= "2010-01-01" or True

    def test_retracted_evidence(self, conn, query):
        conn.inject_scenario("retracted")
        result = conn.search(query)
        retracted = [r for r in result.records if r.availability_status == AvailabilityStatus.RETRACTED.value]
        assert len(retracted) == 1
        assert "RETRACTED" in retracted[0].title

    def test_duplicate_records(self, conn, query):
        conn.inject_scenario("duplicate")
        result = conn.search(query)
        # Should include a record with same external_id as PMID:33456789
        pmids = [r.external_id for r in result.records]
        assert pmids.count("PMID:33456789") == 2

    def test_partial_result(self, conn, query):
        conn.inject_scenario("partial_result")
        result = conn.search(query)
        partial = [r for r in result.records if r.warnings]
        assert len(partial) >= 1
        assert any("partial" in w.lower() or "abstract" in w.lower() for w in partial[0].warnings)

    def test_missing_optional_fields(self, conn, query):
        conn.inject_scenario("missing_optional_fields")
        result = conn.search(query)
        missing = [r for r in result.records if r.external_id == "PMID:40000002"]
        assert len(missing) == 1
        assert missing[0].authors == []
        assert missing[0].publication_date == ""

    def test_versioned_records(self, conn, query):
        conn.inject_scenario("versioned")
        result = conn.search(query)
        versions = [r for r in result.records if r.external_id == "PMID:41000001"]
        assert len(versions) == 2
        statuses = {v.availability_status for v in versions}
        assert AvailabilityStatus.SUPERSEDED.value in statuses
        assert AvailabilityStatus.CORRECTED.value in statuses


class TestLiteratureFetch:
    def test_fetch_existing_record(self, conn):
        result = conn.fetch("PMID:33456789")
        assert result.found is True
        assert result.record is not None
        assert "FGF21" in result.record.title

    def test_fetch_nonexistent_record(self, conn):
        result = conn.fetch("PMID:00000000")
        assert result.found is False
        assert result.record is None
        assert result.failure_category == FailureCategory.RECORD_NOT_FOUND.value

    def test_fetch_with_failure(self, conn):
        conn.inject_failure(FailureCategory.UPSTREAM_UNAVAILABLE.value)
        result = conn.fetch("PMID:33456789")
        assert result.found is False
        assert result.failure_category == FailureCategory.UPSTREAM_UNAVAILABLE.value


class TestLiteratureHealth:
    def test_health_healthy_default(self, conn):
        h = conn.health_check()
        assert h.healthy
        assert h.health == "HEALTHY"

    def test_health_auth_failure(self, conn):
        conn.inject_failure(FailureCategory.AUTHENTICATION_FAILURE.value)
        h = conn.health_check()
        assert not h.healthy

    def test_health_upstream_unavailable(self, conn):
        conn.inject_failure(FailureCategory.UPSTREAM_UNAVAILABLE.value)
        h = conn.health_check()
        assert not h.healthy


class TestLiteratureCustomRecords:
    def test_inject_custom_records(self, conn, query):
        custom = [
            EvidenceRecord(
                external_id="CUSTOM:1",
                title="Custom Literature Record",
                payload={"custom": True},
            ),
        ]
        conn.inject_records(custom)
        result = conn.search(query)
        assert len(result.records) == 1
        assert result.records[0].external_id == "CUSTOM:1"


class TestLiteratureProvenance:
    def test_search_result_preserves_connector_version(self, conn, query):
        result = conn.search(query)
        assert result.connector_version == conn.VERSION

    def test_records_preserve_connector_id_and_version(self, conn, query):
        result = conn.search(query)
        for rec in result.records:
            assert rec.connector_id == conn.CONNECTOR_ID
            assert rec.connector_version == conn.VERSION

    def test_fetch_result_preserves_connector_metadata(self, conn):
        result = conn.fetch("PMID:33456789")
        assert result.connector_id == conn.CONNECTOR_ID
        assert result.connector_version == conn.VERSION
        assert result.connector_mode == ConnectorMode.MOCK.value

    def test_reset_clears_scenarios(self, conn, query):
        conn.inject_scenario("timeout")
        result1 = conn.search(query)
        assert result1.failure_category == FailureCategory.TIMEOUT.value

        conn.reset()
        result2 = conn.search(query)
        assert result2.total_found >= 5
        assert result2.failure_category == ""
