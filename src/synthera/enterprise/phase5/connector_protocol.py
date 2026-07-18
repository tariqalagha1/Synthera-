"""Phase 5A: EvidenceConnector Protocol.

Defines the abstract base class that every evidence connector must implement.
Provides search, fetch, health_check, and describe capabilities with typed
failure semantics. Mock connectors must never present themselves as live.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from .evidence_types import (
    ConnectorCapability,
    ConnectorDescription,
    ConnectorHealth,
    ConnectorMetadata,
    ConnectorMode,
    EvidenceFetchResult,
    EvidenceQuery,
    EvidenceRecord,
    EvidenceSearchResult,
    FailureCategory,
    HealthCheckResult,
)


class EvidenceConnector(ABC):
    """Abstract base for all evidence connectors.

    Every connector must declare:
    - metadata(): ConnectorMetadata with all mandatory properties
    - search(query): EvidenceSearchResult
    - fetch(external_id): EvidenceFetchResult
    - health_check(): HealthCheckResult
    - describe(): ConnectorDescription

    Mock connectors MUST set mode=MOCK and MUST NOT present as LIVE.
    """

    # ── Metadata ──────────────────────────────────────────────────────

    @abstractmethod
    def metadata(self) -> ConnectorMetadata:
        """Return this connector's declared metadata.

        Must include: connector_id, display_name, source_class, version,
        mode, requires_authentication, capabilities, rate limits, timeout,
        retry policy, data license, and current health.
        """
        ...

    # ── Search ────────────────────────────────────────────────────────

    @abstractmethod
    def search(self, query: EvidenceQuery) -> EvidenceSearchResult:
        """Search for evidence matching the query.

        Args:
            query: EvidenceQuery with query_text, filters, max_results, etc.

        Returns:
            EvidenceSearchResult with records, provenance, and any
            failure metadata. Never raises — failures are returned
            with appropriate failure_category.
        """
        ...

    # ── Fetch ─────────────────────────────────────────────────────────

    @abstractmethod
    def fetch(self, external_id: str) -> EvidenceFetchResult:
        """Fetch a single evidence record by its external identifier.

        Args:
            external_id: The external source identifier (e.g., PMID, NCT ID).

        Returns:
            EvidenceFetchResult with the record or appropriate failure state.
        """
        ...

    # ── Health ────────────────────────────────────────────────────────

    @abstractmethod
    def health_check(self) -> HealthCheckResult:
        """Check the connector's current health.

        Returns:
            HealthCheckResult indicating HEALTHY, DEGRADED, UNAVAILABLE,
            RATE_LIMITED, AUTH_FAILURE, or UNKNOWN.
        """
        ...

    # ── Describe ──────────────────────────────────────────────────────

    @abstractmethod
    def describe(self) -> ConnectorDescription:
        """Return a full description including metadata and health.

        Returns:
            ConnectorDescription combining metadata and health check.
        """
        ...

    # ── Helpers for subclasses ────────────────────────────────────────

    def _build_search_result(
        self,
        query: EvidenceQuery,
        records: list[EvidenceRecord],
        total_found: int,
        has_more: bool = False,
        warnings: list[str] | None = None,
    ) -> EvidenceSearchResult:
        """Build a standard search result with provenance."""
        meta = self.metadata()
        result = EvidenceSearchResult(
            query=query,
            records=records,
            total_found=total_found,
            page=query.page,
            page_size=query.page_size,
            has_more=has_more,
            connector_id=meta.connector_id,
            connector_version=meta.version,
            connector_mode=meta.mode,
            warnings=warnings or [],
        )
        return result

    def _build_fetch_result(
        self,
        record: EvidenceRecord | None,
        found: bool = False,
        failure_category: str = "",
        errors: list[str] | None = None,
        warnings: list[str] | None = None,
    ) -> EvidenceFetchResult:
        """Build a standard fetch result with provenance."""
        meta = self.metadata()
        return EvidenceFetchResult(
            record=record,
            found=found,
            connector_id=meta.connector_id,
            connector_version=meta.version,
            connector_mode=meta.mode,
            failure_category=failure_category,
            errors=errors or [],
            warnings=warnings or [],
        )

    def _build_health(
        self,
        healthy: bool = True,
        health: str = ConnectorHealth.HEALTHY.value,
        message: str = "",
        errors: list[str] | None = None,
    ) -> HealthCheckResult:
        """Build a standard health check result."""
        meta = self.metadata()
        return HealthCheckResult(
            connector_id=meta.connector_id,
            healthy=healthy,
            health=health,
            mode=meta.mode,
            capabilities=meta.capabilities,
            message=message,
            errors=errors or [],
        )

    def _failure_result(
        self,
        query: EvidenceQuery,
        failure_category: str,
        errors: list[str] | None = None,
        warnings: list[str] | None = None,
        retries: int = 0,
    ) -> EvidenceSearchResult:
        """Build a failure search result — never returns None."""
        meta = self.metadata()
        return EvidenceSearchResult(
            query=query,
            records=[],
            total_found=0,
            connector_id=meta.connector_id,
            connector_version=meta.version,
            connector_mode=meta.mode,
            failure_category=failure_category,
            errors=errors or [],
            warnings=warnings or [],
            retries_attempted=retries,
        )
