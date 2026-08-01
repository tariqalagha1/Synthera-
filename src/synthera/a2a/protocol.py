"""
Synthera-2 A2A Protocol — Google Agent-to-Agent Protocol Implementation

Implements the Google A2A protocol (JSON-RPC 2.0 over HTTP) for Synthera-2
as both an A2A server and A2A client.

A2A Protocol Specification:
  - Agent Card: /.well-known/agent.json — describes agent capabilities
  - Tasks: tasks/send, tasks/get, tasks/cancel — task lifecycle
  - Messages: Message/Part model for structured communication
  - Streaming: SSE for task status updates
  - Artifacts: structured output from completed tasks

This module is a native Synthera-2 capability. No external A2A SDK dependency.
Pure Python stdlib + existing Synthera-2 governance infrastructure.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4
import json
import hashlib


# ═══════════════════════════════════════════════════════════════
# A2A Core Types (per Google A2A Protocol Specification)
# ═══════════════════════════════════════════════════════════════

class TaskState(str, Enum):
    """A2A Task lifecycle states."""
    SUBMITTED = "submitted"
    WORKING = "working"
    INPUT_REQUIRED = "input-required"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


class PartType(str, Enum):
    """A2A Message Part types."""
    TEXT = "text"
    FILE = "file"
    DATA = "data"


@dataclass
class Part:
    """A content part within an A2A Message."""
    type: str = "text"               # text, file, data
    text: str = ""                    # text content
    file_uri: str = ""                # file reference
    file_mime_type: str = ""
    data: dict[str, Any] = field(default_factory=dict)  # structured data


@dataclass
class Message:
    """A2A Message — the unit of communication between agents."""
    message_id: str = field(default_factory=lambda: str(uuid4()))
    role: str = "user"               # user, agent
    parts: list[Part] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class Artifact:
    """A2A Artifact — structured output from a completed task."""
    artifact_id: str = field(default_factory=lambda: str(uuid4()))
    name: str = ""                    # human-readable name
    description: str = ""
    parts: list[Part] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class Task:
    """A2A Task — a unit of work delegated to an agent."""
    id: str = field(default_factory=lambda: str(uuid4()))
    session_id: str = ""
    context_id: str = ""
    status: TaskState = TaskState.SUBMITTED
    history: list[Message] = field(default_factory=list)
    artifacts: list[Artifact] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    error: str = ""
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = ""


@dataclass
class TaskSendParams:
    """Parameters for tasks/send JSON-RPC method."""
    id: str = ""
    session_id: str = ""
    message: Message | None = None
    accepted_output_modes: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    push_notification_config: dict[str, Any] = field(default_factory=dict)
    history_length: int = 0


@dataclass
class TaskSendResult:
    """Result from tasks/send JSON-RPC method."""
    task: Task
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class TaskGetParams:
    """Parameters for tasks/get JSON-RPC method."""
    id: str = ""
    history_length: int = 0


@dataclass
class TaskGetResult:
    """Result from tasks/get JSON-RPC method."""
    task: Task
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class TaskCancelParams:
    """Parameters for tasks/cancel JSON-RPC method."""
    id: str = ""


@dataclass
class TaskCancelResult:
    """Result from tasks/cancel JSON-RPC method."""
    task: Task
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class TaskStatusUpdateEvent:
    """SSE event for task status updates."""
    task_id: str = ""
    status: TaskState = TaskState.WORKING
    final: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


# ═══════════════════════════════════════════════════════════════
# Agent Card
# ═══════════════════════════════════════════════════════════════

@dataclass
class AgentSkill:
    """A capability/skill exposed by an A2A agent."""
    id: str = ""
    name: str = ""
    description: str = ""
    tags: list[str] = field(default_factory=list)
    examples: list[str] = field(default_factory=list)
    input_modes: list[str] = field(default_factory=lambda: ["text", "data"])
    output_modes: list[str] = field(default_factory=lambda: ["text", "data"])


@dataclass
class AgentCapabilities:
    """Agent capabilities declaration."""
    streaming: bool = False
    push_notifications: bool = False
    state_transition_history: bool = True


@dataclass
class AgentCard:
    """A2A Agent Card — served at /.well-known/agent.json.

    This is the discovery document that describes Synthera-2's capabilities
    to external A2A agents. It declares:
      - What tasks Synthera-2 can perform
      - What inputs it accepts
      - What outputs it produces
      - How to connect
    """
    name: str = "Synthera-2"
    description: str = (
        "Synthera-2 Therapeutic Discovery Engine — AI-native drug repurposing "
        "platform. Discovers, synthesizes, and ranks drug repurposing candidates "
        "through evidence-based scientific reasoning with full provenance."
    )
    url: str = "http://localhost:9100"  # Default A2A endpoint
    provider: dict[str, str] = field(default_factory=lambda: {
        "organization": "Synthera Platform",
        "url": "https://synthera.ai",
    })
    version: str = "2.0.0"
    documentation_url: str = ""
    capabilities: AgentCapabilities = field(default_factory=AgentCapabilities)
    authentication: dict[str, Any] = field(default_factory=dict)
    default_input_modes: list[str] = field(default_factory=lambda: ["text", "data"])
    default_output_modes: list[str] = field(default_factory=lambda: ["text", "data"])
    skills: list[AgentSkill] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "url": self.url,
            "provider": self.provider,
            "version": self.version,
            "documentationUrl": self.documentation_url,
            "capabilities": {
                "streaming": self.capabilities.streaming,
                "pushNotifications": self.capabilities.push_notifications,
                "stateTransitionHistory": self.capabilities.state_transition_history,
            },
            "authentication": self.authentication,
            "defaultInputModes": self.default_input_modes,
            "defaultOutputModes": self.default_output_modes,
            "skills": [
                {
                    "id": s.id,
                    "name": s.name,
                    "description": s.description,
                    "tags": s.tags,
                    "examples": s.examples,
                    "inputModes": s.input_modes,
                    "outputModes": s.output_modes,
                }
                for s in self.skills
            ],
        }


# ═══════════════════════════════════════════════════════════════
# JSON-RPC 2.0 Envelope
# ═══════════════════════════════════════════════════════════════

class JSONRPCErrorCode:
    PARSE_ERROR = -32700
    INVALID_REQUEST = -32600
    METHOD_NOT_FOUND = -32601
    INVALID_PARAMS = -32602
    INTERNAL_ERROR = -32603
    TASK_NOT_FOUND = -32001
    TASK_NOT_CANCELABLE = -32002
    PUSH_NOTIFICATION_NOT_SUPPORTED = -32003
    UNSUPPORTED_OPERATION = -32004


@dataclass
class JSONRPCRequest:
    """JSON-RPC 2.0 Request."""
    jsonrpc: str = "2.0"
    id: str = ""
    method: str = ""
    params: dict[str, Any] = field(default_factory=dict)


@dataclass
class JSONRPCResponse:
    """JSON-RPC 2.0 Response."""
    jsonrpc: str = "2.0"
    id: str = ""
    result: dict[str, Any] | None = None
    error: dict[str, Any] | None = None

    @classmethod
    def success(cls, req_id: str, result: dict) -> JSONRPCResponse:
        return cls(jsonrpc="2.0", id=req_id, result=result)

    @classmethod
    def error_response(cls, req_id: str, code: int, message: str,
                       data: dict | None = None) -> JSONRPCResponse:
        err = {"code": code, "message": message}
        if data:
            err["data"] = data
        return cls(jsonrpc="2.0", id=req_id, error=err)

    def to_dict(self) -> dict:
        d = {"jsonrpc": self.jsonrpc, "id": self.id}
        if self.result is not None:
            d["result"] = self.result
        if self.error is not None:
            d["error"] = self.error
        return d


# ═══════════════════════════════════════════════════════════════
# Synthera-2 A2A Task Mapping
# ═══════════════════════════════════════════════════════════════

@dataclass
class A2AMissionMapping:
    """Maps an A2A task to a Synthera-2 mission.

    This is the bridge between the A2A protocol and Synthera-2's
    internal workflow — every A2A task becomes a governed mission
    with full lifecycle, audit, and provenance.
    """
    a2a_task_id: str = ""
    synthera_mission_id: str = ""
    drug_name: str = ""
    disease_name: str = ""
    mission_type: str = "FULL_DISCOVERY"
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    completed_at: str = ""
    status: str = "pending"
    correlation_hash: str = ""

    def compute_hash(self) -> str:
        raw = f"{self.a2a_task_id}|{self.synthera_mission_id}|{self.drug_name}|{self.disease_name}"
        return hashlib.sha256(raw.encode()).hexdigest()[:16]


# ═══════════════════════════════════════════════════════════════
# A2A Agent Registry Entry
# ═══════════════════════════════════════════════════════════════

@dataclass
class RegisteredAgent:
    """An external A2A agent that Synthera-2 can delegate tasks to."""
    agent_id: str = ""
    name: str = ""
    url: str = ""                      # A2A endpoint URL
    agent_card: dict[str, Any] = field(default_factory=dict)
    skills: list[str] = field(default_factory=list)
    approved: bool = False             # Must be explicitly approved
    max_concurrent_tasks: int = 3
    timeout_seconds: int = 300
    registered_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    last_health_check: str = ""
    is_healthy: bool = True
    uses_mcp_internally: bool = False  # Agent advertises MCP tool usage
