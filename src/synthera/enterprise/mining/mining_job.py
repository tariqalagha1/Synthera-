"""Mining Job Lifecycle Manager.

Orchestrates a complete data mining job through all five phases:

    Discovery → Triage → Deep Execution → Cross-Domain Correlation → Verification & Delivery

Uses all mining engines and specialists.  Records timestamps, tracks progress,
handles failures, and preserves partial results.

Usage::

    from synthera.enterprise.mining.mining_job import MiningJobManager
    mgr = MiningJobManager()
    job = mgr.create_job(tenant_id="t-1", workflow_id="wf-1")
    result = mgr.execute_full_pipeline(job, [{"finding_id": "F-1", "description": "..."}])
"""

from __future__ import annotations

import json as _json
import time
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from synthera.enterprise.mining.mining_types import (
    EnrichedFinding, EntityType, ExtractedFact, ExtractionMethod,
    IngestionRecord, IngestionStatus, MiningDataSource, MiningFailureClass,
    MiningJob, MiningJobStatus, MiningPhase, MiningResult, MinedPattern,
    NormalizedRecord, ResolvedEntity, SourceAuthorizationStatus,
    VerificationResult, VerificationStatus,
)
from synthera.enterprise.mining.source_registry import (
    MiningSourceError, MiningSourceRegistry,
)
from synthera.enterprise.mining.ingestion import IngestionEngine, IngestionError
from synthera.enterprise.mining.preparation import DataPreparationEngine
from synthera.enterprise.mining.extraction import (
    InformationExtractor, extract_from_normalized_record,
)
from synthera.enterprise.mining.entity_resolution import EntityResolutionEngine
from synthera.enterprise.mining.pattern_mining import PatternMiningEngine
from synthera.enterprise.mining.finding_enrichment import FindingEnrichmentEngine
from synthera.enterprise.mining.scoring import ScoringEngine
from synthera.enterprise.mining.quality_controls import DataQualityEngine, FailureHandler
from synthera.enterprise.mining.relationship_graph import RelationshipGraph
from synthera.enterprise.mining.relationship_graph import (
    NodeType as GraphNodeType, EdgeType as GraphEdgeType,
)
from synthera.enterprise.mining.mining_config import (
    MiningGraphConfig, GraphRepositoryFactory,
    GraphRepositoryFactoryError,
)

_DEFAULT_SOURCE_KEYS = [
    "project_db", "uploaded_docs", "internal_kb", "previous_outputs",
    "structured_exports", "reports", "spreadsheets", "event_logs", "activity_logs",
]


class MiningJobManager:
    """Orchestrates the complete mining job lifecycle — all five phases.

    All engines are injectable; defaults are created if not supplied.
    """

    def __init__(
        self,
        source_registry: MiningSourceRegistry | None = None,
        ingestion_engine: IngestionEngine | None = None,
        preparation_engine: DataPreparationEngine | None = None,
        extraction_engine: InformationExtractor | None = None,
        entity_resolution_engine: EntityResolutionEngine | None = None,
        pattern_mining_engine: PatternMiningEngine | None = None,
        enrichment_engine: FindingEnrichmentEngine | None = None,
        scoring_engine: ScoringEngine | None = None,
        quality_engine: DataQualityEngine | None = None,
        failure_handler: FailureHandler | None = None,
        graph_config: MiningGraphConfig | None = None,
        graph_factory: GraphRepositoryFactory | None = None,
    ) -> None:
        self._source_registry = source_registry or MiningSourceRegistry()
        self._ingestion = ingestion_engine or IngestionEngine(self._source_registry)
        self._preparation = preparation_engine or DataPreparationEngine()
        self._extraction = extraction_engine or InformationExtractor()
        self._scoring = scoring_engine or ScoringEngine()
        self._quality = quality_engine or DataQualityEngine()
        self._failure_handler = failure_handler or FailureHandler()
        self._entity_resolution_factory = entity_resolution_engine
        self._pattern_mining = pattern_mining_engine or PatternMiningEngine()
        self._enrichment = enrichment_engine or FindingEnrichmentEngine(
            scoring_engine=self._scoring,
        )

        # Graph persistence
        self._graph_config = graph_config or MiningGraphConfig.from_env()
        self._graph_factory = graph_factory or GraphRepositoryFactory(self._graph_config)
        self._graphs: dict[str, Any] = {}  # job_id → PersistentRelationshipGraph
        self._repositories: dict[str, Any] = {}  # db_path → repository

        self._jobs: dict[str, MiningJob] = {}
        self._results: dict[str, MiningResult] = {}
        self._ingestion_records: dict[str, list[IngestionRecord]] = defaultdict(list)
        self._normalized_records: dict[str, list[NormalizedRecord]] = defaultdict(list)
        self._extracted_facts: dict[str, list[ExtractedFact]] = defaultdict(list)
        self._resolved_entities: dict[str, list[ResolvedEntity]] = defaultdict(list)
        self._mined_patterns: dict[str, list[MinedPattern]] = defaultdict(list)
        self._enriched_findings: dict[str, list[EnrichedFinding]] = defaultdict(list)
        self._verification_results: dict[str, list[VerificationResult]] = defaultdict(list)
        self._phase_timings: dict[str, dict[str, float]] = defaultdict(dict)
        self._phase_errors: dict[str, dict[str, list[str]]] = defaultdict(
            lambda: defaultdict(list)
        )

    # ── Job Lifecycle ────────────────────────────────────────────────────

    def create_job(
        self,
        tenant_id: str,
        workflow_id: str,
        phase: MiningPhase = MiningPhase.DISCOVERY,
        operating_mode: str = "AUTONOMOUS",
        autonomous_bounds: dict | None = None,
    ) -> MiningJob:
        """Create and register a new mining job."""
        job = MiningJob(
            job_id=str(uuid4()),
            tenant_id=tenant_id,
            workflow_id=workflow_id,
            phase=phase,
            status=MiningJobStatus.PENDING,
            operating_mode=operating_mode,
            autonomous_bounds=autonomous_bounds or {},
            created_at=datetime.now(timezone.utc).isoformat(),
            version=1,
        )
        self._jobs[job.job_id] = job
        return job

    def _transition_status(self, job: MiningJob, new_status: MiningJobStatus) -> None:
        job.status = new_status
        job.version += 1

    def _start_phase(self, job: MiningJob, phase: MiningPhase) -> float:
        job.phase = phase
        job.started_at = datetime.now(timezone.utc).isoformat()
        return time.monotonic()

    def _end_phase(self, job: MiningJob, start_time: float, phase_name: str) -> float:
        elapsed = (time.monotonic() - start_time) * 1000.0
        job.completed_at = datetime.now(timezone.utc).isoformat()
        job.duration_ms += elapsed
        self._phase_timings[job.job_id][phase_name] = elapsed
        return elapsed

    def _record_phase_error(self, job: MiningJob, phase_name: str, msg: str) -> None:
        job.errors.append(f"[{phase_name}] {msg}")
        self._phase_errors[job.job_id][phase_name].append(msg)

    # ── Phase 1: Discovery (register → ingest → prepare) ──────────────────

    def execute_phase_discovery(self, job: MiningJob) -> MiningJob:
        """Register sources, ingest data, and normalize records."""
        start = self._start_phase(job, MiningPhase.DISCOVERY)
        try:
            self._transition_status(job, MiningJobStatus.SOURCES_REGISTERED)
            registered = self._register_mining_sources(job)
            job.sources_registered = [s.source_id for s in registered]
            job.cost_estimate += len(registered) * 0.5

            self._transition_status(job, MiningJobStatus.INGESTING)
            ingestion_records = self._ingest_from_sources(job, registered)
            job.ingestions_completed = [r.ingestion_id for r in ingestion_records]
            self._ingestion_records[job.job_id] = ingestion_records

            self._transition_status(job, MiningJobStatus.PREPARING)
            normalized = self._prepare_records(job, ingestion_records)
            job.records_processed = len(normalized)
            self._normalized_records[job.job_id] = normalized
        except Exception as exc:
            self._record_phase_error(job, "DISCOVERY", str(exc))
            self._failure_handler.record_failure(
                job.job_id, MiningFailureClass.SOURCE_UNAVAILABLE,
                "discovery", str(exc), tenant_id=job.tenant_id,
            )
        finally:
            self._end_phase(job, start, "DISCOVERY")
        return job

    def _register_mining_sources(self, job: MiningJob) -> list[MiningDataSource]:
        registered: list[MiningDataSource] = []
        max_sources = job.autonomous_bounds.get("max_sources", len(_DEFAULT_SOURCE_KEYS))
        auto_auth = (job.operating_mode == "AUTONOMOUS")

        for key in _DEFAULT_SOURCE_KEYS[:max_sources]:
            try:
                src = self._source_registry.register_from_template(
                    source_key=key, tenant_id=job.tenant_id,
                    authorization_status=SourceAuthorizationStatus.AUTHORIZED
                    if auto_auth else SourceAuthorizationStatus.PENDING_REVIEW,
                )
                if "ingestion" not in src.permitted_use:
                    src.permitted_use.append("ingestion")
                registered.append(src)
            except MiningSourceError:
                for s in self._source_registry.list_by_tenant(job.tenant_id):
                    tmpl_name = self._source_registry.STANDARD_SOURCES.get(
                        key, {}).get("source_name", "")
                    if s.source_name.lower() == tmpl_name.lower():
                        if "ingestion" not in s.permitted_use:
                            s.permitted_use.append("ingestion")
                        registered.append(s)
                        break
            except Exception as exc:
                self._record_phase_error(job, "DISCOVERY",
                                         f"Source '{key}' failed: {exc}")
        return registered

    def _ingest_from_sources(
        self, job: MiningJob, sources: list[MiningDataSource]
    ) -> list[IngestionRecord]:
        records: list[IngestionRecord] = []
        parsed_by_ingestion: dict[str, list[dict]] = {}

        for src in sources:
            if src.authorization_status != SourceAuthorizationStatus.AUTHORIZED:
                continue
            try:
                content = self._generate_sample_content(src)
                rec = self._ingestion.ingest(
                    source_id=src.source_id, tenant_id=job.tenant_id,
                    content=content, job_id=job.job_id,
                    original_reference=f"{src.source_type.value}:{src.source_name}",
                )
                if rec.status in (IngestionStatus.COMPLETED, IngestionStatus.PARTIAL):
                    records.append(rec)
                    try:
                        parsed = _json.loads(content)
                        if isinstance(parsed, list):
                            parsed_by_ingestion[rec.ingestion_id] = parsed
                        elif isinstance(parsed, dict):
                            parsed_by_ingestion[rec.ingestion_id] = [parsed]
                    except (_json.JSONDecodeError, ValueError):
                        pass
            except IngestionError as exc:
                self._record_phase_error(job, "DISCOVERY",
                    f"Ingestion failed '{src.source_name}': {exc}")
            except Exception as exc:
                self._record_phase_error(job, "DISCOVERY",
                    f"Unexpected error '{src.source_name}': {exc}")

        job.autonomous_bounds["_parsed_by_ingestion"] = parsed_by_ingestion
        return records

    def _prepare_records(
        self, job: MiningJob, ingestion_records: list[IngestionRecord]
    ) -> list[NormalizedRecord]:
        all_norm: list[NormalizedRecord] = []
        parsed_map = job.autonomous_bounds.get("_parsed_by_ingestion", {})

        for irec in ingestion_records:
            parsed = parsed_map.get(irec.ingestion_id, [])
            if not parsed:
                continue
            try:
                norm = self._preparation.prepare(
                    records=parsed, ingestion_id=irec.ingestion_id,
                    tenant_id=job.tenant_id, job_id=job.job_id,
                )
                all_norm.extend(norm)
            except Exception as exc:
                self._record_phase_error(job, "DISCOVERY",
                    f"Preparation failed '{irec.ingestion_id}': {exc}")
        return all_norm

    # ── Phase 2: Triage (score → prioritize) ─────────────────────────────

    def execute_phase_triage(
        self, job: MiningJob, findings: list[dict] | None = None
    ) -> MiningJob:
        """Score and prioritize findings for deep execution."""
        start = self._start_phase(job, MiningPhase.TRIAGE)
        findings = findings or []

        try:
            min_priority = job.autonomous_bounds.get("min_priority_threshold", 0.3)
            source_rel = self._compute_avg_source_reliability(job)
            triaged: list[dict] = []

            for finding in findings:
                fid = finding.get("finding_id", str(uuid4()))
                desc = finding.get("description", "")
                fact = ExtractedFact(
                    entity_value=desc, entity_type=EntityType.THEME,
                    tenant_id=job.tenant_id, job_id=job.job_id,
                    extraction_method=ExtractionMethod.KEYWORD_MATCH,
                    confidence_score=0.7, context_snippet=desc,
                    source_record_id=fid,
                )
                score = self._scoring.score_fact(
                    fact=fact, source_reliability=source_rel,
                    job_context={"keywords": desc.split()},
                )
                finding["priority_score"] = score.priority_score
                finding["confidence_score"] = score.confidence_score
                finding["relevance_score"] = score.relevance_score
                if score.priority_score >= min_priority:
                    triaged.append(finding)

            job.findings_enriched = len(triaged)
        except Exception as exc:
            self._record_phase_error(job, "TRIAGE", str(exc))
            self._failure_handler.record_failure(
                job.job_id, MiningFailureClass.MODEL_UNCERTAINTY,
                "triage", str(exc), tenant_id=job.tenant_id,
            )
        finally:
            self._end_phase(job, start, "TRIAGE")
        return job

    # ── Phase 3: Deep Execution (extract → resolve → mine patterns) ──────

    def execute_phase_deep_execution(
        self, job: MiningJob, findings: list[dict] | None = None
    ) -> MiningJob:
        """Extract facts, resolve entities, and mine patterns."""
        start = self._start_phase(job, MiningPhase.DEEP_EXECUTION)
        findings = findings or []

        try:
            # Extract facts
            self._transition_status(job, MiningJobStatus.EXTRACTING)
            normalized = self._normalized_records.get(job.job_id, [])
            extracted: list[ExtractedFact] = []
            for rec in normalized:
                try:
                    facts_from = extract_from_normalized_record(rec, self._extraction)
                    extracted.extend(facts_from)
                except Exception as exc:
                    self._record_phase_error(
                        job, "DEEP_EXECUTION",
                        f"Extraction failed '{rec.record_id}': {exc}")
            job.facts_extracted = len(extracted)
            self._extracted_facts[job.job_id] = extracted

            # Resolve entities
            self._transition_status(job, MiningJobStatus.RESOLVING)
            entity_engine = self._entity_resolution_factory or EntityResolutionEngine(
                tenant_id=job.tenant_id, job_id=job.job_id,
            )
            resolved = entity_engine.resolve(extracted)
            job.entities_resolved = len(resolved)
            self._resolved_entities[job.job_id] = resolved

            # Mine patterns
            self._transition_status(job, MiningJobStatus.PATTERN_MINING)
            patterns = self._pattern_mining.mine_all(
                facts=extracted,
                records=list(normalized),  # type: ignore[arg-type]
                config={
                    "tenant_id": job.tenant_id, "job_id": job.job_id,
                    "frequency_field": "entity_value",
                    "temporal_date_field": "normalized_at",
                    "temporal_value_field": "confidence_score",
                    "anomaly_field": "confidence_score",
                },
            )
            job.patterns_detected = len(patterns)
            self._mined_patterns[job.job_id] = patterns

            # Quality scoring
            self._apply_quality_scoring(job, extracted)
        except Exception as exc:
            self._record_phase_error(job, "DEEP_EXECUTION", str(exc))
            self._failure_handler.record_failure(
                job.job_id, MiningFailureClass.PARSER_ERROR,
                "deep_execution", str(exc), tenant_id=job.tenant_id,
            )
        finally:
            self._end_phase(job, start, "DEEP_EXECUTION")
        return job

    def _apply_quality_scoring(
        self, job: MiningJob, facts: list[ExtractedFact]
    ) -> None:
        try:
            issues = self._quality.assess_extraction_quality(facts)
            if issues:
                self._quality.apply_confidence_penalty(facts, issues)
                job.warnings.extend(
                    f"{i.issue_type.value}: {i.description}" for i in issues)
        except Exception as exc:
            self._record_phase_error(job, "DEEP_EXECUTION",
                                     f"Quality scoring failed: {exc}")

    # ── Phase 4: Cross-Domain Correlation ─────────────────────────────────

    def execute_phase_correlation(self, job: MiningJob) -> MiningJob:
        """Correlate findings across domains using the knowledge graph."""
        start = self._start_phase(job, MiningPhase.CROSS_DOMAIN_CORRELATION)
        try:
            facts = self._extracted_facts.get(job.job_id, [])
            entities = self._resolved_entities.get(job.job_id, [])
            patterns = self._mined_patterns.get(job.job_id, [])

            graph = self._get_or_create_graph(job)
            self._populate_graph(graph, job, entities, patterns)
            cross = self._detect_cross_domain_correlations(entities, patterns)
            job.warnings.append(
                f"CROSS_DOMAIN: Detected {len(cross)} cross-domain correlations")
            job.autonomous_bounds["_correlation_count"] = len(cross)
        except Exception as exc:
            self._record_phase_error(job, "CROSS_DOMAIN_CORRELATION", str(exc))
            self._failure_handler.record_failure(
                job.job_id, MiningFailureClass.INCONSISTENT_RESULT,
                "correlation", str(exc), tenant_id=job.tenant_id,
            )
        finally:
            self._end_phase(job, start, "CROSS_DOMAIN_CORRELATION")
        return job

    def _populate_graph(
        self, graph: RelationshipGraph, job: MiningJob,
        entities: list[ResolvedEntity], patterns: list[MinedPattern],
    ) -> None:
        try:
            ent_ids: dict[str, str] = {}
            pat_ids: dict[str, str] = {}
            for e in entities:
                n = graph.add_node(
                    node_type=GraphNodeType.ENTITY, label=e.canonical_name,
                    tenant_id=job.tenant_id,
                    properties={"entity_type": e.entity_type.value,
                                "confidence": e.confidence},
                )
                ent_ids[e.entity_id] = n.node_id
            for p in patterns:
                n = graph.add_node(
                    node_type=GraphNodeType.FINDING, label=p.pattern_name,
                    tenant_id=job.tenant_id,
                    properties={"pattern_type": p.pattern_type.value,
                                "confidence": p.confidence},
                )
                pat_ids[p.pattern_id] = n.node_id
            for p in patterns:
                ps = pat_ids.get(p.pattern_id)
                if not ps:
                    continue
                for er in p.entities_involved:
                    es = ent_ids.get(er)
                    if es:
                        try:
                            graph.add_edge(
                                source_node_id=ps, target_node_id=es,
                                edge_type=GraphEdgeType.RELATED_TO,
                                tenant_id=job.tenant_id,
                                confidence=p.confidence,
                            )
                        except Exception:
                            pass
        except Exception as exc:
            self._record_phase_error(job, "CROSS_DOMAIN_CORRELATION",
                                     f"Graph population error: {exc}")

    def _detect_cross_domain_correlations(
        self,
        entities: list[ResolvedEntity],
        patterns: list[MinedPattern],
    ) -> list[dict]:
        correlations: list[dict] = []
        for pattern in patterns:
            involved = [e for e in entities
                        if e.entity_id in pattern.entities_involved]
            types = {e.entity_type.value for e in involved}
            if len(types) >= 2:
                correlations.append({
                    "pattern_id": pattern.pattern_id,
                    "pattern_name": pattern.pattern_name,
                    "domain_types": list(types),
                    "entities_count": len(involved),
                })
        return correlations

    # ── Phase 5: Verification & Delivery ──────────────────────────────────

    def execute_phase_verification(self, job: MiningJob) -> MiningJob:
        """Verify findings, run quality checks, and prepare delivery."""
        start = self._start_phase(job, MiningPhase.VERIFICATION_AND_DELIVERY)
        try:
            self._transition_status(job, MiningJobStatus.VERIFYING)
            normalized = self._normalized_records.get(job.job_id, [])
            facts = self._extracted_facts.get(job.job_id, [])
            patterns = self._mined_patterns.get(job.job_id, [])
            results: list[VerificationResult] = []

            # Record quality
            for rec in normalized:
                issues = self._quality.assess_record(rec)
                if issues:
                    results.append(VerificationResult(
                        target_type="record", target_id=rec.record_id,
                        status=VerificationStatus.CONDITIONAL_PASS
                        if all(i.severity in ("INFO", "WARNING")
                               for i in issues)
                        else VerificationStatus.FAILED,
                        issues_found=issues, tenant_id=job.tenant_id,
                    ))

            # Extraction quality
            if facts:
                xi = self._quality.assess_extraction_quality(facts)
                if xi:
                    results.append(VerificationResult(
                        target_type="extraction_batch", target_id=job.job_id,
                        status=VerificationStatus.CONDITIONAL_PASS,
                        issues_found=xi, tenant_id=job.tenant_id,
                    ))

            # Pattern confidence
            for p in patterns:
                if p.confidence < 0.3:
                    results.append(VerificationResult(
                        target_type="pattern", target_id=p.pattern_id,
                        status=VerificationStatus.REQUIRES_REVIEW,
                        confidence_adjusted=p.confidence,
                        original_confidence=p.confidence,
                        tenant_id=job.tenant_id,
                    ))

            # Staleness
            sources = self._source_registry.list_by_tenant(job.tenant_id)
            if any(s.is_stale() for s in sources):
                results.append(VerificationResult(
                    target_type="sources", target_id=job.job_id,
                    status=VerificationStatus.CONDITIONAL_PASS,
                    stale_data_detected=True, tenant_id=job.tenant_id,
                ))

            self._verification_results[job.job_id] = results
        except Exception as exc:
            self._record_phase_error(job, "VERIFICATION", str(exc))
            self._failure_handler.record_failure(
                job.job_id, MiningFailureClass.PROVENANCE_BREAK,
                "verification", str(exc), tenant_id=job.tenant_id,
            )
        finally:
            self._end_phase(job, start, "VERIFICATION_AND_DELIVERY")
        return job

    # ── Full Pipeline ─────────────────────────────────────────────────────

    def execute_full_pipeline(
        self, job: MiningJob, findings: list[dict] | None = None,
    ) -> MiningResult:
        """End-to-end pipeline: Discovery → Triage → Deep Execution →
        Enrichment → Cross-Domain Correlation → Verification → Result.

        Demonstrates the complete flow:
          Register sources → Ingest → Normalize → Extract facts →
          Resolve entities → Mine patterns → Enrich findings → Verify →
          Generate result.
        """
        findings = findings or []

        # Phase 1: Discovery
        job = self.execute_phase_discovery(job)

        # Phase 2: Triage
        job = self.execute_phase_triage(job, findings)

        # Phase 3: Deep Execution
        job = self.execute_phase_deep_execution(job, findings)

        # Enrich findings
        self._transition_status(job, MiningJobStatus.ENRICHING)
        enrich_start = time.monotonic()

        facts = self._extracted_facts.get(job.job_id, [])
        patterns = self._mined_patterns.get(job.job_id, [])
        entities = self._resolved_entities.get(job.job_id, [])

        enriched_findings: list[EnrichedFinding] = []
        for finding in findings:
            try:
                ef = self._enrichment.enrich_finding(
                    finding_id=finding.get("finding_id", str(uuid4())),
                    facts=facts, patterns=patterns, entities=entities,
                    job_context={
                        "tenant_id": job.tenant_id,
                        "finding_description": finding.get("description", ""),
                        "keywords": finding.get("description", "").split(),
                    },
                )
                enriched_findings.append(ef)
            except Exception as exc:
                self._record_phase_error(
                    job, "ENRICHMENT",
                    f"Enrichment failed for {finding.get('finding_id')}: {exc}")

        job.findings_enriched = len(enriched_findings)
        self._enriched_findings[job.job_id] = enriched_findings
        self._end_phase(job, enrich_start, "ENRICHMENT")

        # Phase 4: Cross-Domain Correlation
        job = self.execute_phase_correlation(job)

        # Phase 5: Verification
        job = self.execute_phase_verification(job)

        # Finalize
        job.status = MiningJobStatus.COMPLETED
        job.completed_at = datetime.now(timezone.utc).isoformat()
        return self.generate_result(job)

    # ── Result Generation ─────────────────────────────────────────────────

    def generate_result(self, job: MiningJob) -> MiningResult:
        """Build the aggregate MiningResult from a completed (or failed) job."""
        sources = self._source_registry.list_by_tenant(job.tenant_id)
        verifications = self._verification_results.get(job.job_id, [])

        passed = sum(1 for v in verifications
                     if v.status == VerificationStatus.PASSED)
        conditional = sum(1 for v in verifications
                          if v.status == VerificationStatus.CONDITIONAL_PASS)
        vr_pass_rate = (passed + conditional * 0.5) / max(len(verifications), 1)

        enriched = self._enriched_findings.get(job.job_id, [])
        with_prov = sum(1 for e in enriched
                        if e.supporting_evidence or e.contradicting_evidence)
        prov_cov = with_prov / max(len(enriched), 1) if enriched else 0.0

        result = MiningResult(
            result_id=str(uuid4()),
            job_id=job.job_id,
            tenant_id=job.tenant_id,
            total_sources=len(sources),
            total_records_ingested=len(self._ingestion_records.get(job.job_id, [])),
            total_records_normalized=job.records_processed,
            total_facts_extracted=job.facts_extracted,
            total_entities_resolved=job.entities_resolved,
            total_patterns_detected=job.patterns_detected,
            total_findings_enriched=job.findings_enriched,
            extraction_accuracy=self._compute_extraction_accuracy(job),
            entity_resolution_accuracy=self._compute_resolution_accuracy(job),
            provenance_coverage=round(prov_cov, 4),
            verification_pass_rate=round(vr_pass_rate, 4),
            errors=list(job.errors),
            warnings=list(job.warnings),
            generated_at=datetime.now(timezone.utc).isoformat(),
        )
        self._results[job.job_id] = result
        return result

    # ── Helpers ───────────────────────────────────────────────────────────

    def _compute_extraction_accuracy(self, job: MiningJob) -> float:
        facts = self._extracted_facts.get(job.job_id, [])
        if not facts:
            return 0.0
        return round(sum(f.confidence_score for f in facts) / len(facts), 4)

    def _compute_resolution_accuracy(self, job: MiningJob) -> float:
        entities = self._resolved_entities.get(job.job_id, [])
        if not entities:
            return 0.0
        return round(sum(e.confidence for e in entities) / len(entities), 4)

    def _compute_avg_source_reliability(self, job: MiningJob) -> float:
        sources = self._source_registry.list_authorized(job.tenant_id)
        if not sources:
            return 0.5
        return sum(s.reliability_score for s in sources) / len(sources)

    def _generate_sample_content(self, source: MiningDataSource) -> str:
        """Generate representative sample content for the given source type."""
        t = source.tenant_id
        st = source.source_type.value

        if st == "PROJECT_DATABASE":
            return _json.dumps([
                {"project_id": f"{t}-p1", "name": "Digital Transformation",
                 "budget": 2500000, "status": "ACTIVE", "start_date": "2024-01-15",
                 "risk_level": "MEDIUM", "department": "Technology"},
                {"project_id": f"{t}-p2", "name": "Cloud Migration",
                 "budget": 1800000, "status": "IN_PROGRESS", "start_date": "2024-03-01",
                 "risk_level": "HIGH", "department": "Infrastructure"},
                {"project_id": f"{t}-p3", "name": "AI Integration",
                 "budget": 3200000, "status": "PLANNING", "start_date": "2024-06-01",
                 "risk_level": "LOW", "department": "Innovation"},
            ])
        elif st == "SPREADSHEET":
            return _json.dumps([
                {"quarter": "Q1 2024", "revenue": 450000, "cost": 320000,
                 "churn_rate": 0.05, "nps": 42, "region": "US"},
                {"quarter": "Q2 2024", "revenue": 480000, "cost": 335000,
                 "churn_rate": 0.07, "nps": 38, "region": "US"},
                {"quarter": "Q3 2024", "revenue": 510000, "cost": 340000,
                 "churn_rate": 0.09, "nps": 35, "region": "US"},
                {"quarter": "Q4 2024", "revenue": 520000, "cost": 355000,
                 "churn_rate": 0.11, "nps": 31, "region": "US"},
            ])
        elif st == "REPORT":
            return _json.dumps([
                {"report_id": f"{t}-r1", "title": "Annual Risk Assessment",
                 "author": "CISO Office", "date": "2024-02-15",
                 "findings": "Three critical vulnerabilities in legacy systems.",
                 "recommendations": "Prioritize patch management."},
                {"report_id": f"{t}-r2", "title": "Q1 Market Analysis",
                 "author": "Strategy Team", "date": "2024-04-01",
                 "findings": "Competitor X launched new product; market share declining.",
                 "recommendations": "Accelerate product roadmap."},
            ])
        elif st == "EVENT_LOG":
            return _json.dumps([
                {"event_id": f"{t}-e1", "timestamp": "2024-01-10T08:30:00Z",
                 "event_type": "INCIDENT", "severity": "HIGH",
                 "description": "Database replication lag exceeded SLA threshold"},
                {"event_id": f"{t}-e2", "timestamp": "2024-01-12T14:15:00Z",
                 "event_type": "DEPLOYMENT", "severity": "INFO",
                 "description": "Rollout of v2.4.1 to production cluster"},
                {"event_id": f"{t}-e3", "timestamp": "2024-02-05T09:00:00Z",
                 "event_type": "SECURITY", "severity": "CRITICAL",
                 "description": "Phishing campaign detected targeting finance team"},
            ])
        elif st == "ACTIVITY_LOG":
            return _json.dumps([
                {"activity_id": f"{t}-a1", "user": "jdoe",
                 "action": "REPORT_GENERATED", "resource": "monthly-financials.pdf",
                 "timestamp": "2024-03-01T11:00:00Z"},
                {"activity_id": f"{t}-a2", "user": "asmith",
                 "action": "DOCUMENT_UPLOADED", "resource": "vendor-assessment-v2.xlsx",
                 "timestamp": "2024-03-02T16:30:00Z"},
                {"activity_id": f"{t}-a3", "user": "mwilson",
                 "action": "WORKFLOW_APPROVED", "resource": "budget-increase-request",
                 "timestamp": "2024-03-03T10:00:00Z"},
            ])
        elif st == "INTERNAL_KB":
            return _json.dumps([
                {"article_id": f"{t}-kb1", "title": "Risk Management Framework",
                 "category": "Governance", "last_updated": "2024-01-20",
                 "key_concepts": ["Risk appetite", "Control framework"]},
                {"article_id": f"{t}-kb2", "title": "Vendor Assessment Process",
                 "category": "Procurement", "last_updated": "2024-02-10",
                 "key_concepts": ["Due diligence", "Third-party risk"]},
            ])
        elif st == "PREVIOUS_OUTPUT":
            return _json.dumps([
                {"output_id": f"{t}-po1", "type": "ENTITY_MAP",
                 "entities": ["Acme Corp", "Beta Inc"], "confidence": 0.88},
                {"output_id": f"{t}-po2", "type": "PATTERN_REPORT",
                 "patterns": ["Rising churn in enterprise segment"],
                 "confidence": 0.75},
            ])
        else:
            return _json.dumps([
                {"record_id": f"{t}-gen1", "data": "Sample content",
                 "source": st, "tenant": t},
            ])

    # ── Graph Management ──────────────────────────────────────────────────

    def _get_or_create_graph(self, job: MiningJob) -> Any:
        """Get the existing persistent graph for a job, or create one.

        In production mode (SQLite), the graph is persisted to disk.
        In memory mode, the graph lives only for the lifetime of this manager.

        Returns:
            PersistentRelationshipGraph scoped to job's tenant + job_id
        """
        if job.job_id in self._graphs:
            return self._graphs[job.job_id]

        graph = self._graph_factory.create_graph(
            tenant_id=job.tenant_id,
            job_id=job.job_id,
        )
        self._graphs[job.job_id] = graph
        return graph

    def _resume_graph(self, job: MiningJob) -> Any:
        """Resume a job's graph from persistent storage.

        Reconstructs the complete graph (nodes, edges, confidence, provenance,
        versions, merge history, audit history) from the persistent backend.

        Raises:
            GraphRepositoryFactoryError: If reconstruction fails in production
        """
        repo = self._graph_factory.create_repository()
        graph = self._graph_factory.create_graph_for_existing_repo(
            repository=repo,
            tenant_id=job.tenant_id,
            job_id=job.job_id,
        )
        self._graphs[job.job_id] = graph

        # Verify reconstruction
        consistency = graph.verify_storage_consistency()
        if not consistency["consistent"]:
            job.warnings.append(
                f"Graph reconstruction inconsistencies: {consistency['issues']}"
            )

        return graph

    def _persist_graph_state(self, job: MiningJob) -> None:
        """Ensure graph mutations are flushed to persistent storage.

        Write-through is the default (PersistentRelationshipGraph), so this
        primarily verifies consistency.
        """
        graph = self._graphs.get(job.job_id)
        if graph is not None and hasattr(graph, 'verify_storage_consistency'):
            consistency = graph.verify_storage_consistency()
            if not consistency["consistent"]:
                job.warnings.append(
                    f"Graph persistence inconsistency: {consistency['issues']}"
                )

    def _close_graph(self, job_id: str) -> None:
        """Close a job's graph and release resources."""
        graph = self._graphs.pop(job_id, None)
        if graph is not None and hasattr(graph, 'repository'):
            try:
                graph.repository.close()
            except Exception:
                pass

    def get_graph(self, job_id: str) -> Any:
        """Get the persistent graph for a job (public accessor)."""
        if job_id not in self._graphs:
            raise KeyError(f"No graph for job '{job_id}'. Call _get_or_create_graph first.")
        return self._graphs[job_id]

    def resume_job(self, job_id: str) -> MiningJob:
        """Resume a previously created job, reconstructing its graph from storage.

        Args:
            job_id: The job to resume

        Returns:
            The reconstructed MiningJob with graph restored

        Raises:
            KeyError: If job_id not found
        """
        job = self.get_job(job_id)
        self._resume_graph(job)
        job.status = MiningJobStatus.PAUSED  # Mark as resumable
        return job

    # ── Retrieval ─────────────────────────────────────────────────────────

    def get_job(self, job_id: str) -> MiningJob:
        if job_id not in self._jobs:
            raise KeyError(f"Job '{job_id}' not found")
        return self._jobs[job_id]

    def get_result(self, job_id: str) -> MiningResult:
        if job_id not in self._results:
            raise KeyError(f"Result for job '{job_id}' not found")
        return self._results[job_id]

    def get_phase_timings(self, job_id: str) -> dict[str, float]:
        return dict(self._phase_timings.get(job_id, {}))

    def get_phase_errors(self, job_id: str) -> dict[str, list[str]]:
        return dict(self._phase_errors.get(job_id, {}))

    def list_jobs(self, tenant_id: str = "") -> list[MiningJob]:
        if tenant_id:
            return [j for j in self._jobs.values() if j.tenant_id == tenant_id]
        return list(self._jobs.values())
