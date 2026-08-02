"""L2 Scientific Manager — Governed A2A Fabric.

The L2 Scientific Manager decomposes scientific missions into domain tasks,
dispatches them through the supervisor hierarchy, and aggregates results.

This is the bridge between the LangGraph workflow and the internal A2A agent fabric.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4
from typing import Any

from synthera.a2a_internal.task_contract import (
    InternalA2ATask, TaskStatus, DataReuseMode,
    SecurityContext, GovernanceConstraints,
)
from synthera.a2a_internal.artifact_contract import (
    InternalA2AArtifact, ArtifactValidationStatus,
)


@dataclass
class ManagementDecision:
    """Decision record for audit trail."""
    decision_id: str = field(default_factory=lambda: f"MDEC-{uuid4().hex[:6]}")
    decision_type: str = ""  # "delegate", "escalate", "complete", "block"
    agent_id: str = ""
    task_id: str = ""
    reason: str = ""
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class L2ScientificManager:
    """L2 Scientific Manager — decomposes missions and coordinates domain work.

    Identity: l2.scientific.management.coordination.{name}.v1

    Sits between the LangGraph workflow and Ruth (L1 Scientific Supervisor).
    Does not perform scientific analysis directly.
    """

    agent_id = "l2.scientific.management.coordination.soren.v1"
    agent_name = "Soren — Scientific Coordination Manager"
    domain = "scientific.management"

    def __init__(self):
        self._decisions: list[ManagementDecision] = []
        self._active_tasks: dict[str, InternalA2ATask] = {}
        self._results: dict[str, InternalA2AArtifact] = {}

    def create_scientific_plan(
        self,
        mission_id: str,
        workflow_id: str,
        tenant_id: str,
        drug_name: str,
        disease_name: str,
        domains: list[str] | None = None,
    ) -> dict[str, Any]:
        """Create a scientific work plan for a mission.

        Current wave: only literature domain.
        Future waves: multiple domains dispatched in parallel.
        """
        if domains is None:
            domains = ["literature_analysis"]

        parent_task_id = f"PTASK-{uuid4().hex[:6]}"

        return {
            "plan_id": f"SPLAN-{uuid4().hex[:6]}",
            "mission_id": mission_id,
            "workflow_id": workflow_id,
            "tenant_id": tenant_id,
            "drug_name": drug_name,
            "disease_name": disease_name,
            "parent_task_id": parent_task_id,
            "domains": domains,
            "manager_id": self.agent_id,
            "supervisor_id": "l1.scientific.sci.ruth.v1",
            "status": "planned",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

    def delegate_to_supervisor(
        self,
        plan: dict,
        domain: str,
        supervisor_instance: Any,  # Ruth
    ) -> InternalA2AArtifact | None:
        """Delegate one domain to Ruth and return validated result."""
        if domain != "literature_analysis":
            self._record_decision("escalate", "", f"Domain {domain} not implemented")
            return None

        task, artifact = supervisor_instance.dispatch_to_specialist(
            mission_id=plan["mission_id"],
            workflow_id=plan["workflow_id"],
            tenant_id=plan["tenant_id"],
            drug_name=plan["drug_name"],
            disease_name=plan["disease_name"],
            parent_task_id=plan["parent_task_id"],
            manager_id=self.agent_id,
            capability_id=domain,
        )

        if task is None or artifact is None:
            self._record_decision("block", task.task_id if task else "", f"Supervisor could not complete domain {domain}")
            return None

        self._active_tasks[task.task_id] = task

        # Validate mission scope
        if not artifact.validate_mission_scope(plan["mission_id"], plan["tenant_id"]):
            self._record_decision("block", task.task_id, "Cross-mission artifact rejected")
            return None

        self._results[domain] = artifact
        self._record_decision("complete", task.task_id, f"Domain {domain} completed")
        return artifact

    def aggregate_results(self) -> dict[str, Any]:
        """Aggregate all domain results for return to workflow."""
        literature = self._results.get("literature_analysis")
        return {
            "manager_id": self.agent_id,
            "domains_completed": list(self._results.keys()),
            "artifacts": {k: v.to_dict() for k, v in self._results.items()},
            "literature_artifact": literature.to_dict() if literature else None,
            "total_evidence_ids": sum(
                len(a.evidence_ids) for a in self._results.values()
            ),
        }

    def get_decisions(self) -> list[dict]:
        return [{
            "decision_id": d.decision_id,
            "type": d.decision_type,
            "task_id": d.task_id,
            "reason": d.reason,
            "timestamp": d.timestamp,
        } for d in self._decisions]

    def _record_decision(self, decision_type: str, task_id: str, reason: str):
        self._decisions.append(ManagementDecision(
            decision_type=decision_type,
            agent_id=self.agent_id,
            task_id=task_id,
            reason=reason,
        ))
