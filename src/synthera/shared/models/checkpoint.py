"""Canonical Checkpoint contract — native Pydantic model."""
from __future__ import annotations
from uuid import uuid4

from pydantic import BaseModel, Field


class CheckpointRecord(BaseModel):
    """Durable execution checkpoint.

    Stored in SQLite checkpoints table. Chain-linked via parent_checkpoint_id.
    """
    schema_version: str = Field(default="1.0", frozen=True)
    checkpoint_id: str = Field(default_factory=lambda: str(uuid4()))
    mission_id: str
    job_id: str
    sequence: int
    state_blob: str  # JSON-serialized runtime state
    state_hash: str  # SHA-256 of state_blob
    parent_checkpoint_id: str = ""
    runtime_version: str = ""
    created_at: str = ""
