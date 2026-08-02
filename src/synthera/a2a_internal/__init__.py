"""Internal A2A Governed Fabric — Synthera Agent Communication Layer.

Implements the Governed Hybrid A2A Fabric (Model 4) for internal agent
communication within canonical Synthera missions.

Components:
- InternalA2ATask: versioned task contract for agent-to-agent work
- InternalA2AArtifact: typed artifact envelope for agent outputs
- L2ScientificManager: mission decomposition and coordination (Soren)
- RuthScientificSupervisor: scientific task routing and validation

--- 13 Production Scientific Agents ---
Evidence layer (5): Vikram (Safety), Fatou (Ethnomedicine), Cheng (RWE), Rahim (Serendipity), Yuki (Omics)
Core chain (4): Alexei (Literature), Klaus (Mechanism), Lucia (Target), Ming (Pathway)
Decision layer (4): Priya (Biomarker), Hakim (Clinical Grading), Nadia (Translational), Charlotte (Ranking)
"""

from synthera.a2a_internal.task_contract import (
    InternalA2ATask, TaskStatus, DataReuseMode,
    SecurityContext, GovernanceConstraints,
)
from synthera.a2a_internal.artifact_contract import (
    InternalA2AArtifact, ArtifactValidationStatus,
)
from synthera.a2a_internal.scientific_manager import L2ScientificManager
from synthera.a2a_internal.ruth_supervisor import RuthScientificSupervisor
from synthera.a2a_internal.alexei_agent import LiteratureAnalysisAgent
from synthera.a2a_internal.klaus_agent import MechanismAnalysisAgent
from synthera.a2a_internal.lucia_agent import TargetIdentificationAgent
from synthera.a2a_internal.ming_agent import PathwayMappingAgent
from synthera.a2a_internal.vikram_agent import SafetyAnalysisAgent
from synthera.a2a_internal.fatou_agent import EthnomedicineMiningAgent
from synthera.a2a_internal.cheng_agent import RWEAnalysisAgent
from synthera.a2a_internal.rahim_agent import SerendipityDiscoveryAgent
from synthera.a2a_internal.yuki_agent import OmicsAnalysisAgent
from synthera.a2a_internal.priya_agent import BiomarkerDiscoveryAgent
from synthera.a2a_internal.hakim_agent import ClinicalEvidenceGradingAgent
from synthera.a2a_internal.nadia_agent import TranslationalAssessmentAgent
from synthera.a2a_internal.charlotte_agent import CandidateRankingAgent

__all__ = [
    "InternalA2ATask", "TaskStatus", "DataReuseMode",
    "SecurityContext", "GovernanceConstraints",
    "InternalA2AArtifact", "ArtifactValidationStatus",
    "L2ScientificManager", "RuthScientificSupervisor",
    "LiteratureAnalysisAgent", "MechanismAnalysisAgent",
    "TargetIdentificationAgent", "PathwayMappingAgent",
    "SafetyAnalysisAgent", "EthnomedicineMiningAgent",
    "RWEAnalysisAgent", "SerendipityDiscoveryAgent",
    "OmicsAnalysisAgent", "BiomarkerDiscoveryAgent",
    "ClinicalEvidenceGradingAgent", "TranslationalAssessmentAgent",
    "CandidateRankingAgent",
]
