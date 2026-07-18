# Data Mining & Intelligence Enrichment — Architecture Specification

**Mission:** Add governed Data Mining and Intelligence Enrichment as a shared service to the existing Multi-Agent Orchestration Layer.
**Principle:** REUSE first → EXTEND second → CREATE only when necessary.
**Date:** 2026-07-15
**Architect:** Synthera Discovery Engine — Data Mining Vertical Slice

---

## 1. Architecture Decision Record

### 1.1 Reuse Analysis

The existing codebase already provides substantial infrastructure that maps to the data mining requirements:

| Mission Requirement | Existing Component | Action |
|---|---|---|
| 3.1 Data Source Registry | `enterprise/integration/__init__.py` — SourceRegistry + ExternalSource | EXTEND with new source categories |
| 3.2 Data Ingestion | `enterprise/integration/sync.py` — SynchronizationEngine | EXTEND with new connectors |
| 3.3 Data Preparation/Normalization | `enterprise/integration/normalization.py` — SchemaNormalizationEngine | EXTEND with cleaning, dedup, language ID |
| 3.4 Information Extraction | NONE — genuinely new capability | CREATE `enterprise/mining/extraction.py` |
| 3.5 Entity Resolution | NONE — genuinely new capability | CREATE `enterprise/mining/entity_resolution.py` |
| 3.6 Pattern/Trend Mining | NONE — genuinely new capability | CREATE `enterprise/mining/pattern_mining.py` |
| 3.7 Knowledge Graph Enrichment | `enterprise/registries/` — EvidenceRegistry, discovery_registry | EXTEND with relationship types |
| 3.8 Finding Enrichment | `enterprise/registries/evidence_registry.py` — EvidenceRegistry.ingest_evidence | EXTEND with new enrichment pipeline |
| 4. Orchestration Integration | `enterprise/orchestration/` — OrchestrationEngine + SpecialistPlugin | REUSE as-is via new specialist plugins |
| 6. Scoring Model | NONE — genuinely new capability | CREATE `enterprise/mining/scoring.py` |
| 7. Evidence/Provenance | `enterprise/integration/provenance.py` — ProvenanceVersioningEngine | EXTEND for full provenance chain |
| 8. Human Review | `enterprise/review_queue/` — ReviewQueueService | REUSE for mining-triggered reviews |

### 1.2 Dependency Direction

```
enterprise/mining/          (NEW — data mining engines)
    ├── depends on: enterprise/integration/   (EXTEND — source registry, sync, normalization, provenance)
    ├── depends on: enterprise/registries/    (EXTEND — evidence registry)
    ├── depends on: enterprise/orchestration/ (REUSE — plugin interface)
    └── depends on: state/schema.py           (REUSE — WorkflowState, ScientificState)

Data mining is a consumer of existing infrastructure, never a replacement.
```

### 1.3 Module Structure

```
src/synthera/enterprise/mining/
    __init__.py                  # Public API surface
    mining_types.py              # Core dataclasses: DataSource, IngestionRecord, ExtractedFact, MinedPattern, etc.
    source_registry.py           # EXTENDED: Mining-specific source categories (docs, spreadsheets, APIs, KBs)
    ingestion.py                 # EXTENDED: Ingestion connectors for new formats (JSON, CSV, XLSX, HTML, PDF, DOCX)
    preparation.py               # EXTENDED: Data cleaning, dedup, missing-value detection, language ID
    extraction.py                # NEW: Entity/relationship extraction from unstructured text
    entity_resolution.py         # NEW: Entity dedup, fuzzy matching, alias handling, reversible merges
    pattern_mining.py            # NEW: Frequency, temporal, correlation, anomaly, sequence mining
    relationship_graph.py        # NEW: Knowledge graph builder linking entities, findings, evidence
    finding_enrichment.py        # EXTENDED: Enrich existing findings with mined evidence
    scoring.py                   # NEW: Multi-dimensional scoring model
    quality_controls.py          # NEW: Data quality assessment and reporting
    mining_job.py                # NEW: Mining job lifecycle management
    specialists/                 # NEW: Mining specialist agents
        __init__.py
        source_discovery.py      # SourceDiscoveryAgent
        ingestion_agent.py       # IngestionAgent
        data_quality_agent.py    # DataQualityAgent
        extraction_agent.py      # ExtractionAgent
        entity_resolution_agent.py  # EntityResolutionAgent
        pattern_mining_agent.py  # PatternMiningAgent
        correlation_agent.py     # CorrelationAgent
        evidence_agent.py        # EvidenceAgent
        verification_agent.py    # VerificationAgent
```

---

## 2. Data Model

### 2.1 Core Types (mining_types.py)

Following the existing patterns (dataclasses with to_dict(), UUID-based IDs, tenant isolation, timestamp tracking):

- **DataSource** — Extended source registry entry (adds: source_type, owner, auth_status, refresh_frequency, reliability_score, permitted_use, retention_policy)
- **IngestionRecord** — Immutable record of data retrieval (source_ref, payload_type, file_hash, ingestion_id, timestamp)
- **NormalizedRecord** — Existing type EXTENDED with: original_record, cleaning_applied, quality_scores
- **ExtractedFact** — New type: entity_value, entity_type, source_ref, location, extraction_method, confidence
- **ResolvedEntity** — New type: canonical_name, aliases, merge_decisions, confidence, reversible_merge_data
- **MinedPattern** — New type: pattern_type, pattern_data, entities_involved, statistical_significance, evidence_direction
- **EvidenceReference** — New type: source_chain linking source → ingestion → normalization → extraction → finding
- **EnrichedFinding** — Extended finding with: supporting_evidence, contradicting_evidence, confidence_score, impacted_entities, frequency, trend
- **MiningJob** — Mining job tracking: job_id, tenant_id, phase, status, sources_used, records_processed
- **MiningResult** — Aggregate result: job_ref, findings_enriched, patterns_detected, entities_resolved
- **VerificationResult** — Verification status, issues found, provenance_checked, confidence_adjusted

### 2.2 Provenance Chain (extended)

```
Source (ExternalSource)
    ↓ registered in
Ingestion Record (IngestionRecord)
    ↓ normalized into
Normalized Record (NormalizedRecord)
    ↓ extracted as
Extracted Fact (ExtractedFact)
    ↓ resolved into
Resolved Entity (ResolvedEntity)
    ↓ linked to
Mined Pattern (MinedPattern)
    ↓ enriches
Finding (via EvidenceRegistry)
    ↓ informs
Recommendation
    ↓ delivered as
Final Deliverable
```

---

## 3. Integration Points

### 3.1 With Orchestration Engine

New specialist agents implement `SpecialistPlugin` and register with `OrchestrationEngine.register_specialist()`. No engine modification:

```python
from synthera.enterprise.orchestration.orchestration_types import SpecialistPlugin, SpecialistCapability
from synthera.enterprise.mining.specialists.extraction_agent import ExtractionAgent

engine = OrchestrationEngine()
engine.register_specialist(ExtractionAgent())
```

### 3.2 With Evidence Registry

The EvidenceRegistry's existing `ingest_evidence()` method is the integration point. Enriched findings use the same fingerprinting/dedup mechanism.

### 3.3 With Source Registry

Existing `SourceRegistry` with its 20+ scientific sources is extended with new mining-specific source categories (internal documents, knowledge bases, previous project outputs).

---

## 4. Quality Gates

| Gate | Requirement | Check |
|---|---|---|
| G1 | No duplicate findings system | New findings go through EvidenceRegistry |
| G2 | No duplicate evidence system | All evidence uses ProvenanceVersioningEngine |
| G3 | Source authorization enforced | SourceRegistry authorization checks |
| G4 | Tenant isolation preserved | tenant_id on every object |
| G5 | Provenance complete | Full chain from source to deliverable |
| G6 | Low-confidence labeled | confidence_score < threshold → flagged |
| G7 | Contradictory evidence preserved | Both supporting and contradicting evidence stored |
| G8 | Entity merges reversible | reversible_merge_data on every merge |
| G9 | Final outputs reproducible | All mining jobs reconstructable from logs |
| G10 | No unsupported claims | VerificationAgent gate before delivery |
