"""Phase 5A: Patents & IP Mock Connector.

Deterministic mock representing patent records, patent families,
assignee/inventor data, and priority/expiry information.
Never presents as live.
"""

from __future__ import annotations

from ..connector_protocol import EvidenceConnector
from ..evidence_types import (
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
    SourceClass,
)


class PatentsMockConnector(EvidenceConnector):
    """Mock connector for patent and intellectual property records."""

    CONNECTOR_ID = "mock-patents-001"
    VERSION = "1.0.0"

    def __init__(self):
        self._scenario: str | None = None
        self._custom_records: list[EvidenceRecord] | None = None
        self._failure: str | None = None

    def metadata(self) -> ConnectorMetadata:
        return ConnectorMetadata(
            connector_id=self.CONNECTOR_ID,
            display_name="Mock Patents & IP Connector",
            source_class=SourceClass.PATENTS_IP.value,
            version=self.VERSION,
            mode=ConnectorMode.MOCK.value,
            requires_authentication=False,
            capabilities=[
                ConnectorCapability.SEARCH.value,
                ConnectorCapability.FETCH_BY_ID.value,
                ConnectorCapability.PAGINATE.value,
            ],
            supported_identifier_types=["USPTO", "EPO", "WIPO", "PATENT_NUMBER"],
            pagination_supported=True,
            pagination_page_size=20,
            timeout_seconds=5.0,
            max_retries=2,
            retry_backoff_seconds=0.5,
            data_license="Mock data — no license restrictions",
            usage_notes="Deterministic mock. Patent-family dedup supported.",
            health=ConnectorHealth.HEALTHY.value,
        )

    def inject_scenario(self, scenario: str) -> None:
        self._scenario = scenario

    def inject_records(self, records: list[EvidenceRecord]) -> None:
        self._custom_records = records

    def inject_failure(self, failure_category: str) -> None:
        self._failure = failure_category

    def reset(self) -> None:
        self._scenario = None
        self._custom_records = None
        self._failure = None

    def search(self, query: EvidenceQuery) -> EvidenceSearchResult:
        meta = self.metadata()
        if self._failure:
            return self._failure_result(query, self._failure)
        if self._scenario == "timeout":
            return self._failure_result(query, FailureCategory.TIMEOUT.value)
        if self._scenario == "rate_limited":
            return self._failure_result(query, FailureCategory.RATE_LIMITED.value)
        if self._scenario == "upstream_unavailable":
            return self._failure_result(query, FailureCategory.UPSTREAM_UNAVAILABLE.value)
        if self._scenario == "empty_result":
            return self._build_search_result(query, [], 0)

        if self._custom_records is not None:
            records = self._enrich(query, self._custom_records)
            return self._build_search_result(query, records, len(records))

        records = self._default_records(query)
        return self._build_search_result(query, records, len(records))

    def fetch(self, external_id: str) -> EvidenceFetchResult:
        if self._failure:
            return self._build_fetch_result(
                None, failure_category=self._failure,
            )
        for rec in self._default_records(EvidenceQuery()):
            if rec.external_id == external_id:
                return self._build_fetch_result(rec, found=True)
        if self._custom_records:
            for rec in self._custom_records:
                if rec.external_id == external_id:
                    return self._build_fetch_result(rec, found=True)
        return self._build_fetch_result(
            None, failure_category=FailureCategory.RECORD_NOT_FOUND.value,
        )

    def health_check(self) -> HealthCheckResult:
        if self._failure:
            return self._build_health(False, ConnectorHealth.UNAVAILABLE.value)
        return self._build_health(True, ConnectorHealth.HEALTHY.value)

    def describe(self) -> ConnectorDescription:
        return ConnectorDescription(metadata=self.metadata(), health=self.health_check())

    def _enrich(self, query: EvidenceQuery, records: list[EvidenceRecord]) -> list[EvidenceRecord]:
        meta = self.metadata()
        for r in records:
            if not r.connector_id:
                r.connector_id = meta.connector_id
            if not r.connector_version:
                r.connector_version = meta.version
            if not r.retrieval_mode:
                r.retrieval_mode = ConnectorMode.MOCK.value
            if not r.source_class:
                r.source_class = SourceClass.PATENTS_IP.value
            if not r.query_text:
                r.query_text = query.query_text
            if not r.query_id:
                r.query_id = query.query_id
        return records

    def _default_records(self, query: EvidenceQuery) -> list[EvidenceRecord]:
        meta = self.metadata()
        records = [
            EvidenceRecord(
                evidence_id="pat-ev-001",
                connector_id=meta.connector_id,
                source_class=SourceClass.PATENTS_IP.value,
                external_id="US11845789B2",
                external_uri="https://patents.google.com/patent/US11845789B2",
                title="Beta-Klotho Selective FGF21 Fusion Proteins and Methods of Use",
                description="Composition-of-matter patent covering beta-Klotho-selective FGF21-Fc fusion proteins with reduced FGFR1c cross-reactivity.",
                payload={
                    "patent_number": "US11845789B2",
                    "patent_family": "WO2022/123456 (PCT), EP4123456A1, JP2023-567890A",
                    "assignee": "Metabolic Therapeutics Inc.",
                    "inventors": ["Chen L", "Smith JA", "Wang R"],
                    "priority_date": "2021-12-15",
                    "expiry_estimate": "2042-12-15",
                    "claims_summary": "Independent composition-of-matter for beta-Klotho-selective FGF21 variants with >10-fold FGFR1c selectivity.",
                    "status": "Granted",
                },
                organization="Metabolic Therapeutics Inc.",
                filing_date="2022-12-15",
                publication_date="2023-12-19",
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
            ),
            EvidenceRecord(
                evidence_id="pat-ev-002",
                connector_id=meta.connector_id,
                source_class=SourceClass.PATENTS_IP.value,
                external_id="WO2023/234567A1",
                external_uri="https://patents.google.com/patent/WO2023234567A1",
                title="PROTAC Degraders Targeting PNPLA3 I148M Mutant Protein",
                description="Bifunctional degraders selectively targeting mutant PNPLA3 I148M for ubiquitin-proteasome degradation.",
                payload={
                    "patent_number": "WO2023/234567A1",
                    "patent_family": "PCT only — national phase pending",
                    "assignee": "University of Cambridge",
                    "inventors": ["Davies SP", "Oakley F"],
                    "priority_date": "2023-06-01",
                    "status": "Pending — PCT application",
                },
                organization="University of Cambridge",
                filing_date="2023-06-01",
                publication_date="2023-12-07",
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
            ),
            EvidenceRecord(
                evidence_id="pat-ev-003",
                connector_id=meta.connector_id,
                source_class=SourceClass.PATENTS_IP.value,
                external_id="US11678901B2",
                external_uri="https://patents.google.com/patent/US11678901B2",
                title="FGF21 Variants and Methods of Use — Broad Composition-of-Matter",
                description="BROAD patent covering FGF21 analogs including efruxifermin. Assigned to Akero Therapeutics.",
                payload={
                    "patent_number": "US11678901B2",
                    "assignee": "Akero Therapeutics",
                    "priority_date": "2019-03-15",
                    "expiry_estimate": "2039-03-15",
                    "status": "Granted",
                    "claims_scope": "Broad FGF21 variant composition-of-matter",
                    "relevance": "COMPETITOR IP — covers efruxifermin and related analogs",
                },
                organization="Akero Therapeutics",
                filing_date="2020-03-15",
                publication_date="2023-06-20",
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
            ),
        ]

        if self._scenario == "patent_family_duplicate":
            # Same family as pat-ev-001, different jurisdiction
            records.append(EvidenceRecord(
                evidence_id="pat-ev-004-family",
                connector_id=meta.connector_id,
                source_class=SourceClass.PATENTS_IP.value,
                external_id="EP4123456A1",
                external_uri="https://patents.google.com/patent/EP4123456A1",
                title="Beta-Klotho Selective FGF21 Fusion Proteins — EP Regional Phase",
                description="European regional phase of the same patent family as US11845789B2.",
                payload={
                    "patent_number": "EP4123456A1",
                    "patent_family": "Same family as US11845789B2 (WO2022/123456)",
                    "assignee": "Metabolic Therapeutics Inc.",
                    "status": "Pending examination",
                },
                organization="Metabolic Therapeutics Inc.",
                filing_date="2023-06-15",
                publication_date="2024-01-31",
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
            ))

        return records
