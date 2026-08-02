"""Internal A2A Governed Fabric — Synthera Agent Communication Layer.

Implements the Governed Hybrid A2A Fabric (Model 4) for internal agent
communication within canonical Synthera missions.

Components:
- InternalA2ATask: versioned task contract for agent-to-agent work
- InternalA2AArtifact: typed artifact envelope for agent outputs
- L2ScientificManager: mission decomposition and coordination (Soren)
- RuthScientificSupervisor: scientific task routing and validation
- LiteratureAnalysisAgent: production literature specialist (Alexei)
- MechanismAnalysisAgent: production mechanism specialist (Klaus)
- TargetIdentificationAgent: production target specialist (Lucia)
- PathwayMappingAgent: production pathway specialist (Ming)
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

__all__ = [
    "InternalA2ATask",
    "TaskStatus",
    "DataReuseMode",
    "SecurityContext",
    "GovernanceConstraints",
    "InternalA2AArtifact",
    "ArtifactValidationStatus",
    "L2ScientificManager",
    "RuthScientificSupervisor",
    "LiteratureAnalysisAgent",
    "MechanismAnalysisAgent",
    "TargetIdentificationAgent",
    "PathwayMappingAgent",
]
