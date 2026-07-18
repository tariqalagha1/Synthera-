"""Phase 5A: Regulatory Evidence Mock Connector.

Deterministic mock representing regulatory labels, public assessment
documents (FDA, EMA), and safety/adverse-event evidence.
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


class RegulatoryMockConnector(EvidenceConnector):
    """Mock connector for regulatory labels and safety evidence."""

    CONNECTOR_ID = "mock-regulatory-001"
    VERSION = "1.0.0"

    def __init__(self):
        self._scenario: str | None = None
        self._custom_records: list[EvidenceRecord] | None = None
        self._failure: str | None = None

    def metadata(self) -> ConnectorMetadata:
        return ConnectorMetadata(
            connector_id=self.CONNECTOR_ID,
            display_name="Mock Regulatory Evidence Connector",
            source_class=SourceClass.REGULATORY.value,
            version=self.VERSION,
            mode=ConnectorMode.MOCK.value,
            requires_authentication=False,
            capabilities=[
                ConnectorCapability.SEARCH.value,
                ConnectorCapability.FETCH_BY_ID.value,
            ],
            supported_identifier_types=["FDA_NDA", "EMA_EPAR", "FDA_LABEL"],
            pagination_supported=False,
            timeout_seconds=5.0,
            max_retries=2,
            retry_backoff_seconds=0.5,
            data_license="Mock data — no license restrictions",
            usage_notes="Deterministic mock. Safety signal scenarios supported.",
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
                r.source_class = SourceClass.REGULATORY.value
            if not r.query_text:
                r.query_text = query.query_text
            if not r.query_id:
                r.query_id = query.query_id
        return records

    def _default_records(self, query: EvidenceQuery) -> list[EvidenceRecord]:
        meta = self.metadata()
        return [
            EvidenceRecord(
                evidence_id="reg-ev-001",
                connector_id=meta.connector_id,
                source_class=SourceClass.REGULATORY.value,
                external_id="FDA_NDA_217780",
                external_uri="https://www.accessdata.fda.gov/drugsatfda_docs/nda/2024/217780",
                title="FDA Label: Resmetirom (Rezdiffra) — First Approved MASH Therapy",
                description="FDA-approved label for resmetirom 80mg/100mg. Accelerated approval March 2024 for NASH with F2-F3 fibrosis.",
                payload={
                    "drug": "Resmetirom (Rezdiffra)",
                    "approval_date": "2024-03-14",
                    "approval_type": "Accelerated Approval",
                    "indication": "Noncirrhotic NASH with moderate-to-advanced fibrosis (F2-F3)",
                    "safety_warnings": "Hepatotoxicity monitoring required. Contraindicated with strong CYP3A4 inducers.",
                    "adverse_events": "Diarrhea (27%), nausea (22%), increased AST (12%)",
                },
                organization="FDA — Center for Drug Evaluation and Research",
                approval_date="2024-03-14",
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
            ),
            EvidenceRecord(
                evidence_id="reg-ev-002",
                connector_id=meta.connector_id,
                source_class=SourceClass.REGULATORY.value,
                external_id="EMA_EPAR_OBETICHOLIC_ACID",
                external_uri="https://www.ema.europa.eu/en/medicines/human/EPAR/ocaliva",
                title="EMA Refusal: Obeticholic Acid (Ocaliva) — MASH Indication Rejected",
                description="EMA CHMP rejected obeticholic acid for MASH (2020). Negative benefit-risk: pruritus, LDL-C elevation, liver safety concerns.",
                payload={
                    "drug": "Obeticholic Acid (Ocaliva)",
                    "decision": "Rejected",
                    "date": "2020-06-26",
                    "reason": "Negative benefit-risk: pruritus (51% severe), LDL-C elevation, increased gallstone risk",
                    "sponsor": "Intercept Pharmaceuticals",
                },
                organization="European Medicines Agency",
                approval_date="2020-06-26",
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
            ),
            EvidenceRecord(
                evidence_id="reg-ev-003",
                connector_id=meta.connector_id,
                source_class=SourceClass.REGULATORY.value,
                external_id="FDA_SAFETY_ACC_INHIBITOR",
                external_uri="https://www.fda.gov/safety/acc-inhibitor-class",
                title="FDA Safety Communication: ACC Inhibitor Class — Hypertriglyceridemia Signal",
                description="FDA identified class-wide hypertriglyceridemia signal across ACC inhibitor programs. Triglyceride monitoring mandated in all ongoing trials.",
                payload={
                    "drug_class": "ACC inhibitors",
                    "safety_signal": "Class-wide hypertriglyceridemia (Grade 3+ in 8-15%)",
                    "action": "Risk evaluation and mitigation strategy (REMS) required",
                    "date": "2022-11-01",
                },
                organization="FDA — Center for Drug Evaluation and Research",
                publication_date="2022-11-01",
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
            ),
            EvidenceRecord(
                evidence_id="reg-ev-004",
                connector_id=meta.connector_id,
                source_class=SourceClass.REGULATORY.value,
                external_id="FDA_SAFETY_BONE_FGF21",
                external_uri="https://www.fda.gov/safety/fgf21-class-bone",
                title="FGF21 Analog Class — Bone Mineral Density Monitoring Recommendation",
                description="FDA advisory: FGF21 analogs associated with decreased bone mineral density in preclinical models. BMD monitoring recommended in trials >6 months.",
                payload={
                    "drug_class": "FGF21 analogs",
                    "safety_signal": "Bone mineral density decrease (preclinical + Phase 2 signals)",
                    "recommendation": "BMD monitoring every 6 months in trials >24 weeks",
                    "date": "2023-05-01",
                },
                organization="FDA",
                publication_date="2023-05-01",
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
            ),
        ]
