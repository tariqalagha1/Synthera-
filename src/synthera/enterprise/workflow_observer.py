"""Workflow Observer — progress visibility for long-running discovery workflows.

Provides structured progress events that can be consumed by UIs, logs,
or streaming APIs. Replaces the black-box app.invoke() experience with
real-time visibility into stage transitions, domain execution, gate
evaluations, and decisions.

No architecture redesign. No schema modifications. No control plane changes.
"""

from __future__ import annotations
from datetime import datetime, timezone
from typing import Any, Callable, Protocol

from synthera.state.schema import LifecycleStage, GateResult, DecisionType


# ── Event types emitted by the observer ──

class ObserverEvent:
    """Base event emitted by the workflow observer."""

    def __init__(self, event_type: str, workflow_id: str):
        self.event_type = event_type
        self.workflow_id = workflow_id
        self.timestamp = datetime.now(timezone.utc).isoformat()

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_type": self.event_type,
            "workflow_id": self.workflow_id,
            "timestamp": self.timestamp,
        }


class WorkflowStartedEvent(ObserverEvent):
    """Emitted when a workflow begins execution."""

    def __init__(self, workflow_id: str, mission_type: str, drug_name: str,
                 disease_name: str, total_stages: int = 15):
        super().__init__("workflow.started", workflow_id)
        self.mission_type = mission_type
        self.drug_name = drug_name
        self.disease_name = disease_name
        self.total_stages = total_stages

    def to_dict(self) -> dict[str, Any]:
        d = super().to_dict()
        d.update({
            "mission_type": self.mission_type,
            "drug_name": self.drug_name,
            "disease_name": self.disease_name,
            "total_stages": self.total_stages,
        })
        return d


class StageEnterEvent(ObserverEvent):
    """Emitted when the workflow enters a new lifecycle stage."""

    def __init__(self, workflow_id: str, stage: LifecycleStage, stage_index: int,
                 total_stages: int):
        super().__init__("stage.enter", workflow_id)
        self.stage = stage
        self.stage_index = stage_index
        self.total_stages = total_stages
        self.progress_pct = round((stage_index / total_stages) * 100, 1)

    def to_dict(self) -> dict[str, Any]:
        d = super().to_dict()
        d.update({
            "stage": self.stage.value,
            "stage_index": self.stage_index,
            "total_stages": self.total_stages,
            "progress_pct": self.progress_pct,
        })
        return d


class StageExitEvent(ObserverEvent):
    """Emitted when the workflow exits a lifecycle stage."""

    def __init__(self, workflow_id: str, stage: LifecycleStage, duration_ms: float,
                 gate_results: dict[str, str] | None = None):
        super().__init__("stage.exit", workflow_id)
        self.stage = stage
        self.duration_ms = duration_ms
        self.gate_results = gate_results or {}

    def to_dict(self) -> dict[str, Any]:
        d = super().to_dict()
        d.update({
            "stage": self.stage.value,
            "duration_ms": self.duration_ms,
            "gate_results": self.gate_results,
        })
        return d


class DomainStartEvent(ObserverEvent):
    """Emitted when a discovery domain begins executing."""

    def __init__(self, workflow_id: str, domain: str, domain_index: int,
                 total_domains: int, stage: LifecycleStage):
        super().__init__("domain.start", workflow_id)
        self.domain = domain
        self.domain_index = domain_index
        self.total_domains = total_domains
        self.stage = stage

    def to_dict(self) -> dict[str, Any]:
        d = super().to_dict()
        d.update({
            "domain": self.domain,
            "domain_index": self.domain_index,
            "total_domains": self.total_domains,
            "stage": self.stage.value,
        })
        return d


class DomainCompleteEvent(ObserverEvent):
    """Emitted when a discovery domain finishes executing."""

    def __init__(self, workflow_id: str, domain: str, duration_ms: float,
                 artifacts_produced: int, confidence: float,
                 status: str = "COMPLETE"):
        super().__init__("domain.complete", workflow_id)
        self.domain = domain
        self.duration_ms = duration_ms
        self.artifacts_produced = artifacts_produced
        self.confidence = confidence
        self.status = status

    def to_dict(self) -> dict[str, Any]:
        d = super().to_dict()
        d.update({
            "domain": self.domain,
            "duration_ms": self.duration_ms,
            "artifacts_produced": self.artifacts_produced,
            "confidence": self.confidence,
            "status": self.status,
        })
        return d


class GateEvaluationEvent(ObserverEvent):
    """Emitted when a quality gate is evaluated."""

    def __init__(self, workflow_id: str, gate_id: str, result: GateResult,
                 score: float, detail: str, stage: LifecycleStage):
        super().__init__("gate.evaluation", workflow_id)
        self.gate_id = gate_id
        self.result = result
        self.score = score
        self.detail = detail
        self.stage = stage

    def to_dict(self) -> dict[str, Any]:
        d = super().to_dict()
        d.update({
            "gate_id": self.gate_id,
            "result": self.result.value,
            "score": self.score,
            "detail": self.detail,
            "stage": self.stage.value,
        })
        return d


class DecisionEvent(ObserverEvent):
    """Emitted when a routing decision is made."""

    def __init__(self, workflow_id: str, decision: str, next_stage: str | None,
                 reason: str):
        super().__init__("decision", workflow_id)
        self.decision = decision
        self.next_stage = next_stage
        self.reason = reason

    def to_dict(self) -> dict[str, Any]:
        d = super().to_dict()
        d.update({
            "decision": self.decision,
            "next_stage": self.next_stage,
            "reason": self.reason,
        })
        return d


class WorkflowCompleteEvent(ObserverEvent):
    """Emitted when a workflow finishes execution."""

    def __init__(self, workflow_id: str, final_stage: LifecycleStage,
                 total_duration_ms: float, candidates_discovered: int,
                 top_confidence: float):
        super().__init__("workflow.complete", workflow_id)
        self.final_stage = final_stage
        self.total_duration_ms = total_duration_ms
        self.candidates_discovered = candidates_discovered
        self.top_confidence = top_confidence

    def to_dict(self) -> dict[str, Any]:
        d = super().to_dict()
        d.update({
            "final_stage": self.final_stage.value,
            "total_duration_ms": self.total_duration_ms,
            "candidates_discovered": self.candidates_discovered,
            "top_confidence": self.top_confidence,
        })
        return d


# ── Observer protocol ──

class ProgressListener(Protocol):
    """Protocol for objects that receive workflow progress events."""

    def on_event(self, event: ObserverEvent) -> None: ...


# ── Workflow Observer ──

class WorkflowObserver:
    """Observable progress stream for workflow execution.

    Manages listeners and emits structured events at every lifecycle stage,
    domain execution, gate evaluation, and routing decision.

    Usage:
        observer = WorkflowObserver()
        observer.add_listener(console_reporter)
        observer.add_listener(logfile_reporter)

        # In workflow nodes:
        observer.emit(StageEnterEvent(wf_id, stage, idx, total))
    """

    def __init__(self):
        self._listeners: list[ProgressListener] = []
        self._event_log: list[ObserverEvent] = []
        self._start_time: dict[str, float] = {}
        self._stage_start: dict[str, float] = {}
        self._domain_start: dict[str, float] = {}

    # ── Listener management ──

    def add_listener(self, listener: ProgressListener) -> None:
        """Register a listener to receive all progress events."""
        self._listeners.append(listener)

    def remove_listener(self, listener: ProgressListener) -> None:
        """Remove a previously registered listener."""
        if listener in self._listeners:
            self._listeners.remove(listener)

    def clear_listeners(self) -> None:
        """Remove all listeners."""
        self._listeners.clear()

    # ── Event emission ──

    def emit(self, event: ObserverEvent) -> None:
        """Emit an event to all registered listeners."""
        self._event_log.append(event)
        for listener in self._listeners:
            try:
                listener.on_event(event)
            except Exception:
                pass  # Listener errors must not crash the workflow

    # ── Convenience emitters (called from workflow nodes) ──

    def workflow_started(self, workflow_id: str, mission_type: str,
                         drug_name: str, disease_name: str) -> None:
        import time
        self._start_time[workflow_id] = time.time()
        self.emit(WorkflowStartedEvent(
            workflow_id, mission_type, drug_name, disease_name,
        ))

    def stage_enter(self, workflow_id: str, stage: LifecycleStage,
                    stage_index: int, total_stages: int) -> None:
        import time
        self._stage_start[stage.value] = time.time()
        self.emit(StageEnterEvent(workflow_id, stage, stage_index, total_stages))

    def stage_exit(self, workflow_id: str, stage: LifecycleStage,
                   gate_results: dict[str, str] | None = None) -> None:
        import time
        start = self._stage_start.get(stage.value, time.time())
        duration_ms = (time.time() - start) * 1000
        self.emit(StageExitEvent(workflow_id, stage, duration_ms, gate_results))

    def domain_start(self, workflow_id: str, domain: str, domain_index: int,
                     total_domains: int, stage: LifecycleStage) -> None:
        import time
        self._domain_start[domain] = time.time()
        self.emit(DomainStartEvent(
            workflow_id, domain, domain_index, total_domains, stage,
        ))

    def domain_complete(self, workflow_id: str, domain: str,
                        artifacts_produced: int, confidence: float,
                        status: str = "COMPLETE") -> None:
        import time
        start = self._domain_start.get(domain, time.time())
        duration_ms = (time.time() - start) * 1000
        self.emit(DomainCompleteEvent(
            workflow_id, domain, duration_ms, artifacts_produced, confidence, status,
        ))

    def gate_evaluation(self, workflow_id: str, gate_id: str, result: GateResult,
                        score: float, detail: str, stage: LifecycleStage) -> None:
        self.emit(GateEvaluationEvent(
            workflow_id, gate_id, result, score, detail, stage,
        ))

    def decision(self, workflow_id: str, decision: str, next_stage: str | None,
                 reason: str) -> None:
        self.emit(DecisionEvent(workflow_id, decision, next_stage, reason))

    def workflow_complete(self, workflow_id: str, final_stage: LifecycleStage,
                          candidates_discovered: int, top_confidence: float) -> None:
        import time
        start = self._start_time.get(workflow_id, time.time())
        duration_ms = (time.time() - start) * 1000
        self.emit(WorkflowCompleteEvent(
            workflow_id, final_stage, duration_ms,
            candidates_discovered, top_confidence,
        ))

    # ── Query methods ──

    def get_event_log(self) -> list[ObserverEvent]:
        """Get the full event log for this observer."""
        return list(self._event_log)

    def get_progress_summary(self, workflow_id: str) -> dict[str, Any]:
        """Get a progress summary for the given workflow."""
        events = [e for e in self._event_log if e.workflow_id == workflow_id]
        stages_completed = [e for e in events if e.event_type == "stage.exit"]
        domains_completed = [e for e in events if e.event_type == "domain.complete"]
        gates_evaluated = [e for e in events if e.event_type == "gate.evaluation"]

        return {
            "workflow_id": workflow_id,
            "events_total": len(events),
            "stages_completed": len(stages_completed),
            "domains_completed": len(domains_completed),
            "gates_evaluated": len(gates_evaluated),
            "last_event": events[-1].to_dict() if events else None,
        }


# ── Built-in listeners ──

class ConsoleProgressListener:
    """Prints workflow progress to stdout in a human-readable format."""

    def on_event(self, event: ObserverEvent) -> None:
        if event.event_type == "workflow.started":
            e = event  # type: WorkflowStartedEvent  # noqa: F821
            print(f"\n{'='*60}")
            print(f"SYNTHERA WORKFLOW: {e.workflow_id}")
            print(f"Mission: {e.mission_type}")
            print(f"Target: {e.drug_name} → {e.disease_name}")
            print(f"{'='*60}")

        elif event.event_type == "stage.enter":
            e = event  # type: StageEnterEvent  # noqa: F821
            bar = "█" * (e.stage_index) + "░" * (e.total_stages - e.stage_index)
            print(f"\n[{bar}] {e.progress_pct:.0f}%  {e.stage.value}")

        elif event.event_type == "domain.start":
            e = event  # type: DomainStartEvent  # noqa: F821
            print(f"  ├─ {e.domain:20s} ⏳ starting... ({e.domain_index}/{e.total_domains})")

        elif event.event_type == "domain.complete":
            e = event  # type: DomainCompleteEvent  # noqa: F821
            icon = "✅" if e.status == "COMPLETE" else "⚠️"
            print(f"  ├─ {e.domain:20s} {icon} {e.artifacts_produced} artifacts "
                  f"in {e.duration_ms/1000:.1f}s  (confidence: {e.confidence:.2f})")

        elif event.event_type == "gate.evaluation":
            e = event  # type: GateEvaluationEvent  # noqa: F821
            icon = "✅" if e.result.value == "PASS" else "❌"
            print(f"  ├─ {e.gate_id}: {icon} {e.result.value} (score: {e.score:.2f})")

        elif event.event_type == "decision":
            e = event  # type: DecisionEvent  # noqa: F821
            print(f"  └─ Decision: {e.decision} → {e.next_stage}")

        elif event.event_type == "workflow.complete":
            e = event  # type: WorkflowCompleteEvent  # noqa: F821
            print(f"\n{'='*60}")
            print(f"WORKFLOW COMPLETE: {e.final_stage.value}")
            print(f"Duration: {e.total_duration_ms/1000:.1f}s")
            print(f"Candidates: {e.candidates_discovered}")
            print(f"Top confidence: {e.top_confidence:.2f}")
            print(f"{'='*60}\n")


class SilentListener:
    """No-op listener for when progress output should be suppressed."""

    def on_event(self, event: ObserverEvent) -> None:
        pass


# ── Global observer instance ──

_default_observer: WorkflowObserver | None = None


def get_observer() -> WorkflowObserver:
    """Get the global workflow observer (creates with ConsoleProgressListener by default)."""
    global _default_observer
    if _default_observer is None:
        _default_observer = WorkflowObserver()
        _default_observer.add_listener(ConsoleProgressListener())
    return _default_observer


def set_observer(observer: WorkflowObserver) -> None:
    """Replace the global workflow observer."""
    global _default_observer
    _default_observer = observer
