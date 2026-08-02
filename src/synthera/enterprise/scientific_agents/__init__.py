"""
Scientific Agent Cascade — 13 agents for drug repurposing discovery.

Each agent wraps a data_plane engine and produces typed ScientificFindings
with drug-research-specific payloads, evidence grading, provenance, and
governance rules.

Agents sit under Ruth (L1 Scientific Supervisor) in the cascade:
  L1 Ruth — Scientific Supervision
   ├── L3 Alexei  — Literature Analysis
   ├── L3 Klaus   — Mechanism Analysis
   ├── L3 Lucia   — Target Identification
   ├── L3 Ming    — Pathway Mapping
   ├── L3 Vikram  — Safety Analysis
   ├── L3 Fatou   — Ethnomedicine Mining
   ├── L3 Cheng   — Real-World Evidence Analysis
   ├── L3 Rahim   — Serendipity Discovery
   ├── L3 Yuki    — Omics Analysis
   ├── L3 Priya   — Biomarker Discovery
   ├── L3 Hakim   — Clinical Evidence Grading
   ├── L3 Nadia   — Translational Assessment
   └── L3 Charlotte — Candidate Ranking
"""

from synthera.enterprise.scientific_agents.contracts import (
    ScientificFinding, FindingType, EvidenceGrade, ConfidenceTier,
    DrugTargetPayload, MechanismPayload, DrugDiseaseLinkPayload,
    SafetyPayload, TranslationalPayload, SerendipityPayload,
    EthnomedicinePayload, OmicsPayload, BiomarkerPayload,
    ClinicalEvidencePayload, CandidateRankingPayload,
)

from synthera.enterprise.scientific_agents.implementations import (
    ScientificAgent,
    LiteratureAnalysisAgent,
    MechanismAnalysisAgent,
    TargetIdentificationAgent,
    PathwayMappingAgent,
    SafetyAnalysisAgent,
    EthnomedicineAgent,
    RealWorldEvidenceAgent,
    SerendipityAgent,
    OmicsAnalysisAgent,
    BiomarkerDiscoveryAgent,
    ClinicalEvidenceGradingAgent,
    TranslationalAssessmentAgent,
    CandidateRankingAgent,
)

# Agent registry — maps agent_id → agent class
SCIENTIFIC_AGENTS: dict[str, ScientificAgent] = {
    a.agent_id: a
    for a in [
        LiteratureAnalysisAgent(),
        MechanismAnalysisAgent(),
        TargetIdentificationAgent(),
        PathwayMappingAgent(),
        SafetyAnalysisAgent(),
        EthnomedicineAgent(),
        RealWorldEvidenceAgent(),
        SerendipityAgent(),
        OmicsAnalysisAgent(),
        BiomarkerDiscoveryAgent(),
        ClinicalEvidenceGradingAgent(),
        TranslationalAssessmentAgent(),
        CandidateRankingAgent(),
    ]
}
