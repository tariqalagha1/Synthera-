"""
Synthesis Node — orchestrates SC-01, SC-02, SC-03 into one workflow node.

R3 canonical integration point: node_synthesize() inserted between
gate_translational and aggregation in workflow.py.

Consumes:
  - Persisted evidence records from RuntimeStore (via _runtime_store)
  - Pipeline artifacts from ScientificState

Produces:
  - SynthesisResult (claims, groups, contradictions, degradation events)
  - Populates ScientificState.contradictions for downstream consumption
  - Sets evidence_state for INV-005/006 enforcement
"""

from __future__ import annotations
from typing import Any

from synthera.state.schema import WorkflowState
from synthera.synthesis.evidence_grouper import EvidenceGrouper
from synthera.synthesis.claim_extractor import ClaimExtractor
from synthera.synthesis.causal_grader import CausalGrader
from synthera.synthesis.models import SynthesisResult, Contradiction


# ── Module-level store reference (set by workflow via _set_runtime_store) ──
# Reuses the same module-level pattern as workflow.py R2 evidence persistence

def _store_list_evidence(store, mission_id: str) -> list[dict]:
    """List evidence records for a mission from RuntimeStore.

    Uses the existing get_evidence pattern — queries individual records
    since RuntimeStore has no list-by-mission method yet.
    """
    records = []
    # Try direct SQL if store has _execute
    if hasattr(store, '_execute'):
        try:
            rows = store._execute(
                "SELECT * FROM evidence_records WHERE mission_id = ?",
                (mission_id,)
            ).fetchall()
            cols = ["evidence_id", "tenant_id", "mission_id", "source_uri",
                    "content_hash", "normalized_content", "provenance_json",
                    "verification_status", "acquired_at", "lineage_ref"]
            for row in rows:
                rec = {}
                for i, col in enumerate(cols):
                    rec[col] = row[i] if i < len(row) else ""
                records.append(rec)
        except Exception:
            pass
    return records


def node_synthesize(state: WorkflowState) -> WorkflowState:
    """R3: Synthesize evidence into scientific claims and groups.

    Inserted between gate_translational and aggregation in the workflow.

    Args:
        state: Current WorkflowState with populated scientific_state fields.

    Returns:
        Updated WorkflowState with synthesis results.
    """
    controller = SynthesisController()
    return controller.synthesize(state)


class SynthesisController:
    """Orchestrates evidence grouping, claim extraction, and causal grading."""

    def synthesize(self, state: WorkflowState) -> WorkflowState:
        """Execute full synthesis pipeline on current state.

        1. Read pipeline artifacts from scientific_state
        2. Load persisted evidence from RuntimeStore (if available)
        3. Group evidence (SC-01)
        4. Extract claims + grade causally (SC-02 + SC-03)
        5. Detect contradictions
        6. Record degradation events
        7. Populate scientific_state for downstream consumption
        """
        sci = state.scientific_state
        ctrl = state.control_state
        mission_id = ctrl.workflow_id

        drug_name = sci.normalized_entities.get("drug_name", "")
        disease_name = sci.normalized_entities.get("disease_name", "")

        result = SynthesisResult(mission_id=mission_id)

        # ── Load pipeline artifacts ──
        pipeline_records = self._collect_pipeline_artifacts(sci)

        # ── Load persisted evidence from RuntimeStore ──
        stored_records = []
        try:
            # Access the module-level store
            from synthera.workflow import _runtime_store
            if _runtime_store is not None:
                stored_records = _store_list_evidence(
                    _runtime_store, mission_id)
        except (ImportError, Exception):
            pass

        # Combine: pipeline artifacts + persisted evidence
        all_records = pipeline_records + stored_records
        result.total_evidence = len(all_records)

        if not all_records:
            result.degradation_events.append({
                "event_id": f"DEG-SYN-NO-EVID-{mission_id[:8]}",
                "cause": "no_evidence_available",
                "detail": "No pipeline artifacts or persisted evidence found",
            })
            sci.input_context["synthesis_result"] = result
            sci.contradictions = []
            return state

        # ── SC-01: Group evidence ──
        groups = EvidenceGrouper.group(
            all_records,
            drug_name=drug_name,
            disease_name=disease_name,
        )
        result.evidence_groups = groups

        # ── SC-02 + SC-03: Extract claims with causal grading ──
        claims = ClaimExtractor.extract(
            all_records, groups, mission_id)
        result.claims = claims
        result.total_claims = len(claims)

        # Count provenance metrics
        result.claims_with_provenance = sum(
            1 for c in claims
            if c.verification_status
            in ("RETRIEVED_NOT_VERIFIED", "VERIFIED_PRIMARY_SOURCE",
                "VERIFIED_REGULATORY_SOURCE")
        )
        result.internal_knowledge_claims = sum(
            1 for c in claims if c.is_internal_knowledge)

        # Determine highest causal level
        levels = [c.causal_level for c in claims if c.causal_level]
        if levels:
            result.highest_causal_level = max(
                levels, key=lambda l: int(l[1]) if l and len(l) > 1 else 0)

        # ── Detect contradictions ──
        contradictions = self._detect_contradictions(claims)
        result.contradictions = contradictions

        # ── Record degradation events ──
        if result.internal_knowledge_claims > 0:
            result.degradation_events.append({
                "event_id": f"DEG-SYN-IK-{mission_id[:8]}",
                "cause": "internal_knowledge_detected",
                "claim_count": result.internal_knowledge_claims,
                "scientific_limitations": [
                    "INV-006: Internal knowledge is not evidence"
                ],
            })

        if result.total_claims == 0:
            result.degradation_events.append({
                "event_id": f"DEG-SYN-NO-CLAIM-{mission_id[:8]}",
                "cause": "no_claims_extracted",
                "detail": "Evidence available but no claims could be extracted",
            })

        # ── Populate state ──
        sci.input_context["synthesis_result"] = result
        sci.contradictions = [
            {
                "contradiction_id": c.contradiction_id,
                "claim_a_id": c.claim_a_id,
                "claim_b_id": c.claim_b_id,
                "causal_level_a": c.causal_level_a,
                "causal_level_b": c.causal_level_b,
                "weight": c.weight,
                "decision_impact": c.decision_impact,
                "resolved": c.resolved,
            }
            for c in contradictions
        ]

        # Store degradation events for INV-008
        sci.input_context["degradation_events"] = result.degradation_events

        # Store claims for downstream ranking
        sci.input_context["synthesis_claims"] = [
            {
                "claim_id": c.claim_id,
                "evidence_id": c.evidence_id,
                "claim_text": c.claim_text,
                "claim_type": c.claim_type,
                "causal_level": c.causal_level,
                "verification_status": c.verification_status,
                "supporting": c.supporting,
                "confidence": c.confidence,
                "PMID": c.PMID,
                "DOI": c.DOI,
            }
            for c in claims
        ]

        return state

    @staticmethod
    def _collect_pipeline_artifacts(sci) -> list[dict]:
        """Collect pipeline artifacts into evidence-like record dicts."""
        records = []

        # Literature evidence (already structured)
        for item in sci.literature_evidence:
            records.append({
                "evidence_id": f"PIPE-LIT-{item.get('pmid', 'unk')}",
                "normalized_content": item.get("abstract",
                                              item.get("key_finding", "")),
                "source_uri": item.get("source_uri",
                                      item.get("url", "")),
                "provenance_json": {
                    "domain": "literature",
                    "pmid": item.get("pmid", ""),
                    "doi": item.get("doi", ""),
                    "title": item.get("title", ""),
                    "year": item.get("year", ""),
                },
            })

        # Ethnomedicine evidence
        for item in sci.traditional_evidence:
            records.append({
                "evidence_id": f"PIPE-ETH-{len(records)}",
                "normalized_content": item.get("key_finding",
                                              str(item)[:500]),
                "source_uri": item.get("source_uri", ""),
                "provenance_json": {
                    "domain": "ethnomedicine",
                    "title": item.get("title", ""),
                    "pmid": item.get("pmid", ""),
                },
            })

        # RWE evidence
        for item in sci.rwe_evidence:
            records.append({
                "evidence_id": f"PIPE-RWE-{len(records)}",
                "normalized_content": item.get("key_finding",
                                              str(item)[:500]),
                "source_uri": item.get("source_uri", ""),
                "provenance_json": {
                    "domain": "rwe",
                    "title": item.get("title", ""),
                    "pmid": item.get("pmid", ""),
                },
            })

        # Serendipity signals
        for item in sci.serendipity_signals:
            records.append({
                "evidence_id": f"PIPE-SER-{len(records)}",
                "normalized_content": item.get("key_finding",
                                              str(item)[:500]),
                "source_uri": item.get("source_uri", ""),
                "provenance_json": {
                    "domain": "serendipity",
                    "title": item.get("title", ""),
                    "pmid": item.get("pmid", ""),
                },
            })

        # Candidate pool (TDC)
        for item in sci.candidate_pool:
            records.append({
                "evidence_id": f"PIPE-TDC-{item.get('drug_id', len(records))}",
                "normalized_content": (
                    f"Drug {item.get('drug_id', 'unknown')} predicted for "
                    f"{item.get('disease_id', 'unknown')} with confidence "
                    f"{item.get('confidence', 0)}"
                ),
                "source_uri": "tdc_pipeline",
                "provenance_json": {
                    "domain": "tdc",
                    "confidence": item.get("confidence", 0),
                },
            })

        # Mechanism dossiers
        for item in sci.mechanism_dossiers:
            records.append({
                "evidence_id": f"PIPE-MECH-{len(records)}",
                "normalized_content": item.get("summary", str(item)[:500]),
                "source_uri": item.get("source", ""),
                "provenance_json": {
                    "domain": "mechanism",
                    "confidence": item.get("confidence", 0),
                },
            })

        return records

    @staticmethod
    def _detect_contradictions(
        claims: list,
    ) -> list[Contradiction]:
        """Detect contradictions between claims with different effect directions.

        Weighted by causal level: L5 > L4 > L3 > L2 > L1 > L0.
        """
        contradictions = []
        supporting = [c for c in claims if c.supporting]
        opposing = [c for c in claims if not c.supporting]

        if not opposing:
            return contradictions

        for opp in opposing[:10]:  # Cap at 10 contradictions
            for sup in supporting[:5]:
                c = Contradiction(
                    claim_a_id=sup.claim_id,
                    claim_b_id=opp.claim_id,
                    source_a=sup.source_uri,
                    source_b=opp.source_uri,
                    causal_level_a=sup.causal_level,
                    causal_level_b=opp.causal_level,
                )
                # Weight: avg of levels, higher-level contradictions matter more
                try:
                    la = int(sup.causal_level[1]) if sup.causal_level else 0
                    lb = int(opp.causal_level[1]) if opp.causal_level else 0
                except (ValueError, IndexError):
                    la, lb = 0, 0
                c.weight = (la + lb) / 12.0  # Normalize 0-1
                c.decision_impact = (
                    "HIGH" if c.weight > 0.6 else
                    "MODERATE" if c.weight > 0.3 else "LOW"
                )
                contradictions.append(c)

        return contradictions
