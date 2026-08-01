"""
Tracing — distributed trace context for all interoperability activity.

Every protocol call (A2A task, MCP tool, REST request) carries a trace
context for end-to-end observability across the interoperability plane.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4


@dataclass
class TraceContext:
    """Distributed trace context propagated across protocol boundaries."""
    trace_id: str = field(default_factory=lambda: str(uuid4()))
    span_id: str = field(default_factory=lambda: str(uuid4()))
    parent_span_id: str = ""
    origin: str = ""          # "a2a", "mcp", "rest", "internal"
    tenant_id: str = ""
    correlation_id: str = ""


@dataclass
class TraceSpan:
    """A single trace span — a unit of work in the interoperability plane."""
    name: str
    span_id: str = field(default_factory=lambda: str(uuid4()))
    trace_id: str = ""
    parent_span_id: str = ""
    start_time: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    end_time: str = ""
    duration_ms: int = 0
    status: str = "ok"
    attributes: dict[str, Any] = field(default_factory=dict)
    events: list[dict] = field(default_factory=list)


class ObservabilityManager:
    """Manages distributed tracing across the interoperability plane."""

    def __init__(self):
        self._spans: list[TraceSpan] = []
        self._metrics: dict[str, int] = {}

    def start_span(self, name: str, context: TraceContext | None = None) -> TraceSpan:
        """Start a new trace span."""
        span = TraceSpan(
            name=name,
            trace_id=context.trace_id if context else str(uuid4()),
            parent_span_id=context.span_id if context else "",
        )
        self._spans.append(span)
        self._metrics[f"span.{name}.count"] = self._metrics.get(
            f"span.{name}.count", 0) + 1
        return span

    def end_span(self, span: TraceSpan, status: str = "ok"):
        span.end_time = datetime.now(timezone.utc).isoformat()
        span.status = status
        try:
            start = datetime.fromisoformat(span.start_time)
            end = datetime.fromisoformat(span.end_time)
            span.duration_ms = int((end - start).total_seconds() * 1000)
        except Exception:
            pass

    def record_event(self, span: TraceSpan, event_name: str,
                     attributes: dict | None = None):
        span.events.append({
            "name": event_name,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "attributes": attributes or {},
        })

    def get_spans(self) -> list[TraceSpan]:
        return list(self._spans)

    def get_metrics(self) -> dict[str, int]:
        return dict(self._metrics)
