"""Nadia Translational Agent — Production Implementation. Consumes Clinical + Safety + Mechanism + Target + Pathway + Biomarker + RWE."""
from __future__ import annotations
from uuid import uuid4
from typing import Any
from synthera.a2a_internal.task_contract import InternalA2ATask, TaskStatus
from synthera.a2a_internal.artifact_contract import InternalA2AArtifact, ArtifactValidationStatus

class TranslationalAssessmentAgent:
    agent_id = "l3.scientific.translational.translational.nadia.v1"
    agent_name = "Nadia — Translational Assessment"
    domain = "scientific.translational"

    def __init__(self): self._runtime_store = None
    def set_runtime_store(self, s): self._runtime_store = s

    def execute(self, task: InternalA2ATask, drug_name: str, disease_name: str) -> InternalA2AArtifact:
        if not task.validate_scope(): return self._insuff(task, "Invalid scope")
        if not task.input_artifact_ids: return self._insuff(task, "No upstream artifacts for translational assessment")
        task.transition(TaskStatus.RUNNING, "Assessing translational readiness")

        try:
            from synthera.data_plane.live_adapters import LiveDataService
            result = LiveDataService.acquire_translational(drug_name, disease_name)
            records = result.records if hasattr(result, 'records') else []
        except Exception as e: return self._insuff(task, str(e))

        if not records: return self._insuff(task, "No translational data")

        phases = {"Phase I":0,"Phase II":0,"Phase III":0,"Phase IV":0,"preclinical":0}
        blockers = []
        for r in records:
            abstract = str(r.get("abstract",""))[:500].lower()
            if "phase iii" in abstract or "phase 3" in abstract: phases["Phase III"]+=1
            elif "phase ii" in abstract or "phase 2" in abstract: phases["Phase II"]+=1
            elif "phase i" in abstract or "phase 1" in abstract: phases["Phase I"]+=1
            elif "phase iv" in abstract or "phase 4" in abstract: phases["Phase IV"]+=1
            else: phases["preclinical"]+=1

        has_clinical = phases["Phase I"]+phases["Phase II"]+phases["Phase III"]+phases["Phase IV"] > 0
        readiness = "EARLY_RESEARCH"
        if phases["Phase III"] >= 2: readiness = "LATE_CLINICAL"
        elif phases["Phase II"] >= 2: readiness = "MID_CLINICAL"
        elif has_clinical: readiness = "EARLY_CLINICAL"
        elif phases["preclinical"] > 5: readiness = "PRECLINICAL"

        if not has_clinical: blockers.append("no_clinical_trial_data")
        if phases["Phase III"] == 0: blockers.append("no_phase_iii_evidence")

        eids = self._persist(records, task.mission_id, task.tenant_id)
        conf = min(0.15+(has_clinical*0.2)+(phases["Phase III"]*0.1), 0.75)

        a = InternalA2AArtifact(artifact_type="translational_assessment", payload_type="TranslationalResult",
            generated_by="SYNTHERA", agent_id=self.agent_id, task_id=task.task_id,
            mission_id=task.mission_id, workflow_id=task.workflow_id, tenant_id=task.tenant_id,
            supervisor_id=task.supervisor_id, manager_id=task.manager_id,
            input_artifact_ids=task.input_artifact_ids, evidence_ids=eids,
            source_query_ids=[f"TRANS-{uuid4().hex[:6]}"], implementation_version="2.0.0",
            confidence=round(conf,2), confidence_rationale=f"Translational: {readiness}, {sum(phases.values())} studies",
            payload={"drug_name":drug_name,"disease_name":disease_name,"translational_readiness":readiness,
                "phase_distribution":phases,"blockers":blockers,"total_studies":sum(phases.values()),
                "regulatory_pathway":"evidence_supported_only","timeline_estimate":"insufficient_data",
                "evidence_summary":f"Translational: {readiness}, {sum(phases.values())} studies, blockers: {blockers}."})
        a.compute_hash()
        a.validation_status = ArtifactValidationStatus.VALID if eids else ArtifactValidationStatus.PARTIAL
        return a

    def _insuff(self, task, reason):
        a = InternalA2AArtifact(artifact_type="insufficient_evidence", payload_type="TranslationalResult",
            generated_by="SYNTHERA", agent_id=self.agent_id, task_id=task.task_id,
            mission_id=task.mission_id, workflow_id=task.workflow_id, tenant_id=task.tenant_id,
            supervisor_id=task.supervisor_id, manager_id=task.manager_id,
            input_artifact_ids=task.input_artifact_ids, evidence_ids=[],
            implementation_version="2.0.0", confidence=0.0, confidence_rationale=reason,
            payload={"drug_name":"","disease_name":"","evidence_summary":f"INSUFFICIENT_EVIDENCE: {reason}"},
            validation_status=ArtifactValidationStatus.PARTIAL)
        a.compute_hash(); return a

    def _persist(self, records, mid, tid):
        if self._runtime_store is None: return []
        import hashlib; eids = []
        for i,r in enumerate(records):
            try:
                c=str(r)[:500]; h=hashlib.sha256(c.encode()).hexdigest()
                eid=f"EVID-{mid[:12]}-TRAN-{i:04d}"
                self._runtime_store.insert_evidence(tenant_id=tid,mission_id=mid,evidence_id=eid,
                    source_uri=str(r.get("_provenance","PubMed")),content_hash=h,
                    normalized_content=str(r)[:2000],provenance={"domain":"translational","provider":"PubMed","index":i})
                eids.append(eid)
            except: pass
        return eids
