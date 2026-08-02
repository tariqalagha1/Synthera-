"""
Interoperability A2A Server — exposes Synthera-2 via governed Agent Card.

Reflects the full 13-agent scientific cascade. Every skill maps to a
registered agent under Ruth (L1 Scientific Supervisor).

External agents can target:
  - Coarse skills for full-pipeline execution
  - Fine-grained scientific skills for individual domain analysis
"""

from __future__ import annotations
import threading, time
from uuid import uuid4

from synthera.interoperability.execution.service import (
    MissionExecutionService, MissionRequest, ExecutionContext,
    ExecutionOrigin, MissionStatus,
)

# ═══════════════════════════════════════════════════════════
# A2A Agent Card — reflects all 13 scientific agents
# ═══════════════════════════════════════════════════════════

AGENT_CARD_DICT = {
    "name": "Synthera-2",
    "description": (
        "Synthera-2 Therapeutic Discovery Engine — AI-native drug repurposing "
        "with 13 specialized scientific agents across 10 domains, L0-L6 causal "
        "grading, 9 governance invariants, 6 stakeholder packages, full provenance. "
        "Supports both coarse full-pipeline execution and fine-grained individual "
        "domain analysis via A2A protocol."
    ),
    "url": "http://localhost:9100",
    "version": "2.1.0",
    "capabilities": {
        "streaming": True,
        "pushNotifications": False,
        "stateTransitionHistory": True,
    },
    "skills": [
        # Coarse — full pipeline
        {
            "id": "therapeutic_repurposing",
            "name": "Therapeutic Repurposing Assessment",
            "description": "Full-pipeline drug repurposing discovery across all 13 scientific agents. Provide drug + disease name.",
            "tags": ["drug-repurposing", "discovery", "full-pipeline", "all-domains"],
            "examples": ["Repurpose Metformin for Type 2 Diabetes"],
        },
        {
            "id": "evidence_synthesis",
            "name": "Evidence Synthesis",
            "description": "Cross-domain evidence synthesis with L0-L6 causal grading.",
            "tags": ["evidence", "synthesis", "causal-grading", "multi-domain"],
        },
        {
            "id": "candidate_prioritization",
            "name": "Candidate Prioritization",
            "description": "Multi-dimensional ranking of repurposing candidates by evidence, safety, feasibility.",
            "tags": ["ranking", "prioritization", "portfolio"],
        },
        {
            "id": "dossier_generation",
            "name": "Dossier Generation",
            "description": "Generate 6 stakeholder packages with full provenance and governance.",
            "tags": ["dossier", "report", "stakeholder"],
        },

        # Fine-grained — individual scientific domain agents
        {
            "id": "literature_analysis",
            "name": "Literature Analysis",
            "description": "Mine biomedical literature for drug-disease associations with PMIDs, effect sizes, study types, and outcome directions.",
            "tags": ["literature", "pubmed", "evidence-extraction", "meta-analysis"],
        },
        {
            "id": "mechanism_analysis",
            "name": "Mechanism of Action Analysis",
            "description": "Analyze molecular mechanisms, targets, and pathways for drug-disease connections.",
            "tags": ["mechanism", "target", "pathway", "molecular"],
        },
        {
            "id": "target_identification",
            "name": "Target Identification",
            "description": "Identify druggable molecular targets with binding affinity, selectivity, and druggability scoring.",
            "tags": ["target", "druggability", "binding-affinity", "selectivity"],
        },
        {
            "id": "pathway_mapping",
            "name": "Pathway Mapping",
            "description": "Map biological pathways, identify intervention points, predict downstream effects.",
            "tags": ["pathway", "network", "intervention", "polypharmacology"],
        },
        {
            "id": "safety_analysis",
            "name": "Safety Analysis",
            "description": "Analyze safety, toxicity, drug interactions, adverse events, and therapeutic index.",
            "tags": ["safety", "toxicity", "drug-interactions", "adverse-events"],
        },
        {
            "id": "ethnomedicine_mining",
            "name": "Ethnomedicine Mining",
            "description": "Mine traditional medicine knowledge systems for drug-disease evidence with modern validation.",
            "tags": ["ethnomedicine", "traditional-medicine", "plant-compounds", "cross-cultural"],
        },
        {
            "id": "rwe_analysis",
            "name": "Real-World Evidence Analysis",
            "description": "Analyze observational studies, claims databases, off-label patterns with confounder adjustment.",
            "tags": ["rwe", "observational", "claims-data", "off-label"],
        },
        {
            "id": "serendipity_discovery",
            "name": "Serendipity Discovery",
            "description": "Discover unexpected drug-disease connections from failed trials, off-target effects, and cross-indication signals.",
            "tags": ["serendipity", "failed-trials", "off-target", "repurposing-opportunity"],
        },
        {
            "id": "omics_analysis",
            "name": "Multi-Omics Analysis",
            "description": "Integrate genomics, transcriptomics, proteomics, metabolomics, and epigenomics evidence.",
            "tags": ["omics", "genomics", "proteomics", "transcriptomics"],
        },
        {
            "id": "biomarker_discovery",
            "name": "Biomarker Discovery",
            "description": "Discover and validate biomarkers for drug response, disease progression, and patient stratification.",
            "tags": ["biomarker", "diagnostic", "prognostic", "pharmacodynamic"],
        },
        {
            "id": "clinical_evidence_grading",
            "name": "Clinical Evidence Grading",
            "description": "Grade clinical evidence using L0-L6 causal ladder with multi-domain synthesis and contradiction preservation.",
            "tags": ["clinical", "evidence-grading", "causal-ladder", "contradiction"],
        },
        {
            "id": "translational_assessment",
            "name": "Translational Readiness Assessment",
            "description": "Evaluate translational readiness with dosing projections, regulatory pathway, and go/no-go criteria.",
            "tags": ["translational", "regulatory", "development", "go-no-go"],
        },
    ],
}


def card_dict() -> dict:
    """Return the A2A Agent Card as a plain dict (A2A 1.0 spec compatible)."""
    return AGENT_CARD_DICT


# ═══════════════════════════════════════════════════════════
# A2A Skill → Scientific Agent Dispatch
# ═══════════════════════════════════════════════════════════

A2A_SKILL_TO_AGENT: dict[str, str | None] = {
    "therapeutic_repurposing": None,    # Full pipeline — all agents
    "evidence_synthesis": "l3.scientific.clinical.clinical.hakim.v1",
    "candidate_prioritization": "l3.scientific.ranking.ranking.charlotte.v1",
    "dossier_generation": None,         # Synthesized from all findings
    "literature_analysis": "l3.scientific.literature.literature.alexei.v1",
    "mechanism_analysis": "l3.scientific.mechanism.mechanism.klaus.v1",
    "target_identification": "l3.scientific.target.target.lucia.v1",
    "pathway_mapping": "l3.scientific.pathway.pathway.ming.v1",
    "safety_analysis": "l3.scientific.safety.safety.vikram.v1",
    "ethnomedicine_mining": "l3.scientific.ethnomedicine.ethno.fatou.v1",
    "rwe_analysis": "l3.scientific.rwe.rwe.cheng.v1",
    "serendipity_discovery": "l3.scientific.serendipity.serendipity.rahim.v1",
    "omics_analysis": "l3.scientific.omics.omics.yuki.v1",
    "biomarker_discovery": "l3.scientific.biomarker.biomarker.priya.v1",
    "clinical_evidence_grading": "l3.scientific.clinical.clinical.hakim.v1",
    "translational_assessment": "l3.scientific.translational.translational.nadia.v1",
}


# Agent name display
A2A_SKILL_NAMES: dict[str, str] = {
    "literature_analysis": "Alexei — Literature Analysis",
    "mechanism_analysis": "Klaus — Mechanism Analysis",
    "target_identification": "Lucia — Target Identification",
    "pathway_mapping": "Ming — Pathway Mapping",
    "safety_analysis": "Vikram — Safety Analysis",
    "ethnomedicine_mining": "Fatou — Ethnomedicine Mining",
    "rwe_analysis": "Cheng — RWE Analysis",
    "serendipity_discovery": "Rahim — Serendipity Discovery",
    "omics_analysis": "Yuki — Omics Analysis",
    "biomarker_discovery": "Priya — Biomarker Discovery",
    "clinical_evidence_grading": "Hakim — Clinical Evidence Grading",
    "translational_assessment": "Nadia — Translational Assessment",
    "candidate_prioritization": "Charlotte — Candidate Ranking",
    "evidence_synthesis": "Hakim — Clinical Evidence Grading",
}


def dispatch_to_agent(skill_id: str, drug: str, disease: str) -> dict | None:
    """Dispatch an A2A skill request to the appropriate scientific agent.

    Returns the agent's ScientificFinding as a dict, or None if the
    skill requires full-pipeline execution.
    """
    if skill_id in ("therapeutic_repurposing", "dossier_generation"):
        return None  # Requires full pipeline

    agent_id = A2A_SKILL_TO_AGENT.get(skill_id)
    if not agent_id:
        return None

    try:
        from synthera.enterprise.scientific_agents import SCIENTIFIC_AGENTS
        agent = SCIENTIFIC_AGENTS.get(agent_id)
        if agent is None:
            return {"error": f"Agent {agent_id} not instantiated"}

        finding = agent.analyze(drug, disease)
        return finding.to_dict()
    except Exception as e:
        return {"error": f"Agent dispatch failed: {e}"}


# ═══════════════════════════════════════════════════════════
# A2A Task Bridge — unchanged
# ═══════════════════════════════════════════════════════════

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
        mid = self._map.get(task_id, "")
        if not mid:
            return None
        ctx = ExecutionContext(origin=ExecutionOrigin.A2A_AGENT,
                               tenant_id=self.svc.tenant_id)
        return self.svc.status(mid, ctx)

    def cancel(self, task_id: str) -> bool:
        mid = self._map.get(task_id, "")
        if not mid:
            return False
        ctx = ExecutionContext(origin=ExecutionOrigin.A2A_AGENT,
                               tenant_id=self.svc.tenant_id)
        return self.svc.cancel(mid, ctx)

    def artifacts(self, task_id: str) -> list:
        mid = self._map.get(task_id, "")
        if not mid:
            return []
        ctx = ExecutionContext(origin=ExecutionOrigin.A2A_AGENT,
                               tenant_id=self.svc.tenant_id)
        return self.svc.retrieve_artifacts(mid, ctx)
