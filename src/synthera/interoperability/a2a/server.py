"""
Interoperability A2A Server — exposes Synthera-2 via governed Agent Card.

Protocol-compatible without SDK protobuf dependency. Agent Card served
as plain JSON dict per A2A 1.0 specification.
"""

from __future__ import annotations
import threading, time
from uuid import uuid4

from synthera.interoperability.execution.service import (
    MissionExecutionService, MissionRequest, ExecutionContext,
    ExecutionOrigin, MissionStatus,
)

# Agent Card as plain dict (A2A 1.0 spec compatible)
AGENT_CARD_DICT = {
    "name": "Synthera-2",
    "description": "Synthera-2 Therapeutic Discovery Engine — AI-native drug repurposing with 10-domain discovery, L0-L6 causal grading, 9 governance invariants, 6 stakeholder packages, full provenance.",
    "url": "http://localhost:9100",
    "version": "2.0.0",
    "capabilities": {"streaming": True, "pushNotifications": False, "stateTransitionHistory": True},
    "skills": [
        {"id": "therapeutic_repurposing", "name": "Therapeutic Repurposing Assessment",
         "description": "Full drug repurposing discovery. Provide drug + disease name.",
         "tags": ["drug-repurposing", "discovery", "full-pipeline"],
         "examples": ["Repurpose Metformin for Type 2 Diabetes"]},
        {"id": "evidence_synthesis", "name": "Evidence Synthesis",
         "description": "Synthesize evidence with L0-L6 causal grading.",
         "tags": ["evidence", "synthesis", "causal-grading"]},
        {"id": "mechanism_analysis", "name": "Mechanism Analysis",
         "description": "Analyze molecular mechanisms and pathways.",
         "tags": ["mechanism", "pathway", "target"]},
        {"id": "safety_review", "name": "Safety Review",
         "description": "Review safety profile and adverse events.",
         "tags": ["safety", "adverse-events"]},
        {"id": "candidate_prioritization", "name": "Candidate Prioritization",
         "description": "Rank candidates by evidence, safety, feasibility.",
         "tags": ["ranking", "prioritization"]},
        {"id": "dossier_generation", "name": "Dossier Generation",
         "description": "Generate 6 stakeholder packages with full provenance.",
         "tags": ["dossier", "report", "stakeholder"]},
    ],
}

def card_dict() -> dict:
    return AGENT_CARD_DICT


class A2ATaskBridge:
    """Connects A2A tasks to MissionExecutionService — the canonical execution boundary.

    Maps:
      A2A task       ↔ Synthera mission
      A2A context    ↔ Synthera workflow/session
      A2A status     ↔ Synthera lifecycle
      A2A artifact   ↔ Synthera governed artifact
    """
    def __init__(self, svc: MissionExecutionService):
        if not svc:
            raise ValueError("MissionExecutionService required")
        self.svc = svc
        self._map: dict[str, str] = {}  # a2a_task_id → mission_id
        self._lock = threading.Lock()

    def submit(self, task_id: str, drug: str, disease: str,
               mtype: str = "FULL_DISCOVERY") -> dict:
        """Submit an A2A task as a Synthera mission through the canonical boundary."""
        ctx = ExecutionContext(
            origin=ExecutionOrigin.A2A_AGENT,
            tenant_id=self.svc.tenant_id,
            agent_id="external-agent",
            correlation_id=task_id,
        )
        handle = self.svc.submit(MissionRequest(
            drug_name=drug, disease_name=disease,
            mission_type=mtype,
            metadata={"a2a_task_id": task_id},
        ), ctx)
        with self._lock:
            self._map[task_id] = handle.mission_id
        return {
            "task_id": task_id,
            "mission_id": handle.mission_id,
            "status": handle.status.value,
        }

    def status(self, task_id: str) -> dict | None:
        """Get A2A task status via canonical mission status."""
        mid = self._map.get(task_id, "")
        if not mid:
            return None
        ctx = ExecutionContext(origin=ExecutionOrigin.A2A_AGENT,
                               tenant_id=self.svc.tenant_id)
        return self.svc.status(mid, ctx)

    def cancel(self, task_id: str) -> bool:
        """Cancel underlying mission — stops execution."""
        mid = self._map.get(task_id, "")
        if not mid:
            return False
        ctx = ExecutionContext(origin=ExecutionOrigin.A2A_AGENT,
                               tenant_id=self.svc.tenant_id)
        return self.svc.cancel(mid, ctx)

    def artifacts(self, task_id: str) -> list:
        """Retrieve governed artifacts from completed mission."""
        mid = self._map.get(task_id, "")
        if not mid:
            return []
        ctx = ExecutionContext(origin=ExecutionOrigin.A2A_AGENT,
                               tenant_id=self.svc.tenant_id)
        return self.svc.retrieve_artifacts(mid, ctx)
