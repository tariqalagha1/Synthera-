"""Mining Source Registry — governed registry of data sources for mining jobs.

Extends the existing SourceRegistry concept with mining-specific source
categories: internal documents, spreadsheets, knowledge bases, previous
outputs, APIs, websites, public datasets, event/activity logs.

Each registered source tracks authorization, reliability, refresh frequency,
permitted use, and retention policy. Only authorized sources may be processed.

Follows Synthera patterns: dataclass-based, to_dict(), hash-based
fingerprinting, tenant isolation, version tracking.
"""
from __future__ import annotations
import hashlib
from datetime import datetime, timezone
from typing import Any

from synthera.enterprise.mining.mining_types import (
    MiningDataSource, MiningSourceType, SourceAuthorizationStatus,
    RefreshFrequency, RetentionPolicy,
)


class MiningSourceError(Exception):
    """Base error for mining source operations."""
    pass


class MiningSourceAuthError(MiningSourceError):
    """Source not authorized for the requested operation."""
    pass


class MiningSourceRegistry:
    """Governed registry of data sources available to mining jobs.

    Sources must be registered and authorized before ingestion.
    Authorization is checked before every operation.
    Staleness is tracked per source.

    Tenant-isolated: sources are scoped to tenant_id.
    """

    # Standard mining source catalog
    STANDARD_SOURCES: dict[str, dict[str, Any]] = {
        "project_db": {
            "source_name": "Project Database",
            "source_type": MiningSourceType.PROJECT_DATABASE,
            "access_method": "direct_db",
            "refresh_frequency": RefreshFrequency.DAILY,
            "reliability_score": 0.90,
            "permitted_use": ["mining", "reporting", "enrichment"],
            "retention_policy": RetentionPolicy.KEEP_INDEFINITELY,
        },
        "uploaded_docs": {
            "source_name": "Uploaded Documents",
            "source_type": MiningSourceType.UPLOADED_DOCUMENT,
            "access_method": "file_path",
            "refresh_frequency": RefreshFrequency.ON_DEMAND,
            "reliability_score": 0.75,
            "permitted_use": ["mining", "extraction"],
            "retention_policy": RetentionPolicy.TENANT_CONFIGURED,
        },
        "customer_repo": {
            "source_name": "Customer-Provided Repository",
            "source_type": MiningSourceType.CUSTOMER_REPOSITORY,
            "access_method": "file_path",
            "refresh_frequency": RefreshFrequency.ON_DEMAND,
            "reliability_score": 0.70,
            "permitted_use": ["mining", "extraction"],
            "retention_policy": RetentionPolicy.DELETE_AFTER_JOB,
        },
        "internal_kb": {
            "source_name": "Internal Knowledge Base",
            "source_type": MiningSourceType.INTERNAL_KB,
            "access_method": "api_key",
            "refresh_frequency": RefreshFrequency.DAILY,
            "reliability_score": 0.85,
            "permitted_use": ["mining", "reporting", "enrichment", "correlation"],
            "retention_policy": RetentionPolicy.KEEP_INDEFINITELY,
        },
        "previous_outputs": {
            "source_name": "Previous Project Outputs",
            "source_type": MiningSourceType.PREVIOUS_OUTPUT,
            "access_method": "direct_db",
            "refresh_frequency": RefreshFrequency.WEEKLY,
            "reliability_score": 0.80,
            "permitted_use": ["mining", "correlation", "enrichment"],
            "retention_policy": RetentionPolicy.KEEP_INDEFINITELY,
        },
        "public_datasets": {
            "source_name": "Public Datasets",
            "source_type": MiningSourceType.PUBLIC_DATASET,
            "access_method": "api_key",
            "refresh_frequency": RefreshFrequency.MONTHLY,
            "reliability_score": 0.65,
            "permitted_use": ["mining", "enrichment"],
            "retention_policy": RetentionPolicy.KEEP_INDEFINITELY,
        },
        "event_logs": {
            "source_name": "Event Logs",
            "source_type": MiningSourceType.EVENT_LOG,
            "access_method": "direct_db",
            "refresh_frequency": RefreshFrequency.HOURLY,
            "reliability_score": 0.95,
            "permitted_use": ["mining", "pattern_detection", "anomaly_detection"],
            "retention_policy": RetentionPolicy.DELETE_AFTER_DAYS_90,
        },
        "activity_logs": {
            "source_name": "Activity Logs",
            "source_type": MiningSourceType.ACTIVITY_LOG,
            "access_method": "direct_db",
            "refresh_frequency": RefreshFrequency.HOURLY,
            "reliability_score": 0.95,
            "permitted_use": ["mining", "pattern_detection"],
            "retention_policy": RetentionPolicy.DELETE_AFTER_DAYS_90,
        },
        "spreadsheets": {
            "source_name": "Spreadsheets",
            "source_type": MiningSourceType.SPREADSHEET,
            "access_method": "file_path",
            "refresh_frequency": RefreshFrequency.ON_DEMAND,
            "reliability_score": 0.70,
            "permitted_use": ["mining", "extraction"],
            "retention_policy": RetentionPolicy.TENANT_CONFIGURED,
        },
        "reports": {
            "source_name": "Reports",
            "source_type": MiningSourceType.REPORT,
            "access_method": "file_path",
            "refresh_frequency": RefreshFrequency.ON_DEMAND,
            "reliability_score": 0.75,
            "permitted_use": ["mining", "enrichment", "correlation"],
            "retention_policy": RetentionPolicy.KEEP_INDEFINITELY,
        },
        "approved_websites": {
            "source_name": "Approved Websites",
            "source_type": MiningSourceType.APPROVED_WEBSITE,
            "access_method": "api_key",
            "refresh_frequency": RefreshFrequency.WEEKLY,
            "reliability_score": 0.60,
            "permitted_use": ["mining"],
            "retention_policy": RetentionPolicy.DELETE_AFTER_DAYS_30,
        },
        "structured_exports": {
            "source_name": "Structured Exports",
            "source_type": MiningSourceType.STRUCTURED_EXPORT,
            "access_method": "file_path",
            "refresh_frequency": RefreshFrequency.ON_DEMAND,
            "reliability_score": 0.85,
            "permitted_use": ["mining", "extraction", "correlation"],
            "retention_policy": RetentionPolicy.TENANT_CONFIGURED,
        },
    }

    def __init__(self):
        self._sources: dict[str, MiningDataSource] = {}  # source_id → source
        self._by_tenant: dict[str, list[str]] = {}  # tenant_id → [source_ids]
        self._by_type: dict[str, list[str]] = {}  # source_type → [source_ids]
        self._audit_log: list[dict] = []

    # ── Registration ──

    def register(
        self,
        source_name: str,
        tenant_id: str,
        source_type: MiningSourceType = MiningSourceType.PROJECT_DATABASE,
        owner: str = "",
        access_method: str = "",
        authorization_status: SourceAuthorizationStatus = SourceAuthorizationStatus.PENDING_REVIEW,
        refresh_frequency: RefreshFrequency = RefreshFrequency.ON_DEMAND,
        reliability_score: float = 0.5,
        permitted_use: list[str] | None = None,
        retention_policy: RetentionPolicy = RetentionPolicy.KEEP_INDEFINITELY,
        provenance_metadata: dict | None = None,
    ) -> MiningDataSource:
        """Register a new data source for mining.

        Deduplication by source_name + tenant_id.
        """
        if not tenant_id:
            raise MiningSourceError("tenant_id is required")
        if not source_name:
            raise MiningSourceError("source_name is required")

        # Dedup check
        for sid, existing in self._sources.items():
            if (
                existing.source_name.lower() == source_name.lower()
                and existing.tenant_id == tenant_id
            ):
                raise MiningSourceError(
                    f"Source '{source_name}' already registered for tenant '{tenant_id}' "
                    f"(source_id: {sid})"
                )

        source = MiningDataSource(
            source_name=source_name,
            source_type=source_type,
            owner=owner,
            tenant_id=tenant_id,
            access_method=access_method,
            authorization_status=authorization_status,
            refresh_frequency=refresh_frequency,
            reliability_score=reliability_score,
            permitted_use=list(permitted_use or []),
            retention_policy=retention_policy,
            provenance_metadata=dict(provenance_metadata or {}),
        )

        sid = source.source_id
        self._sources[sid] = source

        if tenant_id not in self._by_tenant:
            self._by_tenant[tenant_id] = []
        self._by_tenant[tenant_id].append(sid)

        type_key = source_type.value
        if type_key not in self._by_type:
            self._by_type[type_key] = []
        self._by_type[type_key].append(sid)

        self._audit("SOURCE_REGISTERED", sid, tenant_id, {
            "source_name": source_name,
            "source_type": source_type.value,
            "authorization_status": authorization_status.value,
        })

        return source

    def register_from_template(
        self,
        source_key: str,
        tenant_id: str,
        owner: str = "",
        authorization_status: SourceAuthorizationStatus = SourceAuthorizationStatus.PENDING_REVIEW,
        overrides: dict | None = None,
    ) -> MiningDataSource:
        """Register a source from the standard catalog template."""
        if source_key not in self.STANDARD_SOURCES:
            raise MiningSourceError(
                f"Unknown standard source '{source_key}'. "
                f"Available: {list(self.STANDARD_SOURCES.keys())}"
            )

        template = self.STANDARD_SOURCES[source_key].copy()
        overrides = overrides or {}

        return self.register(
            source_name=overrides.get("source_name", template["source_name"]),
            tenant_id=tenant_id,
            source_type=template["source_type"],
            owner=owner or overrides.get("owner", ""),
            access_method=overrides.get("access_method", template["access_method"]),
            authorization_status=authorization_status,
            refresh_frequency=template["refresh_frequency"],
            reliability_score=overrides.get("reliability_score", template["reliability_score"]),
            permitted_use=overrides.get("permitted_use", template["permitted_use"]),
            retention_policy=template["retention_policy"],
        )

    def register_batch_from_templates(
        self,
        source_keys: list[str],
        tenant_id: str,
        owner: str = "",
    ) -> list[MiningDataSource]:
        """Register multiple sources from standard templates."""
        results = []
        for key in source_keys:
            try:
                result = self.register_from_template(
                    key, tenant_id, owner,
                    authorization_status=SourceAuthorizationStatus.AUTHORIZED,
                )
                results.append(result)
            except MiningSourceError as e:
                self._audit("REGISTRATION_SKIPPED", "", tenant_id, {"key": key, "error": str(e)})
        return results

    # ── Retrieval ──

    def get(self, source_id: str) -> MiningDataSource:
        """Get a source by ID."""
        source = self._sources.get(source_id)
        if source is None:
            raise MiningSourceError(f"Source '{source_id}' not registered")
        return source

    def list_by_tenant(self, tenant_id: str) -> list[MiningDataSource]:
        """List all sources for a tenant."""
        ids = self._by_tenant.get(tenant_id, [])
        return [self._sources[sid] for sid in ids if sid in self._sources]

    def list_by_type(
        self, tenant_id: str, source_type: MiningSourceType
    ) -> list[MiningDataSource]:
        """List sources of a specific type for a tenant."""
        type_ids = self._by_type.get(source_type.value, [])
        tenant_ids = set(self._by_tenant.get(tenant_id, []))
        matching = type_ids if not tenant_id else [sid for sid in type_ids if sid in tenant_ids]
        return [self._sources[sid] for sid in matching if sid in self._sources]

    def list_authorized(self, tenant_id: str) -> list[MiningDataSource]:
        """List only authorized sources for a tenant."""
        return [
            s for s in self.list_by_tenant(tenant_id)
            if s.authorization_status == SourceAuthorizationStatus.AUTHORIZED
        ]

    def list_all(self) -> list[MiningDataSource]:
        """List all registered sources across all tenants."""
        return list(self._sources.values())

    # ── Authorization ──

    def authorize(self, source_id: str) -> MiningDataSource:
        """Authorize a source for mining operations."""
        source = self.get(source_id)
        source.authorization_status = SourceAuthorizationStatus.AUTHORIZED
        source.updated_at = datetime.now(timezone.utc).isoformat()
        source.version += 1
        self._audit("SOURCE_AUTHORIZED", source_id, source.tenant_id, {})
        return source

    def revoke(self, source_id: str) -> MiningDataSource:
        """Revoke authorization for a source."""
        source = self.get(source_id)
        source.authorization_status = SourceAuthorizationStatus.REVOKED
        source.updated_at = datetime.now(timezone.utc).isoformat()
        source.version += 1
        self._audit("SOURCE_REVOKED", source_id, source.tenant_id, {})
        return source

    def check_authorization(
        self, source_id: str, operation: str = "mining"
    ) -> bool:
        """Verify a source is authorized for a specific operation.

        Raises MiningSourceAuthError if not authorized.
        """
        source = self.get(source_id)
        if source.authorization_status != SourceAuthorizationStatus.AUTHORIZED:
            raise MiningSourceAuthError(
                f"Source '{source.source_name}' is not authorized "
                f"(status: {source.authorization_status.value})"
            )
        if operation not in source.permitted_use:
            raise MiningSourceAuthError(
                f"Operation '{operation}' not permitted for source '{source.source_name}'. "
                f"Permitted: {source.permitted_use}"
            )
        return True

    # ── Staleness ──

    def record_ingestion(self, source_id: str) -> None:
        """Record a successful ingestion timestamp."""
        source = self.get(source_id)
        source.last_successful_ingestion = datetime.now(timezone.utc).isoformat()
        source.updated_at = source.last_successful_ingestion

    def get_stale_sources(self, tenant_id: str, max_hours: int = 168) -> list[MiningDataSource]:
        """Get sources that haven't been refreshed within max_hours."""
        return [
            s for s in self.list_by_tenant(tenant_id)
            if s.authorization_status == SourceAuthorizationStatus.AUTHORIZED
            and s.is_stale(max_hours)
        ]

    def get_freshness_report(self, tenant_id: str) -> dict:
        """Get a freshness report for all tenant sources."""
        sources = self.list_by_tenant(tenant_id)
        fresh = sum(1 for s in sources if not s.is_stale())
        stale = sum(1 for s in sources if s.is_stale())
        unauthorized = sum(
            1 for s in sources
            if s.authorization_status != SourceAuthorizationStatus.AUTHORIZED
        )

        return {
            "tenant_id": tenant_id,
            "total_sources": len(sources),
            "fresh_sources": fresh,
            "stale_sources": stale,
            "unauthorized_sources": unauthorized,
            "authorized_sources": len(sources) - unauthorized,
            "freshness_pct": round(fresh / max(len(sources), 1) * 100, 1),
        }

    # ── Update ──

    def update_reliability(self, source_id: str, score: float) -> MiningDataSource:
        """Update a source's reliability score."""
        if not 0.0 <= score <= 1.0:
            raise MiningSourceError("reliability_score must be in [0.0, 1.0]")
        source = self.get(source_id)
        source.reliability_score = score
        source.updated_at = datetime.now(timezone.utc).isoformat()
        source.version += 1
        return source

    # ── Audit ──

    def _audit(self, event: str, source_id: str, tenant_id: str,
               detail: dict) -> None:
        self._audit_log.append({
            "event": event,
            "source_id": source_id,
            "tenant_id": tenant_id,
            "detail": detail,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

    def get_audit_log(self, tenant_id: str = "") -> list[dict]:
        if tenant_id:
            return [e for e in self._audit_log if e["tenant_id"] == tenant_id]
        return list(self._audit_log)
