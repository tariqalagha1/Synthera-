"""Phase 1: Chain Budget Tracker — Atomic Reservation and Enforcement.

Tracks separately (DECISION 2):
- max_requests_per_hypothesis (default 12)
- max_children_per_finding (default 3)
- max_hypotheses_per_branch (default 8)
- max_dispatches_per_branch (default 6)
- max_total_hypotheses (default 40)
- max_total_dispatches (default 24)
- max_parallel_dispatches (default 3)
- max_exact_operation_repeats (default 1)
- max_distinct_operations_per_subject (default 5)
- max_runtime_minutes (default 60)

Also tracks: external requests, model calls, agent tasks, compute jobs,
elapsed runtime, estimated monetary cost.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from threading import Lock
from typing import Any


class TerminationReason(str, Enum):
    """Reasons a budget check may fail."""
    NONE = ""
    DEPTH_LIMIT_REACHED = "DEPTH_LIMIT_REACHED"
    HYPOTHESIS_BUDGET_EXHAUSTED = "HYPOTHESIS_BUDGET_EXHAUSTED"
    BRANCH_BUDGET_EXHAUSTED = "BRANCH_BUDGET_EXHAUSTED"
    MISSION_BUDGET_EXHAUSTED = "MISSION_BUDGET_EXHAUSTED"
    RUNTIME_EXCEEDED = "RUNTIME_EXCEEDED"
    CHILDREN_PER_FINDING_EXCEEDED = "CHILDREN_PER_FINDING_EXCEEDED"
    REQUESTS_PER_HYPOTHESIS_EXCEEDED = "REQUESTS_PER_HYPOTHESIS_EXCEEDED"
    PARALLEL_DISPATCH_LIMIT = "PARALLEL_DISPATCH_LIMIT"


@dataclass
class BudgetConfig:
    """Configurable budget defaults (DECISION 2)."""
    max_requests_per_hypothesis: int = 12
    max_children_per_finding: int = 3
    max_hypotheses_per_branch: int = 8
    max_dispatches_per_branch: int = 6
    max_total_hypotheses: int = 40
    max_total_dispatches: int = 24
    max_parallel_dispatches: int = 3
    max_exact_operation_repeats: int = 1
    max_distinct_operations_per_subject: int = 5
    max_runtime_minutes: int = 60

    def to_dict(self) -> dict:
        return {
            "max_requests_per_hypothesis": self.max_requests_per_hypothesis,
            "max_children_per_finding": self.max_children_per_finding,
            "max_hypotheses_per_branch": self.max_hypotheses_per_branch,
            "max_dispatches_per_branch": self.max_dispatches_per_branch,
            "max_total_hypotheses": self.max_total_hypotheses,
            "max_total_dispatches": self.max_total_dispatches,
            "max_parallel_dispatches": self.max_parallel_dispatches,
            "max_exact_operation_repeats": self.max_exact_operation_repeats,
            "max_distinct_operations_per_subject": self.max_distinct_operations_per_subject,
            "max_runtime_minutes": self.max_runtime_minutes,
        }


@dataclass
class ChainBudgetTracker:
    """Tracks and enforces budget across findings, branches, and missions.

    Atomic reservation via threading.Lock ensures concurrent dispatch
    safety (DECISION 4).
    """

    config: BudgetConfig = field(default_factory=BudgetConfig)
    max_depth: int = 4

    # Counters
    _lock: Lock = field(default_factory=Lock)
    _start_time: datetime | None = None

    # Per-hypothesis
    _hypothesis_requests: dict[str, int] = field(default_factory=dict)

    # Per-finding
    _finding_children: dict[str, int] = field(default_factory=dict)

    # Per-branch
    _branch_hypotheses: dict[str, int] = field(default_factory=dict)
    _branch_dispatches: dict[str, int] = field(default_factory=dict)

    # Per-mission
    _total_hypotheses: int = 0
    _total_dispatches: int = 0
    _active_dispatches: int = 0

    # Metrics
    _external_requests: int = 0
    _model_calls: int = 0
    _agent_tasks: int = 0
    _compute_jobs: int = 0
    _estimated_cost: float = 0.0

    # Termination
    _termination_reason: str = ""
    _budget_exhausted: bool = False

    def __post_init__(self):
        self._start_time = datetime.now(timezone.utc)

    # ── Depth check ──

    def check_depth(self, current_depth: int) -> tuple[bool, str]:
        """Check whether a dispatch is allowed at this depth.

        Depth 4 findings may exist but cannot dispatch children
        unless override authorized.
        """
        if current_depth >= self.max_depth:
            return False, TerminationReason.DEPTH_LIMIT_REACHED.value
        return True, ""

    # ── Parallel dispatch ──

    def reserve_parallel_slot(self) -> tuple[bool, str]:
        """Atomically reserve a parallel dispatch slot."""
        with self._lock:
            if self._active_dispatches >= self.config.max_parallel_dispatches:
                return False, TerminationReason.PARALLEL_DISPATCH_LIMIT.value
            self._active_dispatches += 1
        return True, ""

    def release_parallel_slot(self):
        """Release a parallel dispatch slot."""
        with self._lock:
            if self._active_dispatches > 0:
                self._active_dispatches -= 1

    # ── Per-finding children ──

    def check_children_per_finding(self, finding_id: str) -> tuple[bool, str]:
        """Check and reserve a child slot for a finding."""
        with self._lock:
            current = self._finding_children.get(finding_id, 0)
            if current >= self.config.max_children_per_finding:
                return False, TerminationReason.CHILDREN_PER_FINDING_EXCEEDED.value
            self._finding_children[finding_id] = current + 1
        return True, ""

    # ── Per-branch ──

    def check_branch_hypotheses(self, branch_id: str) -> tuple[bool, str]:
        """Check branch hypothesis count."""
        with self._lock:
            current = self._branch_hypotheses.get(branch_id, 0)
            if current >= self.config.max_hypotheses_per_branch:
                return False, TerminationReason.BRANCH_BUDGET_EXHAUSTED.value
            self._branch_hypotheses[branch_id] = current + 1
        return True, ""

    def check_branch_dispatches(self, branch_id: str) -> tuple[bool, str]:
        """Check branch dispatch count."""
        with self._lock:
            current = self._branch_dispatches.get(branch_id, 0)
            if current >= self.config.max_dispatches_per_branch:
                return False, TerminationReason.BRANCH_BUDGET_EXHAUSTED.value
            self._branch_dispatches[branch_id] = current + 1
        return True, ""

    # ── Mission-level ──

    def check_mission_hypotheses(self) -> tuple[bool, str]:
        """Check and reserve a mission hypothesis slot."""
        with self._lock:
            if self._total_hypotheses >= self.config.max_total_hypotheses:
                return False, TerminationReason.MISSION_BUDGET_EXHAUSTED.value
            self._total_hypotheses += 1
        return True, ""

    def check_mission_dispatches(self) -> tuple[bool, str]:
        """Check and reserve a mission dispatch slot."""
        with self._lock:
            if self._total_dispatches >= self.config.max_total_dispatches:
                return False, TerminationReason.MISSION_BUDGET_EXHAUSTED.value
            self._total_dispatches += 1
        return True, ""

    # ── Runtime ──

    def check_runtime(self) -> tuple[bool, str]:
        """Check if runtime budget is exceeded."""
        if self._start_time is None:
            return True, ""
        elapsed = (datetime.now(timezone.utc) - self._start_time).total_seconds() / 60.0
        if elapsed > self.config.max_runtime_minutes:
            return False, TerminationReason.RUNTIME_EXCEEDED.value
        return True, ""

    # ── Metric tracking ──

    def record_metrics(
        self,
        external_requests: int = 0,
        model_calls: int = 0,
        agent_tasks: int = 0,
        compute_jobs: int = 0,
        estimated_cost: float = 0.0,
    ):
        """Record resource usage from an engine dispatch."""
        with self._lock:
            self._external_requests += external_requests
            self._model_calls += model_calls
            self._agent_tasks += agent_tasks
            self._compute_jobs += compute_jobs
            self._estimated_cost += estimated_cost

    # ── Termination ──

    def mark_terminated(self, reason: str):
        """Mark the budget as exhausted with a reason."""
        with self._lock:
            self._budget_exhausted = True
            self._termination_reason = reason

    @property
    def is_exhausted(self) -> bool:
        return self._budget_exhausted

    @property
    def termination_reason(self) -> str:
        return self._termination_reason

    @property
    def elapsed_minutes(self) -> float:
        if self._start_time is None:
            return 0.0
        return (datetime.now(timezone.utc) - self._start_time).total_seconds() / 60.0

    # ── Full budget check (called before dispatch) ──

    def pre_dispatch_check(
        self,
        depth: int,
        finding_id: str,
        branch_id: str,
        hypothesis_id: str,
    ) -> tuple[bool, str]:
        """Run all budget checks atomically before dispatch.

        Returns:
            (allowed, reason) — if allowed is False, dispatch must be rejected.
        """
        with self._lock:
            # Depth
            ok, reason = self.check_depth_within_lock(depth)
            if not ok:
                return False, reason

            # Runtime
            ok, reason = self.check_runtime()
            if not ok:
                return False, reason

            # Mission dispatches
            if self._total_dispatches >= self.config.max_total_dispatches:
                return False, TerminationReason.MISSION_BUDGET_EXHAUSTED.value
            self._total_dispatches += 1

            # Branch dispatches
            current_bd = self._branch_dispatches.get(branch_id, 0)
            if current_bd >= self.config.max_dispatches_per_branch:
                self._total_dispatches -= 1  # rollback
                return False, TerminationReason.BRANCH_BUDGET_EXHAUSTED.value
            self._branch_dispatches[branch_id] = current_bd + 1

            # Parallel slot
            if self._active_dispatches >= self.config.max_parallel_dispatches:
                self._total_dispatches -= 1
                self._branch_dispatches[branch_id] = current_bd
                return False, TerminationReason.PARALLEL_DISPATCH_LIMIT.value
            self._active_dispatches += 1

        return True, ""

    def check_depth_within_lock(self, depth: int) -> tuple[bool, str]:
        """Depth check (caller must hold lock)."""
        if depth >= self.max_depth:
            return False, TerminationReason.DEPTH_LIMIT_REACHED.value
        return True, ""

    # ── Reporting ──

    def get_report(self) -> dict:
        """Return current budget state."""
        return {
            "config": self.config.to_dict(),
            "max_depth": self.max_depth,
            "total_hypotheses": self._total_hypotheses,
            "total_dispatches": self._total_dispatches,
            "active_dispatches": self._active_dispatches,
            "branch_hypotheses": dict(self._branch_hypotheses),
            "branch_dispatches": dict(self._branch_dispatches),
            "finding_children": dict(self._finding_children),
            "external_requests": self._external_requests,
            "model_calls": self._model_calls,
            "agent_tasks": self._agent_tasks,
            "compute_jobs": self._compute_jobs,
            "estimated_cost_usd": self._estimated_cost,
            "elapsed_minutes": self.elapsed_minutes,
            "budget_exhausted": self._budget_exhausted,
            "termination_reason": self._termination_reason,
        }
