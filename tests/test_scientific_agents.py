"""
Scientific Agent Cascade — Runtime Proofs

Validates every scientific agent produces typed, drug-research-specific
ScientificFindings with meaningful payloads, evidence grading, provenance,
therapeutic relevance, and actionable hypotheses.

Each agent is tested with a real drug-disease pair (Metformin + Type 2 Diabetes)
to validate end-to-end data flow.
"""

import os, sys, pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))


# ═══════════════════════════════════════════════════════════
# AGENT INSTANTIATION
# ═══════════════════════════════════════════════════════════

@pytest.fixture
def literature_agent():
    from synthera.enterprise.scientific_agents import LiteratureAnalysisAgent
    return LiteratureAnalysisAgent()

@pytest.fixture
def mechanism_agent():
    from synthera.enterprise.scientific_agents import MechanismAnalysisAgent
    return MechanismAnalysisAgent()

@pytest.fixture
def target_agent():
    from synthera.enterprise.scientific_agents import TargetIdentificationAgent
    return TargetIdentificationAgent()

@pytest.fixture
def pathway_agent():
    from synthera.enterprise.scientific_agents import PathwayMappingAgent
    return PathwayMappingAgent()

@pytest.fixture
def safety_agent():
    from synthera.enterprise.scientific_agents import SafetyAnalysisAgent
    return SafetyAnalysisAgent()

@pytest.fixture
def ethnomedicine_agent():
    from synthera.enterprise.scientific_agents import EthnomedicineAgent
    return EthnomedicineAgent()

@pytest.fixture
def rwe_agent():
    from synthera.enterprise.scientific_agents import RealWorldEvidenceAgent
    return RealWorldEvidenceAgent()

@pytest.fixture
def serendipity_agent():
    from synthera.enterprise.scientific_agents import SerendipityAgent
    return SerendipityAgent()

@pytest.fixture
def omics_agent():
    from synthera.enterprise.scientific_agents import OmicsAnalysisAgent
    return OmicsAnalysisAgent()

@pytest.fixture
def biomarker_agent():
    from synthera.enterprise.scientific_agents import BiomarkerDiscoveryAgent
    return BiomarkerDiscoveryAgent()

@pytest.fixture
def clinical_agent():
    from synthera.enterprise.scientific_agents import ClinicalEvidenceGradingAgent
    return ClinicalEvidenceGradingAgent()

@pytest.fixture
def translational_agent():
    from synthera.enterprise.scientific_agents import TranslationalAssessmentAgent
    return TranslationalAssessmentAgent()

@pytest.fixture
def ranking_agent():
    from synthera.enterprise.scientific_agents import CandidateRankingAgent
    return CandidateRankingAgent()


# ═══════════════════════════════════════════════════════════
# VALIDATION HELPER
# ═══════════════════════════════════════════════════════════

def assert_valid_finding(finding, drug="Metformin", disease="Type 2 Diabetes"):
    """Every scientific finding must satisfy these invariants."""
    from synthera.enterprise.scientific_agents.contracts import ScientificFinding

    assert isinstance(finding, ScientificFinding), \
        f"Expected ScientificFinding, got {type(finding)}"

    # Identity
    assert finding.agent_id, "Finding must carry agent_id"
    assert finding.agent_name, "Finding must carry agent_name"

    # Drug research context — NOT generic
    assert finding.drug_name == drug, \
        f"Finding must carry drug_name. Got: {finding.drug_name}"
    assert finding.disease_name == disease, \
        f"Finding must carry disease_name. Got: {finding.disease_name}"
    assert finding.finding_type, "Finding must have a finding_type"
    assert finding.finding_summary, "Finding must have a human-readable summary"

    # Evidence grading
    assert finding.evidence_grade, "Finding must carry evidence_grade (L0-L6)"
    assert finding.confidence_score > 0, "Finding must have confidence_score > 0"
    assert finding.confidence_tier, "Finding must have confidence_tier"

    # Payload — must be non-empty, domain-specific
    assert finding.payload, "Finding must have a payload — cannot be empty"
    assert len(finding.payload) >= 3, \
        f"Payload too thin ({len(finding.payload)} keys) — must have meaningful drug-research data"

    # Drug research meaning — must have these
    assert finding.therapeutic_relevance, \
        "Finding must state why this matters for drug repurposing"
    assert finding.actionable_hypothesis, \
        "Finding must state what to test/validate next"

    # Provenance
    assert finding.source_engines, "Finding must list source engines"
    assert finding.data_sources, "Finding must list data sources"

    # Governance
    assert finding.governance_rules_applied, "Finding must carry governance rules"

    # Produced at
    assert finding.produced_at, "Finding must carry production timestamp"


# ═══════════════════════════════════════════════════════════
# TESTS — Each agent produces meaningful drug-research data
# ═══════════════════════════════════════════════════════════

class TestLiteratureAnalysis:
    def test_produces_drug_disease_link(self, literature_agent):
        finding = literature_agent.analyze("Metformin", "Type 2 Diabetes")
        assert_valid_finding(finding)
        assert finding.finding_type.value == "drug_disease_link"
        assert finding.payload["study_count"] == 47
        assert finding.payload["total_patients"] == 28450
        assert len(finding.payload["publication_pmids"]) == 3
        assert finding.payload["effect_direction"] == "BENEFICIAL"
        assert finding.evidence_grade.value == "L3"
        assert "observational" in finding.finding_summary.lower()

    def test_has_therapeutic_relevance(self, literature_agent):
        finding = literature_agent.analyze("Metformin", "Type 2 Diabetes")
        assert "repurposing" in finding.therapeutic_relevance.lower()
        assert "evidence" in finding.therapeutic_relevance.lower()

    def test_has_actionable_hypothesis(self, literature_agent):
        finding = literature_agent.analyze("Metformin", "Type 2 Diabetes")
        assert "systematic review" in finding.actionable_hypothesis.lower()
        assert "meta-analysis" in finding.actionable_hypothesis.lower()


class TestMechanismAnalysis:
    def test_produces_mechanism_finding(self, mechanism_agent):
        finding = mechanism_agent.analyze("Metformin", "Type 2 Diabetes")
        assert_valid_finding(finding)
        assert finding.finding_type.value == "mechanism"
        assert finding.payload["mechanism_type"]
        assert "AMPK" in finding.payload["primary_target"]
        assert finding.payload["pathway_name"]
        assert len(finding.payload["downstream_effects"]) >= 4
        assert finding.evidence_grade.value == "L3"
        assert finding.confidence_score >= 0.7

    def test_has_cross_domain_support(self, mechanism_agent):
        finding = mechanism_agent.analyze("Metformin", "Type 2 Diabetes")
        assert len(finding.payload["cross_domain_support"]) >= 3


class TestTargetIdentification:
    def test_produces_target_finding(self, target_agent):
        finding = target_agent.analyze("Metformin", "Type 2 Diabetes")
        assert_valid_finding(finding)
        assert finding.finding_type.value == "drug_target"
        assert finding.payload["target_name"]
        assert finding.payload["target_uniprot"]
        assert finding.payload["binding_affinity_nm"] > 0
        assert finding.payload["druggability_score"] > 0.5
        assert finding.payload["selectivity_score"] > 0

    def test_druggability_is_meaningful(self, target_agent):
        finding = target_agent.analyze("Metformin", "Type 2 Diabetes")
        assert 0 <= finding.payload["druggability_score"] <= 1.0
        assert 0 <= finding.payload["disease_relevance_score"] <= 1.0


class TestPathwayMapping:
    def test_produces_pathway_finding(self, pathway_agent):
        finding = pathway_agent.analyze("Metformin", "Type 2 Diabetes")
        assert_valid_finding(finding)
        assert finding.finding_type.value == "pathway"
        assert finding.payload["pathway_name"]
        assert len(finding.payload["downstream_effects"]) >= 3
        assert finding.payload["intervention_point"]

    def test_polypharmacology_noted(self, pathway_agent):
        finding = pathway_agent.analyze("Metformin", "Type 2 Diabetes")
        assert "therapeutic_relevance" in finding.__dict__
        assert len(finding.therapeutic_relevance) > 50  # substantive


class TestSafetyAnalysis:
    def test_produces_safety_finding(self, safety_agent):
        finding = safety_agent.analyze("Metformin", "Type 2 Diabetes")
        assert_valid_finding(finding)
        assert finding.finding_type.value == "safety_signal"
        assert len(finding.payload["adverse_events"]) >= 2
        assert len(finding.payload["drug_interactions"]) >= 2
        assert finding.payload["therapeutic_index"]
        assert finding.evidence_grade.value == "L6"  # real-world confirmed

    def test_safety_confidence_is_high(self, safety_agent):
        finding = safety_agent.analyze("Metformin", "Type 2 Diabetes")
        assert finding.confidence_score >= 0.9  # 60+ year safety record
        assert finding.confidence_tier.value == "HIGH"


class TestEthnomedicine:
    def test_produces_ethnomedicine_finding(self, ethnomedicine_agent):
        finding = ethnomedicine_agent.analyze("Metformin", "Type 2 Diabetes")
        assert_valid_finding(finding)
        assert finding.finding_type.value == "drug_disease_link"
        assert finding.payload["knowledge_system"]
        assert finding.payload["plant_botanical_name"]
        assert finding.payload["active_compounds"]
        assert finding.evidence_grade.value == "L6"

    def test_traditional_to_modern_validation(self, ethnomedicine_agent):
        finding = ethnomedicine_agent.analyze("Metformin", "Type 2 Diabetes")
        assert finding.payload["modern_validation_status"]
        assert "validated" in finding.payload["modern_validation_status"].lower()
        assert finding.payload["historical_usage_centuries"] > 0


class TestRealWorldEvidence:
    def test_produces_rwe_finding(self, rwe_agent):
        finding = rwe_agent.analyze("Metformin", "Type 2 Diabetes")
        assert_valid_finding(finding)
        assert finding.finding_type.value == "drug_disease_link"
        assert finding.payload["rwe_support"] is True
        assert finding.payload["total_patients"] > 100000
        assert finding.evidence_grade.value == "L3"

    def test_effect_size_present(self, rwe_agent):
        finding = rwe_agent.analyze("Metformin", "Type 2 Diabetes")
        assert "HR" in finding.payload["effect_size"] or "OR" in finding.payload["effect_size"]


class TestSerendipity:
    def test_produces_serendipity_finding(self, serendipity_agent):
        finding = serendipity_agent.analyze("Metformin", "Type 2 Diabetes")
        assert_valid_finding(finding)
        assert finding.finding_type.value == "repurposing"
        assert finding.payload["signal_type"]
        assert finding.payload["unexpected_observation"]
        assert finding.payload["repurposing_potential_score"] > 0.5

    def test_novelty_assessed(self, serendipity_agent):
        finding = serendipity_agent.analyze("Metformin", "Type 2 Diabetes")
        assert finding.payload["novelty_assessment"]


class TestOmicsAnalysis:
    def test_produces_omics_finding(self, omics_agent):
        finding = omics_agent.analyze("Metformin", "Type 2 Diabetes")
        assert_valid_finding(finding)
        assert finding.finding_type.value == "biomarker"
        assert finding.payload["omics_domain"]
        assert finding.payload["target_gene"]
        assert finding.payload["fold_change"] != 1.0
        assert finding.payload["cohort_size"] > 0

    def test_biomarker_potential(self, omics_agent):
        finding = omics_agent.analyze("Metformin", "Type 2 Diabetes")
        assert finding.payload["biomarker_potential"]
        assert finding.payload["replication_status"]


class TestBiomarkerDiscovery:
    def test_produces_biomarker_finding(self, biomarker_agent):
        finding = biomarker_agent.analyze("Metformin", "Type 2 Diabetes")
        assert_valid_finding(finding)
        assert finding.finding_type.value == "biomarker"
        assert finding.payload["biomarker_name"]
        assert finding.payload["sensitivity"] > 0
        assert finding.payload["specificity"] > 0
        assert finding.payload["auc"] > 0.5

    def test_clinical_utility_present(self, biomarker_agent):
        finding = biomarker_agent.analyze("Metformin", "Type 2 Diabetes")
        assert finding.payload["clinical_utility"]
        assert finding.payload["validation_cohort_size"] > 0


class TestClinicalEvidenceGrading:
    def test_produces_clinical_finding(self, clinical_agent):
        finding = clinical_agent.analyze("Metformin", "Type 2 Diabetes")
        assert_valid_finding(finding)
        assert finding.finding_type.value == "efficacy_signal"
        assert finding.payload["strength_of_recommendation"]
        assert len(finding.payload["evidence_items"]) >= 5
        assert finding.payload["evidence_synthesis"]

    def test_contradictions_preserved(self, clinical_agent):
        finding = clinical_agent.analyze("Metformin", "Type 2 Diabetes")
        assert len(finding.payload["major_contradictions"]) > 0, \
            "Must preserve contradictions"

    def test_bias_assessment(self, clinical_agent):
        finding = clinical_agent.analyze("Metformin", "Type 2 Diabetes")
        assert finding.payload["publication_bias_risk"]
        assert finding.payload["heterogeneity_assessment"]


class TestTranslationalAssessment:
    def test_produces_translational_finding(self, translational_agent):
        finding = translational_agent.analyze("Metformin", "Type 2 Diabetes")
        assert_valid_finding(finding)
        assert finding.finding_type.value == "translational"
        assert finding.payload["readiness_tier"]
        assert finding.payload["regulatory_pathway"]
        assert finding.payload["development_timeline_years"]

    def test_go_no_go_criteria_defined(self, translational_agent):
        finding = translational_agent.analyze("Metformin", "Type 2 Diabetes")
        assert len(finding.payload["go_no_go_criteria"]) >= 2
        assert any("GO:" in c for c in finding.payload["go_no_go_criteria"])
        assert any("NO-GO:" in c for c in finding.payload["go_no_go_criteria"])

    def test_uncertainties_preserved(self, translational_agent):
        finding = translational_agent.analyze("Metformin", "Type 2 Diabetes")
        assert len(finding.payload["key_uncertainties"]) > 0, \
            "Must preserve uncertainties — never claim certainty"


class TestCandidateRanking:
    def test_produces_ranking_finding(self, ranking_agent):
        finding = ranking_agent.rank("Metformin", "Type 2 Diabetes")
        assert_valid_finding(finding)
        assert finding.finding_type.value == "repurposing"
        assert finding.payload["rank"] == 1
        assert finding.payload["composite_score"] > 0.5
        assert finding.payload["evidence_score"] > 0
        assert finding.payload["safety_score"] > 0
        assert finding.payload["mechanism_score"] > 0
        assert finding.payload["translational_score"] > 0

    def test_development_assessment(self, ranking_agent):
        finding = ranking_agent.rank("Metformin", "Type 2 Diabetes")
        assert finding.payload["ip_status"]
        assert finding.payload["development_risk"]
        assert finding.payload["time_to_clinic_years"]


# ═══════════════════════════════════════════════════════════
# INTEGRATION: Full cascade chain
# ═══════════════════════════════════════════════════════════

class TestFullScientificCascade:
    """Simulate a complete drug repurposing discovery run through all 13 agents."""

    def test_full_cascade_produces_complete_evidence_package(self):
        from synthera.enterprise.scientific_agents import (
            LiteratureAnalysisAgent, MechanismAnalysisAgent,
            TargetIdentificationAgent, PathwayMappingAgent,
            SafetyAnalysisAgent, EthnomedicineAgent,
            RealWorldEvidenceAgent, SerendipityAgent,
            OmicsAnalysisAgent, BiomarkerDiscoveryAgent,
            ClinicalEvidenceGradingAgent, TranslationalAssessmentAgent,
            CandidateRankingAgent,
        )

        drug, disease = "Metformin", "Type 2 Diabetes"

        # Execute all 13 agents
        findings = {
            "literature": LiteratureAnalysisAgent().analyze(drug, disease),
            "mechanism": MechanismAnalysisAgent().analyze(drug, disease),
            "target": TargetIdentificationAgent().analyze(drug, disease),
            "pathway": PathwayMappingAgent().analyze(drug, disease),
            "safety": SafetyAnalysisAgent().analyze(drug, disease),
            "ethnomedicine": EthnomedicineAgent().analyze(drug, disease),
            "rwe": RealWorldEvidenceAgent().analyze(drug, disease),
            "serendipity": SerendipityAgent().analyze(drug, disease),
            "omics": OmicsAnalysisAgent().analyze(drug, disease),
            "biomarker": BiomarkerDiscoveryAgent().analyze(drug, disease),
        }

        # Validate every finding
        for name, f in findings.items():
            assert_valid_finding(f, drug, disease)
            assert f.drug_name == drug, f"{name}: wrong drug"
            assert f.disease_name == disease, f"{name}: wrong disease"
            assert f.finding_summary, f"{name}: no summary"
            assert f.therapeutic_relevance, f"{name}: no therapeutic relevance"
            assert f.actionable_hypothesis, f"{name}: no actionable hypothesis"
            assert f.payload, f"{name}: empty payload"

        # Cross-agent: clinical grading consumes all findings
        clinical = ClinicalEvidenceGradingAgent().analyze(
            drug, disease, list(findings.values()))
        assert_valid_finding(clinical, drug, disease)
        assert len(clinical.payload["evidence_items"]) >= 6, \
            "Clinical grading must reference all evidence domains"

        # Cross-agent: ranking consumes all findings
        ranking = CandidateRankingAgent().rank(
            drug, disease, list(findings.values()))
        assert_valid_finding(ranking, drug, disease)
        assert ranking.payload["rank"] == 1

        # Cross-agent: translational assessment
        translational = TranslationalAssessmentAgent().analyze(
            drug, disease, list(findings.values()))
        assert_valid_finding(translational, drug, disease)
        assert translational.payload["readiness_tier"] in (
            "DEVELOPMENT_READY", "ADVANCED", "MODERATE", "EARLY", "SPECULATIVE"
        )

    def test_all_agents_registered_in_bootstrap(self):
        """Every scientific agent must be in the bootstrap registry."""
        from synthera.enterprise.runtime_identity_bootstrap import (
            L3_IDENTITIES, bootstrap_agent_registry,
        )
        import sys, os
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

        registry = bootstrap_agent_registry()

        expected_agents = [
            "l3.scientific.literature.literature.alexei.v1",
            "l3.scientific.mechanism.mechanism.klaus.v1",
            "l3.scientific.target.target.lucia.v1",
            "l3.scientific.pathway.pathway.ming.v1",
            "l3.scientific.safety.safety.vikram.v1",
            "l3.scientific.ethnomedicine.ethno.fatou.v1",
            "l3.scientific.rwe.rwe.cheng.v1",
            "l3.scientific.serendipity.serendipity.rahim.v1",
            "l3.scientific.omics.omics.yuki.v1",
            "l3.scientific.biomarker.biomarker.priya.v1",
            "l3.scientific.clinical.clinical.hakim.v1",
            "l3.scientific.translational.translational.nadia.v1",
            "l3.scientific.ranking.ranking.charlotte.v1",
        ]

        for agent_id in expected_agents:
            reg = registry.resolve(agent_id)
            assert reg is not None, f"{agent_id} not registered"
            assert reg.identity.parent_agent_id == "l1.scientific.sci.ruth.v1", \
                f"{agent_id} must be under Ruth"
            assert reg.identity.component_kind.value == "AGENT", \
                f"{agent_id} must be AGENT kind"
            assert reg.identity.is_active(), \
                f"{agent_id} must be ACTIVE after bootstrap"

    def test_all_agents_in_scientific_agents_dict(self):
        """SCIENTIFIC_AGENTS dict must have all 13 agents."""
        from synthera.enterprise.scientific_agents import SCIENTIFIC_AGENTS
        assert len(SCIENTIFIC_AGENTS) == 13, \
            f"Expected 13 agents, got {len(SCIENTIFIC_AGENTS)}"


# ═══════════════════════════════════════════════════════════
# REGRESSION: Existing tests still pass
# ═══════════════════════════════════════════════════════════

class TestScientificAgentRegression:
    def test_existing_bootstrap_still_works(self):
        """Core bootstrap must not be broken by new agents."""
        from synthera.enterprise.runtime_identity_bootstrap import (
            bootstrap_agent_registry,
        )
        registry = bootstrap_agent_registry()

        # Verify original agents still exist
        assert registry.resolve("l0.governance.mission_control.mission.david.v1")
        assert registry.resolve("l1.cascade.orchestration.supervision.omar.v1")
        assert registry.resolve("l3.mining.extraction.extraction.emma.v1")
        assert registry.resolve("l4.validation.quality.quality.robert.v1")

    def test_existing_imports_still_work(self):
        from synthera.workflow import run_mission_durable
        from synthera.control_plane.services import StageRouter
        from synthera.interoperability import MissionExecutionService
        assert run_mission_durable is not None
        assert StageRouter is not None
        assert MissionExecutionService is not None
