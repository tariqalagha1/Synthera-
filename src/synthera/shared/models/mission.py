"""Canonical Mission contracts — native Pydantic models.

Single authority for mission identity, request, and record.
"""
from __future__ import annotations
from datetime import datetime, timezone
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from synthera.shared.models.common_enums import MissionState


class MissionRequest(BaseModel):
    """Immutable mission creation request.

    Hash-stable: identical request produces identical hash.
    """
    schema_version: str = Field(default="1.0", frozen=True)
    mission_id: str = Field(default_factory=lambda: str(uuid4()))
    tenant_id: str
    title: str
    mission_class: str  # DRUG_REPURPOSING, SAFETY_SIGNAL, MECHANISM_DISCOVERY, etc.
    target_molecule: str = ""
    target_indication: str = ""
    query: str = ""
    context: dict = Field(default_factory=dict)
    constraints: dict = Field(default_factory=dict)
    created_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class MissionRecord(BaseModel):
    """Durable mission state record.

    Persisted to SQLite missions table. Survives process restart.
    """
    schema_version: str = Field(default="1.0", frozen=True)
    mission_id: str
    tenant_id: str
    request_hash: str  # SHA-256 of serialized MissionRequest
    state: MissionState = MissionState.RECEIVED
    state_version: int = 1
    authorization: str = ""
    retry_count: int = 0
    created_at: str = ""
    updated_at: str = ""
    completed_at: str = ""
    result_ref: str = ""
