"""Ruth Runtime Supervisor — Governed A2A Fabric.

Ruth is the L1 Scientific Supervisor. Converts from metadata-only identity
to real runtime supervisor. Receives parent tasks from L2 Manager, dispatches
to scientific specialists, validates artifacts, and returns governed results.

Wave 002: supports 4 domains (literature, mechanism, target, pathway).
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4
from typing import Any

from synthera.a2a_internal.task_contract import (
    InternalA2ATask, TaskStatus,
    SecurityContext, GovernanceConstraints,
)
from synthera.a2a_internal.artifact_contract import (
    InternalA2AArtifact, ArtifactValidationStatus,
)


class RuthScientificSupervisor:
    """Ruth — L1 Scientific Supervisor (runtime instance).

    Canonical identity: l1.scientific.sci.ruth.v1
    Supervises scientific domain specialists through governed A2A tasks.
    Validates every artifact before returning to the manager.
    """

    agent_id = "l1.scientific.sci.ruth.v1"
    agent_name = "Ruth — Scientific Supervision"
    domain = "scientific"

    def __init__(self):
        self._specialist_registry: dict[str, Any] = {}
        self._active_tasks: dict[str, InternalA2ATask] = {}
        self._audit: list[dict] = []

    def register_specialist(self, capability_id: str, specialist: Any):
        """Register a domain specialist by capability_id.

        capability_id must match Soren's SCIENTIFIC_DOMAINS:
          - "literature_analysis" → Alexei
          - "mechanism_analysis"   → Klaus
          - "target_identification" → Lucia
          - "pathway_mapping"      → Ming
        """
        self._specialist_registry[capability_id] = specialist

    def dispatch_to_specialist(
        self,
        mission_id: str,
        workflow_id: str,
        tenant_id: str,
        drug_name: str,
        disease_name: str,
        parent_task_id: str,
        manager_id: str,
        capability_id: str,
        input_artifact_ids: list[str] | None = None,
    ) -> tuple[InternalA2ATask | None, InternalA2AArtifact | None]:
        """Create governed A2A task and execute specialist.

        Wave 002: passes input_artifact_ids for inter-agent artifact chaining.

        Returns (task, artifact) tuple. (None, None) if capability unavailable.
        (task, None) if specialist execution failed.
        """
        specialist = self._specialist_registry.get(capability_id)
        if specialist is None:
            self._audit_event("specialist_unavailable", capability_id=capability_id)
            return (None, None)

        task = InternalA2ATask(
            parent_task_id=parent_task_id,
            mission_id=mission_id,
            workflow_id=workflow_id,
            tenant_id=tenant_id,
            sender_agent_id=self.agent_id,
            recipient_agent_id=specialist.agent_id,
            manager_id=manager_id,
            supervisor_id=self.agent_id,
            capability_id=capability_id,
            input_artifact_ids=input_artifact_ids or [],
            security_context=SecurityContext(
                mission_scoped=True,
                tenant_id=tenant_id,
                permitted_capabilities=[capability_id],
            ),
            governance_constraints=GovernanceConstraints(
                require_evidence_linking=True,
                require_artifact_validation=True,
                block_external_substitution=True,
            ),
        )

        if not task.validate_routing():
            self._audit_event("task_routing_invalid", task_id=task.task_id)
            return (task, None)

        task.transition(TaskStatus.ACCEPTED, f"Dispatched to {specialist.agent_name}")
        task.transition(TaskStatus.RUNNING, "Specialist executing")
        self._active_tasks[task.task_id] = task

        # Execute specialist
        artifact = None
        try:
            artifact = specialist.execute(task, drug_name, disease_name)
        except Exception as e:
            task.transition(TaskStatus.FAILED, str(e))
            self._audit_event("specialist_failed", task_id=task.task_id, error=str(e))
            return (task, None)

        if artifact is None:
            task.transition(TaskStatus.FAILED, "No artifact produced")
            return (task, None)

        # Supervisor validates artifact
        artifact = self.accept_artifact(artifact, task)
        if artifact is None:
            return (task, None)

        task.transition(TaskStatus.COMPLETED, "Artifact validated by supervisor")
        self._audit_event("artifact_validated",
                        artifact_id=artifact.artifact_id,
                        agent_id=artifact.agent_id)
        return (task, artifact)

    def accept_artifact(
        self,
        artifact: InternalA2AArtifact,
        task: InternalA2ATask,
    ) -> InternalA2AArtifact | None:
        """Validate and accept an artifact from a specialist.

        Accepts VALID and PARTIAL artifacts. Rejects hardcoded, unverified, cross-mission.
        """
        # Reject ORIGIN_UNVERIFIED
        if artifact.validation_status == ArtifactValidationStatus.ORIGIN_UNVERIFIED:
            self._audit_event("artifact_rejected_origin_unverified",
                            artifact_id=artifact.artifact_id)
            return None

        # Reject hardcoded Metformin data (covers AMPK defaults, Galega, etc.)
        if self._detect_hardcoded_contamination(artifact.payload):
            artifact.validation_status = ArtifactValidationStatus.INVALID
            self._audit_event("artifact_rejected_hardcoded",
                            artifact_id=artifact.artifact_id)
            return None

        # Reject EVIDENCE_UNLINKED with no evidence at all
        if artifact.validation_status == ArtifactValidationStatus.EVIDENCE_UNLINKED:
            if artifact.artifact_type != "insufficient_evidence":
                self._audit_event("artifact_rejected_evidence_unlinked",
                                artifact_id=artifact.artifact_id)
                return None

        # Run full validation
        artifact.validate()
        if artifact.validation_status not in (
            ArtifactValidationStatus.VALID, ArtifactValidationStatus.PARTIAL
        ):
            return None

        return artifact

    def _detect_hardcoded_contamination(self, payload: dict) -> bool:
        """Detect hardcoded Metformin/AMPK contamination markers."""
        contamination_markers = [
            "38001234", "38001567", "38001890", "38002000", "38002001",
            "Galega officinalis", "galegine",
            # Wave 002 additions — universal templates
            "AMPK-mTOR-SIRT1",  # Ming's old universal pathway template
            "AMPK α2",           # Lucia's old fixed target
        ]
        payload_str = str(payload)
        return any(marker in payload_str for marker in contamination_markers)

    def _audit_event(self, event_type: str, **kwargs):
        self._audit.append({
            "event": event_type,
            "supervisor_id": self.agent_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **kwargs,
        })

    def get_audit_trail(self) -> list[dict]:
        return list(self._audit)
