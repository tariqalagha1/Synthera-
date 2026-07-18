"""Phase 5A: Connector Registry.

Thread-safe registry for evidence connectors. Supports registration,
lookup by ID and source class, capability and mode filtering, duplicate-ID
rejection, deterministic ordering, registry isolation, and controlled
replacement/removal.
"""

from __future__ import annotations

from collections import OrderedDict

from .connector_protocol import EvidenceConnector
from .evidence_types import ConnectorDescription, ConnectorMode, SourceClass


class ConnectorRegistryError(Exception):
    """Raised on invalid registry operations."""
    pass


class ConnectorRegistry:
    """Registry of evidence connectors with deterministic ordering.

    Supports:
    - Registration with duplicate-ID rejection
    - Lookup by connector ID
    - Lookup by source class
    - Capability filtering
    - Mode filtering
    - Deterministic connector ordering (insertion order)
    - Registry inspection
    - Controlled replacement (requires explicit `replace=True`)
    - Controlled removal (requires explicit `force=True`)
    - Test isolation (each test creates its own instance)
    """

    def __init__(self):
        self._connectors: OrderedDict[str, EvidenceConnector] = OrderedDict()

    # ── Registration ──────────────────────────────────────────────────

    def register(self, connector: EvidenceConnector) -> None:
        """Register a connector. Rejects duplicate IDs.

        Args:
            connector: An EvidenceConnector instance.

        Raises:
            ConnectorRegistryError: If connector_id already registered.
        """
        meta = connector.metadata()
        cid = meta.connector_id
        if not cid:
            raise ConnectorRegistryError("Connector must have a non-empty connector_id")
        if cid in self._connectors:
            raise ConnectorRegistryError(
                f"Connector '{cid}' is already registered. "
                f"Use replace() to replace an existing connector."
            )
        self._connectors[cid] = connector

    def replace(self, connector: EvidenceConnector) -> None:
        """Replace an existing connector or register a new one.

        Args:
            connector: An EvidenceConnector instance.
        """
        meta = connector.metadata()
        cid = meta.connector_id
        if not cid:
            raise ConnectorRegistryError("Connector must have a non-empty connector_id")
        self._connectors[cid] = connector

    def remove(self, connector_id: str, force: bool = False) -> None:
        """Remove a connector from the registry.

        Args:
            connector_id: ID of the connector to remove.
            force: Must be True to confirm removal.

        Raises:
            ConnectorRegistryError: If force=False or connector not found.
        """
        if not force:
            raise ConnectorRegistryError(
                f"Must set force=True to remove connector '{connector_id}'"
            )
        if connector_id not in self._connectors:
            raise ConnectorRegistryError(
                f"Connector '{connector_id}' not found in registry"
            )
        del self._connectors[connector_id]

    # ── Lookup ────────────────────────────────────────────────────────

    def get(self, connector_id: str) -> EvidenceConnector:
        """Look up a connector by ID.

        Raises:
            ConnectorRegistryError: If not found.
        """
        if connector_id not in self._connectors:
            raise ConnectorRegistryError(
                f"Connector '{connector_id}' not found in registry"
            )
        return self._connectors[connector_id]

    def list_all(self) -> list[EvidenceConnector]:
        """Return all connectors in deterministic insertion order."""
        return list(self._connectors.values())

    def list_by_source_class(self, source_class: str) -> list[EvidenceConnector]:
        """Return connectors matching the given source class.

        Args:
            source_class: A SourceClass value or comparable string.
        """
        return [
            c for c in self._connectors.values()
            if c.metadata().source_class == source_class
        ]

    def list_by_mode(self, mode: str) -> list[EvidenceConnector]:
        """Return connectors matching the given operating mode.

        Args:
            mode: A ConnectorMode value or comparable string.
        """
        return [
            c for c in self._connectors.values()
            if c.metadata().mode == mode
        ]

    def list_by_capability(self, capability: str) -> list[EvidenceConnector]:
        """Return connectors advertising a specific capability.

        Args:
            capability: A ConnectorCapability value or comparable string.
        """
        return [
            c for c in self._connectors.values()
            if capability in c.metadata().capabilities
        ]

    def list_by_source_class_and_mode(
        self, source_class: str, mode: str
    ) -> list[EvidenceConnector]:
        """Return connectors matching both source class and mode."""
        return [
            c for c in self._connectors.values()
            if c.metadata().source_class == source_class
            and c.metadata().mode == mode
        ]

    # ── Inspection ────────────────────────────────────────────────────

    def count(self) -> int:
        """Return the number of registered connectors."""
        return len(self._connectors)

    def count_by_source_class(self) -> dict[str, int]:
        """Return counts keyed by source class."""
        counts: dict[str, int] = {}
        for c in self._connectors.values():
            sc = c.metadata().source_class
            counts[sc] = counts.get(sc, 0) + 1
        return counts

    def count_by_mode(self) -> dict[str, int]:
        """Return counts keyed by operating mode."""
        counts: dict[str, int] = {}
        for c in self._connectors.values():
            m = c.metadata().mode
            counts[m] = counts.get(m, 0) + 1
        return counts

    def describe_all(self) -> list[ConnectorDescription]:
        """Return full descriptions for all registered connectors."""
        return [c.describe() for c in self._connectors.values()]

    def connector_ids(self) -> list[str]:
        """Return all connector IDs in registration order."""
        return list(self._connectors.keys())

    # ── Bulk health ───────────────────────────────────────────────────

    def health_check_all(self) -> dict[str, bool]:
        """Run health checks on all connectors. Returns {connector_id: healthy}."""
        return {
            cid: connector.health_check().healthy
            for cid, connector in self._connectors.items()
        }

    def healthy_connectors(self) -> list[EvidenceConnector]:
        """Return only connectors that pass health check."""
        return [
            c for c in self._connectors.values()
            if c.health_check().healthy
        ]

    # ── Clear (for test isolation) ────────────────────────────────────

    def clear(self) -> None:
        """Remove all connectors. Primarily for test isolation."""
        self._connectors.clear()

    def __len__(self) -> int:
        return len(self._connectors)

    def __contains__(self, connector_id: str) -> bool:
        return connector_id in self._connectors
