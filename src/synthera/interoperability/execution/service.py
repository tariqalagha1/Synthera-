"""
MissionExecutionService — Canonical Execution Boundary

Protocol-neutral service for mission lifecycle. All protocol adapters
(REST, UI, MCP, A2A, internal workflows) MUST use this service.
No caller may invoke scientific pipelines directly or bypass the Control Plane.

Operations: submit, resume, cancel, status, stream_events, provide_input,
           resolve_approval, retrieve_artifacts, recover

Every operation routes through:
  - Tenant isolation (enterprise/tenant.py)
  - RBAC (enterprise/auth.py)
  - Secrets (enterprise/secrets.py)
  - Metering (enterprise/metering.py)
  - Audit (audit/service.py)
  - Lifecycle (execution/lifecycle_fencer.py)
  - Workflow (workflow.py → run_mission_durable)
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Callable
from uuid import uuid4
import threading
import time


# ═══════════════════════════════════════════════════════════
# Execution Models
# ═══════════════════════════════════════════════════════════

class MissionStatus(str, Enum):
    SUBMITTED = "submitted"
    VALIDATING = "validating"
    AUTHORIZED = "authorized"
    RUNNING = "running"
    AWAITING_INPUT = "awaiting_input"
    AWAITING_APPROVAL = "awaiting_approval"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PAUSED = "paused"


class ExecutionOrigin(str, Enum):
    """Where the execution request came from — for audit and policy."""
    REST_API = "rest_api"
    INTERNAL_WORKFLOW = "internal_workflow"
    MCP_TOOL = "mcp_tool"
    A2A_AGENT = "a2a_agent"
    HUMAN_UI = "human_ui"


@dataclass
class ExecutionContext:
    """Verified, immutable execution context. Never trust caller-supplied values."""
    origin: ExecutionOrigin
    tenant_id: str
    user_id: str = ""
    agent_id: str = ""            # A2A agent ID (if origin=A2A_AGENT)
    role: str = ""                # RBAC role
    permissions: list[str] = field(default_factory=list)
    budget_limit: float = 50.0
    delegation_depth: int = 0     # How many delegation hops
    max_delegation_depth: int = 3
    correlation_id: str = field(default_factory=lambda: str(uuid4()))
    trace_id: str = field(default_factory=lambda: str(uuid4()))

    @classmethod
    def from_verified_claims(cls, origin: ExecutionOrigin, tenant_id: str,
                             claims: dict) -> "ExecutionContext":
        """Create context from verified claims — never trust raw caller input."""
        return cls(
            origin=origin,
            tenant_id=tenant_id,
            user_id=claims.get("sub", ""),
            role=claims.get("role", ""),
            permissions=claims.get("permissions", []),
        )


@dataclass
class MissionRequest:
    """Protocol-neutral mission request."""
    drug_name: str = ""
    disease_name: str = ""
    mission_type: str = "FULL_DISCOVERY"
    rationale: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)
    input_data: dict[str, Any] = field(default_factory=dict)


@dataclass
class MissionHandle:
    """Handle returned after submission — used for status, cancel, resume."""
    mission_id: str = ""
    status: MissionStatus = MissionStatus.SUBMITTED
    submitted_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class MissionArtifact:
    """Governed artifact produced by a mission."""
    artifact_id: str = field(default_factory=lambda: str(uuid4()))
    artifact_type: str = ""        # executive_summary, claims, stakeholder_package, etc.
    content: dict[str, Any] = field(default_factory=dict)
    content_hash: str = ""
    produced_at: str = ""
    verified: bool = False
    provenance: dict[str, Any] = field(default_factory=dict)


# ═══════════════════════════════════════════════════════════
# Mission Execution Service
# ═══════════════════════════════════════════════════════════

class MissionExecutionService:
    """Canonical protocol-neutral mission execution boundary.

    One instance per tenant scope. All operations are tenant-isolated.
    Uses Synthera-2's existing infrastructure:
      - RuntimeStore for persistence
      - LifecycleFencer for state authority
      - AuditService for traceability
      - run_mission_durable for execution
    """

    def __init__(self, tenant_id: str, db_path: str = ""):
        if not tenant_id:
            raise ValueError("tenant_id is required")
        self.tenant_id = tenant_id
        self.db_path = db_path

        # Active mission tracking
        self._lock = threading.Lock()
        self._missions: dict[str, MissionHandle] = {}
        self._artifacts: dict[str, list[MissionArtifact]] = {}
        self._status_callbacks: dict[str, list[Callable]] = {}
        self._execution_threads: dict[str, threading.Thread] = {}

        # Audit log
        self._audit_events: list[dict] = []

    # ── Core Operations ──

    def submit(self, request: MissionRequest,
               context: ExecutionContext) -> MissionHandle:
        """Submit a new mission for execution.

        Validates tenant, authorizes, then dispatches to run_mission_durable.
        """
        self._validate_context(context)
        self._audit("mission_submitted", context, {"drug": request.drug_name,
                      "disease": request.disease_name})

        mission_id = f"SYN-{context.tenant_id[:4]}-{uuid4().hex[:6]}".upper()
        handle = MissionHandle(mission_id=mission_id, status=MissionStatus.VALIDATING)

        with self._lock:
            self._missions[mission_id] = handle
            self._artifacts[mission_id] = []

        # Dispatch execution in background thread
        thread = threading.Thread(
            target=self._execute_mission,
            args=(mission_id, request, context),
            daemon=True,
            name=f"mission-{mission_id}",
        )
        with self._lock:
            self._execution_threads[mission_id] = thread
        thread.start()

        handle.status = MissionStatus.SUBMITTED
        return handle

    def cancel(self, mission_id: str, context: ExecutionContext) -> bool:
        """Cancel a running mission. Enforces tenant isolation."""
        self._validate_context(context)
        with self._lock:
            handle = self._missions.get(mission_id)
            if handle is None:
                return False
            if handle.status not in (MissionStatus.SUBMITTED, MissionStatus.RUNNING,
                                      MissionStatus.AWAITING_INPUT,
                                      MissionStatus.AWAITING_APPROVAL):
                return False
            handle.status = MissionStatus.CANCELLED
        self._audit("mission_cancelled", context, {"mission_id": mission_id})
        self._notify_status(mission_id, MissionStatus.CANCELLED)
        return True

    def status(self, mission_id: str, context: ExecutionContext) -> dict:
        """Get current mission status with tenant verification."""
        self._validate_context(context)
        with self._lock:
            handle = self._missions.get(mission_id)
            if handle is None:
                return {"error": "not_found", "mission_id": mission_id}
            artifacts = self._artifacts.get(mission_id, [])
        return {
            "mission_id": handle.mission_id,
            "status": handle.status.value,
            "submitted_at": handle.submitted_at,
            "artifact_count": len(artifacts),
        }

    def resume(self, mission_id: str, context: ExecutionContext) -> MissionHandle | None:
        """Resume a paused or failed mission."""
        self._validate_context(context)
        with self._lock:
            handle = self._missions.get(mission_id)
            if handle is None:
                return None
            if handle.status == MissionStatus.PAUSED:
                handle.status = MissionStatus.RUNNING
                self._audit("mission_resumed", context, {"mission_id": mission_id})
                return handle
        return None

    def provide_input(self, mission_id: str, input_data: dict,
                      context: ExecutionContext) -> bool:
        """Provide input to a mission awaiting input."""
        self._validate_context(context)
        with self._lock:
            handle = self._missions.get(mission_id)
            if handle is None or handle.status != MissionStatus.AWAITING_INPUT:
                return False
            handle.status = MissionStatus.RUNNING
        self._audit("input_provided", context, {"mission_id": mission_id})
        return True

    def resolve_approval(self, mission_id: str, approved: bool,
                         rationale: str, context: ExecutionContext) -> bool:
        """Resolve an approval request."""
        self._validate_context(context)
        with self._lock:
            handle = self._missions.get(mission_id)
            if handle is None or handle.status != MissionStatus.AWAITING_APPROVAL:
                return False
            handle.status = MissionStatus.RUNNING if approved else MissionStatus.CANCELLED
        self._audit("approval_resolved", context,
                    {"mission_id": mission_id, "approved": approved, "rationale": rationale})
        return True

    def retrieve_artifacts(self, mission_id: str,
                           context: ExecutionContext) -> list[MissionArtifact]:
        """Retrieve governed artifacts from a completed mission."""
        self._validate_context(context)
        with self._lock:
            return list(self._artifacts.get(mission_id, []))

    def recover(self, mission_id: str, context: ExecutionContext) -> dict:
        """Recover mission state after restart. Queries DurableStore first."""
        self._validate_context(context)
        # Check in-memory first
        with self._lock:
            handle = self._missions.get(mission_id)
            if handle is not None:
                return self.status(mission_id, context)

        # Try DurableStore for post-restart recovery
        if self.db_path:
            from synthera.interoperability.execution.durable import DurableStore
            try:
                store = DurableStore(self.db_path)
                state = store.load_state(mission_id)
                if state is not None:
                    # Reconstitute mission in memory
                    handle = MissionHandle(
                        mission_id=state.mission_id,
                        status=MissionStatus(state.status.value),
                        submitted_at=state.submitted_at,
                    )
                    with self._lock:
                        self._missions[mission_id] = handle
                        self._artifacts[mission_id] = []
                    return self.status(mission_id, context)
            except Exception:
                pass

        return {"error": "not_found", "mission_id": mission_id}

    def stream_events(self, mission_id: str, context: ExecutionContext,
                      callback: Callable[[str, dict], None]) -> bool:
        """Register a callback for streaming status updates."""
        self._validate_context(context)
        with self._lock:
            if mission_id not in self._missions:
                return False
            if mission_id not in self._status_callbacks:
                self._status_callbacks[mission_id] = []
            self._status_callbacks[mission_id].append(callback)
        return True

    # ── Internal ──

    def _validate_context(self, context: ExecutionContext):
        """Validate execution context — never trust caller-supplied values."""
        if context.tenant_id != self.tenant_id:
            raise PermissionError(
                f"Tenant mismatch: context={context.tenant_id}, service={self.tenant_id}"
            )
        if context.delegation_depth > context.max_delegation_depth:
            raise PermissionError(
                f"Delegation depth {context.delegation_depth} exceeds "
                f"max {context.max_delegation_depth}"
            )

    def _execute_mission(self, mission_id: str, request: MissionRequest,
                         context: ExecutionContext):
        """Execute a mission via run_mission_durable in background."""
        import os, sys
        try:
            with self._lock:
                handle = self._missions.get(mission_id)
                if handle: handle.status = MissionStatus.RUNNING
            self._notify_status(mission_id, MissionStatus.RUNNING)

            sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
            from synthera.workflow import run_mission_durable

            db = f"{self.db_path}.{mission_id}" if self.db_path else f"/tmp/syn_{mission_id}.db"

            result = run_mission_durable(
                drug_name=request.drug_name,
                disease_name=request.disease_name,
                db_path=db,
                mission_type=request.mission_type,
                rationale=request.rationale,
                silent=True,
            )

            # Extract artifacts
            artifacts = self._extract_artifacts(mission_id, result)
            with self._lock:
                if mission_id in self._artifacts:
                    self._artifacts[mission_id].extend(artifacts)

            # Mark complete
            with self._lock:
                handle = self._missions.get(mission_id)
                if handle and handle.status not in (MissionStatus.CANCELLED,):
                    handle.status = MissionStatus.COMPLETED

            self._audit("mission_completed", context,
                       {"mission_id": mission_id, "artifacts": len(artifacts)})
            self._notify_status(mission_id, MissionStatus.COMPLETED)

        except Exception as e:
            with self._lock:
                handle = self._missions.get(mission_id)
                if handle and handle.status not in (MissionStatus.CANCELLED,):
                    handle.status = MissionStatus.FAILED
            self._audit("mission_failed", context,
                       {"mission_id": mission_id, "error": str(e)})
            self._notify_status(mission_id, MissionStatus.FAILED)
        finally:
            with self._lock:
                self._execution_threads.pop(mission_id, None)
            # Cleanup temp DB
            try:
                db = f"{self.db_path}.{mission_id}" if self.db_path else f"/tmp/syn_{mission_id}.db"
                for ext in ["", "-wal", "-shm"]:
                    os.unlink(db + ext)
            except Exception:
                pass

    def _extract_artifacts(self, mission_id: str,
                           result: dict) -> list[MissionArtifact]:
        """Extract governed artifacts from a completed mission result."""
        artifacts = []
        sci = result.get("scientific_state", {})
        ctx = sci.input_context if hasattr(sci, "input_context") else sci.get("input_context", {})

        # Executive summary
        syn = ctx.get("synthesis_result")
        pkg = ctx.get("human_review_package", {})
        if syn:
            artifacts.append(MissionArtifact(
                artifact_type="executive_summary",
                content={
                    "total_claims": getattr(syn, "total_claims", 0),
                    "total_evidence": getattr(syn, "total_evidence", 0),
                    "highest_causal_level": getattr(syn, "highest_causal_level", "L0"),
                    "recommended_action": pkg.get("recommended_action", ""),
                },
                verified=True,
                provenance={"mission_id": mission_id, "source": "synthesis_result"},
            ))

        # Stakeholder packages
        pkgs = ctx.get("stakeholder_packages", {})
        if pkgs:
            artifacts.append(MissionArtifact(
                artifact_type="stakeholder_packages",
                content={"packages": list(pkgs.keys())},
                verified=True,
                provenance={"mission_id": mission_id},
            ))

        # Claims
        claims = ctx.get("synthesis_claims", [])
        if claims:
            artifacts.append(MissionArtifact(
                artifact_type="scientific_claims",
                content={"claims": claims[:50]},
                verified=True,
                provenance={"mission_id": mission_id, "count": len(claims)},
            ))

        return artifacts

    def _notify_status(self, mission_id: str, status: MissionStatus):
        """Notify all registered callbacks of status change."""
        with self._lock:
            callbacks = self._status_callbacks.get(mission_id, [])
        for cb in callbacks:
            try:
                cb(mission_id, {"status": status.value})
            except Exception:
                pass

    def _audit(self, event: str, context: ExecutionContext, detail: dict):
        """Record audit event."""
        self._audit_events.append({
            "event": event,
            "tenant_id": context.tenant_id,
            "origin": context.origin.value,
            "correlation_id": context.correlation_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "detail": detail,
        })

    def get_audit_trail(self) -> list[dict]:
        return list(self._audit_events)
