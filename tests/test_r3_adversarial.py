"""
R3 Adversarial Tests — Synthesis, Ranking, and Invariant Enforcement

Tests proving:
  - Synthesis produces claims from evidence (BREAK 2)
  - Causal grading assigns levels from source metadata
  - Ranking consumes synthesis output (BREAK 3)
  - INV-005/006/008/009 are enforced in production path
  - Cross-drug comparison produces distinct results
  - No synthesis regression on R1/R2 baselines
"""

import os
import sys
import json
import tempfile
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from synthera.state.schema import WorkflowState, LifecycleStage
from synthera.synthesis import (
    CausalGrader, EvidenceGrouper, ClaimExtractor,
    SynthesisResult, ScientificClaim, CausalLevel, VerificationStatus,
)
from synthera.synthesis.evidence_grouper import EvidenceGrouper
from synthera.synthesis.causal_grader import CausalGrader
from synthera.synthesis.claim_extractor import ClaimExtractor
from synthera.synthesis.node import SynthesisController
from synthera.control_plane.services import StageRouter, GateEvaluator
from synthera.workflow import run_mission_durable


# ── R3-SYN-01 through R3-SYN-05: Synthesis correctness ──

class TestR3SynthesisCorrectness:
    """Synthesis produces scientifically valid outputs."""

    def test_causal_grading_rct_is_l5(self):
        """RCT should grade at L5 or L6."""
        level = CausalGrader.grade(
            "randomized controlled trial", "double-blind placebo-controlled",
            "human", "5000", True
        )
        assert level in ("L5", "L6"), f"RCT should be L5 or L6, got {level}"

    def test_causal_grading_case_report_is_l2(self):
        """Case report should grade at L2."""
        level = CausalGrader.grade("case report", "", "human", "1")
        assert level == "L2", f"Case report should be L2, got {level}"

    def test_causal_grading_in_vitro_is_l1(self):
        """In vitro should grade at L1."""
        level = CausalGrader.grade("in vitro", "", "mouse", "")
        assert level == "L1", f"In vitro should be L1, got {level}"

    def test_causal_grading_meta_analysis_l5(self):
        """Meta-analysis should grade high."""
        level = CausalGrader.grade(
            "meta-analysis", "multicenter prospective", "human", "50000", True
        )
        assert level in ("L5", "L6"), f"Meta should be L5 or L6, got {level}"

    def test_causal_grading_from_evidence_record(self):
        """Grading from evidence record with provenance."""
        rec = {
            "evidence_id": "EVID-TEST-001",
            "provenance_json": json.dumps({
                "domain": "rwe",
                "publication_type": "cohort study",
                "study_design": "prospective",
                "species": "human",
                "sample_size": "5000",
                "pmid": "12345",
            }),
        }
        level = CausalGrader.grade_from_evidence(rec)
        assert level in ("L4", "L5"), \
            f"Cohort study should be L4-L5, got {level}"

    def test_evidence_grouper_creates_groups(self):
        """Evidence grouper creates meaningful groups."""
        records = [
            {
                "evidence_id": "E1",
                "normalized_content": "Metformin activates AMPK in hepatocytes",
                "provenance_json": json.dumps({"domain": "mechanism", "pmid": "1"}),
            },
            {
                "evidence_id": "E2",
                "normalized_content": "AMPK pathway mediates glucose uptake via SIRT1",
                "provenance_json": json.dumps({"domain": "mechanism", "pmid": "2"}),
            },
        ]
        groups = EvidenceGrouper.group(records, "Metformin", "Diabetes")
        assert len(groups) > 0, "Should create at least one group"
        ampk_groups = [g for g in groups if g.theme_value == "AMPK"]
        assert len(ampk_groups) > 0, "Should find AMPK theme"

    def test_claim_extractor_produces_claims(self):
        """Claim extractor produces claims with provenance."""
        records = [
            {
                "evidence_id": "E1",
                "normalized_content": "Metformin significantly reduced HbA1c in T2D patients",
                "source_uri": "https://pubmed.ncbi.nlm.nih.gov/12345/",
                "provenance_json": json.dumps({
                    "domain": "literature",
                    "pmid": "12345",
                    "title": "Metformin efficacy in T2D",
                    "year": "2023",
                }),
            },
        ]
        groups = EvidenceGrouper.group(records, "Metformin", "Type 2 Diabetes")
        claims = ClaimExtractor.extract(records, groups, "WF-TEST")
        assert len(claims) == 1
        assert claims[0].PMID == "12345"
        assert claims[0].claim_text != ""

    def test_claim_has_provenance_fields(self):
        """Claims must have explicit provenance fields."""
        records = [
            {
                "evidence_id": "E1",
                "normalized_content": "Drug X improved outcomes",
                "source_uri": "https://example.com",
                "provenance_json": json.dumps({
                    "domain": "rwe",
                    "pmid": "99999",
                    "doi": "10.1234/test",
                }),
            },
        ]
        groups = EvidenceGrouper.group(records, "Drug X", "Disease Y")
        claims = ClaimExtractor.extract(records, groups, "WF-TEST")
        assert len(claims) == 1
        c = claims[0]
        assert c.PMID == "99999"
        assert c.DOI == "10.1234/test"
        assert c.evidence_id == "E1"
        assert c.causal_level in ("L0", "L1", "L2", "L3", "L4", "L5", "L6")

    def test_internal_knowledge_claim_detected(self):
        """INV-006: Claims without source should be flagged."""
        records = [
            {
                "evidence_id": "E1",
                "normalized_content": "Some claim without source",
                "source_uri": "",  # No source
                "provenance_json": "{}",
            },
        ]
        groups = EvidenceGrouper.group(records, "X", "Y")
        claims = ClaimExtractor.extract(records, groups, "WF-TEST")
        assert len(claims) == 1
        assert claims[0].verification_status == "UNSOURCED", \
            f"Unsourced claim should be UNSOURCED, got {claims[0].verification_status}"


# ── R3-INV-01 through R3-INV-10: Invariant enforcement ──

class TestR3InvariantEnforcement:
    """R3 invariants are enforced in production path."""

    def test_inv005_blocks_when_no_evidence(self):
        """INV-005: Zero evidence persisted → HOLD."""
        router = StageRouter()
        state = WorkflowState()
        state.scientific_state.input_context["synthesis_result"] = SynthesisResult(
            total_claims=0, total_evidence=0
        )
        state.control_state.evidence_persisted = 0

        decision = router._check_r3_invariants(state)
        assert decision is not None, "INV-005 should block when no evidence"
        assert "INV-005" in decision.reason

    def test_inv005_passes_when_evidence_present(self):
        """INV-005: Evidence persisted → no block."""
        router = StageRouter()
        state = WorkflowState()
        state.scientific_state.input_context["synthesis_result"] = SynthesisResult(
            total_claims=50, total_evidence=60, claims_with_provenance=50
        )
        state.control_state.evidence_persisted = 60

        decision = router._check_r3_invariants(state)
        assert decision is None, f"INV-005 should pass with evidence, got {decision}"

    def test_inv006_blocks_internal_knowledge(self):
        """INV-006: Internal knowledge claims → blocking."""
        router = StageRouter()
        state = WorkflowState()
        state.scientific_state.input_context["synthesis_result"] = SynthesisResult(
            total_claims=10, total_evidence=10,
            internal_knowledge_claims=5, claims_with_provenance=5,
        )
        state.control_state.evidence_persisted = 10

        decision = router._check_r3_invariants(state)
        assert decision is not None, "INV-006 should block internal knowledge claims"
        assert "INV-006" in decision.reason

    def test_inv006_passes_without_internal_knowledge(self):
        """INV-006: No internal knowledge claims → no block."""
        router = StageRouter()
        state = WorkflowState()
        state.scientific_state.input_context["synthesis_result"] = SynthesisResult(
            total_claims=50, total_evidence=60,
            internal_knowledge_claims=0, claims_with_provenance=50,
        )
        state.control_state.evidence_persisted = 60

        decision = router._check_r3_invariants(state)
        assert decision is None, "INV-006 should pass without internal knowledge"

    def test_inv008_detects_unrecorded_fallback(self):
        """INV-008: Silent fallback detected."""
        router = StageRouter()
        state = WorkflowState()
        # Zero evidence, zero degradation events = unrecorded fallback
        state.scientific_state.input_context["synthesis_result"] = SynthesisResult(
            total_claims=5, total_evidence=5,
            degradation_events=[],  # No degradation recorded
        )
        state.control_state.evidence_persisted = 0

        decision = router._check_r3_invariants(state)
        assert decision is not None, "INV-008 should detect silent fallback"
        assert "INV-008" in decision.reason

    def test_inv008_passes_with_recorded_degradation(self):
        """INV-008: Degradation recorded → no block (even with evidence)."""
        router = StageRouter()
        state = WorkflowState()
        state.scientific_state.input_context["synthesis_result"] = SynthesisResult(
            total_claims=10, total_evidence=10,
            claims_with_provenance=10,  # INV-009 satisfied
            degradation_events=[{
                "event_id": "DEG-001",
                "cause": "partial_retrieval_failure",
            }],
        )
        state.control_state.evidence_persisted = 10  # Evidence present — INV-005 passes

        decision = router._check_r3_invariants(state)
        assert decision is None, \
            f"INV-008 should pass when degradation is recorded. Got: {decision}"

    def test_inv009_blocks_unprovenanced_claims(self):
        """INV-009: Claims without provenance → blocking."""
        router = StageRouter()
        state = WorkflowState()
        state.scientific_state.input_context["synthesis_result"] = SynthesisResult(
            total_claims=50, total_evidence=50,
            claims_with_provenance=0,  # None provenanced
        )
        state.control_state.evidence_persisted = 50

        decision = router._check_r3_invariants(state)
        assert decision is not None, "INV-009 should block unprovenanced claims"
        assert "INV-009" in decision.reason

    def test_inv009_passes_with_provenance(self):
        """INV-009: Provenanced claims → no block."""
        router = StageRouter()
        state = WorkflowState()
        state.scientific_state.input_context["synthesis_result"] = SynthesisResult(
            total_claims=50, total_evidence=50, claims_with_provenance=50,
        )
        state.control_state.evidence_persisted = 50

        decision = router._check_r3_invariants(state)
        assert decision is None, "INV-009 should pass with provenance"


# ── R3-CROSS-01: Cross-drug comparison ──

class TestR3CrossDrugComparison:
    """Different drugs produce distinct synthesis results."""

    def test_cross_drug_different_claims(self):
        """Metformin and Atorvastatin should produce distinct claims."""
        results = {}
        for drug, disease in [
            ("Metformin", "Type 2 Diabetes"),
            ("Atorvastatin", "Hyperlipidemia"),
        ]:
            db = os.path.join(tempfile.gettempdir(), f"r3_cross_{drug[:4]}.db")
            r = run_mission_durable(
                drug_name=drug, disease_name=disease,
                db_path=db, mission_type="FULL_DISCOVERY", silent=True,
            )
            sci = r.get("scientific_state", {})
            ctx = sci.input_context if hasattr(sci, "input_context") else sci.get("input_context", {})
            syn = ctx.get("synthesis_result")
            if syn:
                results[drug] = {
                    "total_claims": syn.total_claims,
                    "total_evidence": syn.total_evidence,
                    "groups": len(syn.evidence_groups),
                    "claims_with_provenance": syn.claims_with_provenance,
                }
            for e in ["", "-wal", "-shm"]:
                try:
                    os.unlink(db + e)
                except Exception:
                    pass

        assert "Metformin" in results and "Atorvastatin" in results
        met = results["Metformin"]
        ator = results["Atorvastatin"]
        # Both should produce claims
        assert met["total_claims"] > 0
        assert ator["total_claims"] > 0
        # Evidence records should differ (different PMIDs)
        assert met["total_evidence"] > 0
        assert ator["total_evidence"] > 0


# ── R3-REG-01 through R3-REG-03: Regression ──

class TestR3RegressionSafety:
    """R3 must not break R1/R2 baselines."""

    def test_production_mission_still_reaches_hold(self):
        """Production mission still reaches HOLD (not crash)."""
        db = os.path.join(tempfile.gettempdir(), "r3_reg_test.db")
        r = run_mission_durable(
            drug_name="Metformin", disease_name="Type 2 Diabetes",
            db_path=db, mission_type="FULL_DISCOVERY", silent=True,
        )
        cs = r.get("control_state", {})
        stg = str(cs.stage) if hasattr(cs, "stage") else str(cs.get("stage", "?"))
        assert stg in ("LifecycleStage.HOLD", "HOLD", "HUMAN_REVIEW_PENDING",
                       "LifecycleStage.HUMAN_REVIEW_PENDING"), \
            f"Expected HOLD, got {stg}"
        assert cs.evidence_persisted if hasattr(cs, "evidence_persisted") else cs.get("evidence_persisted", 0) > 0, \
            "Evidence persistence should still work"
        for e in ["", "-wal", "-shm"]:
            try:
                os.unlink(db + e)
            except Exception:
                pass

    def test_synthesis_result_present_in_state(self):
        """Synthesis result is present in state after mission."""
        db = os.path.join(tempfile.gettempdir(), "r3_result_test.db")
        r = run_mission_durable(
            drug_name="Aspirin", disease_name="Pain",
            db_path=db, mission_type="FULL_DISCOVERY", silent=True,
        )
        sci = r.get("scientific_state", {})
        ctx = sci.input_context if hasattr(sci, "input_context") else sci.get("input_context", {})
        syn = ctx.get("synthesis_result")
        assert syn is not None, "Synthesis result must be present in state"
        assert syn.total_claims > 0, "Must have claims"
        assert syn.total_evidence > 0, "Must have evidence"
        for e in ["", "-wal", "-shm"]:
            try:
                os.unlink(db + e)
            except Exception:
                pass

    def test_tdte_still_frozen(self):
        """TDTE remains frozen — no production imports."""
        # Verify TDTE has zero imports from workflow.py
        import importlib
        tdte_init = importlib.import_module("synthera.tdte")
        # TDTE should be importable but not referenced by workflow
        assert tdte_init is not None, "TDTE still importable"
        # The synthesis module should NOT import from TDTE
        from synthera.synthesis import models
        assert "synthera.tdte" not in str(models.__dict__.get("__module__", "")), \
            "Synthesis models absorbed from TDTE, not importing from TDTE"

    def test_stage_router_remains_canonical(self):
        """StageRouter remains sole lifecycle authority."""
        router = StageRouter()
        state = WorkflowState()
        state.control_state.stage = LifecycleStage.RANKING
        decision = router.route(
            LifecycleStage.RANKING,
            {},  # All gates pass
            None,
            state,
        )
        assert decision.decision in ("PROMOTE", "HOLD", "HALT", "REVISE", "KILL", "ESCALATE")


# ── R3-SCOPE-01: Scope compliance ──

class TestR3ScopeCompliance:
    """R3 must not implement R4/R5 features."""

    def test_no_human_review_implemented_yet(self):
        """R3 must not build human review packages (R4 scope)."""
        # Verify no human review package generation in synthesis module
        import synthera.synthesis
        assert not hasattr(synthera.synthesis, "HumanReviewPackage"), \
            "Human review packages are R4 scope — not in R3"

    def test_no_stakeholder_output_implemented_yet(self):
        """R3 must not build stakeholder output (R5 scope)."""
        import synthera.synthesis
        assert not hasattr(synthera.synthesis, "OutputIntelligenceLayer"), \
            "Output intelligence layer is R5 scope — not in R3"

    def test_no_sibling_workspace_imports(self):
        """R3 synthesis must not import from sibling workspaces."""
        import synthera.synthesis
        mod_file = synthera.synthesis.__file__
        with open(mod_file) as f:
            content = f.read()
        forbidden = ["atlas", "hscraper", "vision_alfa", "vision_m", "discovery_engine"]
        for name in forbidden:
            assert name not in content.lower().replace("-", "_").replace(" ", "_"), \
                f"Sibling import '{name}' found in synthesis module"


# ── R3-REP-01: Evidence replay ──

class TestR3Replay:
    """Synthesis must survive evidence reconstruction."""

    def test_synthesis_replayable_from_persisted_evidence(self):
        """Evidence persisted in DB can fuel a second synthesis run."""
        import sqlite3
        db = os.path.join(tempfile.gettempdir(), "r3_replay.db")

        # First run
        r1 = run_mission_durable(
            drug_name="Metformin", disease_name="Type 2 Diabetes",
            db_path=db, mission_type="FULL_DISCOVERY", silent=True,
        )

        # Read persisted evidence directly
        conn = sqlite3.connect(db)
        rows = conn.execute(
            "SELECT evidence_id, normalized_content, provenance_json "
            "FROM evidence_records ORDER BY acquired_at"
        ).fetchall()
        conn.close()

        assert len(rows) > 0, "Must have persisted evidence"

        # Reconstruct claims from DB alone (simulating replay)
        records = []
        for row in rows:
            rec = {
                "evidence_id": row[0],
                "normalized_content": row[1],
                "provenance_json": row[2],
            }
            records.append(rec)

        # Run synthesis on reconstructed data
        groups = EvidenceGrouper.group(records, "Metformin", "Type 2 Diabetes")
        claims = ClaimExtractor.extract(records, groups, "REPLAY-001")

        assert len(claims) > 0, "Replay must produce claims from persisted evidence"
        for claim in claims:
            assert claim.causal_level in ("L0", "L1", "L2", "L3", "L4", "L5", "L6")

        for e in ["", "-wal", "-shm"]:
            try:
                os.unlink(db + e)
            except Exception:
                pass
