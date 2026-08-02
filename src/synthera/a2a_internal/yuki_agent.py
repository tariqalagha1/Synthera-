"""Yuki Omics Agent — Production Implementation."""
from __future__ import annotations
from uuid import uuid4
from typing import Any
from synthera.a2a_internal.task_contract import InternalA2ATask, TaskStatus
from synthera.a2a_internal.artifact_contract import InternalA2AArtifact, ArtifactValidationStatus

class OmicsAnalysisAgent:
    agent_id = "l3.scientific.omics.omics.yuki.v1"
    agent_name = "Yuki — Omics Analysis"
    domain = "scientific.omics"

    def __init__(self): self._runtime_store = None
    def set_runtime_store(self, s): self._runtime_store = s

    def execute(self, task: InternalA2ATask, drug_name: str, disease_name: str) -> InternalA2AArtifact:
        if not task.validate_scope(): return self._insuff(task, "Invalid scope", "OMICS_EVIDENCE_INSUFFICIENT")
        task.transition(TaskStatus.RUNNING, "Retrieving omics evidence")
        try:
            from synthera.data_plane.live_adapters import LiveDataService
            result = LiveDataService.acquire_omics(drug_name, disease_name)
            records = result.records if hasattr(result, 'records') else []
        except Exception as e: return self._insuff(task, str(e), "OMICS_EVIDENCE_INSUFFICIENT")
        if not records: return self._insuff(task, f"No omics data for {drug_name}+{disease_name}", "OMICS_EVIDENCE_INSUFFICIENT")

        entries = [{"omics_id":r.get("omics_id",""),"pmid":r.get("pmid",""),"title":r.get("title","")} for r in records]
        eids = self._persist(records, task.mission_id, task.tenant_id)
        conf = min(0.2+len(records)*0.04, 0.65)

        a = InternalA2AArtifact(artifact_type="omics_analysis", payload_type="OmicsResult",
            generated_by="SYNTHERA", agent_id=self.agent_id, task_id=task.task_id,
            mission_id=task.mission_id, workflow_id=task.workflow_id, tenant_id=task.tenant_id,
            supervisor_id=task.supervisor_id, manager_id=task.manager_id,
            input_artifact_ids=task.input_artifact_ids, evidence_ids=eids,
            source_query_ids=[f"OMICS-{uuid4().hex[:6]}"], implementation_version="2.0.0",
            confidence=round(conf,2), confidence_rationale=f"Omics: {len(records)} records",
            payload={"drug_name":drug_name,"disease_name":disease_name,"entries":entries[:15],
                "total_records":len(records),"evidence_summary":f"Omics found {len(records)} records for {drug_name} in {disease_name}."})
        a.compute_hash()
        a.validation_status = ArtifactValidationStatus.VALID if eids else ArtifactValidationStatus.PARTIAL
        return a

    def _insuff(self, task, reason, state):
        a = InternalA2AArtifact(artifact_type="insufficient_evidence", payload_type="OmicsResult",
            generated_by="SYNTHERA", agent_id=self.agent_id, task_id=task.task_id,
            mission_id=task.mission_id, workflow_id=task.workflow_id, tenant_id=task.tenant_id,
            supervisor_id=task.supervisor_id, manager_id=task.manager_id,
            input_artifact_ids=task.input_artifact_ids, evidence_ids=[],
            implementation_version="2.0.0", confidence=0.0, confidence_rationale=reason,
            payload={"drug_name":"","disease_name":"","evidence_summary":f"{state}: {reason}"},
            validation_status=ArtifactValidationStatus.PARTIAL)
        a.compute_hash(); return a

    def _persist(self, records, mid, tid):
        if self._runtime_store is None: return []
        import hashlib; eids = []
        for i,r in enumerate(records):
            try:
                c=str(r)[:500]; h=hashlib.sha256(c.encode()).hexdigest()
                eid=f"EVID-{mid[:12]}-OMIC-{i:04d}"
                self._runtime_store.insert_evidence(tenant_id=tid,mission_id=mid,evidence_id=eid,
                    source_uri=str(r.get("_provenance","PubMed")),content_hash=h,
                    normalized_content=str(r)[:2000],provenance={"domain":"omics","provider":"PubMed","index":i})
                eids.append(eid)
            except: pass
        return eids
