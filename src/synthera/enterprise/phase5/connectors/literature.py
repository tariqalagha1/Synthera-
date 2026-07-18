"""Phase 5A: Scientific Literature Mock Connector.

Deterministic mock representing peer-reviewed publications, preprints,
systematic reviews, and meta-analyses. Never presents as live.
"""

from __future__ import annotations

from ..connector_protocol import EvidenceConnector
from ..evidence_types import (
    AvailabilityStatus,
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


class ScientificLiteratureMockConnector(EvidenceConnector):
    """Mock connector for scientific literature (PubMed-like).

    Provides deterministic mock evidence for peer-reviewed publications,
    preprints, systematic reviews, meta-analyses, and missing/stale/
    contradictory scenarios. Controlled via scenario injection.
    """

    CONNECTOR_ID = "mock-literature-001"
    VERSION = "1.0.0"

    def __init__(self):
        self._scenario: str | None = None
        self._custom_records: list[EvidenceRecord] | None = None
        self._failure: str | None = None

    # ── Metadata ──────────────────────────────────────────────────────

    def metadata(self) -> ConnectorMetadata:
        return ConnectorMetadata(
            connector_id=self.CONNECTOR_ID,
            display_name="Mock Scientific Literature Connector",
            source_class=SourceClass.SCIENTIFIC_LITERATURE.value,
            version=self.VERSION,
            mode=ConnectorMode.MOCK.value,
            requires_authentication=False,
            capabilities=[
                ConnectorCapability.SEARCH.value,
                ConnectorCapability.FETCH_BY_ID.value,
                ConnectorCapability.FETCH_BY_CITATION.value,
                ConnectorCapability.PAGINATE.value,
                ConnectorCapability.ABSTRACT_ONLY.value,
                ConnectorCapability.CITATION_EXPORT.value,
            ],
            supported_identifier_types=["PMID", "DOI", "PMCID", "arXiv"],
            pagination_supported=True,
            pagination_page_size=20,
            timeout_seconds=5.0,
            max_retries=2,
            retry_backoff_seconds=0.5,
            data_license="Mock data — no license restrictions",
            usage_notes="Deterministic mock. Scenario injection supported.",
            health=ConnectorHealth.HEALTHY.value,
        )

    # ── Scenario injection ────────────────────────────────────────────

    def inject_scenario(self, scenario: str) -> None:
        """Inject a specific failure or evidence scenario.

        Supported scenarios:
        - 'timeout', 'rate_limited', 'upstream_unavailable',
        - 'malformed_response', 'auth_failure',
        - 'empty_result', 'partial_result', 'missing_optional_fields',
        - 'contradictory', 'duplicate', 'stale', 'retracted', 'versioned',
        - 'normal' (default)
        """
        self._scenario = scenario

    def inject_records(self, records: list[EvidenceRecord]) -> None:
        """Inject custom evidence records to return on search."""
        self._custom_records = records

    def inject_failure(self, failure_category: str) -> None:
        """Inject a specific failure mode."""
        self._failure = failure_category

    def reset(self) -> None:
        """Reset all injected scenarios."""
        self._scenario = None
        self._custom_records = None
        self._failure = None

    # ── Search ────────────────────────────────────────────────────────

    def search(self, query: EvidenceQuery) -> EvidenceSearchResult:
        meta = self.metadata()

        # Handle injected failure
        if self._failure:
            return self._failure_result(query, self._failure)

        # Handle scenario
        if self._scenario == "timeout":
            return self._failure_result(query, FailureCategory.TIMEOUT.value)
        if self._scenario == "rate_limited":
            return self._failure_result(query, FailureCategory.RATE_LIMITED.value)
        if self._scenario == "upstream_unavailable":
            return self._failure_result(query, FailureCategory.UPSTREAM_UNAVAILABLE.value)
        if self._scenario == "malformed_response":
            return self._failure_result(query, FailureCategory.MALFORMED_RESPONSE.value)
        if self._scenario == "auth_failure":
            return self._failure_result(query, FailureCategory.AUTHENTICATION_FAILURE.value)
        if self._scenario == "empty_result":
            return self._build_search_result(query, [], 0)

        # Use custom records if injected
        if self._custom_records is not None:
            records = self._enrich(query, self._custom_records)
            return self._build_search_result(query, records, len(records))

        # Default: return realistic mock evidence
        records = self._default_records(query)
        return self._build_search_result(query, records, len(records))

    # ── Fetch ─────────────────────────────────────────────────────────

    def fetch(self, external_id: str) -> EvidenceFetchResult:
        meta = self.metadata()

        if self._failure:
            return self._build_fetch_result(
                None, failure_category=self._failure,
                errors=[f"Fetch failed: {self._failure}"],
            )

        # Look up in default records
        for rec in self._default_records(EvidenceQuery()):
            if rec.external_id == external_id:
                return self._build_fetch_result(rec, found=True)

        # Look up in custom records
        if self._custom_records:
            for rec in self._custom_records:
                if rec.external_id == external_id:
                    return self._build_fetch_result(rec, found=True)

        return self._build_fetch_result(
            None, failure_category=FailureCategory.RECORD_NOT_FOUND.value,
            errors=[f"Record '{external_id}' not found"],
        )

    # ── Health ────────────────────────────────────────────────────────

    def health_check(self) -> HealthCheckResult:
        if self._failure == FailureCategory.AUTHENTICATION_FAILURE.value:
            return self._build_health(False, ConnectorHealth.AUTH_FAILURE.value)
        if self._failure == FailureCategory.UPSTREAM_UNAVAILABLE.value:
            return self._build_health(False, ConnectorHealth.UNAVAILABLE.value)
        if self._failure == FailureCategory.RATE_LIMITED.value:
            return self._build_health(False, ConnectorHealth.RATE_LIMITED.value)
        return self._build_health(True, ConnectorHealth.HEALTHY.value, "Mock connector healthy")

    # ── Describe ──────────────────────────────────────────────────────

    def describe(self) -> ConnectorDescription:
        return ConnectorDescription(
            metadata=self.metadata(),
            health=self.health_check(),
        )

    # ── Helpers ───────────────────────────────────────────────────────

    def _enrich(self, query: EvidenceQuery, records: list[EvidenceRecord]) -> list[EvidenceRecord]:
        """Enrich records with connector metadata."""
        meta = self.metadata()
        for r in records:
            if not r.connector_id:
                r.connector_id = meta.connector_id
            if not r.connector_version:
                r.connector_version = meta.version
            if not r.retrieval_mode:
                r.retrieval_mode = ConnectorMode.MOCK.value
            if not r.source_class:
                r.source_class = SourceClass.SCIENTIFIC_LITERATURE.value
            if not r.query_text:
                r.query_text = query.query_text
            if not r.query_id:
                r.query_id = query.query_id
        return records

    def _default_records(self, query: EvidenceQuery) -> list[EvidenceRecord]:
        """Build default deterministic evidence records."""
        meta = self.metadata()

        records = [
            EvidenceRecord(
                evidence_id="lit-ev-001",
                connector_id=meta.connector_id,
                source_class=SourceClass.SCIENTIFIC_LITERATURE.value,
                external_id="PMID:33456789",
                external_uri="https://pubmed.ncbi.nlm.nih.gov/33456789",
                title="FGF21 Analog Reduces Liver Fat in NASH: A Phase 2 Randomized Trial",
                description="Efruxifermin (FGF21 analog) significantly reduced liver fat fraction by 63% vs placebo in biopsy-confirmed NASH patients.",
                payload={
                    "abstract": "FGF21 analogs show promise for NASH treatment...",
                    "journal": "New England Journal of Medicine",
                    "volume": "384",
                    "pages": "1515-1525",
                    "doi": "10.1056/NEJMoa2032200",
                    "keywords": ["FGF21", "NASH", "MASH", "liver fat", "steatohepatitis"],
                },
                authors=["Harrison SA", "Rinella ME", "Abdelmalek MF"],
                organization="University of Oxford; Akero Therapeutics",
                publication_date="2021-04-15",
                peer_review_status="PEER_REVIEWED",
                citation_text="Harrison SA et al. (2021) NEJM 384:1515-1525",
                citation_metadata={"journal": "NEJM", "year": "2021", "volume": "384"},
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
            ),
            EvidenceRecord(
                evidence_id="lit-ev-002",
                connector_id=meta.connector_id,
                source_class=SourceClass.SCIENTIFIC_LITERATURE.value,
                external_id="PMID:34567890",
                external_uri="https://pubmed.ncbi.nlm.nih.gov/34567890",
                title="PNPLA3 I148M Variant and Risk of MASH Progression: Mendelian Randomization Study",
                description="Genetic evidence confirms PNPLA3 I148M as causal driver of MASH progression, independent of metabolic confounders.",
                payload={
                    "abstract": "Mendelian randomization analysis of 12,000 MASH patients...",
                    "journal": "Nature Genetics",
                    "volume": "53",
                    "pages": "1250-1258",
                    "doi": "10.1038/s41588-021-00901-2",
                },
                authors=["Anstee QM", "Darlay R", "Cockell S"],
                organization="Newcastle University",
                publication_date="2021-08-01",
                peer_review_status="PEER_REVIEWED",
                citation_text="Anstee QM et al. (2021) Nat Genet 53:1250-1258",
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
            ),
            EvidenceRecord(
                evidence_id="lit-ev-003",
                connector_id=meta.connector_id,
                source_class=SourceClass.SCIENTIFIC_LITERATURE.value,
                external_id="arXiv:2106.12345",
                external_uri="https://arxiv.org/abs/2106.12345",
                title="Beta-Klotho Selectivity Enhances FGF21 Metabolic Efficacy Without Bone Toxicity",
                description="Preprint: Structural basis for beta-Klotho-selective FGF21 variants with reduced FGFR1c cross-reactivity.",
                payload={
                    "abstract": "We engineered beta-Klotho-selective FGF21 variants...",
                    "repository": "bioRxiv",
                },
                authors=["Smith JA", "Chen L"],
                publication_date="2021-06-15",
                peer_review_status="PREPRINT",
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
            ),
            EvidenceRecord(
                evidence_id="lit-ev-004",
                connector_id=meta.connector_id,
                source_class=SourceClass.SCIENTIFIC_LITERATURE.value,
                external_id="PMID:35678901",
                external_uri="https://pubmed.ncbi.nlm.nih.gov/35678901",
                title="ACC Inhibitor Firsocostat: Phase 2b Results in NASH — Efficacy Limited by Hypertriglyceridemia",
                description="ACC inhibitor showed histological improvement but class-wide triglyceride elevation was dose-limiting.",
                payload={
                    "abstract": "Firsocostat 20mg achieved NASH resolution in 23% vs 12% placebo...",
                    "journal": "Hepatology",
                    "volume": "75",
                    "pages": "1200-1212",
                },
                authors=["Loomba R", "Kayali Z", "Noureddin M"],
                publication_date="2022-03-01",
                peer_review_status="PEER_REVIEWED",
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
            ),
            EvidenceRecord(
                evidence_id="lit-ev-005",
                connector_id=meta.connector_id,
                source_class=SourceClass.SCIENTIFIC_LITERATURE.value,
                external_id="PMID:36789012",
                external_uri="https://pubmed.ncbi.nlm.nih.gov/36789012",
                title="Systematic Review: Pharmacological Interventions for MASH — Network Meta-Analysis of 47 Trials",
                description="Network meta-analysis comparing FGF21 analogs, THR-beta agonists, GLP-1 RAs, and FXR agonists in MASH.",
                payload={
                    "abstract": "FGF21 analogs demonstrated largest effect on NAS resolution...",
                    "journal": "Journal of Hepatology",
                    "volume": "78",
                    "pages": "500-520",
                },
                authors=["Younossi ZM", "Corey KE", "Lim JK"],
                publication_date="2023-02-01",
                peer_review_status="PEER_REVIEWED",
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
            ),
        ]

        # Handle special scenarios within default records
        if self._scenario == "contradictory":
            records.append(EvidenceRecord(
                evidence_id="lit-ev-006-contra",
                connector_id=meta.connector_id,
                source_class=SourceClass.SCIENTIFIC_LITERATURE.value,
                external_id="PMID:37890123",
                title="FGF21-Fc Fusion Shows No Benefit Over Placebo in MASH F4 Cirrhosis",
                description="CONTRADICTORY: FGF21-Fc failed to improve fibrosis in compensated cirrhosis cohort.",
                payload={"abstract": "In F4 patients, FGF21-Fc did not...", "journal": "Gastroenterology"},
                authors=["Wong VW"],
                publication_date="2023-06-01",
                peer_review_status="PEER_REVIEWED",
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
            ))

        if self._scenario == "stale":
            records.append(EvidenceRecord(
                evidence_id="lit-ev-007-stale",
                connector_id=meta.connector_id,
                source_class=SourceClass.SCIENTIFIC_LITERATURE.value,
                external_id="PMID:20000123",
                title="FGF21: Early Characterization in Rodent Models (2005)",
                description="STALE: Early FGF21 characterization predating human NASH trials.",
                payload={"abstract": "FGF21 is a metabolic regulator in mice...", "journal": "Cell Metabolism"},
                authors=["Kharitonenkov A"],
                publication_date="2005-06-01",
                peer_review_status="PEER_REVIEWED",
                availability_status=AvailabilityStatus.STALE.value,
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
            ))

        if self._scenario == "retracted":
            records.append(EvidenceRecord(
                evidence_id="lit-ev-008-retracted",
                connector_id=meta.connector_id,
                source_class=SourceClass.SCIENTIFIC_LITERATURE.value,
                external_id="PMID:40000001",
                title="RETRACTED: FGF21 Resolution of NASH in All Patients",
                description="This paper was retracted due to data fabrication.",
                payload={"abstract": "[RETRACTED]", "journal": "Retracted Journal"},
                authors=["Unknown"],
                publication_date="2024-01-01",
                peer_review_status="PEER_REVIEWED",
                availability_status=AvailabilityStatus.RETRACTED.value,
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
            ))

        if self._scenario == "duplicate":
            # Return two records with same external_id to test dedup
            records.append(EvidenceRecord(
                evidence_id="lit-ev-009-dup",
                connector_id=meta.connector_id,
                source_class=SourceClass.SCIENTIFIC_LITERATURE.value,
                external_id="PMID:33456789",  # Same as lit-ev-001
                title="FGF21 Analog Reduces Liver Fat in NASH — DUPLICATE ENTRY",
                payload={"abstract": "Duplicate record...", "journal": "Same as PMID:33456789"},
                authors=["Harrison SA"],
                publication_date="2021-04-15",
                peer_review_status="PEER_REVIEWED",
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
            ))

        if self._scenario == "partial_result":
            records.append(EvidenceRecord(
                evidence_id="lit-ev-010-partial",
                connector_id=meta.connector_id,
                source_class=SourceClass.SCIENTIFIC_LITERATURE.value,
                external_id="PMID:39000001",
                title="Incomplete Record — Abstract Only, No Full Text Available",
                description="PARTIAL: Full text not available due to embargo.",
                payload={},  # Empty payload — partial
                authors=["Unknown — partial record"],
                publication_date="2024-07-01",
                peer_review_status="PEER_REVIEWED",
                availability_status=AvailabilityStatus.AVAILABLE.value,
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
                warnings=["Full text not available — abstract only"],
            ))

        if self._scenario == "missing_optional_fields":
            records.append(EvidenceRecord(
                evidence_id="lit-ev-011-missing",
                connector_id=meta.connector_id,
                source_class=SourceClass.SCIENTIFIC_LITERATURE.value,
                external_id="PMID:40000002",
                title="Minimal Record — Missing Optional Fields",
                description="",
                payload={},
                authors=[],
                organization="",
                publication_date="",
                licensing_restrictions="",
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
            ))

        if self._scenario == "versioned":
            records.append(EvidenceRecord(
                evidence_id="lit-ev-012-v1",
                connector_id=meta.connector_id,
                source_class=SourceClass.SCIENTIFIC_LITERATURE.value,
                external_id="PMID:41000001",
                title="Versioned Record — Version 1",
                payload={"version": "1"},
                authors=["Author A"],
                publication_date="2024-01-01",
                peer_review_status="PEER_REVIEWED",
                availability_status=AvailabilityStatus.SUPERSEDED.value,
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
            ))
            records.append(EvidenceRecord(
                evidence_id="lit-ev-013-v2",
                connector_id=meta.connector_id,
                source_class=SourceClass.SCIENTIFIC_LITERATURE.value,
                external_id="PMID:41000001",  # Same external ID, different version
                title="Versioned Record — Version 2 (Corrected)",
                payload={"version": "2", "correction": "Author list updated"},
                authors=["Author A", "Author B"],
                publication_date="2024-03-01",
                peer_review_status="PEER_REVIEWED",
                availability_status=AvailabilityStatus.CORRECTED.value,
                connector_version=meta.version,
                query_text=query.query_text,
                query_id=query.query_id,
            ))

        return records
