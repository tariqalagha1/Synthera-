"""Phase 5A: Test Suite — Connector Protocol + Registry.

Covers: EvidenceConnector ABC enforcement, valid/invalid implementations,
ConnectorRegistry registration, lookup, filtering, isolation,
duplicate rejection, replacement, removal.
"""

import pytest

from synthera.enterprise.phase5 import (
    ConnectorCapability,
    ConnectorDescription,
    ConnectorHealth,
    ConnectorMetadata,
    ConnectorMode,
    ConnectorRegistry,
    ConnectorRegistryError,
    EvidenceConnector,
    EvidenceFetchResult,
    EvidenceQuery,
    EvidenceSearchResult,
    HealthCheckResult,
    SourceClass,
)


# ═══════════════════════════════════════════════════════════════════════
# Minimal valid implementation
# ═══════════════════════════════════════════════════════════════════════

class _ValidMockConnector(EvidenceConnector):
    """Minimal valid connector for protocol testing."""

    def __init__(self, connector_id="test-valid", source_class=SourceClass.SCIENTIFIC_LITERATURE.value):
        self._cid = connector_id
        self._sc = source_class

    def metadata(self) -> ConnectorMetadata:
        return ConnectorMetadata(
            connector_id=self._cid,
            display_name="Test Valid Connector",
            source_class=self._sc,
            version="1.0.0",
            mode=ConnectorMode.MOCK.value,
            capabilities=[ConnectorCapability.SEARCH.value],
            health=ConnectorHealth.HEALTHY.value,
        )

    def search(self, query: EvidenceQuery) -> EvidenceSearchResult:
        return self._build_search_result(query, [], 0)

    def fetch(self, external_id: str) -> EvidenceFetchResult:
        return self._build_fetch_result(None, found=False)

    def health_check(self) -> HealthCheckResult:
        return self._build_health(True, ConnectorHealth.HEALTHY.value)

    def describe(self) -> ConnectorDescription:
        return ConnectorDescription(metadata=self.metadata(), health=self.health_check())


# ═══════════════════════════════════════════════════════════════════════
# Protocol tests
# ═══════════════════════════════════════════════════════════════════════

class TestConnectorProtocol:
    def test_valid_connector_is_instance(self):
        c = _ValidMockConnector()
        assert isinstance(c, EvidenceConnector)

    def test_valid_connector_metadata(self):
        c = _ValidMockConnector(connector_id="x", source_class=SourceClass.CLINICAL_TRIALS.value)
        meta = c.metadata()
        assert meta.connector_id == "x"
        assert meta.source_class == "CLINICAL_TRIALS"
        assert meta.mode == "MOCK"

    def test_valid_connector_search_returns_result(self):
        c = _ValidMockConnector()
        result = c.search(EvidenceQuery(query_text="test"))
        assert isinstance(result, EvidenceSearchResult)
        assert result.records == []

    def test_valid_connector_fetch_returns_result(self):
        c = _ValidMockConnector()
        result = c.fetch("any-id")
        assert isinstance(result, EvidenceFetchResult)
        assert result.found is False

    def test_valid_connector_health_check(self):
        c = _ValidMockConnector()
        h = c.health_check()
        assert h.healthy
        assert h.health == "HEALTHY"

    def test_valid_connector_describe(self):
        c = _ValidMockConnector()
        d = c.describe()
        assert isinstance(d, ConnectorDescription)
        assert d.metadata is not None
        assert d.health is not None

    def test_mock_connector_never_reports_live(self):
        """IMPORTANT: Mock connectors must never present as live."""
        c = _ValidMockConnector()
        meta = c.metadata()
        assert meta.mode == ConnectorMode.MOCK.value
        assert meta.mode != ConnectorMode.LIVE.value

        search_result = c.search(EvidenceQuery())
        assert search_result.connector_mode == ConnectorMode.MOCK.value

        fetch_result = c.fetch("x")
        assert fetch_result.connector_mode == ConnectorMode.MOCK.value

    def test_missing_abstract_method_raises(self):
        """Cannot instantiate a connector missing abstract methods."""
        class _BadConnector(EvidenceConnector):
            pass
        with pytest.raises(TypeError):
            _BadConnector()  # type: ignore


# ═══════════════════════════════════════════════════════════════════════
# Invalid connector implementations
# ═══════════════════════════════════════════════════════════════════════

class TestInvalidConnector:
    def test_empty_connector_id_rejected_by_registry(self):
        """No empty connector_id — registry should catch it."""
        registry = ConnectorRegistry()
        c = _ValidMockConnector(connector_id="")
        with pytest.raises(ConnectorRegistryError, match="non-empty"):
            registry.register(c)

    def test_invalid_source_class_handled(self):
        """Source class can be any string — mock connectors should be honest about it."""
        c = _ValidMockConnector(source_class="MADE_UP_SOURCE")
        meta = c.metadata()
        assert meta.source_class == "MADE_UP_SOURCE"
        # Registry doesn't validate source class — only connector does

    def test_invalid_mode_caught(self):
        """Connector setting an invalid mode should still be detectable."""
        # This is about the connector being honest about being mock
        class _FakeLiveMock(EvidenceConnector):
            def metadata(self):
                return ConnectorMetadata(
                    connector_id="fake-live", source_class="LIT",
                    mode=ConnectorMode.LIVE.value,  # Claiming LIVE but is mock
                    health=ConnectorHealth.HEALTHY.value,
                )
            def search(self, q): return EvidenceSearchResult()
            def fetch(self, eid): return EvidenceFetchResult()
            def health_check(self): return HealthCheckResult()
            def describe(self): return ConnectorDescription(metadata=self.metadata(), health=self.health_check())

        c = _FakeLiveMock()
        meta = c.metadata()
        # A mock must never present as live
        assert meta.mode != ConnectorMode.MOCK.value  # It's falsely claiming LIVE
        # But the registry can't automatically detect this — it's a governance concern
        assert meta.mode == ConnectorMode.LIVE.value


# ═══════════════════════════════════════════════════════════════════════
# Registry tests
# ═══════════════════════════════════════════════════════════════════════

class TestRegistryRegistration:
    def test_register_connector(self):
        reg = ConnectorRegistry()
        c = _ValidMockConnector("c1")
        reg.register(c)
        assert reg.count() == 1
        assert "c1" in reg

    def test_register_multiple(self):
        reg = ConnectorRegistry()
        reg.register(_ValidMockConnector("c1", SourceClass.SCIENTIFIC_LITERATURE.value))
        reg.register(_ValidMockConnector("c2", SourceClass.CLINICAL_TRIALS.value))
        reg.register(_ValidMockConnector("c3", SourceClass.PATENTS_IP.value))
        assert reg.count() == 3

    def test_duplicate_id_rejected(self):
        reg = ConnectorRegistry()
        reg.register(_ValidMockConnector("c1"))
        with pytest.raises(ConnectorRegistryError, match="already registered"):
            reg.register(_ValidMockConnector("c1"))

    def test_replace_existing(self):
        reg = ConnectorRegistry()
        c1 = _ValidMockConnector("c1", SourceClass.SCIENTIFIC_LITERATURE.value)
        reg.register(c1)
        c2 = _ValidMockConnector("c1", SourceClass.CLINICAL_TRIALS.value)
        reg.replace(c2)
        assert reg.get("c1").metadata().source_class == "CLINICAL_TRIALS"

    def test_remove_without_force_raises(self):
        reg = ConnectorRegistry()
        reg.register(_ValidMockConnector("c1"))
        with pytest.raises(ConnectorRegistryError, match="force=True"):
            reg.remove("c1")

    def test_remove_with_force(self):
        reg = ConnectorRegistry()
        reg.register(_ValidMockConnector("c1"))
        reg.remove("c1", force=True)
        assert reg.count() == 0
        assert "c1" not in reg

    def test_get_missing_raises(self):
        reg = ConnectorRegistry()
        with pytest.raises(ConnectorRegistryError, match="not found"):
            reg.get("nonexistent")


class TestRegistryLookup:
    @pytest.fixture
    def populated(self):
        reg = ConnectorRegistry()
        reg.register(_ValidMockConnector("c-lit", SourceClass.SCIENTIFIC_LITERATURE.value))
        reg.register(_ValidMockConnector("c-ct", SourceClass.CLINICAL_TRIALS.value))
        reg.register(_ValidMockConnector("c-pat", SourceClass.PATENTS_IP.value))
        reg.register(_ValidMockConnector("c-reg", SourceClass.REGULATORY.value))
        reg.register(_ValidMockConnector("c-com", SourceClass.COMMERCIAL_MARKET.value))
        return reg

    def test_list_all_returns_all(self, populated):
        all_c = populated.list_all()
        assert len(all_c) == 5

    def test_list_by_source_class(self, populated):
        lit = populated.list_by_source_class(SourceClass.SCIENTIFIC_LITERATURE.value)
        assert len(lit) == 1
        assert lit[0].metadata().connector_id == "c-lit"

    def test_list_by_mode(self, populated):
        mocks = populated.list_by_mode(ConnectorMode.MOCK.value)
        assert len(mocks) == 5

    def test_list_by_capability(self, populated):
        with_search = populated.list_by_capability(ConnectorCapability.SEARCH.value)
        assert len(with_search) == 5

    def test_deterministic_ordering(self, populated):
        ids = populated.connector_ids()
        assert ids == ["c-lit", "c-ct", "c-pat", "c-reg", "c-com"]

    def test_count_by_source_class(self, populated):
        counts = populated.count_by_source_class()
        assert counts["SCIENTIFIC_LITERATURE"] == 1
        assert counts["CLINICAL_TRIALS"] == 1
        assert counts["PATENTS_IP"] == 1
        assert counts["REGULATORY"] == 1
        assert counts["COMMERCIAL_MARKET"] == 1

    def test_count_by_mode(self, populated):
        counts = populated.count_by_mode()
        assert counts["MOCK"] == 5

    def test_connector_ids(self, populated):
        assert len(populated.connector_ids()) == 5


class TestRegistryIsolation:
    def test_registries_are_isolated(self):
        reg1 = ConnectorRegistry()
        reg2 = ConnectorRegistry()
        reg1.register(_ValidMockConnector("c1"))
        assert reg1.count() == 1
        assert reg2.count() == 0

    def test_clear_empties_registry(self):
        reg = ConnectorRegistry()
        reg.register(_ValidMockConnector("c1"))
        reg.clear()
        assert reg.count() == 0

    def test_registry_no_global_state(self):
        """Each ConnectorRegistry is independent — no global side effects."""
        r1 = ConnectorRegistry()
        r2 = ConnectorRegistry()
        r1.register(_ValidMockConnector("a"))
        r2.register(_ValidMockConnector("a"))  # Same ID, different registry — OK
        assert r1.count() == 1
        assert r2.count() == 1

    def test_health_check_all(self):
        reg = ConnectorRegistry()
        reg.register(_ValidMockConnector("c1"))
        reg.register(_ValidMockConnector("c2"))
        results = reg.health_check_all()
        assert results == {"c1": True, "c2": True}

    def test_healthy_connectors(self):
        reg = ConnectorRegistry()
        reg.register(_ValidMockConnector("c1"))
        assert len(reg.healthy_connectors()) == 1

    def test_describe_all(self):
        reg = ConnectorRegistry()
        reg.register(_ValidMockConnector("c1"))
        descriptions = reg.describe_all()
        assert len(descriptions) == 1
        assert descriptions[0].metadata.connector_id == "c1"
