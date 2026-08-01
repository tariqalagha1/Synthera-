"""
External Agent Registry — allowlisted agents with tenant/skill/permission mapping.

Agents must be EXPLICITLY approved before Synthera-2 will delegate to them.
This prevents unauthorized agents from being invoked, and ensures A2A agents
are never confused with MCP tools.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any
from uuid import uuid4
import threading


class AgentState(str, Enum):
    PENDING_APPROVAL = "pending"
    APPROVED = "approved"
    SUSPENDED = "suspended"
    REVOKED = "revoked"


class SkillPermission(str, Enum):
    """Permission level for a specific skill."""
    FULL = "full"
    READ_ONLY = "read_only"
    SEND_ONLY = "send_only"
    NONE = "none"


@dataclass
class AgentApproval:
    """Approval record for an external agent."""
    agent_id: str
    approved_by: str = ""
    approved_at: str = ""
    approved_skills: list[str] = field(default_factory=list)
    approved_tenants: list[str] = field(default_factory=list)
    skill_permissions: dict[str, SkillPermission] = field(default_factory=dict)
    max_delegation_depth: int = 2
    max_budget_per_month: float = 500.0
    requires_human_review_for: list[str] = field(default_factory=list)


@dataclass
class RegisteredAgent:
    """An external agent in the registry."""
    agent_id: str
    name: str
    url: str
    agent_card: dict[str, Any] = field(default_factory=dict)
    state: AgentState = AgentState.PENDING_APPROVAL
    approval: AgentApproval | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentDelegationPolicy:
    """Policy rules for delegating to external agents."""
    require_approval_for_new_agents: bool = True
    max_delegation_depth: int = 3
    max_concurrent_delegations: int = 5
    timeout_seconds: int = 300
    require_human_review_for_sensitive: bool = True
    quarantine_untrusted_output: bool = True


class AgentRegistry:
    """Central registry for all external A2A agents.

    Every delegation MUST go through this registry for authorization.
    No agent may be used without being approved here.
    """

    def __init__(self, policy: AgentDelegationPolicy | None = None):
        self.policy = policy or AgentDelegationPolicy()
        self._lock = threading.Lock()
        self._agents: dict[str, RegisteredAgent] = {}
        self._audit_log: list[dict] = []

    def register(self, agent_id: str, name: str, url: str,
                 agent_card: dict | None = None) -> RegisteredAgent:
        """Register a new agent — PENDING until approved."""
        with self._lock:
            agent = RegisteredAgent(
                agent_id=agent_id,
                name=name,
                url=url,
                agent_card=agent_card or {},
                state=AgentState.PENDING_APPROVAL,
            )
            self._agents[agent_id] = agent
            self._audit("agent_registered", agent_id)
            return agent

    def approve(self, agent_id: str, approval: AgentApproval) -> bool:
        """Approve an agent for delegation with specific constraints."""
        with self._lock:
            agent = self._agents.get(agent_id)
            if agent is None:
                return False
            agent.state = AgentState.APPROVED
            agent.approval = approval
            self._audit("agent_approved", agent_id,
                       {"skills": approval.approved_skills,
                        "tenants": approval.approved_tenants})
            return True

    def suspend(self, agent_id: str) -> bool:
        with self._lock:
            agent = self._agents.get(agent_id)
            if agent is None:
                return False
            agent.state = AgentState.SUSPENDED
            self._audit("agent_suspended", agent_id)
            return True

    def revoke(self, agent_id: str) -> bool:
        with self._lock:
            agent = self._agents.get(agent_id)
            if agent is None:
                return False
            agent.state = AgentState.REVOKED
            self._audit("agent_revoked", agent_id)
            return True

    def check_authorization(self, agent_id: str, tenant_id: str,
                            skill: str, delegation_depth: int = 0) -> dict:
        """Check if a delegation is authorized. Returns {allowed, reason, ...}."""
        agent = self._agents.get(agent_id)
        if agent is None:
            return {"allowed": False, "reason": "agent_not_found"}

        if agent.state != AgentState.APPROVED:
            return {"allowed": False, "reason": f"agent_{agent.state.value}"}

        if agent.approval is None:
            return {"allowed": False, "reason": "agent_not_approved"}

        if tenant_id not in agent.approval.approved_tenants:
            return {"allowed": False, "reason": "tenant_not_authorized"}

        if skill not in agent.approval.approved_skills:
            return {"allowed": False, "reason": "skill_not_permitted"}

        if delegation_depth > agent.approval.max_delegation_depth:
            return {"allowed": False, "reason": "delegation_depth_exceeded"}

        perm = agent.approval.skill_permissions.get(skill,
                                                     SkillPermission.FULL)
        return {"allowed": True, "agent": agent, "permission": perm.value}

    def get(self, agent_id: str) -> RegisteredAgent | None:
        return self._agents.get(agent_id)

    def list_approved(self) -> list[RegisteredAgent]:
        return [a for a in self._agents.values()
                if a.state == AgentState.APPROVED]

    def _audit(self, action: str, agent_id: str, detail: dict | None = None):
        from datetime import datetime, timezone
        self._audit_log.append({
            "action": action,
            "agent_id": agent_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "detail": detail or {},
        })

    def get_audit_trail(self) -> list[dict]:
        return list(self._audit_log)
