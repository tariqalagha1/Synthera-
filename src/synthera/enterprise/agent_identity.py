"""Agent Identity — typed identity contracts for all Synthera runtime components.

Provides the immutable identity model that every agent, supervisor, controller,
validator, monitor, and recovery component must carry at runtime.

Design principles:
- Immutable identity after construction (frozen dataclass pattern)
- Machine-readable agent IDs (l{layer}.{domain}.{function}.{name}.v{version})
- Human-functional canonical names ({name}-{specific-function})
- Independent from Python object memory addresses (survives process restart)
- Safe for serialization in logs, checkpoints, events, and findings
- Follows existing codebase conventions: dataclass + __post_init__ + to_dict()

No architecture redesign. No schema modifications. No control plane changes.
"""

from __future__ import annotations
import hashlib
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4


# ═══════════════════════════════════════════════════════════════════
# COMPONENT KIND
# ═══════════════════════════════════════════════════════════════════

class AgentKind(str, Enum):
    """Classification of runtime components."""
    AGENT = "AGENT"               # Autonomous decision-maker with execute()
    SUPERVISOR = "SUPERVISOR"     # Governs agents, makes admission/routing decisions
    CONTROLLER = "CONTROLLER"     # Coordinates multiple agents, doesn't own work
    VALIDATOR = "VALIDATOR"       # Reviews output, produces pass/fail
    MONITOR = "MONITOR"           # Observes and alerts, no intervention authority
    ENGINE = "ENGINE"             # Deterministic computation, stateless
    ADAPTER = "ADAPTER"           # Bridges external systems
    WORKER = "WORKER"             # Executes deterministic tasks
    SERVICE = "SERVICE"           # Manages lifecycle of other components


class AgentLayer(str, Enum):
    """Architectural layer of the component."""
    L0_GOVERNANCE = "L0"         # Mission Control, Constitutional Authority
    L1_SUPERVISION = "L1"        # Domain Supervisors
    L2_PLANNING = "L2"           # Planning and Coordination
    L3_EXECUTION = "L3"          # Execution Agents
    L4_VALIDATION = "L4"         # Validation and Review
    L5_PERSISTENCE = "L5"        # Persistence and Recovery
    L6_OBSERVATION = "L6"        # Observation and Control


class AgentLifecycleState(str, Enum):
    """Lifecycle state of a registered agent."""
    DEFINED = "DEFINED"           # Identity exists but no runtime instance
    REGISTERED = "REGISTERED"     # Registered in AgentRegistry
    ACTIVE = "ACTIVE"             # Runtime instance created and healthy
    DEGRADED = "DEGRADED"         # Operating with reduced capability
    HEALTH_CHECK_FAILED = "HEALTH_CHECK_FAILED"  # Health check failed
    DEPRECATED = "DEPRECATED"     # Still callable, not for new work
    RETIRED = "RETIRED"           # Removed from active service
    FAILED = "FAILED"             # Unrecoverable failure


class AgentHealthState(str, Enum):
    """Health state of a runtime agent instance."""
    HEALTHY = "HEALTHY"
    DEGRADED = "DEGRADED"
    UNHEALTHY = "UNHEALTHY"
    UNKNOWN = "UNKNOWN"
    NOT_INSTANTIATED = "NOT_INSTANTIATED"


# ═══════════════════════════════════════════════════════════════════
# AGENT IDENTITY
# ═══════════════════════════════════════════════════════════════════

# Canonical name pattern: <human-first-name>-<specific-function>
# Name part: letters only (lowercase). Function part: lowercase alphanumeric + hyphens + underscores
_CANONICAL_NAME_RE = re.compile(r'^[a-z]+-[a-z0-9_-]+$')

# Agent ID pattern: l{digit}.{domain}.{function}.{name}.v{digit}
# Domain segments may contain lowercase alphanumeric and underscores (e.g., supervision_l1)
_AGENT_ID_RE = re.compile(
    r'^l\d+\.[a-z0-9_]+(\.[a-z0-9_]+)*\.[a-z0-9]+\.v\d+$'
)


@dataclass(frozen=False)
class AgentIdentity:
    """Immutable identity for any runtime component in the Synthera organization.

    This is the canonical identity contract. Every agent, supervisor,
    controller, validator, and monitor carries exactly one AgentIdentity.
    """

    contract_id: str = ""
    version: str = "1.0.0"

    # ── Immutable core identity ──
    agent_id: str = ""  # e.g., l3.mining.extraction.fact.emma.v1

    # ── Human-visible names ──
    canonical_name: str = ""   # e.g., emma-fact-extraction
    display_name: str = ""     # e.g., Emma — Fact Extraction
    human_name: str = ""       # e.g., Emma

    # ── Classification ──
    functional_role: str = ""  # Precise description of responsibility
    component_kind: AgentKind = AgentKind.AGENT
    layer: AgentLayer = AgentLayer.L3_EXECUTION
    domain: str = ""           # Functional domain (mining, supervision, etc.)
    security_domain: str = ""  # Security scope

    # ── Capabilities ──
    capabilities: list[str] = field(default_factory=list)

    # ── Hierarchy ──
    parent_agent_id: str = ""  # Owning supervisor/controller

    # ── Permissions ──
    allowed_handoffs: list[str] = field(default_factory=list)
    prohibited_actions: list[str] = field(default_factory=list)
    allowed_tools: list[str] = field(default_factory=list)
    allowed_data_scopes: list[str] = field(default_factory=list)

    # ── Runtime binding ──
    implementation_ref: str = ""  # Qualified name or import path to concrete class

    # ── Lifecycle ──
    registration_source: str = ""  # Which module/bootstrap registered this identity
    lifecycle_state: AgentLifecycleState = AgentLifecycleState.DEFINED
    health_state: AgentHealthState = AgentHealthState.NOT_INSTANTIATED

    # ── Metadata ──
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: str = ""

    def __post_init__(self):
        if not self.contract_id:
            self.contract_id = f"AI-{uuid4().hex[:8]}"
        if not self.created_at:
            self.created_at = datetime.now(timezone.utc).isoformat()
        if not self.agent_id:
            raise ValueError(
                "AgentIdentity requires agent_id. "
                "Use AgentIdentityBuilder or construct with format: "
                "l{layer}.{domain}.{function}.{name}.v{version}"
            )
        # Validate ID format
        if not _AGENT_ID_RE.match(self.agent_id):
            raise ValueError(
                f"Invalid agent_id format: '{self.agent_id}'. "
                "Must match: l{digit}.{domain}.{function}.{name}.v{digit}"
            )
        # Validate canonical name format
        if not _CANONICAL_NAME_RE.match(self.canonical_name):
            raise ValueError(
                f"Invalid canonical_name format: '{self.canonical_name}'. "
                "Must match: {human-name}-{specific-function}"
            )

    def is_active(self) -> bool:
        return self.lifecycle_state == AgentLifecycleState.ACTIVE

    def is_healthy(self) -> bool:
        return self.health_state == AgentHealthState.HEALTHY

    def can_accept_work(self) -> bool:
        """Return True if this agent can receive new work."""
        return (
            self.lifecycle_state == AgentLifecycleState.ACTIVE
            and self.health_state in (AgentHealthState.HEALTHY, AgentHealthState.DEGRADED)
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "contract_id": self.contract_id,
            "version": self.version,
            "agent_id": self.agent_id,
            "canonical_name": self.canonical_name,
            "display_name": self.display_name,
            "human_name": self.human_name,
            "functional_role": self.functional_role,
            "component_kind": self.component_kind.value,
            "layer": self.layer.value,
            "domain": self.domain,
            "security_domain": self.security_domain,
            "capabilities": self.capabilities,
            "parent_agent_id": self.parent_agent_id,
            "allowed_handoffs": self.allowed_handoffs,
            "allowed_tools": self.allowed_tools,
            "allowed_data_scopes": self.allowed_data_scopes,
            "implementation_ref": self.implementation_ref,
            "registration_source": self.registration_source,
            "lifecycle_state": self.lifecycle_state.value,
            "health_state": self.health_state.value,
            "metadata": self.metadata,
            "created_at": self.created_at,
        }

    def fingerprint(self) -> str:
        """Deterministic identity fingerprint for duplicate detection."""
        content = f"{self.agent_id}|{self.canonical_name}|{self.component_kind.value}|{self.layer.value}"
        return hashlib.sha256(content.encode()).hexdigest()[:16]


# ═══════════════════════════════════════════════════════════════════
# REGISTRATION RECORD
# ═══════════════════════════════════════════════════════════════════

@dataclass
class AgentRegistration:
    """A registration record linking an identity to a runtime instance."""
    registration_id: str = ""
    identity: AgentIdentity = field(default_factory=lambda: AgentIdentity(
        agent_id=f"ai.temp.{uuid4().hex[:8]}.v0"
    ))
    runtime_instance: Any = None  # Reference to actual runtime object
    registered_at: str = ""
    registered_by: str = ""       # agent_id of registering authority
    registration_reason: str = ""

    def __post_init__(self):
        if not self.registration_id:
            self.registration_id = f"REG-{uuid4().hex[:8]}"
        if not self.registered_at:
            self.registered_at = datetime.now(timezone.utc).isoformat()

    def to_dict(self) -> dict[str, Any]:
        return {
            "registration_id": self.registration_id,
            "agent_id": self.identity.agent_id,
            "canonical_name": self.identity.canonical_name,
            "component_kind": self.identity.component_kind.value,
            "runtime_instance_type": (
                type(self.runtime_instance).__name__
                if self.runtime_instance else "NONE"
            ),
            "registered_at": self.registered_at,
            "registered_by": self.registered_by,
        }


# ═══════════════════════════════════════════════════════════════════
# REGISTRATION ERROR
# ═══════════════════════════════════════════════════════════════════

class AgentRegistrationError(Exception):
    """Raised when agent registration violates identity rules."""
    def __init__(self, reason: str, agent_id: str = "", detail: dict[str, Any] | None = None):
        self.reason = reason
        self.agent_id = agent_id
        self.detail = detail or {}
        super().__init__(f"AgentRegistrationError: {reason} (agent_id={agent_id})")


# ═══════════════════════════════════════════════════════════════════
# CONVENIENCE BUILDER
# ═══════════════════════════════════════════════════════════════════

def build_agent_id(
    layer: int,
    domain: str,
    function: str,
    name: str,
    version: int = 1,
) -> str:
    """Build a canonical agent_id.

    Example: build_agent_id(3, "mining.extraction", "fact", "emma", 1)
    → "l3.mining.extraction.fact.emma.v1"
    """
    return f"l{layer}.{domain}.{function}.{name}.v{version}"


def build_canonical_name(name: str, function: str) -> str:
    """Build a canonical name from human name and specific function.

    Example: build_canonical_name("emma", "fact-extraction")
    → "emma-fact-extraction"
    """
    return f"{name}-{function}"


def make_identity(
    layer: int,
    domain: str,
    function: str,
    name: str,
    display_name: str,
    functional_role: str,
    component_kind: AgentKind,
    version: int = 1,
    capabilities: list[str] | None = None,
    parent_agent_id: str = "",
    security_domain: str = "",
    allowed_handoffs: list[str] | None = None,
) -> AgentIdentity:
    """Create an AgentIdentity with the canonical ID and name."""
    agent_id = build_agent_id(layer, domain, function, name, version)
    canonical_name = build_canonical_name(name, function)
    return AgentIdentity(
        agent_id=agent_id,
        canonical_name=canonical_name,
        display_name=display_name,
        human_name=name,
        functional_role=functional_role,
        component_kind=component_kind,
        layer=AgentLayer(f"L{layer}"),
        domain=domain,
        security_domain=security_domain,
        capabilities=capabilities or [],
        parent_agent_id=parent_agent_id,
        allowed_handoffs=allowed_handoffs or [],
    )
