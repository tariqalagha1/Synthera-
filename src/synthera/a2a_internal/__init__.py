"""Internal A2A Governed Fabric — Synthera Agent Communication Layer.

Implements the Governed Hybrid A2A Fabric (Model 4) for internal agent
communication within canonical Synthera missions.

Components:
- InternalA2ATask: versioned task contract for agent-to-agent work
- InternalA2AArtifact: typed artifact envelope for agent outputs
- L2ScientificManager: mission decomposition and coordination
- RuthScientificSupervisor: scientific task routing and validation
- LiteratureAnalysisAgent: production literature specialist (Alexei)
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
]
