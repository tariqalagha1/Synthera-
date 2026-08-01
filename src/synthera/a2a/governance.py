"""
Synthera-2 A2A Governance — Shared Lifecycle for MCP + A2A Paths

Both MCP tool activity and A2A delegation route through the same:
  - Permissions (approved agents only, tool allowlists)
  - Audit trail (every delegation recorded in audit_journal)
  - Cancellation (tasks cancellable at any lifecycle stage)
  - Budgets (per-agent cost tracking, rate limiting)
  - Observability (metrics, status, health checks)

This ensures A2A is not a side channel — it's governed identically to local
and MCP execution.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4
import threading


class DelegationType(str, Enum):
    LOCAL = "local"
    MCP_TOOL = "mcp_tool"
    A2A_AGENT = "a2a_agent"


class DelegationStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMED_OUT = "timed_out"


@dataclass
class DelegationRecord:
    """Audit record for every delegation (MCP or A2A)."""
    delegation_id: str = field(default_factory=lambda: str(uuid4()))
    delegation_type: DelegationType = DelegationType.LOCAL
    target_id: str = ""           # MCP tool name or A2A agent ID
    target_url: str = ""          # A2A agent URL (empty for MCP)
    requirement: str = ""         # What was requested
    mission_id: str = ""          # Correlated Synthera-2 mission
    status: DelegationStatus = DelegationStatus.PENDING
    result_summary: str = ""
    error: str = ""
    cost: float = 0.0
    duration_ms: int = 0
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    completed_at: str = ""
    audit_hash: str = ""


class A2ABudgetTracker:
    """Tracks per-agent budgets and rate limits.

    Prevents runaway delegation costs and enforces:
      - Max concurrent delegations per agent
      - Max total cost per mission
      - Rate limiting per agent
    """

    def __init__(self, max_concurrent: int = 3, max_cost_per_mission: float = 50.0):
        self._lock = threading.Lock()
        self.max_concurrent = max_concurrent
        self.max_cost_per_mission = max_cost_per_mission
        self._agent_active: dict[str, int] = {}     # agent_id → active count
        self._mission_cost: dict[str, float] = {}   # mission_id → total cost
        self._agent_requests: dict[str, list[float]] = {}  # agent_id → timestamps

    def can_delegate(self, agent_id: str, mission_id: str,
                     estimated_cost: float = 0.0) -> tuple[bool, str]:
        """Check if delegation is allowed under current budgets.

        Returns (allowed, reason).
        """
        with self._lock:
            # Check concurrency
            active = self._agent_active.get(agent_id, 0)
            if active >= self.max_concurrent:
                return False, f"Agent {agent_id} at max concurrent ({self.max_concurrent})"

            # Check mission cost
            mission_total = self._mission_cost.get(mission_id, 0.0)
            if mission_total + estimated_cost > self.max_cost_per_mission:
                return False, (
                    f"Mission {mission_id[:8]} cost limit exceeded: "
                    f"${mission_total:.2f} + ${estimated_cost:.2f} > "
                    f"${self.max_cost_per_mission:.2f}"
                )

            # Check rate limit (10 requests per minute per agent)
            now = datetime.now(timezone.utc).timestamp()
            timestamps = self._agent_requests.get(agent_id, [])
            timestamps = [t for t in timestamps if now - t < 60]
            if len(timestamps) >= 10:
                return False, f"Agent {agent_id} rate limited (10/min)"

            return True, "ok"

    def record_start(self, agent_id: str, mission_id: str):
        with self._lock:
            self._agent_active[agent_id] = self._agent_active.get(agent_id, 0) + 1
            now = datetime.now(timezone.utc).timestamp()
            ts = self._agent_requests.get(agent_id, [])
            ts.append(now)
            self._agent_requests[agent_id] = ts

    def record_end(self, agent_id: str, mission_id: str, cost: float = 0.0):
        with self._lock:
            active = self._agent_active.get(agent_id, 0)
            if active > 0:
                self._agent_active[agent_id] = active - 1
            self._mission_cost[mission_id] = self._mission_cost.get(mission_id, 0.0) + cost

    def get_agent_status(self, agent_id: str) -> dict:
        with self._lock:
            now = datetime.now(timezone.utc).timestamp()
            ts = self._agent_requests.get(agent_id, [])
            recent = len([t for t in ts if now - t < 60])
            return {
                "active_delegations": self._agent_active.get(agent_id, 0),
                "requests_last_minute": recent,
                "max_concurrent": self.max_concurrent,
            }


class A2AGovernanceController:
    """Governs all A2A and MCP delegation through Synthera-2's lifecycle.

    Every A2A task send and MCP tool call flows through this controller for:
      - Permission check (agent approved? tool enabled?)
      - Budget check (within limits?)
      - Audit recording (delegation record + audit event)
      - Status tracking (pending → running → completed/failed/cancelled)
      - Cancellation (graceful shutdown of delegated work)
    """

    def __init__(self, budget_tracker: A2ABudgetTracker | None = None):
        self.budget_tracker = budget_tracker or A2ABudgetTracker()
        self._lock = threading.Lock()
        self._records: dict[str, DelegationRecord] = {}
        self._audit_log: list[dict] = []

    def authorize(self, delegation_type: DelegationType,
                  target_id: str, target_url: str,
                  requirement: str, mission_id: str,
                  estimated_cost: float = 0.0,
                  is_approved: bool = True,
                  ) -> tuple[DelegationRecord | None, str]:
        """Authorize a delegation before execution.

        Returns (record, error_message). Record is None if rejected.
        """
        # Permission check
        if not is_approved:
            return None, f"Target '{target_id}' is not approved for delegation"

        # Budget check
        allowed, reason = self.budget_tracker.can_delegate(
            target_id, mission_id, estimated_cost)
        if not allowed:
            return None, reason

        # Create record
        record = DelegationRecord(
            delegation_type=delegation_type,
            target_id=target_id,
            target_url=target_url,
            requirement=requirement,
            mission_id=mission_id,
            status=DelegationStatus.APPROVED,
        )

        with self._lock:
            self._records[record.delegation_id] = record
            self._audit_log.append({
                "event": "delegation_authorized",
                "delegation_id": record.delegation_id,
                "type": delegation_type.value,
                "target": target_id,
                "mission_id": mission_id,
                "timestamp": record.created_at,
            })

        self.budget_tracker.record_start(target_id, mission_id)
        return record, ""

    def mark_running(self, delegation_id: str):
        with self._lock:
            rec = self._records.get(delegation_id)
            if rec:
                rec.status = DelegationStatus.RUNNING

    def mark_completed(self, delegation_id: str, result: str = "",
                       cost: float = 0.0, duration_ms: int = 0):
        with self._lock:
            rec = self._records.get(delegation_id)
            if rec:
                rec.status = DelegationStatus.COMPLETED
                rec.result_summary = result
                rec.cost = cost
                rec.duration_ms = duration_ms
                rec.completed_at = datetime.now(timezone.utc).isoformat()
                self.budget_tracker.record_end(rec.target_id, rec.mission_id, cost)
                self._audit_log.append({
                    "event": "delegation_completed",
                    "delegation_id": delegation_id,
                    "status": "completed",
                    "cost": cost,
                    "timestamp": rec.completed_at,
                })

    def mark_failed(self, delegation_id: str, error: str = "",
                    cost: float = 0.0):
        with self._lock:
            rec = self._records.get(delegation_id)
            if rec:
                rec.status = DelegationStatus.FAILED
                rec.error = error
                rec.cost = cost
                rec.completed_at = datetime.now(timezone.utc).isoformat()
                self.budget_tracker.record_end(rec.target_id, rec.mission_id, cost)
                self._audit_log.append({
                    "event": "delegation_failed",
                    "delegation_id": delegation_id,
                    "error": error,
                    "timestamp": rec.completed_at,
                })

    def cancel(self, delegation_id: str) -> bool:
        with self._lock:
            rec = self._records.get(delegation_id)
            if rec and rec.status in (DelegationStatus.APPROVED,
                                       DelegationStatus.RUNNING,
                                       DelegationStatus.PENDING):
                rec.status = DelegationStatus.CANCELLED
                rec.completed_at = datetime.now(timezone.utc).isoformat()
                self.budget_tracker.record_end(rec.target_id, rec.mission_id)
                self._audit_log.append({
                    "event": "delegation_cancelled",
                    "delegation_id": delegation_id,
                    "timestamp": rec.completed_at,
                })
                return True
        return False

    def get_record(self, delegation_id: str) -> DelegationRecord | None:
        with self._lock:
            return self._records.get(delegation_id)

    def get_mission_delegations(self, mission_id: str) -> list[DelegationRecord]:
        with self._lock:
            return [r for r in self._records.values()
                    if r.mission_id == mission_id]

    def get_audit_trail(self) -> list[dict]:
        with self._lock:
            return list(self._audit_log)

    def get_status_summary(self) -> dict:
        with self._lock:
            by_type = {}
            by_status = {}
            for rec in self._records.values():
                t = rec.delegation_type.value
                s = rec.status.value
                by_type[t] = by_type.get(t, 0) + 1
                by_status[s] = by_status.get(s, 0) + 1
            return {
                "total_delegations": len(self._records),
                "by_type": by_type,
                "by_status": by_status,
                "agent_statuses": {
                    aid: self.budget_tracker.get_agent_status(aid)
                    for aid in set(r.target_id for r in self._records.values())
                },
            }
