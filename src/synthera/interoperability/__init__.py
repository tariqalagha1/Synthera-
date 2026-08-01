"""
Synthera-2 Interoperability Plane — MCP + A2A Native Integration

Complete protocol-neutral agent interoperability plane:
  contracts/     — Typed capability, trust, cost, data-sensitivity models
  execution/     — Canonical MissionExecutionService + durable persistence + streaming
  a2a/           — A2A server (Agent Card + TaskBridge) + client (delegation)
  mcp/           — MCP tool integration routed through enterprise services
  registry/      — External agent registry with allowlisting
  routing/       — Typed deterministic policy router + enterprise enforcement
  security/      — Auth bridge + injection guard
  artifacts/     — Governed artifact provenance
  observability/ — Distributed tracing and metrics
"""

from synthera.interoperability.execution.service import (
    MissionExecutionService, MissionRequest, ExecutionContext,
    ExecutionOrigin, MissionStatus, MissionHandle, MissionArtifact,
)
from synthera.interoperability.execution.durable import (
    DurableStore, MissionState, PersistedStatus,
)
from synthera.interoperability.execution.streaming import (
    StreamingManager, StreamingEvent,
)
from synthera.interoperability.contracts.models import (
    CapabilityDomain, TrustTier, DataSensitivity,
    CapabilityContract, TrustPolicy, CostPolicy,
)
from synthera.interoperability.routing.router import (
    PolicyRouter, RouteTarget, RouteDecision, EnterpriseEnforcer,
)
from synthera.interoperability.a2a.server import A2ATaskBridge, card_dict
from synthera.interoperability.a2a.client import (
    A2AClient, ExternalAgentRegistry, DelegationResult, DelegationDecision,
    ApprovedAgent, AgentState,
)
from synthera.interoperability.mcp.integration import (
    MCPIntegrationService, MCPToolCall, MCPToolResult, MCPToolRegistry,
    MCPToolDefinition, MCPToolStatus,
)
from synthera.interoperability.registry.agent_registry import (
    AgentRegistry, RegisteredAgent, AgentApproval, AgentDelegationPolicy,
    SkillPermission,
)
from synthera.interoperability.security.auth_bridge import (
    AuthBridge, VerifiedClaims, TokenValidator,
)
from synthera.interoperability.security.injection_guard import (
    InjectionGuard, InjectionScanResult,
)
from synthera.interoperability.observability.tracing import (
    TraceSpan, TraceContext, ObservabilityManager,
)
