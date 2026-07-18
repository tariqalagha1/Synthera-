"""Phase 5: Production Readiness and Decision-Grade Validation.

Additive namespace for Phase 5A-J. Builds on certified Phase 1-4
infrastructure without modifying existing findings/ module.

Phase 5A: Evidence connector foundation.
"""

from synthera.enterprise.phase5.evidence_types import (
    AvailabilityStatus,
    ConnectorCapability,
    ConnectorDescription,
    ConnectorHealth,
    ConnectorMetadata,
    ConnectorMode,
    EvidenceFetchResult,
    EvidenceIdentity,
    EvidenceQuery,
    EvidenceRecord,
    EvidenceSearchResult,
    FailureCategory,
    HealthCheckResult,
    SourceClass,
)
from synthera.enterprise.phase5.connector_protocol import EvidenceConnector
from synthera.enterprise.phase5.connector_registry import (
    ConnectorRegistry,
    ConnectorRegistryError,
)
from synthera.enterprise.phase5.connectors import (
    ScientificLiteratureMockConnector,
    ClinicalTrialsMockConnector,
    PatentsMockConnector,
    RegulatoryMockConnector,
    CommercialMockConnector,
)

__all__ = [
    # Types
    "SourceClass",
    "ConnectorMode",
    "ConnectorHealth",
    "FailureCategory",
    "AvailabilityStatus",
    "ConnectorCapability",
    "ConnectorMetadata",
    "EvidenceQuery",
    "EvidenceRecord",
    "EvidenceSearchResult",
    "EvidenceFetchResult",
    "HealthCheckResult",
    "ConnectorDescription",
    "EvidenceIdentity",
    # Protocol
    "EvidenceConnector",
    # Registry
    "ConnectorRegistry",
    "ConnectorRegistryError",
    # Mock connectors
    "ScientificLiteratureMockConnector",
    "ClinicalTrialsMockConnector",
    "PatentsMockConnector",
    "RegulatoryMockConnector",
    "CommercialMockConnector",
]
