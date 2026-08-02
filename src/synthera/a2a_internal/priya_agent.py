"""Priya Biomarker Agent — Production Implementation. Depends on Omics + evidence upstream."""
from __future__ import annotations
from uuid import uuid4
from typing import Any
from synthera.a2a_internal.task_contract import InternalA2ATask, TaskStatus
from synthera.a2a_internal.artifact_contract import InternalA2AArtifact, ArtifactValidationStatus

class BiomarkerDiscoveryAgent:
    agent_id = "l3.scientific.biomarker.biomarker.priya.v1"
    agent_name = "Priya — Biomarker Discovery"
    domain = "scientific.biomarker"

    def __init__(self): self._runtime_store = None
    def set_runtime_store(self, s): self._runtime_store = s

    def execute(self, task: InternalA2ATask, drug_name: str, disease_name: str) -> InternalA2AArtifact:
        if not task.validate_scope(): return self._insuff(task, "Invalid scope", "BIOMARKER_EVIDENCE_INSUFFICIENT")
        task.transition(TaskStatus.RUNNING, "Analyzing biomarkers from evidence")

        # Check we have upstream artifacts
        if not task.input_artifact_ids:
            return self._insuff(task, "No upstream evidence artifacts — cannot identify biomarkers", "BIOMARKER_EVIDENCE_INSUFFICIENT")

        # Search for biomarker-relevant literature
        try:
            from synthera.data_plane.live_adapters import LiveDataService, EuropePMCClient
            # Use omics data (first) and mechanism data for biomarker hints
            omics_result = LiveDataService.acquire_omics(drug_name, disease_name)
            omics_records = omics_result.records if hasattr(omics_result, 'records') else []

            # Biomarker-specific literature via EuropePMC
            biomarker_query = f'("{drug_name}" AND "{disease_name}" AND (biomarker OR "prognostic marker" OR "diagnostic marker" OR "therapeutic monitoring"))'
            import urllib.parse
            encoded = urllib.parse.quote(biomarker_query)
            import urllib.request, json as _json
            url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/search?query={encoded}&resultType=core&pageSize=10&format=json"
            data = _json.loads(urllib.request.urlopen(urllib.request.Request(url), timeout=15).read())
            lit_results = data.get("resultList",{}).get("result",[]) if isinstance(data,dict) else []
        except Exception as e:
            return self._insuff(task, str(e), "BIOMARKER_EVIDENCE_INSUFFICIENT")

        records = list(omics_records) + [{"pmid":r.get("pmid",""),"title":r.get("title",""),"source_type":"PubMed_Biomarker"} for r in lit_results]
        if not records:
            return self._insuff(task, "No biomarker evidence found", "BIOMARKER_EVIDENCE_INSUFFICIENT")

        biomarkers = []
        for r in records:
            abstract = str(r.get("abstract", r.get("title","")))[:300]
            for kw in ["biomarker","prognostic","diagnostic","predictive","monitoring","serum","plasma","blood","urine","CSF","expression","level"]:
                if kw.lower() in abstract.lower():
                    biomarkers.append({"keyword":kw,"pmid":r.get("pmid",""),"source":r.get("source_type","unknown")})
                    break
        biomarkers = biomarkers[:15]

        eids = self._persist(records, task.mission_id, task.tenant_id)
        conf = min(0.15+len(biomarkers)*0.03, 0.55)

        a = InternalA2AArtifact(artifact_type="biomarker_discovery", payload_type="BiomarkerResult",
            generated_by="SYNTHERA", agent_id=self.agent_id, task_id=task.task_id,
            mission_id=task.mission_id, workflow_id=task.workflow_id, tenant_id=task.tenant_id,
            supervisor_id=task.supervisor_id, manager_id=task.manager_id,
            input_artifact_ids=task.input_artifact_ids, evidence_ids=eids,
            source_query_ids=[f"BIO-{uuid4().hex[:6]}"], implementation_version="2.0.0",
            confidence=round(conf,2), confidence_rationale=f"Biomarker: {len(biomarkers)} potential markers from {len(records)} records",
            payload={"drug_name":drug_name,"disease_name":disease_name,"biomarkers_identified":biomarkers,
                "total_candidates":len(biomarkers),"total_records":len(records),
                "assay_context":"literature-derived","validation_status":"exploratory",
                "evidence_summary":f"Biomarker discovery identified {len(biomarkers)} candidate markers for {drug_name} in {disease_name}."})
        a.compute_hash()
        a.validation_status = ArtifactValidationStatus.VALID if eids else ArtifactValidationStatus.PARTIAL
        return a

    def _insuff(self, task, reason, state):
        a = InternalA2AArtifact(artifact_type="insufficient_evidence", payload_type="BiomarkerResult",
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
                eid=f"EVID-{mid[:12]}-BIOM-{i:04d}"
                self._runtime_store.insert_evidence(tenant_id=tid,mission_id=mid,evidence_id=eid,
                    source_uri=str(r.get("_provenance","PubMed")),content_hash=h,
                    normalized_content=str(r)[:2000],provenance={"domain":"biomarker","provider":"PubMed","index":i})
                eids.append(eid)
            except: pass
        return eids
