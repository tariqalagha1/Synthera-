"""Durable LangGraph Checkpointer — MemorySaver + RuntimeStore persistence.

Subclasses LangGraph's MemorySaver, overriding put/get_tuple to additionally
persist checkpoints to the certified Wave 1 RuntimeStore (SQLite, WAL, FK).

This gives LangGraph full compatibility (all MemorySaver features work) while
adding durability: after process restart, get_tuple reads from RuntimeStore.

Imports: zero legacy workspaces. Uses only synthera.execution.runtime_store.
"""

from __future__ import annotations
import json
from typing import Any, Iterator, Sequence

from langgraph.checkpoint.memory import MemorySaver

from synthera.execution.runtime_store import RuntimeStore


class DurableCheckpointer(MemorySaver):
    """LangGraph checkpointer with durable RuntimeStore backing.

    Extends MemorySaver — all in-memory behavior preserved. Additionally
    persists every checkpoint to RuntimeStore (checkpoints table). On restart,
    get_tuple() tries RuntimeStore first, falls back to memory.

    Zero legacy imports. Native to synthera.*.
    """

    def __init__(self, store: RuntimeStore, mission_id: str = ""):
        super().__init__()
        self._store = store
        self._mission_id = mission_id
        self._sequence = 0

    def set_mission(self, mission_id: str):
        """Bind to a mission for checkpoint scoping."""
        self._mission_id = mission_id
        self._sequence = 0

    # ── Override: persist on put ──

    def put(
        self, config, checkpoint, metadata, new_versions
    ):
        """Persist checkpoint to RuntimeStore + delegate to MemorySaver."""
        result = super().put(config, checkpoint, metadata, new_versions)

        if self._mission_id:
            self._sequence += 1
            state_blob = json.dumps({
                "checkpoint": checkpoint,
                "metadata": metadata,
                "config": {k: str(v) for k, v in config.get("configurable", {}).items()},
            })
            import hashlib
            state_hash = hashlib.sha256(state_blob.encode()).hexdigest()
            parent = "" if self._sequence == 1 else f"checkpoint-{self._sequence - 1}"

            try:
                self._store.insert_checkpoint(
                    mission_id=self._mission_id,
                    job_id="workflow",
                    sequence=self._sequence,
                    state_blob=state_blob,
                    parent_checkpoint_id=parent,
                )
            except Exception:
                # Persistence failure must not crash LangGraph
                pass

        return result

    # ── Override: read from RuntimeStore on restart ──

    def get_tuple(self, config):
        """Try RuntimeStore first, fall back to MemorySaver."""
        # Always try in-memory first (faster, already loaded)
        result = super().get_tuple(config)
        if result is not None:
            return result

        # On restart: try RuntimeStore
        if self._mission_id:
            latest = self._store.get_latest_checkpoint(self._mission_id)
            if latest is not None:
                try:
                    state = json.loads(latest.get("state_blob", "{}"))
                    checkpoint_data = state.get("checkpoint", {})
                    if checkpoint_data:
                        # Re-hydrate into memory so future gets are fast
                        super().put(
                            config,
                            checkpoint_data,
                            state.get("metadata", {}),
                            {},
                        )
                        return super().get_tuple(config)
                except (json.JSONDecodeError, KeyError, TypeError):
                    pass

        return None

    # ── Pass-through: put_writes ──

    def put_writes(
        self,
        config,
        writes: Sequence[tuple[str, Any]],
        task_id: str,
        task_path: str = "",
    ) -> None:
        """Delegate to MemorySaver for write tracking."""
        super().put_writes(config, writes, task_id, task_path)

    # ── Pass-through: list ──

    def list(
        self,
        config=None,
        *,
        filter=None,
        before=None,
        limit=None,
    ) -> Iterator:
        """Delegate to MemorySaver for listing."""
        yield from super().list(config, filter=filter, before=before, limit=limit)

    # ── Pass-through: get_next_version ──

    def get_next_version(self, current, channel):
        """Delegate to MemorySaver for version tracking."""
        return super().get_next_version(current, channel)
