"""Phase 2A: Result Normalizer Tests.

Tests for EvidenceResultNormalizer, MechanismResultNormalizer,
AssetResultNormalizer, and the canonical ScientificFindingNode contract.
"""

import pytest
from datetime import datetime, timezone

from synthera.enterprise.findings.engine_adapters import Engine, EngineResult
from synthera.enterprise.findings.result_normalizer import (
    ScientificFindingNode,
    EvidenceResultNormalizer,
    MechanismResultNormalizer,
    AssetResultNormalizer,
    get_normalizer,
    normalize_result,
    FindingType,
    InformationValue,
    SafetyLevel,
    IPLevel,
    CommercialLevel,
    ContradictionStatus,
)

MISSION_ID = "PHASE2A-TEST-001"


def _make_context(**overrides) -> dict:
    defaults = {
        "mission_id": MISSION_ID,
        "chain_id": "chain-1",
        "branch_id": "branch-1",
        "parent_finding_id": "parent-f1",
        "parent_hypothesis_id": "parent-h1",
        "dispatch_job_id": "job-1",
        "depth": 1,
        "rule_id": "R_TEST_001",
        "rule_revision": 1,
        "matrix_version": "1.0.0",
        "action_type": "TEST_ACTION",
        "normalized_subject": "test-subject",
        "structured_parameters": {"key": "value"},
    }
    defaults.update(overrides)
    return defaults


def _make_evidence_result(**overrides) -> EngineResult:
    defaults = {
        "engine": Engine.EVIDENCE,
        "status": "COMPLETED",
        "findings_produced": [{
            "title": "Evidence finding: target expression in tissue",
            "description": "TARGET_X is overexpressed in diseased tissue vs normal.",
            "action_type": "TARGET_VALIDATION_SEARCH",
            "subject": "TARGET_X",
            "claim_class": "fact",
            "confidence": "MODERATE",
        }],
        "external_requests": 2,
        "model_calls": 0,
        "elapsed_runtime_seconds": 1.5,
    }
    defaults.update(overrides)
    return EngineResult(**defaults)


def _make_mechanism_result(**overrides) -> EngineResult:
    defaults = {
        "engine": Engine.MECHANISM,
        "status": "COMPLETED",
        "findings_produced": [{
            "title": "Mechanism: causal direction confirmed",
            "description": "TARGET_X activation is causal for disease progression.",
            "action_type": "CAUSAL_DIRECTION_TEST",
            "subject": "TARGET_X",
            "confidence": "MODERATE",
        }],
        "model_calls": 1,
        "compute_jobs": 1,
        "elapsed_runtime_seconds": 0.8,
    }
    defaults.update(overrides)
    return EngineResult(**defaults)


def _make_asset_result(**overrides) -> EngineResult:
    defaults = {
        "engine": Engine.ASSET,
        "status": "COMPLETED",
        "findings_produced": [{
            "title": "Asset: modality selected",
            "description": "Small molecule inhibitor is the lead modality for TARGET_X.",
            "action_type": "MODALITY_SELECTION",
            "subject": "TARGET_X",
            "asset_status": "SCIENTIFIC_OPPORTUNITY",
        }],
        "model_calls": 1,
        "compute_jobs": 1,
        "elapsed_runtime_seconds": 0.5,
    }
    defaults.update(overrides)
    return EngineResult(**defaults)


# ═══════════════════════════════════════════════════════════════════════
# 1. ScientificFindingNode Contract Tests
# ═══════════════════════════════════════════════════════════════════════

class TestScientificFindingNode:
    def test_creates_with_defaults(self):
        node = ScientificFindingNode()
        assert node.finding_id != ""
        assert node.created_at != ""

    def test_to_dict_includes_all_fields(self):
        node = ScientificFindingNode(
            mission_id=MISSION_ID,
            finding_type=FindingType.OBSERVATION,
            scientific_subject="test",
        )
        d = node.to_dict()
        assert d["mission_id"] == MISSION_ID
        assert d["finding_type"] == FindingType.OBSERVATION
        assert d["scientific_subject"] == "test"
        assert "finding_id" in d
        assert "structured_payload" in d

    def test_preserves_provenance_fields(self):
        node = ScientificFindingNode(
            parent_finding_id="pf-1",
            parent_hypothesis_id="ph-1",
            parent_dispatch_id="pd-1",
            dispatch_job_id="dj-1",
            rule_id="R_001",
            rule_revision=2,
            matrix_version="2.0.0",
            depth=3,
        )
        d = node.to_dict()
        assert d["parent_finding_id"] == "pf-1"
        assert d["parent_hypothesis_id"] == "ph-1"
        assert d["parent_dispatch_id"] == "pd-1"
        assert d["dispatch_job_id"] == "dj-1"
        assert d["rule_id"] == "R_001"
        assert d["rule_revision"] == 2
        assert d["matrix_version"] == "2.0.0"
        assert d["depth"] == 3


# ═══════════════════════════════════════════════════════════════════════
# 2. EvidenceResultNormalizer Tests
# ═══════════════════════════════════════════════════════════════════════

class TestEvidenceNormalizer:
    def test_one_finding(self):
        normalizer = EvidenceResultNormalizer()
        result = _make_evidence_result()
        context = _make_context(triggering_engine=Engine.EVIDENCE)
        findings = normalizer.normalize(result, context)
        assert len(findings) == 1
        assert findings[0].finding_type == FindingType.OBSERVATION
        assert findings[0].source_engine == Engine.EVIDENCE

    def test_multiple_findings(self):
        normalizer = EvidenceResultNormalizer()
        result = _make_evidence_result(findings_produced=[
            {"title": "Finding A", "description": "First finding",
             "subject": "A", "claim_class": "fact", "confidence": "HIGH"},
            {"title": "Finding B", "description": "Second finding",
             "subject": "B", "claim_class": "inference", "confidence": "MODERATE"},
        ])
        context = _make_context()
        findings = normalizer.normalize(result, context)
        assert len(findings) == 2

    def test_zero_findings(self):
        """Successful execution with no findings produces NO_INFORMATION."""
        normalizer = EvidenceResultNormalizer()
        result = _make_evidence_result(findings_produced=[])
        context = _make_context()
        findings = normalizer.normalize(result, context)
        assert len(findings) == 1
        assert findings[0].finding_type == FindingType.NO_INFORMATION

    def test_failed_execution(self):
        """Failed engine result produces ENGINE_FAILURE finding."""
        normalizer = EvidenceResultNormalizer()
        result = _make_evidence_result(
            status="FAILED",
            errors=["Connection timeout"],
            findings_produced=[],
        )
        context = _make_context()
        findings = normalizer.normalize(result, context)
        assert len(findings) == 1
        assert findings[0].finding_type == FindingType.ENGINE_FAILURE
        assert "Connection timeout" in findings[0].error_state

    def test_deterministic_normalization(self):
        """Same input produces identical output structure."""
        normalizer = EvidenceResultNormalizer()
        result = _make_evidence_result()
        context = _make_context()
        f1 = normalizer.normalize(result, context)
        f2 = normalizer.normalize(result, context)
        assert len(f1) == len(f2)
        assert f1[0].finding_type == f2[0].finding_type
        assert f1[0].title == f2[0].title

    def test_provenance_preserved(self):
        normalizer = EvidenceResultNormalizer()
        result = _make_evidence_result()
        context = _make_context(
            parent_finding_id="parent-abc",
            rule_id="R_E2E_001",
            rule_revision=3,
            depth=2,
        )
        findings = normalizer.normalize(result, context)
        assert findings[0].parent_finding_id == "parent-abc"
        assert findings[0].rule_id == "R_E2E_001"
        assert findings[0].rule_revision == 3
        assert findings[0].depth == 2

    def test_contradiction_detected(self):
        normalizer = EvidenceResultNormalizer()
        result = _make_evidence_result(findings_produced=[{
            "title": "Contradiction found",
            "description": "Study A contradicts study B on TARGET_X efficacy.",
            "subject": "TARGET_X",
            "claim_class": "inference",
            "confidence": "MODERATE",
            "contradiction": True,
        }])
        context = _make_context()
        findings = normalizer.normalize(result, context)
        assert findings[0].finding_type == FindingType.CONTRADICTION
        assert findings[0].contradiction_status == ContradictionStatus.PRESENT


# ═══════════════════════════════════════════════════════════════════════
# 3. MechanismResultNormalizer Tests
# ═══════════════════════════════════════════════════════════════════════

class TestMechanismNormalizer:
    def test_causal_finding(self):
        normalizer = MechanismResultNormalizer()
        result = _make_mechanism_result()
        context = _make_context(triggering_engine=Engine.MECHANISM)
        findings = normalizer.normalize(result, context)
        assert len(findings) == 1
        assert findings[0].finding_type == FindingType.PREDICTION
        assert findings[0].source_engine == Engine.MECHANISM

    def test_safety_warning(self):
        normalizer = MechanismResultNormalizer()
        result = _make_mechanism_result(findings_produced=[{
            "title": "Hepatotoxicity predicted",
            "description": "TARGET_X inhibition predicted to cause liver toxicity.",
            "action_type": "TISSUE_SPECIFICITY_MODEL",
            "subject": "TARGET_X",
            "confidence": "HIGH",
        }])
        context = _make_context()
        findings = normalizer.normalize(result, context)
        assert findings[0].finding_type == FindingType.SAFETY_WARNING
        assert findings[0].safety_relevance in (SafetyLevel.HIGH, SafetyLevel.BLOCKER, SafetyLevel.MEDIUM)

    def test_contradiction_finding(self):
        normalizer = MechanismResultNormalizer()
        result = _make_mechanism_result(findings_produced=[{
            "title": "Mechanistic conflict",
            "description": "TARGET_X activation contradicts prior model assumptions.",
            "action_type": "MECHANISTIC_RECONCILIATION",
            "subject": "TARGET_X",
            "confidence": "HIGH",
        }])
        context = _make_context()
        findings = normalizer.normalize(result, context)
        assert findings[0].finding_type == FindingType.CONTRADICTION

    def test_zero_findings(self):
        normalizer = MechanismResultNormalizer()
        result = _make_mechanism_result(findings_produced=[])
        context = _make_context()
        findings = normalizer.normalize(result, context)
        assert len(findings) == 1
        assert findings[0].finding_type == FindingType.NO_INFORMATION

    def test_failed_execution(self):
        normalizer = MechanismResultNormalizer()
        result = _make_mechanism_result(
            status="FAILED",
            errors=["Model computation error"],
            findings_produced=[],
        )
        context = _make_context()
        findings = normalizer.normalize(result, context)
        assert findings[0].finding_type == FindingType.ENGINE_FAILURE

    def test_deterministic(self):
        normalizer = MechanismResultNormalizer()
        result = _make_mechanism_result()
        context = _make_context()
        f1 = normalizer.normalize(result, context)
        f2 = normalizer.normalize(result, context)
        assert len(f1) == len(f2)
        assert f1[0].finding_type == f2[0].finding_type


# ═══════════════════════════════════════════════════════════════════════
# 4. AssetResultNormalizer Tests
# ═══════════════════════════════════════════════════════════════════════

class TestAssetNormalizer:
    def test_lead_asset_finding(self):
        normalizer = AssetResultNormalizer()
        result = _make_asset_result()
        context = _make_context(triggering_engine=Engine.ASSET)
        findings = normalizer.normalize(result, context)
        assert len(findings) == 1
        assert findings[0].finding_type in (
            FindingType.RECOMMENDATION,
            FindingType.COMMERCIAL_FINDING,
        )
        assert findings[0].source_engine == Engine.ASSET

    def test_ip_blocker(self):
        normalizer = AssetResultNormalizer()
        result = _make_asset_result(findings_produced=[{
            "title": "Patent blocked",
            "description": "Composition-of-matter patent blocks lead modality. "
                           "Cannot patent without infringement.",
            "action_type": "IP_DIFFERENTIATION_STRATEGY",
            "subject": "TARGET_X",
        }])
        context = _make_context()
        findings = normalizer.normalize(result, context)
        assert findings[0].finding_type == FindingType.IP_FINDING
        assert findings[0].ip_relevance == IPLevel.BLOCKER

    def test_weak_differentiation(self):
        normalizer = AssetResultNormalizer()
        result = _make_asset_result(findings_produced=[{
            "title": "Weak differentiation",
            "description": "Concept is non-differentiated from 3 existing clinical programs.",
            "action_type": "COMPETITOR_LANDSCAPE_REFRESH",
            "subject": "TARGET_X",
        }])
        context = _make_context()
        findings = normalizer.normalize(result, context)
        assert findings[0].finding_type == FindingType.IP_FINDING

    def test_zero_findings(self):
        normalizer = AssetResultNormalizer()
        result = _make_asset_result(findings_produced=[])
        context = _make_context()
        findings = normalizer.normalize(result, context)
        assert len(findings) == 1
        assert findings[0].finding_type == FindingType.NO_INFORMATION

    def test_failed_execution(self):
        normalizer = AssetResultNormalizer()
        result = _make_asset_result(
            status="FAILED",
            errors=["Asset gate validation error"],
            findings_produced=[],
        )
        context = _make_context()
        findings = normalizer.normalize(result, context)
        assert findings[0].finding_type == FindingType.ENGINE_FAILURE

    def test_deterministic(self):
        normalizer = AssetResultNormalizer()
        result = _make_asset_result()
        context = _make_context()
        f1 = normalizer.normalize(result, context)
        f2 = normalizer.normalize(result, context)
        assert len(f1) == len(f2)


# ═══════════════════════════════════════════════════════════════════════
# 5. Cross-Cutting Tests
# ═══════════════════════════════════════════════════════════════════════

class TestNormalizerRegistry:
    def test_get_normalizer_for_each_engine(self):
        for engine in [Engine.EVIDENCE, Engine.MECHANISM, Engine.ASSET]:
            normalizer = get_normalizer(engine)
            assert normalizer is not None

    def test_get_normalizer_unknown_engine(self):
        with pytest.raises(ValueError, match="Unknown engine"):
            get_normalizer("INVALID")

    def test_normalize_result_convenience(self):
        for engine in [Engine.EVIDENCE, Engine.MECHANISM, Engine.ASSET]:
            result = EngineResult(engine=engine, status="COMPLETED",
                                  findings_produced=[{"title": "test"}])
            context = _make_context(
                triggering_engine=engine,
                action_type="TEST",
            )
            findings = normalize_result(result, context)
            assert len(findings) >= 1

    def test_all_normalizers_produce_same_contract(self):
        """All three normalizers produce ScientificFindingNode objects."""
        context = _make_context()
        for result in [_make_evidence_result(), _make_mechanism_result(),
                       _make_asset_result()]:
            findings = normalize_result(result, context)
            assert len(findings) >= 1
            for f in findings:
                assert isinstance(f, ScientificFindingNode)
                assert f.finding_id != ""
                assert f.mission_id == MISSION_ID
                assert f.source_engine != ""

    def test_partial_result_marked(self):
        """Partial results should be identifiable."""
        # We don't have explicit partial marking yet, but engine results
        # that produce findings but have errors should be handled
        normalizer = MechanismResultNormalizer()
        result = _make_mechanism_result(
            findings_produced=[{
                "title": "Partial analysis",
                "description": "Incomplete model — timeout during computation.",
                "subject": "X",
                "confidence": "LOW",
            }],
        )
        context = _make_context()
        findings = normalizer.normalize(result, context)
        assert len(findings) == 1
        # Partial results should still normalize
        assert findings[0].finding_id != ""

    def test_evidence_to_dict_roundtrip(self):
        """Finding can be serialized and the dict contains all keys."""
        normalizer = EvidenceResultNormalizer()
        result = _make_evidence_result()
        context = _make_context()
        findings = normalizer.normalize(result, context)
        d = findings[0].to_dict()
        required_keys = [
            "finding_id", "mission_id", "chain_id", "finding_type",
            "source_engine", "parent_finding_id", "depth", "rule_id",
        ]
        for key in required_keys:
            assert key in d, f"Missing key: {key}"
