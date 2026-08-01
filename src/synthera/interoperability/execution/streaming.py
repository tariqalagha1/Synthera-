"""
Streaming — SSE transport for mission event streaming.

Exposes mission lifecycle events as Server-Sent Events so external
A2A agents and UIs can receive real-time status updates.
"""

from __future__ import annotations
from collections import deque
from typing import Any, Callable
import json
import threading
import time


class StreamingEvent:
    """A single streaming event."""
    def __init__(self, event_type: str, data: dict,
                 event_id: str = ""):
        self.event_type = event_type
        self.data = data
        self.event_id = event_id

    def to_sse(self) -> str:
        """Format as SSE text."""
        lines = []
        if self.event_type:
            lines.append(f"event: {self.event_type}")
        if self.event_id:
            lines.append(f"id: {self.event_id}")
        lines.append(f"data: {json.dumps(self.data)}")
        lines.append("")  # SSE terminator
        return "\n".join(lines)


class StreamingManager:
    """Manages streaming of mission events to subscribers."""

    def __init__(self, max_events: int = 1000):
        self._lock = threading.Lock()
        self._subscribers: dict[str, list[Callable[[StreamingEvent], None]]] = {}
        self._event_history: deque[StreamingEvent] = deque(maxlen=max_events)

    def subscribe(self, mission_id: str,
                  callback: Callable[[StreamingEvent], None]) -> bool:
        """Subscribe to events for a mission. Returns False if mission unknown."""
        with self._lock:
            if mission_id not in self._subscribers:
                return False
            self._subscribers[mission_id].append(callback)
            return True

    def register_mission(self, mission_id: str):
        """Register a mission for streaming."""
        with self._lock:
            if mission_id not in self._subscribers:
                self._subscribers[mission_id] = []

    def unregister_mission(self, mission_id: str):
        """Remove all subscribers for a mission."""
        with self._lock:
            self._subscribers.pop(mission_id, None)

    def publish(self, mission_id: str, event_type: str, data: dict):
        """Publish an event to all subscribers of a mission."""
        event = StreamingEvent(event_type, data)
        self._event_history.append(event)

        with self._lock:
            subscribers = list(self._subscribers.get(mission_id, []))
        for callback in subscribers:
            try:
                callback(event)
            except Exception:
                pass

    def get_events_since(self, event_id: str = "") -> list[StreamingEvent]:
        """Get events since a given event ID (for reconnect)."""
        if not event_id:
            return list(self._event_history)
        found = False
        result = []
        for evt in self._event_history:
            if found:
                result.append(evt)
            elif evt.event_id == event_id:
                found = True
        return result
