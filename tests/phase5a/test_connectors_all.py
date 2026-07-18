"""Phase 5A: Test Suite — Clinical Trials, Patents, Regulatory, Commercial Mock Connectors."""

import pytest

from synthera.enterprise.phase5 import (
    AvailabilityStatus,
    ClinicalTrialsMockConnector,
    CommercialMockConnector,
    ConnectorMode,
    EvidenceQuery,
    EvidenceRecord,
    FailureCategory,
    PatentsMockConnector,
    RegulatoryMockConnector,
    SourceClass,
)


# ═══════════════════════════════════════════════════════════════════════
# Clinical Trials
# ═══════════════════════════════════════════════════════════════════════

class TestClinicalTrials:
    @pytest.fixture
    def conn(self):
        return ClinicalTrialsMockConnector()

    @pytest.fixture
    def q(self):
        return EvidenceQuery(query_text="MASH trial")

    def test_search_returns_trials(self, conn, q):
        r = conn.search(q)
        assert r.total_found >= 3
        assert r.connector_mode == ConnectorMode.MOCK.value

    def test_fetch_nct(self, conn):
        r = conn.fetch("NCT04768972")
        assert r.found
        assert "Efruxifermin" in r.record.title

    def test_fetch_nonexistent(self, conn):
        r = conn.fetch("NCT_FAKE")
        assert not r.found

    def test_empty_result(self, conn, q):
        conn.inject_scenario("empty_result")
        r = conn.search(q)
        assert r.total_found == 0

    def test_timeout(self, conn, q):
        conn.inject_scenario("timeout")
        r = conn.search(q)
        assert r.failure_category == FailureCategory.TIMEOUT.value

    def test_inject_custom(self, conn, q):
        conn.inject_records([EvidenceRecord(external_id="NCT-CUSTOM", title="Custom")])
        r = conn.search(q)
        assert r.records[0].external_id == "NCT-CUSTOM"

    def test_failure_mode(self, conn, q):
        conn.inject_failure(FailureCategory.UPSTREAM_UNAVAILABLE.value)
        r = conn.search(q)
        assert r.failure_category == FailureCategory.UPSTREAM_UNAVAILABLE.value

    def test_metadata_source_class(self, conn):
        assert conn.metadata().source_class == SourceClass.CLINICAL_TRIALS.value


# ═══════════════════════════════════════════════════════════════════════
# Patents & IP
# ═══════════════════════════════════════════════════════════════════════

class TestPatents:
    @pytest.fixture
    def conn(self):
        return PatentsMockConnector()

    @pytest.fixture
    def q(self):
        return EvidenceQuery(query_text="FGF21 patent")

    def test_search_returns_patents(self, conn, q):
        r = conn.search(q)
        assert r.total_found >= 3

    def test_fetch_patent(self, conn):
        r = conn.fetch("US11845789B2")
        assert r.found
        assert "Beta-Klotho" in r.record.title

    def test_patent_family_dedup(self, conn, q):
        conn.inject_scenario("patent_family_duplicate")
        r = conn.search(q)
        # Should have normal records + family duplicate
        assert r.total_found >= 4

    def test_empty_result(self, conn, q):
        conn.inject_scenario("empty_result")
        r = conn.search(q)
        assert r.total_found == 0

    def test_timeout(self, conn, q):
        conn.inject_scenario("timeout")
        r = conn.search(q)
        assert r.failure_category == FailureCategory.TIMEOUT.value

    def test_metadata_source_class(self, conn):
        assert conn.metadata().source_class == SourceClass.PATENTS_IP.value


# ═══════════════════════════════════════════════════════════════════════
# Regulatory
# ═══════════════════════════════════════════════════════════════════════

class TestRegulatory:
    @pytest.fixture
    def conn(self):
        return RegulatoryMockConnector()

    @pytest.fixture
    def q(self):
        return EvidenceQuery(query_text="MASH FDA label")

    def test_search_returns_regulatory(self, conn, q):
        r = conn.search(q)
        assert r.total_found >= 3

    def test_fetch_fda_label(self, conn):
        r = conn.fetch("FDA_NDA_217780")
        assert r.found
        assert "Resmetirom" in r.record.title

    def test_safety_signal_present(self, conn, q):
        r = conn.search(q)
        safety = [rec for rec in r.records if "Safety" in rec.title or "Hypertriglyceridemia" in (rec.description or "")]
        assert len(safety) >= 1

    def test_empty_result(self, conn, q):
        conn.inject_scenario("empty_result")
        r = conn.search(q)
        assert r.total_found == 0

    def test_timeout(self, conn, q):
        conn.inject_scenario("timeout")
        r = conn.search(q)
        assert r.failure_category == FailureCategory.TIMEOUT.value

    def test_metadata_source_class(self, conn):
        assert conn.metadata().source_class == SourceClass.REGULATORY.value


# ═══════════════════════════════════════════════════════════════════════
# Commercial
# ═══════════════════════════════════════════════════════════════════════

class TestCommercial:
    @pytest.fixture
    def conn(self):
        return CommercialMockConnector()

    @pytest.fixture
    def q(self):
        return EvidenceQuery(query_text="MASH market")

    def test_search_returns_commercial(self, conn, q):
        r = conn.search(q)
        assert r.total_found >= 3

    def test_fetch_deal(self, conn):
        r = conn.fetch("DEAL_GILD_AKERO")
        assert r.found
        assert "Gilead" in r.record.title or "Gilead" in r.record.description

    def test_transaction_comparable_present(self, conn, q):
        r = conn.search(q)
        deals = [rec for rec in r.records if "DEAL_" in rec.external_id]
        assert len(deals) >= 2

    def test_empty_result(self, conn, q):
        conn.inject_scenario("empty_result")
        r = conn.search(q)
        assert r.total_found == 0

    def test_timeout(self, conn, q):
        conn.inject_scenario("timeout")
        r = conn.search(q)
        assert r.failure_category == FailureCategory.TIMEOUT.value

    def test_metadata_source_class(self, conn):
        assert conn.metadata().source_class == SourceClass.COMMERCIAL_MARKET.value
