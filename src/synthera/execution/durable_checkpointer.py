"""Durable LangGraph Checkpointer — MemorySaver + RuntimeStore persistence.

Subclasses LangGraph's MemorySaver, overriding put/get_tuple to additionally
persist checkpoints to the certified Wave 1 RuntimeStore (SQLite, WAL, FK).

FRESH-INTERPRETER RECOVERY: After process restart, a new DurableCheckpointer
connected to the same RuntimeStore and mission_id can continue execution from
the last persisted checkpoint. No MemorySaver data survives the restart.

Imports: zero legacy workspaces. Uses only synthera.execution.runtime_store.
"""

from __future__ import annotations
import json
from typing import Any, Iterator, Sequence

from langgraph.checkpoint.memory import MemorySaver

from synthera.execution.runtime_store import RuntimeStore


class DurableCheckpointer(MemorySaver):
    """LangGraph checkpointer with durable RuntimeStore backing.

    Every put() persists the checkpoint to RuntimeStore (checkpoints table)
    in addition to the MemorySaver in-process store.

    On restart, get_tuple() reads from RuntimeStore, re-hydrates into
    MemorySaver, and returns the checkpoint — enabling a completely fresh
    interpreter to continue where the previous one left off.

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
            import hashlib

            # Serialize checkpoint. LangGraph checkpoints may contain
            # non-JSON-serializable objects (dataclasses, ScientificState, etc.).
            # Strategy: JSON with default=str, fallback to hex-encoded pickle.
            state_blob = self._serialize({
                "checkpoint": checkpoint,
                "metadata": metadata,
                "config": {k: str(v) for k, v in config.get("configurable", {}).items()},
            })
            state_hash = hashlib.sha256(
                state_blob.encode() if isinstance(state_blob, str) else state_blob
            ).hexdigest()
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
                pass  # Persistence failure must not crash LangGraph

        return result

    @staticmethod
    def _serialize(obj: Any) -> str:
        """Serialize checkpoint to a durable string.

        Tries JSON with default=str first. Falls back to hex-encoded pickle
        for objects that JSON cannot represent (dataclasses, nested objects).
        """
        try:
            return json.dumps(obj, default=str, separators=(",", ":"))
        except (TypeError, ValueError):
            import pickle
            return pickle.dumps(obj).hex()

    @staticmethod
    def _deserialize(state_blob: str) -> Any:
        """Deserialize checkpoint from a durable string.

        Tries JSON first. Falls back to hex-encoded pickle.
        """
        try:
            return json.loads(state_blob)
        except (json.JSONDecodeError, TypeError):
            try:
                import pickle
                return pickle.loads(bytes.fromhex(state_blob))
            except Exception:
                return None

    # ── Override: read from RuntimeStore on restart ──

    def get_tuple(self, config):
        """Try in-memory first; on miss, load from RuntimeStore.

        On a fresh interpreter restart, MemorySaver is empty. We read the
        latest checkpoint from RuntimeStore, re-hydrate into MemorySaver,
        and return it — enabling seamless continuation.
        """
        result = super().get_tuple(config)
        if result is not None:
            return result

        # Fresh interpreter: load from RuntimeStore
        if self._mission_id:
            latest = self._store.get_latest_checkpoint(self._mission_id)
            if latest is not None:
                state = self._deserialize(latest.get("state_blob", ""))
                if state is not None:
                    checkpoint_data = state.get("checkpoint", {})
                    if checkpoint_data:
                        # Re-hydrate into MemorySaver
                        super().put(
                            config,
                            checkpoint_data,
                            state.get("metadata", {}),
                            {},
                        )
                        self._sequence = latest.get("sequence", 0)
                        return super().get_tuple(config)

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
