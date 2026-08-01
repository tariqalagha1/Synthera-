"""
Synthera-2 A2A — Google Agent-to-Agent Protocol Native Implementation

Architecture:
  ┌─────────────────────────────────────────────────┐
  │              Synthera-2 Platform                 │
  │  ┌──────────┐  ┌──────────┐  ┌───────────────┐  │
  │  │  Local    │  │   MCP    │  │   A2A Client  │  │
  │  │ Execution │  │  Client  │  │  (delegates →) │  │
  │  └────┬─────┘  └────┬─────┘  └───────┬───────┘  │
  │       │             │               │           │
  │       └──────┬──────┴───────────────┘           │
  │              │                                   │
  │     ┌────────▼────────┐                         │
  │     │ Orchestration   │  ← Routing Policy       │
  │     │    Policy       │                         │
  │     └────────┬────────┘                         │
  │              │                                   │
  │     ┌────────▼────────┐                         │
  │     │   Governance    │  ← Permissions, Audit,   │
  │     │   Controller    │     Budget, Cancel       │
  │     └────────┬────────┘                         │
  │              │                                   │
  │  ┌───────────▼──────────────────────────────┐   │
  │  │         A2A Server (port 9100)            │   │
  │  │  /.well-known/agent.json                 │   │
  │  │  tasks/send | tasks/get | tasks/cancel    │   │
  │  └──────────────────────────────────────────┘   │
  └─────────────────────────────────────────────────┘
           ▲                      │
           │    A2A Protocol      │
           │    (JSON-RPC/HTTP)   │
           │                      ▼
  ┌────────┴────────┐   ┌───────────────────┐
  │ External A2A    │   │  External A2A     │
  │ Agent (client)  │   │  Agent (server)   │
  │ delegates to    │   │  receives tasks   │
  │ Synthera-2      │   │  from Synthera-2  │
  └─────────────────┘   └───────────────────┘

Key Design Rules:
  - MCP = Hermes → Tool/Resource communication (existing, unchanged)
  - A2A = Agent → Agent task delegation (new)
  - A2A agents are NEVER registered as MCP tools
  - MCP tools are NEVER advertised as A2A agents (unless genuine runtime)
  - Both paths share Synthera-2 governance (StageRouter, audit, cancel, budget)
"""

from synthera.a2a.protocol import (
    Task, TaskState, Message, Part, PartType, Artifact,
    AgentCard, AgentSkill, AgentCapabilities,
    JSONRPCRequest, JSONRPCResponse, JSONRPCErrorCode,
    A2AMissionMapping, RegisteredAgent,
)
from synthera.a2a.server import (
    SyntheraA2AServer, build_synthera_agent_card,
)
from synthera.a2a.client import A2AClient, A2AAgentRegistry
from synthera.a2a.orchestrator import (
    OrchestrationPolicy, RoutingDecision, ExecutionTarget,
)
from synthera.a2a.governance import (
    A2AGovernanceController, A2ABudgetTracker,
    DelegationRecord, DelegationType, DelegationStatus,
)

__all__ = [
    # Protocol
    "Task", "TaskState", "Message", "Part", "PartType", "Artifact",
    "AgentCard", "AgentSkill", "AgentCapabilities",
    "JSONRPCRequest", "JSONRPCResponse", "JSONRPCErrorCode",
    "A2AMissionMapping", "RegisteredAgent",
    # Server
    "SyntheraA2AServer", "build_synthera_agent_card",
    # Client
    "A2AClient", "A2AAgentRegistry",
    # Orchestrator
    "OrchestrationPolicy", "RoutingDecision", "ExecutionTarget",
    # Governance
    "A2AGovernanceController", "A2ABudgetTracker",
    "DelegationRecord", "DelegationType", "DelegationStatus",
]
