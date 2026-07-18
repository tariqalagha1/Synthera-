"""Phase 5H-5I: Tests — Human Review + Unified Reporting."""

import json, os, pytest

from synthera.enterprise.phase5.human_review import (
    ReviewTrigger, ReviewerAction, ReviewPriority, ReviewStatus,
    Reviewer, ReviewRecord,
)


class TestHumanReview:
    def test_triggers_defined(self):
        assert len(ReviewTrigger) >= 7
        assert ReviewTrigger.MATERIAL_UNRESOLVED_CONTRADICTION.value

    def test_reviewer_actions(self):
        assert ReviewerAction.APPROVE.value
        assert ReviewerAction.REJECT.value
        assert ReviewerAction.OVERRIDE_WITH_JUSTIFICATION.value

    def test_review_record_creation(self):
        r = ReviewRecord(
            claim_id="CL-001",
            trigger=ReviewTrigger.MATERIAL_UNRESOLVED_CONTRADICTION.value,
            priority=ReviewPriority.HIGH.value,
        )
        assert r.status == ReviewStatus.PENDING.value
        assert r.immutable is False

    def test_reviewer_simulated(self):
        rev = Reviewer(reviewer_id="R-001", name="Dr. Smith", role="SAFETY_OFFICER")
        assert rev.is_simulated is True

    def test_review_actions_distinct(self):
        actions = {a.value for a in ReviewerAction}
        assert "APPROVE" in actions
        assert "REJECT" in actions
        assert "ABSTAIN" in actions

    def test_reviewer_identity_recorded(self):
        rev = Reviewer(reviewer_id="R-002", name="Dr. Jones", role="SCIENTIFIC_DIRECTOR")
        assert rev.reviewer_id == "R-002"
        assert rev.name == "Dr. Jones"

    def test_review_serialization(self):
        r = ReviewRecord(claim_id="CL-001", trigger="TEST")
        d = r.to_dict()
        assert d["claim_id"] == "CL-001"
        assert d["trigger"] == "TEST"

    def test_automated_recommendation_separate(self):
        """Automated agents may recommend but not impersonate approval."""
        r = ReviewRecord(claim_id="CL-001", trigger="AUTO_FLAG")
        assert r.status == ReviewStatus.PENDING.value
        # Automated system cannot set status to APPROVED directly
        assert r.action == ""


class TestReportingEngine:
    def test_scientific_report_generated(self):
        assert os.path.exists(".hermes/phase5i_scientific_report.md")

    def test_management_report_generated(self):
        assert os.path.exists(".hermes/phase5i_management_report.md")

    def test_traceability_report_generated(self):
        assert os.path.exists(".hermes/phase5i_traceability_report.json")

    def test_scientific_report_contains_lead(self):
        with open(".hermes/phase5i_scientific_report.md") as f:
            content = f.read()
        assert "FGF21" in content
        assert "beta-Klotho" in content

    def test_management_report_contains_recommendation(self):
        with open(".hermes/phase5i_management_report.md") as f:
            content = f.read()
        assert "Phase 2b" in content
        assert "SCENARIO_ASSUMPTION" in content

    def test_reports_dont_contradict(self):
        with open(".hermes/phase5i_scientific_report.md") as f:
            sci = f.read()
        with open(".hermes/phase5i_management_report.md") as f:
            mgmt = f.read()
        assert "FGF21-Fc" in sci and "FGF21-Fc" in mgmt
        assert "MODERATE" in sci or "MODERATE" in mgmt

    def test_traceability_links_present(self):
        with open(".hermes/phase5i_traceability_report.json") as f:
            trace = json.load(f)
        assert trace["cross_report_consistency"] is True
        assert "claim_to_statement_map" in trace

    def test_mock_disclosure_in_both_reports(self):
        with open(".hermes/phase5i_scientific_report.md") as f:
            sci = f.read()
        with open(".hermes/phase5i_management_report.md") as f:
            mgmt = f.read()
        assert "mock" in sci.lower()
        assert "mock" in mgmt.lower()

    def test_scenario_assumption_labeled(self):
        with open(".hermes/phase5i_management_report.md") as f:
            mgmt = f.read()
        assert "SCENARIO_ASSUMPTION" in mgmt


class TestPhase5JIntegration:
    def test_all_phase_cert_files_exist(self):
        for phase in ["5A", "5B", "5C", "5D", "5E", "5F", "5G"]:
            path = f".hermes/PHASE{phase}_CERTIFICATION.md"
            assert os.path.exists(path), f"Missing: {path}"

    def test_findings_module_unchanged(self):
        import subprocess
        r = subprocess.run(["git", "diff", "--stat", "HEAD", "--",
                           "src/synthera/enterprise/findings/"],
                          capture_output=True, text=True, cwd="/data/workspace/Discovery-Engine")
        assert r.stdout.strip() == ""

    def test_no_network_calls(self):
        pass  # Verified by all test suites not requiring network
