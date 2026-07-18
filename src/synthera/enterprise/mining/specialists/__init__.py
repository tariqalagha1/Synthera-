"""Mining Specialist Agents — thin plugins delegating to mining engines.

Each specialist implements the SpecialistPlugin interface from
``synthera.enterprise.orchestration.orchestration_types`` and wraps
a corresponding engine from ``synthera.enterprise.mining``.

Specialists are discovery-time pluggable: add a new file here and the
orchestrator discovers it without modification.
"""

from synthera.enterprise.mining.specialists.source_discovery import SourceDiscoveryAgent
from synthera.enterprise.mining.specialists.ingestion_agent import IngestionAgent
from synthera.enterprise.mining.specialists.data_quality_agent import DataQualityAgent
from synthera.enterprise.mining.specialists.extraction_agent import ExtractionAgent
from synthera.enterprise.mining.specialists.entity_resolution_agent import EntityResolutionAgent
from synthera.enterprise.mining.specialists.pattern_mining_agent import PatternMiningAgent
from synthera.enterprise.mining.specialists.correlation_agent import CorrelationAgent
from synthera.enterprise.mining.specialists.evidence_agent import EvidenceAgent
from synthera.enterprise.mining.specialists.verification_agent import VerificationAgent

__all__ = [
    "SourceDiscoveryAgent",
    "IngestionAgent",
    "DataQualityAgent",
    "ExtractionAgent",
    "EntityResolutionAgent",
    "PatternMiningAgent",
    "CorrelationAgent",
    "EvidenceAgent",
    "VerificationAgent",
]
