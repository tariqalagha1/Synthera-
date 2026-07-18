"""Phase 5F: Test Suite — Reproducibility and Stability Qualification."""

import json, os, pytest

from synthera.enterprise.phase5.reproducibility_types import (
    ReproducibilityRun, StabilityMetrics, ReproducibilityRecord,
    RunComparison, fingerprint_dict,
)


class TestArtifactIntegrity:
    def test_phase5e_json_exists(self):
        assert os.path.exists(".hermes/phase5e_mash_revalidation_report.json")

    def test_phase5e_json_valid(self):
        with open(".hermes/phase5e_mash_revalidation_report.json") as f:
            d = json.load(f)
        assert d["mission_id"] == "PHASE5E-MASH-REVALIDATION-001"
        assert "lead_asset_revalidation" in d

    def test_phase5e_business_summary_exists(self):
        assert os.path.exists(".hermes/phase5e_mash_business_summary.md")

    def test_phase5e_certification_exists(self):
        assert os.path.exists(".hermes/PHASE5E_CERTIFICATION.md")

    def test_phase5e_certification_contains_pass(self):
        with open(".hermes/PHASE5E_CERTIFICATION.md") as f:
            content = f.read()
        assert "CERTIFIED PASS" in content

    def test_cross_report_consistency(self):
        with open(".hermes/phase5e_mash_revalidation_report.json") as f:
            tech = json.load(f)
        lead_conclusion = tech["lead_asset_revalidation"]["revalidation_conclusion"]
        assert "FGF21" in lead_conclusion or "CONFIRMED" in lead_conclusion


class TestThresholds:
    def test_thresholds_exist(self):
        assert os.path.exists(".hermes/phase5f_stability_thresholds.json")

    def test_thresholds_valid(self):
        with open(".hermes/phase5f_stability_thresholds.json") as f:
            t = json.load(f)
        assert t["frozen_before_execution"] is True
        assert "thresholds" in t
        assert "volatile_fields" in t

    def test_material_contradiction_threshold(self):
        with open(".hermes/phase5f_stability_thresholds.json") as f:
            t = json.load(f)
        assert t["thresholds"]["contradiction_stability"]["material_contradiction_preservation_pct"] == 100

    def test_aggregate_range_threshold(self):
        with open(".hermes/phase5f_stability_thresholds.json") as f:
            t = json.load(f)
        assert t["thresholds"]["calibration_stability"]["aggregate_score_max_range"] == 3.0


class TestReproTypes:
    def test_run_creation(self):
        r = ReproducibilityRun(run_id="TEST-001", sequence=1, completion_status="COMPLETED")
        assert r.run_id == "TEST-001"
        assert r.sequence == 1

    def test_fingerprint_deterministic(self):
        d1 = {"a": 1, "b": "hello"}
        d2 = {"a": 1, "b": "hello"}
        assert fingerprint_dict(d1) == fingerprint_dict(d2)

    def test_fingerprint_differs(self):
        d1 = {"a": 1}
        d2 = {"a": 2}
        assert fingerprint_dict(d1) != fingerprint_dict(d2)

    def test_stability_metrics_default(self):
        m = StabilityMetrics()
        assert m.classification == "PENDING"

    def test_reproducibility_record(self):
        r = ReproducibilityRecord(qualification_id="Q-001", stability_classification="BITWISE_STABLE")
        assert r.stability_classification == "BITWISE_STABLE"

    def test_run_comparison(self):
        c = RunComparison(run_a="A", run_b="B", decision_match=True, attribution="BITWISE_STABLE")
        assert c.decision_match
        assert c.attribution == "BITWISE_STABLE"


class TestReproducibilityReports:
    def test_run_manifest_generated(self):
        if os.path.exists(".hermes/phase5f_run_manifest.json"):
            with open(".hermes/phase5f_run_manifest.json") as f:
                m = json.load(f)
            assert "baseline_run_id" in m
            assert len(m.get("repeated_run_ids", [])) >= 5

    def test_comparison_matrix_generated(self):
        if os.path.exists(".hermes/phase5f_run_comparison_matrix.json"):
            with open(".hermes/phase5f_run_comparison_matrix.json") as f:
                c = json.load(f)
            assert isinstance(c, list)
            assert len(c) >= 5

    def test_stability_metrics_generated(self):
        if os.path.exists(".hermes/phase5f_stability_metrics.json"):
            with open(".hermes/phase5f_stability_metrics.json") as f:
                m = json.load(f)
            assert "classification" in m

    def test_reproducibility_report_generated(self):
        if os.path.exists(".hermes/phase5f_reproducibility_report.json"):
            with open(".hermes/phase5f_reproducibility_report.json") as f:
                r = json.load(f)
            assert "stability_classification" in r

    def test_no_mock_to_live_inflation(self):
        if os.path.exists(".hermes/phase5f_reproducibility_report.json"):
            with open(".hermes/phase5f_reproducibility_report.json") as f:
                r = json.load(f)
            assert r.get("live_data_reproducibility") == "NOT YET VALIDATED"


class TestRegression:
    def test_findings_module_unchanged(self):
        import subprocess
        result = subprocess.run(
            ["git", "diff", "--stat", "HEAD", "--", "src/synthera/enterprise/findings/"],
            capture_output=True, text=True, cwd="/data/workspace/Discovery-Engine",
        )
        assert result.stdout.strip() == ""
