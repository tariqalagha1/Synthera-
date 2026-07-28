"""Data Mining & Intelligence Enrichment — Core Types.

Defines the complete data model for the mining capability:
- Data sources, ingestion records, normalized records
- Extracted facts, resolved entities, mined patterns
- Evidence references, enriched findings, relationships
- Mining jobs, mining results, verification results
- Scoring dimensions, quality assessments, failure classes

Follows existing Synthera patterns: dataclasses with to_dict(),
UUID-based identifiers, tenant isolation, hash-based fingerprinting,
SHA-256 audit chains, version tracking.

Extension of existing infrastructure — no schema replacement.
"""
from __future__ import annotations
import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4


# ═══════════════════════════════════════════
# Source Registry Types (Section 3.1)
# ═══════════════════════════════════════════

class MiningSourceType(str, Enum):
    """Categories of data sources available for mining."""
    PROJECT_DATABASE = "PROJECT_DATABASE"
    UPLOADED_DOCUMENT = "UPLOADED_DOCUMENT"
    SPREADSHEET = "SPREADSHEET"
    REPORT = "REPORT"
    API = "API"
    APPROVED_WEBSITE = "APPROVED_WEBSITE"
    PUBLIC_DATASET = "PUBLIC_DATASET"
    INTERNAL_KB = "INTERNAL_KB"
    PREVIOUS_OUTPUT = "PREVIOUS_OUTPUT"
    CUSTOMER_REPOSITORY = "CUSTOMER_REPOSITORY"
    STRUCTURED_EXPORT = "STRUCTURED_EXPORT"
    EVENT_LOG = "EVENT_LOG"
    ACTIVITY_LOG = "ACTIVITY_LOG"


class SourceAuthorizationStatus(str, Enum):
    AUTHORIZED = "AUTHORIZED"
    PENDING_REVIEW = "PENDING_REVIEW"
    RESTRICTED = "RESTRICTED"
    REVOKED = "REVOKED"
    DENIED = "DENIED"


class RefreshFrequency(str, Enum):
    ON_DEMAND = "ON_DEMAND"
    HOURLY = "HOURLY"
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
    MONTHLY = "MONTHLY"
    NEVER = "NEVER"


class RetentionPolicy(str, Enum):
    KEEP_INDEFINITELY = "KEEP_INDEFINITELY"
    DELETE_AFTER_JOB = "DELETE_AFTER_JOB"
    DELETE_AFTER_DAYS_30 = "DELETE_AFTER_DAYS_30"
    DELETE_AFTER_DAYS_90 = "DELETE_AFTER_DAYS_90"
    DELETE_AFTER_DAYS_365 = "DELETE_AFTER_DAYS_365"
    TENANT_CONFIGURED = "TENANT_CONFIGURED"


@dataclass
class MiningDataSource:
    """A governed data source available for mining jobs.

    Extends the existing ExternalSource concept with mining-specific
    metadata including authorization, reliability, permitted use,
    and retention policy.
    """
    source_id: str = field(default_factory=lambda: str(uuid4()))
    source_name: str = ""
    source_type: MiningSourceType = MiningSourceType.PROJECT_DATABASE
    owner: str = ""
    tenant_id: str = ""
    access_method: str = ""  # "direct_db", "api_key", "file_path", "s3_uri"
    authorization_status: SourceAuthorizationStatus = SourceAuthorizationStatus.PENDING_REVIEW
    refresh_frequency: RefreshFrequency = RefreshFrequency.ON_DEMAND
    reliability_score: float = 0.5  # 0.0-1.0
    permitted_use: list[str] = field(default_factory=list)  # e.g. ["mining", "reporting"]
    retention_policy: RetentionPolicy = RetentionPolicy.KEEP_INDEFINITELY
    last_successful_ingestion: str = ""
    provenance_metadata: dict = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = ""
    version: int = 1
    status: str = "ACTIVE"

    def to_dict(self) -> dict:
        return {
            "source_id": self.source_id,
            "source_name": self.source_name,
            "source_type": self.source_type.value,
            "owner": self.owner,
            "tenant_id": self.tenant_id,
            "access_method": self.access_method,
            "authorization_status": self.authorization_status.value,
            "refresh_frequency": self.refresh_frequency.value,
            "reliability_score": self.reliability_score,
            "permitted_use": self.permitted_use,
            "retention_policy": self.retention_policy.value,
            "last_successful_ingestion": self.last_successful_ingestion,
            "provenance_metadata": self.provenance_metadata,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "version": self.version,
            "status": self.status,
        }

    def is_authorized(self) -> bool:
        return self.authorization_status == SourceAuthorizationStatus.AUTHORIZED

    def is_stale(self, max_hours: int = 168) -> bool:
        if not self.last_successful_ingestion:
            return True
        try:
            last = datetime.fromisoformat(self.last_successful_ingestion)
            elapsed = (datetime.now(timezone.utc) - last).total_seconds() / 3600
            return elapsed > max_hours
        except (ValueError, TypeError):
            return True

    def compute_fingerprint(self) -> str:
        content = f"{self.tenant_id}{self.source_name}{self.source_type.value}{self.owner}"
        return hashlib.sha256(content.encode()).hexdigest()


# ═══════════════════════════════════════════
# Ingestion Types (Section 3.2)
# ═══════════════════════════════════════════

class IngestionStatus(str, Enum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    PARTIAL = "PARTIAL"
    FAILED = "FAILED"
    DUPLICATE = "DUPLICATE"


class PayloadType(str, Enum):
    JSON = "JSON"
    CSV = "CSV"
    XLSX = "XLSX"
    XML = "XML"
    TXT = "TXT"
    HTML = "HTML"
    PDF = "PDF"
    DOCX = "DOCX"
    DATABASE_RECORD = "DATABASE_RECORD"
    API_RESPONSE = "API_RESPONSE"
    EVENT_STREAM = "EVENT_STREAM"
    UNKNOWN = "UNKNOWN"


@dataclass
class IngestionRecord:
    """Immutable record of data retrieval from a source.

    Every ingestion is versioned, timestamped, and linked to its source.
    Duplicate detection via content hash.
    """
    ingestion_id: str = field(default_factory=lambda: str(uuid4()))
    source_id: str = ""
    tenant_id: str = ""
    job_id: str = ""
    payload_type: PayloadType = PayloadType.UNKNOWN
    content_hash: str = ""  # SHA-256 of raw content
    original_reference: str = ""  # Original file path, URL, or query reference
    record_count: int = 0
    byte_size: int = 0
    status: IngestionStatus = IngestionStatus.PENDING
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    ingested_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    ingestion_version: str = "1.0"
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "ingestion_id": self.ingestion_id,
            "source_id": self.source_id,
            "tenant_id": self.tenant_id,
            "job_id": self.job_id,
            "payload_type": self.payload_type.value,
            "content_hash": self.content_hash,
            "original_reference": self.original_reference,
            "record_count": self.record_count,
            "byte_size": self.byte_size,
            "status": self.status.value,
            "errors": self.errors,
            "warnings": self.warnings,
            "ingested_at": self.ingested_at,
            "ingestion_version": self.ingestion_version,
            "metadata": self.metadata,
        }

    def compute_content_hash(self, raw_content: str | bytes) -> str:
        if isinstance(raw_content, str):
            raw_content = raw_content.encode("utf-8")
        self.content_hash = hashlib.sha256(raw_content).hexdigest()
        return self.content_hash


# ═══════════════════════════════════════════
# Preparation / Normalization Types (Section 3.3)
# ═══════════════════════════════════════════

class PreparationAction(str, Enum):
    CLEANED = "CLEANED"
    DEDUPLICATED = "DEDUPLICATED"
    NORMALIZED = "NORMALIZED"
    SCHEMA_INFERRED = "SCHEMA_INFERRED"
    MISSING_VALUES_FLAGGED = "MISSING_VALUES_FLAGGED"
    DATE_NORMALIZED = "DATE_NORMALIZED"
    UNIT_NORMALIZED = "UNIT_NORMALIZED"
    LANGUAGE_IDENTIFIED = "LANGUAGE_IDENTIFIED"
    RECORD_LINKED = "RECORD_LINKED"
    ENTITY_NORMALIZED = "ENTITY_NORMALIZED"
    NOISE_FILTERED = "NOISE_FILTERED"
    QUALITY_ASSESSED = "QUALITY_ASSESSED"


@dataclass
class NormalizedRecord:
    """A record that has been cleaned, deduplicated, and normalized.

    Preserves both the original record and the normalized version.
    No transformation may destroy traceability to the source.
    """
    record_id: str = field(default_factory=lambda: str(uuid4()))
    ingestion_id: str = ""
    tenant_id: str = ""
    job_id: str = ""
    original_record: dict = field(default_factory=dict)
    normalized_record: dict = field(default_factory=dict)
    actions_applied: list[PreparationAction] = field(default_factory=list)
    detected_language: str = ""
    missing_fields: list[str] = field(default_factory=list)
    quality_score: float = 0.0
    duplicate_of: str = ""  # record_id of the record this duplicates
    normalized_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    version: int = 1

    def to_dict(self) -> dict:
        return {
            "record_id": self.record_id,
            "ingestion_id": self.ingestion_id,
            "tenant_id": self.tenant_id,
            "job_id": self.job_id,
            "original_record": self.original_record,
            "normalized_record": self.normalized_record,
            "actions_applied": [a.value for a in self.actions_applied],
            "detected_language": self.detected_language,
            "missing_fields": self.missing_fields,
            "quality_score": self.quality_score,
            "duplicate_of": self.duplicate_of,
            "normalized_at": self.normalized_at,
            "version": self.version,
        }


# ═══════════════════════════════════════════
# Information Extraction Types (Section 3.4)
# ═══════════════════════════════════════════

class EntityType(str, Enum):
    PERSON = "PERSON"
    ORGANIZATION = "ORGANIZATION"
    PRODUCT = "PRODUCT"
    SERVICE = "SERVICE"
    LOCATION = "LOCATION"
    DATE = "DATE"
    AMOUNT = "AMOUNT"
    EVENT = "EVENT"
    PROCESS = "PROCESS"
    RISK = "RISK"
    OPPORTUNITY = "OPPORTUNITY"
    DEPENDENCY = "DEPENDENCY"
    DECISION = "DECISION"
    OUTCOME = "OUTCOME"
    PERFORMANCE_INDICATOR = "PERFORMANCE_INDICATOR"
    THEME = "THEME"
    DOMAIN_SPECIFIC = "DOMAIN_SPECIFIC"


class ExtractionMethod(str, Enum):
    REGEX = "REGEX"
    NAMED_ENTITY = "NAMED_ENTITY"
    KEYWORD_MATCH = "KEYWORD_MATCH"
    PATTERN_MATCH = "PATTERN_MATCH"
    STRUCTURED_FIELD = "STRUCTURED_FIELD"
    ML_MODEL = "ML_MODEL"
    HEURISTIC = "HEURISTIC"


@dataclass
class ExtractedFact:
    """A structured fact extracted from raw or normalized content.

    Each extracted item carries source provenance, extraction method,
    confidence, and precise location within the source.
    """
    fact_id: str = field(default_factory=lambda: str(uuid4()))
    entity_value: str = ""
    entity_type: EntityType = EntityType.THEME
    source_ingestion_id: str = ""
    source_record_id: str = ""
    source_reference: str = ""  # File path, URL, document section
    location_within_source: str = ""  # "page 3, paragraph 2" or "row 45, column 'revenue'"
    extraction_method: ExtractionMethod = ExtractionMethod.HEURISTIC
    confidence_score: float = 0.0
    tenant_id: str = ""
    job_id: str = ""
    extracted_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    responsible_agent: str = ""  # Name of extracting agent/component
    context_snippet: str = ""  # Surrounding text for verification
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "fact_id": self.fact_id,
            "entity_value": self.entity_value,
            "entity_type": self.entity_type.value,
            "source_ingestion_id": self.source_ingestion_id,
            "source_record_id": self.source_record_id,
            "source_reference": self.source_reference,
            "location_within_source": self.location_within_source,
            "extraction_method": self.extraction_method.value,
            "confidence_score": self.confidence_score,
            "tenant_id": self.tenant_id,
            "job_id": self.job_id,
            "extracted_at": self.extracted_at,
            "responsible_agent": self.responsible_agent,
            "context_snippet": self.context_snippet,
            "metadata": self.metadata,
        }

    def compute_fingerprint(self) -> str:
        key = f"{self.entity_value.lower()}{self.entity_type.value}{self.source_ingestion_id}"
        return hashlib.sha256(key.encode()).hexdigest()


# ═══════════════════════════════════════════
# Entity Resolution Types (Section 3.5)
# ═══════════════════════════════════════════

class MatchMethod(str, Enum):
    EXACT = "EXACT"
    NORMALIZED = "NORMALIZED"
    FUZZY = "FUZZY"
    ALIAS = "ALIAS"
    IDENTIFIER = "IDENTIFIER"
    CONTEXTUAL = "CONTEXTUAL"
    HUMAN_REVIEW = "HUMAN_REVIEW"


class MergeDecision(str, Enum):
    MERGED = "MERGED"
    KEPT_SEPARATE = "KEPT_SEPARATE"
    FLAGGED_FOR_REVIEW = "FLAGGED_FOR_REVIEW"
    AUTO_MERGED = "AUTO_MERGED"


@dataclass
class EntityMergeRecord:
    """Record of an entity merge decision — always reversible."""
    merge_id: str = field(default_factory=lambda: str(uuid4()))
    canonical_entity: str = ""
    merged_from: list[str] = field(default_factory=list)
    match_method: MatchMethod = MatchMethod.EXACT
    confidence: float = 0.0
    merge_decision: MergeDecision = MergeDecision.FLAGGED_FOR_REVIEW
    reviewer: str = ""  # "auto" or human identifier
    tenant_id: str = ""
    job_id: str = ""
    merged_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    reversible_merge_data: dict = field(default_factory=dict)  # Contains pre-merge data for undo
    audit_hash: str = ""

    def to_dict(self) -> dict:
        return {
            "merge_id": self.merge_id,
            "canonical_entity": self.canonical_entity,
            "merged_from": self.merged_from,
            "match_method": self.match_method.value,
            "confidence": self.confidence,
            "merge_decision": self.merge_decision.value,
            "reviewer": self.reviewer,
            "tenant_id": self.tenant_id,
            "job_id": self.job_id,
            "merged_at": self.merged_at,
            "reversible_merge_data": self.reversible_merge_data,
            "audit_hash": self.audit_hash,
        }

    def compute_audit_hash(self) -> str:
        content = f"{self.merge_id}{self.canonical_entity}{sorted(self.merged_from)}{self.merged_at}"
        self.audit_hash = hashlib.sha256(content.encode()).hexdigest()
        return self.audit_hash


@dataclass
class ResolvedEntity:
    """A canonical entity with aliases, merge history, and confidence."""
    entity_id: str = field(default_factory=lambda: str(uuid4()))
    canonical_name: str = ""
    entity_type: EntityType = EntityType.ORGANIZATION
    aliases: list[str] = field(default_factory=list)
    identifiers: dict[str, str] = field(default_factory=dict)  # "tax_id": "12345"
    source_facts: list[str] = field(default_factory=list)  # fact_ids
    merge_history: list[EntityMergeRecord] = field(default_factory=list)
    confidence: float = 0.0
    tenant_id: str = ""
    resolved_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    version: int = 1

    def to_dict(self) -> dict:
        return {
            "entity_id": self.entity_id,
            "canonical_name": self.canonical_name,
            "entity_type": self.entity_type.value,
            "aliases": self.aliases,
            "identifiers": self.identifiers,
            "source_facts": self.source_facts,
            "merge_count": len(self.merge_history),
            "confidence": self.confidence,
            "tenant_id": self.tenant_id,
            "resolved_at": self.resolved_at,
            "version": self.version,
        }


# ═══════════════════════════════════════════
# Pattern & Trend Mining Types (Section 3.6)
# ═══════════════════════════════════════════

class PatternType(str, Enum):
    FREQUENCY = "FREQUENCY"
    TEMPORAL_TREND = "TEMPORAL_TREND"
    RECURRING_EVENT = "RECURRING_EVENT"
    CORRELATION = "CORRELATION"
    CO_OCCURRENCE = "CO_OCCURRENCE"
    CLUSTER = "CLUSTER"
    SEQUENCE = "SEQUENCE"
    DEPENDENCY = "DEPENDENCY"
    OUTLIER = "OUTLIER"
    ANOMALY = "ANOMALY"
    EMERGING_THEME = "EMERGING_THEME"
    BEHAVIOR_CHANGE = "BEHAVIOR_CHANGE"
    REPEATED_CAUSE = "REPEATED_CAUSE"
    REPEATED_OUTCOME = "REPEATED_OUTCOME"


class EvidenceDirection(str, Enum):
    SUPPORTS = "SUPPORTS"
    CONTRADICTS = "CONTRADICTS"
    NEUTRAL = "NEUTRAL"
    UNKNOWN = "UNKNOWN"


class EvidenceClass(str, Enum):
    DIRECT_EVIDENCE = "DIRECT_EVIDENCE"
    STATISTICAL_ASSOCIATION = "STATISTICAL_ASSOCIATION"
    MODEL_INFERENCE = "MODEL_INFERENCE"
    AGENT_HYPOTHESIS = "AGENT_HYPOTHESIS"


@dataclass
class MinedPattern:
    """A detected pattern, trend, relationship, or anomaly."""
    pattern_id: str = field(default_factory=lambda: str(uuid4()))
    pattern_type: PatternType = PatternType.FREQUENCY
    pattern_name: str = ""
    description: str = ""
    entities_involved: list[str] = field(default_factory=list)  # entity_ids or fact_ids
    evidence_direction: EvidenceDirection = EvidenceDirection.UNKNOWN
    evidence_class: EvidenceClass = EvidenceClass.AGENT_HYPOTHESIS
    statistical_significance: float = 0.0  # p-value or equivalent
    confidence: float = 0.0
    supporting_evidence: list[str] = field(default_factory=list)  # evidence_ids
    contradicting_evidence: list[str] = field(default_factory=list)
    pattern_data: dict = field(default_factory=dict)  # Structured pattern details
    source_job_id: str = ""
    tenant_id: str = ""
    detected_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    detected_by: str = ""  # agent/component name
    version: int = 1

    def to_dict(self) -> dict:
        return {
            "pattern_id": self.pattern_id,
            "pattern_type": self.pattern_type.value,
            "pattern_name": self.pattern_name,
            "description": self.description,
            "entities_involved": self.entities_involved,
            "evidence_direction": self.evidence_direction.value,
            "evidence_class": self.evidence_class.value,
            "statistical_significance": self.statistical_significance,
            "confidence": self.confidence,
            "supporting_evidence_count": len(self.supporting_evidence),
            "contradicting_evidence_count": len(self.contradicting_evidence),
            "tenant_id": self.tenant_id,
            "source_job_id": self.source_job_id,
            "detected_at": self.detected_at,
            "detected_by": self.detected_by,
        }

    def is_causal_claim(self) -> bool:
        """Correlation must never be presented as causation without evidence."""
        return (
            self.evidence_class == EvidenceClass.DIRECT_EVIDENCE
            and len(self.supporting_evidence) > 0
        )

    def compute_fingerprint(self) -> str:
        content = f"{self.pattern_type.value}{self.pattern_name}{sorted(self.entities_involved)}{self.tenant_id}"
        return hashlib.sha256(content.encode()).hexdigest()


# ═══════════════════════════════════════════
# Evidence Reference & Provenance (Section 7)
# ═══════════════════════════════════════════

@dataclass
class EvidenceReference:
    """Complete provenance chain from source to finding."""
    reference_id: str = field(default_factory=lambda: str(uuid4()))
    source_id: str = ""
    ingestion_id: str = ""
    normalized_record_id: str = ""
    extracted_fact_id: str = ""
    pattern_id: str = ""
    finding_id: str = ""
    tenant_id: str = ""
    transformation_path: list[str] = field(default_factory=list)  # Ordered list of record IDs
    is_verified: bool = False
    verified_by: str = ""
    verified_at: str = ""
    has_contradictory_evidence: bool = False
    contradictory_references: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict:
        return {
            "reference_id": self.reference_id,
            "source_id": self.source_id,
            "ingestion_id": self.ingestion_id,
            "normalized_record_id": self.normalized_record_id,
            "extracted_fact_id": self.extracted_fact_id,
            "pattern_id": self.pattern_id,
            "finding_id": self.finding_id,
            "tenant_id": self.tenant_id,
            "transformation_path_length": len(self.transformation_path),
            "is_verified": self.is_verified,
            "verified_by": self.verified_by,
            "has_contradictory_evidence": self.has_contradictory_evidence,
        }

    def provenance_complete(self) -> bool:
        """Check the full provenance chain exists."""
        return all([
            self.source_id,
            self.ingestion_id,
            self.normalized_record_id,
            self.extracted_fact_id,
            self.finding_id,
        ])


# ═══════════════════════════════════════════
# Finding Enrichment Types (Section 3.8)
# ═══════════════════════════════════════════

@dataclass
class FindingScore:
    """Multi-dimensional scoring for a mined finding."""
    confidence_score: float = 0.0
    relevance_score: float = 0.0
    source_reliability_score: float = 0.0
    source_diversity_score: float = 0.0
    impact_score: float = 0.0
    novelty_score: float = 0.0
    completeness_score: float = 0.0
    priority_score: float = 0.0
    score_explanations: dict[str, str] = field(default_factory=dict)
    scored_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    scoring_version: str = "1.0"

    def to_dict(self) -> dict:
        return {
            "confidence_score": self.confidence_score,
            "relevance_score": self.relevance_score,
            "source_reliability_score": self.source_reliability_score,
            "source_diversity_score": self.source_diversity_score,
            "impact_score": self.impact_score,
            "novelty_score": self.novelty_score,
            "completeness_score": self.completeness_score,
            "priority_score": self.priority_score,
            "score_explanations": self.score_explanations,
            "scoring_version": self.scoring_version,
        }

    def compute_priority(self) -> float:
        """priority = relevance × confidence × impact × source_reliability."""
        self.priority_score = round(
            self.relevance_score
            * self.confidence_score
            * self.impact_score
            * self.source_reliability_score,
            4,
        )
        return self.priority_score


@dataclass
class EnrichedFinding:
    """An existing finding enriched with data mining evidence."""
    finding_id: str = ""
    original_finding_ref: str = ""  # Reference to existing finding
    tenant_id: str = ""
    job_id: str = ""
    supporting_evidence: list[EvidenceReference] = field(default_factory=list)
    contradicting_evidence: list[EvidenceReference] = field(default_factory=list)
    historical_examples: list[str] = field(default_factory=list)  # finding_ids
    related_findings: list[str] = field(default_factory=list)
    frequency_data: dict = field(default_factory=dict)
    trend_direction: str = ""  # "INCREASING", "DECREASING", "STABLE", "UNKNOWN"
    entities_affected: list[str] = field(default_factory=list)
    estimated_impact: str = ""
    scores: FindingScore = field(default_factory=FindingScore)
    missing_evidence: list[str] = field(default_factory=list)
    recommended_follow_up: str = ""
    enriched_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    enrichment_version: str = "1.0"

    def to_dict(self) -> dict:
        return {
            "finding_id": self.finding_id,
            "original_finding_ref": self.original_finding_ref,
            "tenant_id": self.tenant_id,
            "job_id": self.job_id,
            "supporting_evidence_count": len(self.supporting_evidence),
            "contradicting_evidence_count": len(self.contradicting_evidence),
            "historical_examples": self.historical_examples,
            "related_findings": self.related_findings,
            "frequency_data": self.frequency_data,
            "trend_direction": self.trend_direction,
            "entities_affected": self.entities_affected,
            "estimated_impact": self.estimated_impact,
            "scores": self.scores.to_dict(),
            "missing_evidence": self.missing_evidence,
            "recommended_follow_up": self.recommended_follow_up,
            "enriched_at": self.enriched_at,
        }


# ═══════════════════════════════════════════
# Relationship / Knowledge Graph Types (Section 3.7)
# ═══════════════════════════════════════════

class NodeType(str, Enum):
    SOURCE = "SOURCE"
    RECORD = "RECORD"
    ENTITY = "ENTITY"
    EVENT = "EVENT"
    FINDING = "FINDING"
    HYPOTHESIS = "HYPOTHESIS"
    TASK = "TASK"
    DECISION = "DECISION"
    RECOMMENDATION = "RECOMMENDATION"
    OUTPUT = "OUTPUT"


class EdgeType(str, Enum):
    DERIVED_FROM = "DERIVED_FROM"
    MENTIONS = "MENTIONS"
    RELATED_TO = "RELATED_TO"
    CAUSED_BY = "CAUSED_BY"
    PRECEDED = "PRECEDED"
    FOLLOWED = "FOLLOWED"
    SUPPORTS = "SUPPORTS"
    CONTRADICTS = "CONTRADICTS"
    DUPLICATES = "DUPLICATES"
    DEPENDS_ON = "DEPENDS_ON"
    TRANSFORMED_INTO = "TRANSFORMED_INTO"
    REVIEWED_BY = "REVIEWED_BY"
    INCLUDED_IN = "INCLUDED_IN"


@dataclass
class GraphNode:
    """A node in the knowledge graph."""
    node_id: str = field(default_factory=lambda: str(uuid4()))
    node_type: NodeType = NodeType.FINDING
    label: str = ""
    properties: dict = field(default_factory=dict)
    confidence: float = 0.0
    provenance_ref: str = ""
    tenant_id: str = ""
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict:
        return {
            "node_id": self.node_id,
            "node_type": self.node_type.value,
            "label": self.label,
            "properties": self.properties,
            "confidence": self.confidence,
            "provenance_ref": self.provenance_ref,
            "tenant_id": self.tenant_id,
        }


@dataclass
class GraphEdge:
    """A relationship between two nodes in the knowledge graph."""
    edge_id: str = field(default_factory=lambda: str(uuid4()))
    source_node_id: str = ""
    target_node_id: str = ""
    edge_type: EdgeType = EdgeType.RELATED_TO
    confidence: float = 0.0
    provenance_ref: str = ""
    evidence_ids: list[str] = field(default_factory=list)
    tenant_id: str = ""
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict:
        return {
            "edge_id": self.edge_id,
            "source_node_id": self.source_node_id,
            "target_node_id": self.target_node_id,
            "edge_type": self.edge_type.value,
            "confidence": self.confidence,
            "provenance_ref": self.provenance_ref,
            "evidence_ids": self.evidence_ids,
            "tenant_id": self.tenant_id,
        }


# ═══════════════════════════════════════════
# Mining Job & Result Types
# ═══════════════════════════════════════════

class MiningPhase(str, Enum):
    DISCOVERY = "DISCOVERY"
    TRIAGE = "TRIAGE"
    DEEP_EXECUTION = "DEEP_EXECUTION"
    CROSS_DOMAIN_CORRELATION = "CROSS_DOMAIN_CORRELATION"
    VERIFICATION_AND_DELIVERY = "VERIFICATION_AND_DELIVERY"


class MiningJobStatus(str, Enum):
    """DEPRECATED: Use synthera.shared.models.common_enums.JobState instead.
    This enum will be removed in Phase 3."""
    PENDING = "PENDING"
    SOURCES_REGISTERED = "SOURCES_REGISTERED"
    INGESTING = "INGESTING"
    PREPARING = "PREPARING"
    EXTRACTING = "EXTRACTING"
    RESOLVING = "RESOLVING"
    PATTERN_MINING = "PATTERN_MINING"
    ENRICHING = "ENRICHING"
    VERIFYING = "VERIFYING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    PAUSED = "PAUSED"
    REQUIRES_REVIEW = "REQUIRES_REVIEW"


@dataclass
class MiningJob:
    """DEPRECATED: Use synthera.shared.models.job.JobContract/JobRecord instead.
    This class will be removed in Phase 3.
    A governed data mining job within a workflow phase."""
    job_id: str = field(default_factory=lambda: str(uuid4()))
    tenant_id: str = ""
    workflow_id: str = ""
    phase: MiningPhase = MiningPhase.DISCOVERY
    status: MiningJobStatus = MiningJobStatus.PENDING
    sources_registered: list[str] = field(default_factory=list)
    ingestions_completed: list[str] = field(default_factory=list)
    records_processed: int = 0
    facts_extracted: int = 0
    entities_resolved: int = 0
    patterns_detected: int = 0
    findings_enriched: int = 0
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    started_at: str = ""
    completed_at: str = ""
    duration_ms: float = 0.0
    cost_estimate: float = 0.0
    operating_mode: str = "AUTONOMOUS"  # "AUTONOMOUS" or "SUPERVISED"
    autonomous_bounds: dict = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    version: int = 1

    def to_dict(self) -> dict:
        return {
            "job_id": self.job_id,
            "tenant_id": self.tenant_id,
            "workflow_id": self.workflow_id,
            "phase": self.phase.value,
            "status": self.status.value,
            "sources_registered": self.sources_registered,
            "ingestions_completed": self.ingestions_completed,
            "records_processed": self.records_processed,
            "facts_extracted": self.facts_extracted,
            "entities_resolved": self.entities_resolved,
            "patterns_detected": self.patterns_detected,
            "findings_enriched": self.findings_enriched,
            "errors": self.errors,
            "warnings": self.warnings,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "operating_mode": self.operating_mode,
        }


@dataclass
class MiningResult:
    """Aggregate result of a mining job."""
    result_id: str = field(default_factory=lambda: str(uuid4()))
    job_id: str = ""
    tenant_id: str = ""
    total_sources: int = 0
    total_records_ingested: int = 0
    total_records_normalized: int = 0
    total_facts_extracted: int = 0
    total_entities_resolved: int = 0
    total_patterns_detected: int = 0
    total_findings_enriched: int = 0
    extraction_accuracy: float = 0.0
    entity_resolution_accuracy: float = 0.0
    provenance_coverage: float = 0.0  # % of findings with complete provenance
    verification_pass_rate: float = 0.0
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    generated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict:
        return {
            "result_id": self.result_id,
            "job_id": self.job_id,
            "tenant_id": self.tenant_id,
            "total_sources": self.total_sources,
            "total_records_ingested": self.total_records_ingested,
            "total_records_normalized": self.total_records_normalized,
            "total_facts_extracted": self.total_facts_extracted,
            "total_entities_resolved": self.total_entities_resolved,
            "total_patterns_detected": self.total_patterns_detected,
            "total_findings_enriched": self.total_findings_enriched,
            "extraction_accuracy": self.extraction_accuracy,
            "entity_resolution_accuracy": self.entity_resolution_accuracy,
            "provenance_coverage": self.provenance_coverage,
            "verification_pass_rate": self.verification_pass_rate,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "generated_at": self.generated_at,
        }


# ═══════════════════════════════════════════
# Verification & Quality Types (Section 5, 8, 9)
# ═══════════════════════════════════════════

class VerificationStatus(str, Enum):
    PASSED = "PASSED"
    FAILED = "FAILED"
    CONDITIONAL_PASS = "CONDITIONAL_PASS"
    REQUIRES_REVIEW = "REQUIRES_REVIEW"


class QualityIssueType(str, Enum):
    MISSING_FIELD = "MISSING_FIELD"
    DUPLICATE_RECORD = "DUPLICATE_RECORD"
    CONFLICTING_RECORD = "CONFLICTING_RECORD"
    STALE_DATA = "STALE_DATA"
    UNSUPPORTED_FORMAT = "UNSUPPORTED_FORMAT"
    LOW_QUALITY_SOURCE = "LOW_QUALITY_SOURCE"
    INCONSISTENT_UNITS = "INCONSISTENT_UNITS"
    INCONSISTENT_DATES = "INCONSISTENT_DATES"
    UNRESOLVED_ENTITY = "UNRESOLVED_ENTITY"
    BIASED_SAMPLE = "BIASED_SAMPLE"
    INSUFFICIENT_SAMPLE = "INSUFFICIENT_SAMPLE"
    ANOMALOUS_VALUE = "ANOMALOUS_VALUE"
    EXTRACTION_UNCERTAINTY = "EXTRACTION_UNCERTAINTY"
    PROVENANCE_GAP = "PROVENANCE_GAP"
    TENANT_ISOLATION_RISK = "TENANT_ISOLATION_RISK"


@dataclass
class QualityIssue:
    """A detected data quality problem."""
    issue_id: str = field(default_factory=lambda: str(uuid4()))
    issue_type: QualityIssueType = QualityIssueType.MISSING_FIELD
    record_id: str = ""
    field_name: str = ""
    description: str = ""
    severity: str = "WARNING"  # INFO, WARNING, ERROR, CRITICAL
    affected_count: int = 1
    recommendation: str = ""
    detected_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict:
        return {
            "issue_id": self.issue_id,
            "issue_type": self.issue_type.value,
            "record_id": self.record_id,
            "field_name": self.field_name,
            "description": self.description,
            "severity": self.severity,
            "affected_count": self.affected_count,
            "recommendation": self.recommendation,
        }


@dataclass
class VerificationResult:
    """Result of verifying a mined finding or pattern."""
    verification_id: str = field(default_factory=lambda: str(uuid4()))
    target_type: str = ""  # "finding", "pattern", "entity", "extraction"
    target_id: str = ""
    status: VerificationStatus = VerificationStatus.REQUIRES_REVIEW
    issues_found: list[QualityIssue] = field(default_factory=list)
    source_valid: bool = True
    duplicates_found: int = 0
    unsupported_claims: list[str] = field(default_factory=list)
    contradictory_evidence_found: bool = False
    confidence_adjusted: float = 0.0
    original_confidence: float = 0.0
    provenance_complete: bool = False
    statistical_misuse_detected: bool = False
    stale_data_detected: bool = False
    entity_resolution_uncertainty: bool = False
    missing_context: list[str] = field(default_factory=list)
    verified_by: str = ""
    verified_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    tenant_id: str = ""

    def to_dict(self) -> dict:
        return {
            "verification_id": self.verification_id,
            "target_type": self.target_type,
            "target_id": self.target_id,
            "status": self.status.value,
            "issues_count": len(self.issues_found),
            "source_valid": self.source_valid,
            "duplicates_found": self.duplicates_found,
            "unsupported_claims": self.unsupported_claims,
            "contradictory_evidence_found": self.contradictory_evidence_found,
            "confidence_adjusted": self.confidence_adjusted,
            "provenance_complete": self.provenance_complete,
            "verified_by": self.verified_by,
        }


# ═══════════════════════════════════════════
# Failure Classes (Section 14)
# ═══════════════════════════════════════════

class MiningFailureClass(str, Enum):
    SOURCE_UNAVAILABLE = "SOURCE_UNAVAILABLE"
    MALFORMED_FILE = "MALFORMED_FILE"
    API_FAILURE = "API_FAILURE"
    INCOMPLETE_INGESTION = "INCOMPLETE_INGESTION"
    PARSER_ERROR = "PARSER_ERROR"
    DUPLICATE_RECORD = "DUPLICATE_RECORD"
    ENTITY_CONFLICT = "ENTITY_CONFLICT"
    MODEL_UNCERTAINTY = "MODEL_UNCERTAINTY"
    TIMEOUT = "TIMEOUT"
    COMPUTE_BUDGET_EXHAUSTED = "COMPUTE_BUDGET_EXHAUSTED"
    UNSUPPORTED_DATA = "UNSUPPORTED_DATA"
    INCONSISTENT_RESULT = "INCONSISTENT_RESULT"
    AUTHORIZATION_DENIED = "AUTHORIZATION_DENIED"
    TENANT_ISOLATION_VIOLATION = "TENANT_ISOLATION_VIOLATION"
    PROVENANCE_BREAK = "PROVENANCE_BREAK"


@dataclass
class MiningFailure:
    """A recorded failure during a mining operation."""
    failure_id: str = field(default_factory=lambda: str(uuid4()))
    failure_class: MiningFailureClass = MiningFailureClass.SOURCE_UNAVAILABLE
    job_id: str = ""
    operation: str = ""  # "ingest", "normalize", "extract", "resolve", "mine"
    target_id: str = ""  # source_id, record_id, etc.
    message: str = ""
    partial_results_preserved: bool = False
    retry_safe: bool = False
    requires_escalation: bool = False
    occurred_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    tenant_id: str = ""

    def to_dict(self) -> dict:
        return {
            "failure_id": self.failure_id,
            "failure_class": self.failure_class.value,
            "job_id": self.job_id,
            "operation": self.operation,
            "target_id": self.target_id,
            "message": self.message,
            "partial_results_preserved": self.partial_results_preserved,
            "retry_safe": self.retry_safe,
            "requires_escalation": self.requires_escalation,
            "occurred_at": self.occurred_at,
        }
