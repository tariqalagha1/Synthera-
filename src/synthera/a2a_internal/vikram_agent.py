"""Vikram Safety Agent — Production Implementation.

Replaces hardcoded safety stub. Uses PubMed + ChEMBL + PubChem safety data.
"""

from __future__ import annotations
from uuid import uuid4
from typing import Any
from synthera.a2a_internal.task_contract import InternalA2ATask, TaskStatus
from synthera.a2a_internal.artifact_contract import InternalA2AArtifact, ArtifactValidationStatus


class SafetyAnalysisAgent:
    agent_id = "l3.scientific.safety.safety.vikram.v1"
    agent_name = "Vikram — Safety Analysis"
    domain = "scientific.safety"

    def __init__(self):
        self._runtime_store = None

    def set_runtime_store(self, store: Any):
        self._runtime_store = store

    def execute(self, task: InternalA2ATask, drug_name: str, disease_name: str) -> InternalA2AArtifact:
        if not task.validate_scope():
            return self._insufficient(task, "Invalid mission scope", "SAFETY_EVIDENCE_INSUFFICIENT")
        task.transition(TaskStatus.RUNNING, "Retrieving safety evidence")
        try:
            from synthera.data_plane.live_adapters import LiveDataService
            result = LiveDataService.acquire_safety(drug_name, disease_name)
            records = result.records if hasattr(result, 'records') else []
        except Exception as e:
            return self._insufficient(task, f"Safety retrieval failed: {e}", "SAFETY_EVIDENCE_INSUFFICIENT")
        if not records:
            return self._insufficient(task, f"No safety data for {drug_name}", "SAFETY_EVIDENCE_INSUFFICIENT")

        safety_pmids = [r.get("pmid","") for r in records if r.get("pmid")]
        chembl_props = [r for r in records if r.get("source_type")=="drug_properties"]
        pubchem_props = [r for r in records if r.get("source_type")=="physicochemical_safety"]

        evidence_ids = self._persist(records, task.mission_id, task.tenant_id)
        confidence = min(0.3 + len(safety_pmids)*0.05, 0.75) if safety_pmids else 0.15

        artifact = InternalA2AArtifact(
            artifact_type="safety_analysis", payload_type="SafetyAnalysisResult",
            generated_by="SYNTHERA", agent_id=self.agent_id, task_id=task.task_id,
            mission_id=task.mission_id, workflow_id=task.workflow_id, tenant_id=task.tenant_id,
            supervisor_id=task.supervisor_id, manager_id=task.manager_id,
            input_artifact_ids=task.input_artifact_ids, evidence_ids=evidence_ids,
            source_query_ids=[f"SAFE-QUERY-{uuid4().hex[:6]}"],
            implementation_version="2.0.0", confidence=round(confidence,2),
            confidence_rationale=f"Safety analysis: {len(safety_pmids)} PMIDs, {len(chembl_props)} ChEMBL props, {len(pubchem_props)} PubChem props",
            payload={
                "drug_name": drug_name, "disease_name": disease_name,
                "safety_pmids_found": safety_pmids[:15],
                "safety_records_total": len(records),
                "chembl_properties": chembl_props[:5],
                "pubchem_properties": pubchem_props[:5],
                "evidence_records_persisted": len(evidence_ids),
                "evidence_summary": f"Safety analysis found {len(records)} records for {drug_name}. {len(safety_pmids)} PMIDs.",
            },
        )
        artifact.compute_hash()
        artifact.validation_status = ArtifactValidationStatus.VALID if evidence_ids else ArtifactValidationStatus.PARTIAL
        return artifact

    def _insufficient(self, task, reason, state):
        a = InternalA2AArtifact(artifact_type="insufficient_evidence", payload_type="SafetyAnalysisResult",
            generated_by="SYNTHERA", agent_id=self.agent_id, task_id=task.task_id,
            mission_id=task.mission_id, workflow_id=task.workflow_id, tenant_id=task.tenant_id,
            supervisor_id=task.supervisor_id, manager_id=task.manager_id,
            input_artifact_ids=task.input_artifact_ids, evidence_ids=[],
            implementation_version="2.0.0", confidence=0.0, confidence_rationale=reason,
            payload={"drug_name":"","disease_name":"","evidence_summary":f"{state}: {reason}"},
            validation_status=ArtifactValidationStatus.PARTIAL)
        a.compute_hash(); return a

    def _persist(self, records, mission_id, tenant_id):
        if self._runtime_store is None: return []
        import hashlib
        eids = []
        for i, r in enumerate(records):
            try:
                c = str(r)[:500]; h = hashlib.sha256(c.encode()).hexdigest()
                eid = f"EVID-{mission_id[:12]}-SAFE-{i:04d}"
                self._runtime_store.insert_evidence(tenant_id=tenant_id, mission_id=mission_id,
                    evidence_id=eid, source_uri=str(r.get("_provenance","PubMed")),
                    content_hash=h, normalized_content=str(r)[:2000],
                    provenance={"domain":"safety","provider":"PubMed/ChEMBL/PubChem","index":i})
                eids.append(eid)
            except: pass
        return eids
