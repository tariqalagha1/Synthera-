"""
A2A Client — delegates tasks to approved external A2A agents.

Synthera-2 may delegate only when:
  1. The capability is unavailable locally or policy-authorized externally
  2. The agent is approved (allowlisted)
  3. The tenant is authorized
  4. The skill is permitted
  5. Delegation depth and budget allow it

Remote output is untrusted evidence and must pass Synthera validation,
provenance, contradiction, and quality gates.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any
from uuid import uuid4
import threading


class AgentState(str, Enum):
    APPROVED = "approved"
    SUSPENDED = "suspended"
    REVOKED = "revoked"
    PENDING = "pending"


class DelegationDecision(str, Enum):
    ALLOWED = "allowed"
    REJECTED_AGENT_NOT_APPROVED = "rejected_agent_not_approved"
    REJECTED_TENANT_NOT_AUTHORIZED = "rejected_tenant_not_authorized"
    REJECTED_SKILL_NOT_PERMITTED = "rejected_skill_not_permitted"
    REJECTED_DEPTH_EXCEEDED = "rejected_depth_exceeded"
    REJECTED_BUDGET_EXCEEDED = "rejected_budget_exceeded"


@dataclass
class ApprovedAgent:
    """An external A2A agent approved for delegation."""
    agent_id: str
    name: str
    url: str
    state: AgentState = AgentState.APPROVED
    skills: list[str] = field(default_factory=list)
    authorized_tenants: list[str] = field(default_factory=list)
    max_budget_per_call: float = 10.0
    trust_tier: str = "untrusted"
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class DelegationResult:
    """Result of delegating a task to an external A2A agent."""
    decision: DelegationDecision
    agent_id: str = ""
    task_id: str = ""
    result: dict[str, Any] | None = None
    error: str = ""
    is_untrusted_evidence: bool = True


class ExternalAgentRegistry:
    """Allowlisted registry of external A2A agents.

    Agents must be explicitly approved with tenant and skill constraints.
    No agent may be used without being in this registry.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._agents: dict[str, ApprovedAgent] = {}

    def approve(self, agent: ApprovedAgent) -> bool:
        with self._lock:
            if agent.agent_id in self._agents:
                return False
            self._agents[agent.agent_id] = agent
            return True

    def revoke(self, agent_id: str) -> bool:
        with self._lock:
            agent = self._agents.get(agent_id)
            if agent is None:
                return False
            agent.state = AgentState.REVOKED
            return True

    def suspend(self, agent_id: str) -> bool:
        with self._lock:
            agent = self._agents.get(agent_id)
            if agent is None:
                return False
            agent.state = AgentState.SUSPENDED
            return True

    def get(self, agent_id: str) -> ApprovedAgent | None:
        return self._agents.get(agent_id)

    def list_approved(self) -> list[ApprovedAgent]:
        return [a for a in self._agents.values()
                if a.state == AgentState.APPROVED]

    def is_authorized(self, agent_id: str, tenant_id: str,
                      skill: str) -> bool:
        agent = self._agents.get(agent_id)
        if agent is None:
            return False
        if agent.state != AgentState.APPROVED:
            return False
        if tenant_id not in agent.authorized_tenants:
            return False
        if skill not in agent.skills:
            return False
        return True


class A2AClient:
    """Client for delegating tasks to external A2A agents.

    Every delegation goes through the registry for authorization,
    and every result is marked as untrusted evidence.
    """

    def __init__(self, registry: ExternalAgentRegistry,
                 max_delegation_depth: int = 3,
                 max_budget: float = 100.0):
        self.registry = registry
        self.max_delegation_depth = max_delegation_depth
        self.max_budget = max_budget
        self._budget_used: float = 0.0
        self._lock = threading.Lock()
        self._audit_log: list[dict] = []

    def delegate(self, agent_id: str, tenant_id: str, skill: str,
                 payload: dict[str, Any],
                 delegation_depth: int = 0) -> DelegationResult:
        """Attempt to delegate a task to an external A2A agent.

        Checks every policy gate before allowing delegation.
        Returns DelegationResult — remote output is always untrusted evidence.
        """
        # Gate 1: Agent approval
        agent = self.registry.get(agent_id)
        if agent is None or agent.state != AgentState.APPROVED:
            return DelegationResult(
                decision=DelegationDecision.REJECTED_AGENT_NOT_APPROVED,
                agent_id=agent_id,
                error=f"Agent '{agent_id}' is not approved",
            )

        # Gate 2: Tenant authorization
        if tenant_id not in agent.authorized_tenants:
            return DelegationResult(
                decision=DelegationDecision.REJECTED_TENANT_NOT_AUTHORIZED,
                agent_id=agent_id,
                error=f"Tenant '{tenant_id}' not authorized for agent '{agent_id}'",
            )

        # Gate 3: Skill permission
        if skill not in agent.skills:
            return DelegationResult(
                decision=DelegationDecision.REJECTED_SKILL_NOT_PERMITTED,
                agent_id=agent_id,
                error=f"Skill '{skill}' not permitted for agent '{agent_id}'",
            )

        # Gate 4: Delegation depth
        if delegation_depth >= self.max_delegation_depth:
            return DelegationResult(
                decision=DelegationDecision.REJECTED_DEPTH_EXCEEDED,
                agent_id=agent_id,
                error=f"Delegation depth {delegation_depth} >= {self.max_delegation_depth}",
            )

        # Gate 5: Budget
        with self._lock:
            if self._budget_used + agent.max_budget_per_call > self.max_budget:
                return DelegationResult(
                    decision=DelegationDecision.REJECTED_BUDGET_EXCEEDED,
                    agent_id=agent_id,
                    error=f"Budget would exceed limit",
                )
            self._budget_used += agent.max_budget_per_call

        # Execute delegation (simulated — in production, calls agent.url)
        task_id = str(uuid4())
        self._audit(agent_id, tenant_id, skill, task_id, "delegated")

        try:
            result_data = self._invoke_agent(agent, skill, payload)
            self._audit(agent_id, tenant_id, skill, task_id, "completed")

            return DelegationResult(
                decision=DelegationDecision.ALLOWED,
                agent_id=agent_id,
                task_id=task_id,
                result=result_data,
                is_untrusted_evidence=True,
            )
        except Exception as e:
            self._audit(agent_id, tenant_id, skill, task_id,
                       "failed", str(e))
            return DelegationResult(
                decision=DelegationDecision.ALLOWED,
                agent_id=agent_id,
                task_id=task_id,
                error=str(e),
                is_untrusted_evidence=True,
            )

    def _invoke_agent(self, agent: ApprovedAgent, skill: str,
                      payload: dict) -> dict:
        """Invoke external agent — returns untrusted evidence.

        In production, this would make an HTTP call to agent.url with
        A2A protocol. Here we simulate for runtime provability.
        """
        return {
            "agent_id": agent.agent_id,
            "skill": skill,
            "input": payload,
            "source": "external_a2a_agent",
            "trust_level": agent.trust_tier,
            "output": {
                "findings": [f"External result for {skill}"],
                "confidence": 0.7,
                "evidence_level": "L2",
            },
            "provenance": {
                "agent_url": agent.url,
                "agent_trust_tier": agent.trust_tier,
                "is_untrusted": True,
            },
        }

    def _audit(self, agent_id: str, tenant_id: str, skill: str,
               task_id: str, action: str, error: str = ""):
        from datetime import datetime, timezone
        self._audit_log.append({
            "action": action,
            "agent_id": agent_id,
            "tenant_id": tenant_id,
            "skill": skill,
            "task_id": task_id,
            "error": error,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

    def get_audit_trail(self) -> list[dict]:
        return list(self._audit_log)
