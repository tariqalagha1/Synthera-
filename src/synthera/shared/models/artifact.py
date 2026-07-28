"""Canonical Artifact contract — native Pydantic model."""
from __future__ import annotations
from uuid import uuid4

from pydantic import BaseModel, Field


class ArtifactRecord(BaseModel):
    """Durable artifact reference.

    Links produced artifacts (reports, evidence files, findings) to their
    producing mission and job. Content stored externally; this is the reference.
    """
    schema_version: str = Field(default="1.0", frozen=True)
    artifact_id: str = Field(default_factory=lambda: str(uuid4()))
    mission_id: str
    job_id: str
    tenant_id: str
    artifact_type: str  # REPORT, EVIDENCE, FINDING, CHECKPOINT, etc.
    artifact_path: str = ""  # filesystem path or URI
    content_hash: str = ""  # SHA-256 of artifact content
    mime_type: str = ""
    size_bytes: int = 0
    created_at: str = ""
