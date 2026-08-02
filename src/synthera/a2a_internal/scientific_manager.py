"""L2 Scientific Manager — Governed A2A Fabric.

The L2 Scientific Manager decomposes scientific missions into domain tasks,
dispatches them through the supervisor hierarchy, and aggregates results.
Supports sequential inter-agent artifact chain: Literature → Mechanism → Target → Pathway.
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

    Identity: l2.scientific.management.coordination.{name}.v1  (Soren)

    Sits between the LangGraph workflow and Ruth (L1 Scientific Supervisor).
    Does not perform scientific analysis directly.

    Wave 002: supports 4-domain sequential chain:
      literature_analysis → mechanism_analysis → target_identification → pathway_mapping
    """

    agent_id = "l2.scientific.management.coordination.soren.v1"
    agent_name = "Soren — Scientific Coordination Manager"
    domain = "scientific.management"

    # Wave 003-004: 13-domain chain with dependency gates
    # Evidence layer (parallel, no mutual dependencies)
    SCIENTIFIC_DOMAINS = [
        "literature_analysis",       # Alexei — no upstream
        "mechanism_analysis",        # Klaus — needs literature
        "target_identification",     # Lucia — needs literature + mechanism
        "pathway_mapping",           # Ming — needs mechanism + target
        "safety_analysis",           # Vikram — parallel evidence, no upstream
        "ethnomedicine_analysis",    # Fatou — parallel evidence, no upstream
        "rwe_analysis",              # Cheng — parallel evidence, no upstream
        "serendipity_discovery",     # Rahim — parallel evidence, no upstream
        "omics_analysis",            # Yuki — parallel evidence, no upstream
        # GATE A — all evidence validated
        "biomarker_discovery",       # Priya — needs omics + mechanism + target + pathway + literature
        # GATE B — biomarker validated
        "clinical_evidence_grading", # Hakim — needs all evidence
        # GATE C — clinical grading validated
        "translational_assessment",  # Nadia — needs clinical + safety + mechanism + target + pathway + biomarker + rwe
        # GATE D — translational validated
        "candidate_ranking",         # Charlotte — needs all domains
    ]

    # Artifact dependency chain with gate enforcement
    DOMAIN_INPUTS = {
        # Core chain
        "literature_analysis": [],
        "mechanism_analysis": ["literature_analysis"],
        "target_identification": ["literature_analysis", "mechanism_analysis"],
        "pathway_mapping": ["mechanism_analysis", "target_identification"],
        # Evidence layer (independent)
        "safety_analysis": [],
        "ethnomedicine_analysis": [],
        "rwe_analysis": [],
        "serendipity_discovery": [],
        "omics_analysis": [],
        # GATE A: Decision agents after all evidence
        "biomarker_discovery": [
            "omics_analysis", "mechanism_analysis", "target_identification",
            "pathway_mapping", "literature_analysis",
        ],
        # GATE B
        "clinical_evidence_grading": [
            "literature_analysis", "mechanism_analysis", "target_identification",
            "pathway_mapping", "safety_analysis", "rwe_analysis",
            "ethnomedicine_analysis", "omics_analysis", "serendipity_discovery",
        ],
        # GATE C
        "translational_assessment": [
            "clinical_evidence_grading", "safety_analysis", "mechanism_analysis",
            "target_identification", "pathway_mapping", "biomarker_discovery",
            "rwe_analysis",
        ],
        # GATE D
        "candidate_ranking": [
            "literature_analysis", "mechanism_analysis", "target_identification",
            "pathway_mapping", "safety_analysis", "rwe_analysis",
            "ethnomedicine_analysis", "omics_analysis", "serendipity_discovery",
            "biomarker_discovery", "clinical_evidence_grading", "translational_assessment",
        ],
    }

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

        Wave 002: supports up to 4 domains in sequential chain.
        """
        if domains is None:
            domains = list(self.SCIENTIFIC_DOMAINS)

        return {
            "plan_id": f"SPLAN-{uuid4().hex[:6]}",
            "mission_id": mission_id,
            "workflow_id": workflow_id,
            "tenant_id": tenant_id,
            "drug_name": drug_name,
            "disease_name": disease_name,
            "parent_task_id": f"PTASK-{uuid4().hex[:6]}",
            "domains": domains,
            "manager_id": self.agent_id,
            "supervisor_id": "l1.scientific.sci.ruth.v1",
            "status": "planned",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

    def execute_scientific_chain(
        self,
        plan: dict,
        supervisor_instance: Any,  # Ruth
        drug_name: str,
        disease_name: str,
    ) -> dict[str, Any]:
        """Execute all 4 domains sequentially with inter-agent artifact flow.

        Each domain consumes previous domain's validated artifact through
        the task.input_artifact_ids chain.
        """
        chain_results: dict[str, InternalA2AArtifact | None] = {}

        for domain in self.SCIENTIFIC_DOMAINS:
            if domain not in plan.get("domains", []):
                self._record_decision("block", "", f"Domain {domain} not in plan")
                chain_results[domain] = None
                continue

            # Build input artifact IDs from upstream domains
            input_artifact_ids = []
            for upstream_domain in self.DOMAIN_INPUTS.get(domain, []):
                upstream_artifact = chain_results.get(upstream_domain)
                if upstream_artifact and upstream_artifact.validation_status in (
                    ArtifactValidationStatus.VALID, ArtifactValidationStatus.PARTIAL,
                ):
                    input_artifact_ids.append(upstream_artifact.artifact_id)

            # If a required upstream artifact is missing, block dependent execution
            required_upstream = self.DOMAIN_INPUTS.get(domain, [])
            for upstream in required_upstream:
                if chain_results.get(upstream) is None:
                    self._record_decision(
                        "block", "",
                        f"Upstream domain {upstream} failed — cannot execute {domain}"
                    )
                    chain_results[domain] = None
                    continue

            # Delegate to supervisor
            artifact = self.delegate_to_supervisor(
                plan, domain, supervisor_instance,
                drug_name, disease_name, input_artifact_ids,
            )

            chain_results[domain] = artifact

        return self._build_chain_summary(chain_results, plan)

    def delegate_to_supervisor(
        self,
        plan: dict,
        domain: str,
        supervisor_instance: Any,  # Ruth
        drug_name: str = "",
        disease_name: str = "",
        input_artifact_ids: list[str] | None = None,
    ) -> InternalA2AArtifact | None:
        """Delegate one domain to Ruth and return validated result."""
        if domain not in self.SCIENTIFIC_DOMAINS:
            self._record_decision("escalate", "", f"Domain {domain} not implemented")
            return None

        task, artifact = supervisor_instance.dispatch_to_specialist(
            mission_id=plan["mission_id"],
            workflow_id=plan["workflow_id"],
            tenant_id=plan["tenant_id"],
            drug_name=drug_name or plan.get("drug_name", ""),
            disease_name=disease_name or plan.get("disease_name", ""),
            parent_task_id=plan["parent_task_id"],
            manager_id=self.agent_id,
            capability_id=domain,
            input_artifact_ids=input_artifact_ids or [],
        )

        if task is None or artifact is None:
            self._record_decision(
                "block",
                task.task_id if task else "",
                f"Supervisor could not complete domain {domain}"
            )
            return None

        self._active_tasks[task.task_id] = task

        # Validate mission scope
        if not artifact.validate_mission_scope(plan["mission_id"], plan["tenant_id"]):
            self._record_decision("block", task.task_id, "Cross-mission artifact rejected")
            return None

        self._results[domain] = artifact
        self._record_decision("complete", task.task_id, f"Domain {domain} completed")
        return artifact

    def _build_chain_summary(
        self,
        chain_results: dict[str, InternalA2AArtifact | None],
        plan: dict,
    ) -> dict[str, Any]:
        """Build aggregate summary of the scientific chain."""
        completed = []
        failed = []
        total_evidence = 0

        for domain, artifact in chain_results.items():
            if artifact is not None:
                completed.append(domain)
                total_evidence += len(artifact.evidence_ids)
            else:
                failed.append(domain)

        return {
            "manager_id": self.agent_id,
            "mission_id": plan["mission_id"],
            "domains_requested": plan.get("domains", []),
            "domains_completed": completed,
            "domains_failed": failed,
            "total_evidence_ids": total_evidence,
            "artifacts": {
                k: v.to_dict() for k, v in chain_results.items() if v is not None
            },
            "literature_artifact": (
                chain_results.get("literature_analysis").to_dict()
                if chain_results.get("literature_analysis") else None
            ),
            "mechanism_artifact": (
                chain_results.get("mechanism_analysis").to_dict()
                if chain_results.get("mechanism_analysis") else None
            ),
            "target_artifact": (
                chain_results.get("target_identification").to_dict()
                if chain_results.get("target_identification") else None
            ),
            "pathway_artifact": (
                chain_results.get("pathway_mapping").to_dict()
                if chain_results.get("pathway_mapping") else None
            ),
            "chain_complete": len(failed) == 0,
            "partial_failure": len(failed) > 0,
        }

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
