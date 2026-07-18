"""Data Mining & Intelligence Enrichment — Synthera Enterprise Module.

Provides governed data ingestion, normalization, information extraction,
entity resolution, pattern mining, finding enrichment, and multi-dimensional
scoring for enterprise data mining workflows.
"""
from synthera.enterprise.mining.mining_types import (
    MiningSourceType, SourceAuthorizationStatus, RefreshFrequency, RetentionPolicy,
    MiningDataSource, IngestionStatus, PayloadType, IngestionRecord,
    PreparationAction, NormalizedRecord,
    EntityType, ExtractionMethod, ExtractedFact,
    MatchMethod, MergeDecision, EntityMergeRecord, ResolvedEntity,
    PatternType, EvidenceDirection, EvidenceClass, MinedPattern,
    EvidenceReference, FindingScore, EnrichedFinding,
    NodeType, EdgeType, GraphNode, GraphEdge,
    MiningPhase, MiningJobStatus, MiningJob, MiningResult,
    VerificationStatus, QualityIssueType, QualityIssue, VerificationResult,
    MiningFailureClass, MiningFailure,
)
from synthera.enterprise.mining.source_registry import (
    MiningSourceRegistry, MiningSourceError, MiningSourceAuthError,
)
from synthera.enterprise.mining.ingestion import IngestionEngine
from synthera.enterprise.mining.preparation import DataPreparationEngine
from synthera.enterprise.mining.extraction import InformationExtractor
from synthera.enterprise.mining.entity_resolution import EntityResolutionEngine
from synthera.enterprise.mining.pattern_mining import PatternMiningEngine
from synthera.enterprise.mining.relationship_graph import RelationshipGraph
from synthera.enterprise.mining.finding_enrichment import FindingEnrichmentEngine
from synthera.enterprise.mining.scoring import ScoringEngine
from synthera.enterprise.mining.quality_controls import DataQualityEngine, FailureHandler

__all__ = [
    # Types
    "MiningSourceType", "SourceAuthorizationStatus", "RefreshFrequency", "RetentionPolicy",
    "MiningDataSource", "IngestionStatus", "PayloadType", "IngestionRecord",
    "PreparationAction", "NormalizedRecord",
    "EntityType", "ExtractionMethod", "ExtractedFact",
    "MatchMethod", "MergeDecision", "EntityMergeRecord", "ResolvedEntity",
    "PatternType", "EvidenceDirection", "EvidenceClass", "MinedPattern",
    "EvidenceReference", "FindingScore", "EnrichedFinding",
    "NodeType", "EdgeType", "GraphNode", "GraphEdge",
    "MiningPhase", "MiningJobStatus", "MiningJob", "MiningResult",
    "VerificationStatus", "QualityIssueType", "QualityIssue", "VerificationResult",
    "MiningFailureClass", "MiningFailure",
    # Engines
    "MiningSourceRegistry", "MiningSourceError", "MiningSourceAuthError",
    "IngestionEngine", "DataPreparationEngine",
    "InformationExtractor", "EntityResolutionEngine",
    "PatternMiningEngine", "RelationshipGraph",
    "FindingEnrichmentEngine", "ScoringEngine",
    "DataQualityEngine", "FailureHandler",
]
