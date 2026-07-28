"""RuntimeStore Checkpoint Adapter — bridges RuntimeStore to workflow checkpointing.

Implements the LangGraph-compatible checkpoint interface using RuntimeStore.
This makes workflow.py state durable across process restarts.
"""
from __future__ import annotations
import json
from typing import Any

from synthera.execution.runtime_store import RuntimeStore


class RuntimeStoreSaver:
    """Checkpoint saver backed by RuntimeStore.

    Compatible with LangGraph's checkpoint protocol.
    Each save creates a durable checkpoint in SQLite.
    """

    def __init__(self, store: RuntimeStore, mission_id: str = ""):
        self._store = store
        self._mission_id = mission_id
        self._sequence = 0

    def set_mission(self, mission_id: str):
        self._mission_id = mission_id
        self._sequence = 0

    def put(
        self,
        config: dict,
        checkpoint: dict,
        metadata: dict | None = None,
        new_versions: dict | None = None,
    ) -> dict:
        """Persist a checkpoint to RuntimeStore."""
        if not self._mission_id:
            # No mission assigned yet — skip persistence
            return {}

        self._sequence += 1
        state_blob = json.dumps({
            "checkpoint": checkpoint,
            "metadata": metadata or {},
            "config": {k: str(v) for k, v in config.items()},
        })

        import hashlib
        state_hash = hashlib.sha256(state_blob.encode()).hexdigest()

        parent = "" if self._sequence == 1 else f"checkpoint-{self._sequence - 1}"

        self._store.insert_checkpoint(
            mission_id=self._mission_id,
            job_id="workflow",
            sequence=self._sequence,
            state_blob=state_blob,
            parent_checkpoint_id=parent,
        )

        return {
            "configurable": {
                "checkpoint_id": f"checkpoint-{self._sequence}",
                "sequence": self._sequence,
            }
        }

    def get(self, config: dict) -> dict | None:
        """Retrieve latest checkpoint for the current mission."""
        if not self._mission_id:
            return None

        latest = self._store.get_latest_checkpoint(self._mission_id)
        if latest is None:
            return None

        try:
            state = json.loads(latest["state_blob"])
        except (json.JSONDecodeError, KeyError):
            return None

        return state.get("checkpoint", {})

    def list(
        self,
        config: dict | None = None,
        *,
        filter: dict | None = None,
        before: dict | None = None,
        limit: int | None = None,
    ) -> list[dict]:
        """List checkpoints. Returns empty — reconstruction from DB is manual."""
        return []
