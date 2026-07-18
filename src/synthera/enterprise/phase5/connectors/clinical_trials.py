"""Phase 5A: Clinical Trials Mock Connector.

Deterministic mock representing clinical trial registries (ClinicalTrials.gov),
published results, and regulatory submissions. Never presents as live.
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


class ClinicalTrialsMockConnector(EvidenceConnector):
    """Mock connector for clinical trial registries and results."""

    CONNECTOR_ID = "mock-clinical-trials-001"
    VERSION = "1.0.0"

    def __init__(self):
        self._scenario: str | None = None
        self._custom_records: list[EvidenceRecord] | None = None
        self._failure: str | None = None

    def metadata(self) -> ConnectorMetadata:
        return ConnectorMetadata(
            connector_id=self.CONNECTOR_ID,
            display_name="Mock Clinical Trials Connector",
            source_class=SourceClass.CLINICAL_TRIALS.value,
            version=self.VERSION,
            mode=ConnectorMode.MOCK.value,
            requires_authentication=False,
            capabilities=[
                ConnectorCapability.SEARCH.value,
                ConnectorCapability.FETCH_BY_ID.value,
                ConnectorCapability.PAGINATE.value,
            ],
            supported_identifier_types=["NCT", "EudraCT"],
            pagination_supported=True,
            pagination_page_size=20,
            timeout_seconds=5.0,
            max_retries=2,
            retry_backoff_seconds=0.5,
            data_license="Mock data — no license restrictions",
            usage_notes="Deterministic mock. Scenario injection supported.",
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
                errors=[f"Fetch failed: {self._failure}"],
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
        if self._failure == FailureCategory.AUTHENTICATION_FAILURE.value:
            return self._build_health(False, ConnectorHealth.AUTH_FAILURE.value)
        if self._failure == FailureCategory.UPSTREAM_UNAVAILABLE.value:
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
                r.source_class = SourceClass.CLINICAL_TRIALS.value
            if not r.query_text:
                r.query_text = query.query_text
            if not r.query_id:
                r.query_id = query.query_id
        return records

    def _default_records(self, query: EvidenceQuery) -> list[EvidenceRecord]:
        meta = self.metadata()
        return [
            EvidenceRecord(
                evidence_id="ct-ev-001",
                connector_id=meta.connector_id,
                source_class=SourceClass.CLINICAL_TRIALS.value,
                external_id="NCT04768972",
                external_uri="https://clinicaltrials.gov/ct2/show/NCT04768972",
                title="Phase 2b Study of Efruxifermin in NASH Patients with F2-F3 Fibrosis (HARMONY)",
                description="Randomized, double-blind, placebo-controlled trial. Primary endpoint: >=1 stage fibrosis improvement without worsening NASH at 24 weeks.",
                payload={
                    "phase": "Phase 2b",
                    "status": "Completed",
                    "enrollment": 128,
                    "primary_endpoint_met": "Yes — 41% efruxifermin 50mg vs 20% placebo",
                    "arms": ["Efruxifermin 28mg", "Efruxifermin 50mg", "Placebo"],
                    "sponsor": "Akero Therapeutics",
                },
                authors=["Harrison SA (PI)"],
                organization="Akero Therapeutics",
                registration_date="2021-03-01",
                publication_date="2023-06-01",
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
            ),
            EvidenceRecord(
                evidence_id="ct-ev-002",
                connector_id=meta.connector_id,
                source_class=SourceClass.CLINICAL_TRIALS.value,
                external_id="NCT04912345",
                external_uri="https://clinicaltrials.gov/ct2/show/NCT04912345",
                title="Phase 3 Study of Resmetirom (THR-beta Agonist) in NASH with Fibrosis (MAESTRO-NASH)",
                description="Pivotal Phase 3: Resmetirom 80mg/100mg vs placebo. Primary: NASH resolution with >=2-point NAS reduction AND no worsening fibrosis at 52 weeks.",
                payload={
                    "phase": "Phase 3",
                    "status": "Completed — positive",
                    "enrollment": 1750,
                    "primary_endpoint_met": "Yes — 26% resmetirom 100mg vs 10% placebo",
                    "sponsor": "Madrigal Pharmaceuticals",
                    "fda_approval": "March 2024 — first FDA-approved MASH therapy",
                },
                organization="Madrigal Pharmaceuticals",
                registration_date="2021-05-15",
                publication_date="2024-02-08",
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
            ),
            EvidenceRecord(
                evidence_id="ct-ev-003",
                connector_id=meta.connector_id,
                source_class=SourceClass.CLINICAL_TRIALS.value,
                external_id="NCT04445678",
                external_uri="https://clinicaltrials.gov/ct2/show/NCT04445678",
                title="ACC Inhibitor Firsocostat + FXR Agonist Cilofexor Combination in NASH (ATLAS)",
                description="Phase 2: Firsocostat 20mg + Cilofexor 100mg vs monotherapies. Terminated early due to hypertriglyceridemia safety signal.",
                payload={
                    "phase": "Phase 2",
                    "status": "Terminated — safety",
                    "enrollment": 392,
                    "termination_reason": "Dose-dependent hypertriglyceridemia (Grade 3/4 in 12% of firsocostat arms)",
                    "sponsor": "Gilead Sciences",
                },
                organization="Gilead Sciences",
                registration_date="2020-09-01",
                publication_date="2022-05-01",
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
            ),
            EvidenceRecord(
                evidence_id="ct-ev-004",
                connector_id=meta.connector_id,
                source_class=SourceClass.CLINICAL_TRIALS.value,
                external_id="NCT04012345",
                external_uri="https://clinicaltrials.gov/ct2/show/NCT04012345",
                title="Semaglutide 2.4mg in NASH with F1-F3 Fibrosis: Phase 2 Proof-of-Concept",
                description="Semaglutide achieved NASH resolution in 59% vs 17% placebo, but no significant fibrosis improvement at 72 weeks.",
                payload={
                    "phase": "Phase 2",
                    "status": "Completed",
                    "enrollment": 320,
                    "primary_endpoint_met": "NASH resolution: Yes. Fibrosis improvement: No (p=0.48)",
                    "sponsor": "Novo Nordisk",
                },
                organization="Novo Nordisk",
                registration_date="2019-07-01",
                publication_date="2022-03-01",
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
            ),
        ]
