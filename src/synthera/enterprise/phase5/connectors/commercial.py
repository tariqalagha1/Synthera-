"""Phase 5A: Commercial & Market Mock Connector.

Deterministic mock representing public company pipelines, transactions,
deal terms, market data, and epidemiology data.
Never presents as live. No model-generated commercial values presented as facts.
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


class CommercialMockConnector(EvidenceConnector):
    """Mock connector for commercial and market intelligence."""

    CONNECTOR_ID = "mock-commercial-001"
    VERSION = "1.0.0"

    def __init__(self):
        self._scenario: str | None = None
        self._custom_records: list[EvidenceRecord] | None = None
        self._failure: str | None = None

    def metadata(self) -> ConnectorMetadata:
        return ConnectorMetadata(
            connector_id=self.CONNECTOR_ID,
            display_name="Mock Commercial & Market Connector",
            source_class=SourceClass.COMMERCIAL_MARKET.value,
            version=self.VERSION,
            mode=ConnectorMode.MOCK.value,
            requires_authentication=False,
            capabilities=[
                ConnectorCapability.SEARCH.value,
                ConnectorCapability.FETCH_BY_ID.value,
                ConnectorCapability.STRUCTURED_DATA.value,
            ],
            supported_identifier_types=["DEAL_ID", "COMPANY_TICKER", "DRUG_NAME"],
            pagination_supported=True,
            pagination_page_size=20,
            timeout_seconds=5.0,
            max_retries=2,
            retry_backoff_seconds=0.5,
            data_license="Mock data — no license restrictions",
            usage_notes="Deterministic mock. Transaction comparables support.",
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
                r.source_class = SourceClass.COMMERCIAL_MARKET.value
            if not r.query_text:
                r.query_text = query.query_text
            if not r.query_id:
                r.query_id = query.query_id
        return records

    def _default_records(self, query: EvidenceQuery) -> list[EvidenceRecord]:
        meta = self.metadata()
        return [
            EvidenceRecord(
                evidence_id="com-ev-001",
                connector_id=meta.connector_id,
                source_class=SourceClass.COMMERCIAL_MARKET.value,
                external_id="DEAL_GILD_AKERO",
                external_uri="",
                title="Transaction Comparable: Gilead Licenses FGF21 Analog for NASH — Upfront $250M (2018-2020 vintage)",
                description="HISTORICAL COMPARABLE: Gilead entered a licensing agreement for an FGF21 analog (Phase 1/2) with upfront $250M, milestones up to $1.2B.",
                payload={
                    "deal_type": "License",
                    "buyer": "Gilead Sciences",
                    "seller": "NGM Biopharmaceuticals",
                    "asset": "Aldafermin (FGF19 analog, not FGF21)",
                    "upfront": "$250M",
                    "total_value": "$1.2B",
                    "stage": "Phase 2",
                    "year": 2018,
                    "relevance": "Comparable FGF-pathway deal for NASH. FGF19, not FGF21 — structural differences noted.",
                },
                publication_date="2018-05-15",
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
            ),
            EvidenceRecord(
                evidence_id="com-ev-002",
                connector_id=meta.connector_id,
                source_class=SourceClass.COMMERCIAL_MARKET.value,
                external_id="DEAL_GILD_ACC",
                external_uri="",
                title="Transaction Comparable: Gilead Acquires ACC Inhibitor Program — $1.2B Nimbus Acquisition (2016)",
                description="HISTORICAL COMPARABLE: Gilead acquired Nimbus Therapeutics' ACC inhibitor program (Phase 1) for $400M upfront + $800M milestones. Program later terminated (hypertriglyceridemia).",
                payload={
                    "deal_type": "Acquisition — program only",
                    "buyer": "Gilead Sciences",
                    "seller": "Nimbus Therapeutics",
                    "asset": "Firsocostat (ACC inhibitor)",
                    "upfront": "$400M",
                    "total_value": "$1.2B",
                    "stage": "Phase 1",
                    "year": 2016,
                    "outcome": "Program terminated — hypertriglyceridemia (2022)",
                    "lesson": "High upfront for early-stage metabolic asset can fail on class-wide toxicity",
                },
                publication_date="2016-04-04",
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
            ),
            EvidenceRecord(
                evidence_id="com-ev-003",
                connector_id=meta.connector_id,
                source_class=SourceClass.COMMERCIAL_MARKET.value,
                external_id="MASH_MARKET_2030",
                external_uri="",
                title="MASH Market Forecast: $24B by 2030 (Multiple Analyst Consensus)",
                description="Consensus analyst estimate: global MASH therapeutics market projected at $20-30B by 2030, with first approved therapy (resmetirom) in 2024.",
                payload={
                    "market_size_2030": "$20-30B",
                    "consensus_estimate": "$24B",
                    "drivers": "Rising obesity/diabetes, first approved therapy, large untreated population (5% of US adults)",
                    "key_players": "Madrigal, Akero, Novo Nordisk, 89bio, Viking Therapeutics",
                    "note": "Projections are speculative. Actual market size depends on payer coverage, biopsy requirement, and competition.",
                },
                publication_date="2024-01-15",
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
            ),
            EvidenceRecord(
                evidence_id="com-ev-004",
                connector_id=meta.connector_id,
                source_class=SourceClass.COMMERCIAL_MARKET.value,
                external_id="DEAL_NOVO_MASH",
                external_uri="",
                title="Novo Nordisk MASH Pipeline Strategy: Semaglutide + FGF21 Combination Trial Initiated (2024)",
                description="Novo Nordisk is developing semaglutide + FGF21 combination (Phase 2 initiated 2024) for MASH. Internal pipeline includes FGF21 analog (NN-9500).",
                payload={
                    "company": "Novo Nordisk",
                    "strategy": "Combination: GLP-1 RA (semaglutide) + FGF21 analog",
                    "internal_FGF21": "NN-9500 (Phase 1 completed)",
                    "semaglutide_MASH": "Phase 3 ESSENCE trial ongoing — NASH resolution endpoint",
                    "partnership_history": "Historically builds internal; rare external licensing in metabolic",
                    "relevance": "May be competitor, not buyer, for FGF21 assets unless differentiated",
                },
                publication_date="2024-06-01",
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
            ),
            EvidenceRecord(
                evidence_id="com-ev-005",
                connector_id=meta.connector_id,
                source_class=SourceClass.COMMERCIAL_MARKET.value,
                external_id="DEAL_MERCK_MASH",
                external_uri="",
                title="Merck MASH Strategy: Internal THR-beta Program + NASH deal history",
                description="Merck has internal MASH programs (THR-beta agonist MK-3655) + history of NASH dealmaking. Acquired NGM Bio NASH assets (2022).",
                payload={
                    "company": "Merck",
                    "internal_programs": "MK-3655 (THR-beta agonist), FXR agonist",
                    "deal_history": "NGM Bio NASH programs acquisition ($250M+ 2022). Active dealmaking in metabolic.",
                    "strategic_fit": "MASH complementary to diabetes franchise (Januvia). Seeking differentiated mechanisms.",
                    "relevance": "Plausible strategic fit for novel FGF21 or PROTAC approach",
                },
                publication_date="2023-09-01",
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
            ),
        ]
