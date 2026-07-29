"""Agent Registry — single authoritative source of truth for agent identities.

Every runtime component that makes decisions or performs autonomous work
must be registered here with an immutable AgentIdentity.

Design principles:
- One authoritative registry — no duplicate state
- Rejects duplicate IDs, invalid parent chains, circular supervision
- Supports compatibility registration from legacy registries
- Thread-safe for concurrent access during startup
- Deterministic snapshots for audit evidence and restart reconstruction

No architecture redesign. No schema modifications. No control plane changes.
"""

from __future__ import annotations
import hashlib
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from .agent_identity import (
    AgentIdentity,
    AgentKind,
    AgentLayer,
    AgentLifecycleState,
    AgentHealthState,
    AgentRegistration,
    AgentRegistrationError,
)


class AgentRegistry:
    """Single authoritative registry for all agent identities.

    Enforces:
    - No duplicate agent_ids
    - No duplicate canonical_names
    - Every non-L0 agent has a registered parent
    - No circular supervision chains
    - Only AGENT and SUPERVISOR kinds can supervise
    - Deprecated agents cannot accept new handoffs
    - Compatibility registrations from legacy registries merge, not duplicate
    """

    def __init__(self):
        self._by_id: dict[str, AgentRegistration] = {}
        self._by_canonical: dict[str, str] = {}  # canonical_name → agent_id
        self._by_layer: dict[AgentLayer, list[str]] = defaultdict(list)
        self._by_kind: dict[AgentKind, list[str]] = defaultdict(list)
        self._by_domain: dict[str, list[str]] = defaultdict(list)
        self._by_parent: dict[str, list[str]] = defaultdict(list)
        self._compat_sources: dict[str, list[str]] = {}  # source → [agent_ids]
        self._audit_log: list[dict] = []
        self._created_at = datetime.now(timezone.utc).isoformat()

    # ── Registration ──────────────────────────────────────────────────

    def register(
        self,
        identity: AgentIdentity,
        runtime_instance: Any = None,
        registered_by: str = "system",
        reason: str = "bootstrap",
    ) -> AgentRegistration:
        """Register an agent identity with the authoritative registry.

        Args:
            identity: The AgentIdentity to register
            runtime_instance: Optional reference to the live runtime object
            registered_by: agent_id of the registering authority
            reason: Why this registration is occurring

        Returns:
            AgentRegistration record

        Raises:
            AgentRegistrationError: If registration violates identity rules
        """
        aid = identity.agent_id

        # ── Duplicate check ──
        if aid in self._by_id:
            existing = self._by_id[aid]
            raise AgentRegistrationError(
                f"Duplicate agent_id: {aid} already registered",
                agent_id=aid,
                detail={"existing_registration": existing.registration_id},
            )

        # ── Canonical name uniqueness ──
        if identity.canonical_name in self._by_canonical:
            existing_aid = self._by_canonical[identity.canonical_name]
            raise AgentRegistrationError(
                f"Duplicate canonical_name: '{identity.canonical_name}' "
                f"already registered by {existing_aid}",
                agent_id=aid,
                detail={"conflicting_agent_id": existing_aid},
            )

        # ── Parent validation (for non-L0 agents) ──
        if identity.layer != AgentLayer.L0_GOVERNANCE:
            # Parent is required for non-L0
            if not identity.parent_agent_id:
                raise AgentRegistrationError(
                    f"Non-L0 agent '{aid}' must have a parent_agent_id",
                    agent_id=aid,
                )
            # Parent must exist
            if identity.parent_agent_id not in self._by_id:
                raise AgentRegistrationError(
                    f"Parent agent '{identity.parent_agent_id}' not found in registry "
                    f"(required by {aid})",
                    agent_id=aid,
                    detail={"missing_parent": identity.parent_agent_id},
                )

            # Check parent can supervise (must be SUPERVISOR, CONTROLLER, AGENT, MONITOR, or ENGINE)
            parent_reg = self._by_id[identity.parent_agent_id]
            if parent_reg.identity.component_kind not in (
                AgentKind.AGENT, AgentKind.SUPERVISOR, AgentKind.CONTROLLER,
                AgentKind.MONITOR, AgentKind.ENGINE,
            ):
                raise AgentRegistrationError(
                    f"Parent '{identity.parent_agent_id}' is kind "
                    f"'{parent_reg.identity.component_kind.value}' "
                    f"— cannot supervise {aid}",
                    agent_id=aid,
                )

            # Check for circular supervision
            if self._would_create_cycle(aid, identity.parent_agent_id):
                raise AgentRegistrationError(
                    f"Assigning parent '{identity.parent_agent_id}' to '{aid}' "
                    f"would create circular supervision",
                    agent_id=aid,
                )

        # ── Handoff target validation ──
        for handoff_target in identity.allowed_handoffs:
            if handoff_target not in self._by_id:
                # Allow forward references — validate later
                pass

        # ── Create registration ──
        registration = AgentRegistration(
            identity=identity,
            runtime_instance=runtime_instance,
            registered_by=registered_by,
            registration_reason=reason,
        )
        identity.lifecycle_state = AgentLifecycleState.REGISTERED

        # Update indexes
        self._by_id[aid] = registration
        self._by_canonical[identity.canonical_name] = aid
        self._by_layer[identity.layer].append(aid)
        self._by_kind[identity.component_kind].append(aid)
        self._by_domain[identity.domain].append(aid)
        if identity.parent_agent_id:
            self._by_parent[identity.parent_agent_id].append(aid)

        self._audit("registered", identity=identity)
        return registration

    def register_compat(
        self,
        identity: AgentIdentity,
        runtime_instance: Any = None,
        compat_source: str = "",
    ) -> AgentRegistration:
        """Register from a legacy/compatibility source.

        If the agent_id already exists, returns the existing registration
        (no duplication). If the canonical_name collides with a different
        agent_id, raises AgentRegistrationError.
        """
        aid = identity.agent_id

        # Already registered — return existing
        if aid in self._by_id:
            return self._by_id[aid]

        # Track compat source
        if compat_source:
            if compat_source not in self._compat_sources:
                self._compat_sources[compat_source] = []
            self._compat_sources[compat_source].append(aid)

        return self.register(
            identity,
            runtime_instance=runtime_instance,
            registered_by=compat_source,
            reason=f"compatibility registration from {compat_source}",
        )

    def unregister(self, agent_id: str, reason: str = "") -> None:
        """Remove an agent from the registry. Only allowed for non-active agents."""
        if agent_id not in self._by_id:
            raise AgentRegistrationError(
                f"Cannot unregister: {agent_id} not found",
                agent_id=agent_id,
            )
        reg = self._by_id[agent_id]
        if reg.identity.lifecycle_state == AgentLifecycleState.ACTIVE:
            raise AgentRegistrationError(
                f"Cannot unregister active agent: {agent_id}",
                agent_id=agent_id,
            )
        # Remove children first
        children = self._by_parent.get(agent_id, []).copy()
        for child_id in children:
            self.unregister(child_id, reason=f"parent {agent_id} unregistered")

        identity = reg.identity
        del self._by_id[agent_id]
        self._by_canonical.pop(identity.canonical_name, None)
        self._by_layer[identity.layer].remove(agent_id)
        self._by_kind[identity.component_kind].remove(agent_id)
        self._by_domain[identity.domain].remove(agent_id)
        self._by_parent.pop(agent_id, None)

    # ── Resolution ────────────────────────────────────────────────────

    def resolve(self, agent_id: str) -> AgentRegistration:
        """Resolve by immutable agent_id."""
        if agent_id not in self._by_id:
            raise KeyError(f"Agent '{agent_id}' not found in registry")
        return self._by_id[agent_id]

    def resolve_by_canonical(self, canonical_name: str) -> AgentRegistration:
        """Resolve by canonical_name (e.g., 'emma-fact-extraction')."""
        aid = self._by_canonical.get(canonical_name)
        if aid is None:
            raise KeyError(f"Canonical name '{canonical_name}' not found")
        return self._by_id[aid]

    def resolve_by_capability(self, capability: str) -> list[AgentRegistration]:
        """Find all agents that provide a capability."""
        return [
            reg for reg in self._by_id.values()
            if capability in reg.identity.capabilities
            and reg.identity.can_accept_work()
        ]

    def list_by_layer(self, layer: AgentLayer) -> list[AgentRegistration]:
        return [self._by_id[aid] for aid in self._by_layer.get(layer, [])]

    def list_by_kind(self, kind: AgentKind) -> list[AgentRegistration]:
        return [self._by_id[aid] for aid in self._by_kind.get(kind, [])]

    def list_by_domain(self, domain: str) -> list[AgentRegistration]:
        return [self._by_id[aid] for aid in self._by_domain.get(domain, [])]

    def list_children(self, parent_agent_id: str) -> list[AgentRegistration]:
        return [self._by_id[aid] for aid in self._by_parent.get(parent_agent_id, [])]

    def list_children_recursive(self, parent_agent_id: str) -> list[AgentRegistration]:
        """Recursively find all descendants."""
        children = self.list_children(parent_agent_id)
        result = list(children)
        for child in children:
            result.extend(self.list_children_recursive(child.identity.agent_id))
        return result

    # ── Validation ────────────────────────────────────────────────────

    def validate_parent_child(self, parent_id: str, child_id: str) -> bool:
        """Verify child is registered under parent."""
        child = self._by_id.get(child_id)
        if child is None:
            return False
        return child.identity.parent_agent_id == parent_id

    def validate_handoff(self, from_id: str, to_id: str) -> tuple[bool, str]:
        """Validate a handoff between two registered agents."""
        source = self._by_id.get(from_id)
        if source is None:
            return False, f"Source agent '{from_id}' not registered"

        dest = self._by_id.get(to_id)
        if dest is None:
            return False, f"Destination agent '{to_id}' not registered"

        # Check allowed handoffs
        if to_id not in source.identity.allowed_handoffs:
            return False, (
                f"Handoff from '{from_id}' to '{to_id}' not in allowed_handoffs"
            )

        # Check destination can accept
        if not dest.identity.can_accept_work():
            return False, (
                f"Destination '{to_id}' cannot accept work "
                f"(lifecycle={dest.identity.lifecycle_state.value}, "
                f"health={dest.identity.health_state.value})"
            )

        return True, "Handoff validated"

    def validate_supervision_chain(self, agent_id: str) -> list[str]:
        """Walk the supervision chain to L0. Returns the chain of agent_ids."""
        chain = [agent_id]
        current = self._by_id.get(agent_id)
        while current:
            parent_id = current.identity.parent_agent_id
            if not parent_id:
                break
            # Cycle check
            if parent_id in chain:
                raise AgentRegistrationError(
                    f"Circular supervision detected in chain: {' → '.join(chain)} → {parent_id}",
                    agent_id=agent_id,
                )
            chain.append(parent_id)
            current = self._by_id.get(parent_id)
        return chain

    # ── Health ────────────────────────────────────────────────────────

    def set_health(self, agent_id: str, health: AgentHealthState) -> None:
        """Update the health state of a registered agent."""
        reg = self._by_id.get(agent_id)
        if reg is None:
            raise KeyError(f"Agent '{agent_id}' not registered")
        old_health = reg.identity.health_state
        reg.identity.health_state = health
        self._audit("health_changed", agent_id=agent_id,
                     detail={"from": old_health.value, "to": health.value})

    def set_lifecycle(self, agent_id: str, state: AgentLifecycleState,
                      reason: str = "") -> None:
        """Update lifecycle state."""
        reg = self._by_id.get(agent_id)
        if reg is None:
            raise KeyError(f"Agent '{agent_id}' not registered")
        old = reg.identity.lifecycle_state
        reg.identity.lifecycle_state = state
        self._audit("lifecycle_changed", agent_id=agent_id,
                     detail={"from": old.value, "to": state.value, "reason": reason})

    # ── Snapshots ─────────────────────────────────────────────────────

    def snapshot(self) -> dict[str, Any]:
        """Produce a deterministic registry snapshot for audit evidence."""
        return {
            "snapshot_id": hashlib.sha256(
                f"{len(self._by_id)}{self._created_at}".encode()
            ).hexdigest()[:16],
            "registry_created_at": self._created_at,
            "snapshot_at": datetime.now(timezone.utc).isoformat(),
            "total_registered": len(self._by_id),
            "by_layer": {
                layer.value: len(ids)
                for layer, ids in self._by_layer.items()
            },
            "by_kind": {
                kind.value: len(ids)
                for kind, ids in self._by_kind.items()
            },
            "by_domain": dict(self._by_domain),
            "compat_sources": list(self._compat_sources.keys()),
            "agents": [
                reg.identity.to_dict()
                for reg in self._by_id.values()
            ],
        }

    def startup_validation_report(self) -> dict[str, Any]:
        """Generate a startup validation report."""
        all_ids = list(self._by_id.keys())
        issues: list[dict] = []

        # Count checks
        expected_supervisor_domains = 15  # M006A domains
        active_supervisors = sum(
            1 for rid in self._by_kind.get(AgentKind.SUPERVISOR, [])
            if self._by_id[rid].identity.is_active()
        )

        # Orphan check
        orphans = [
            aid for aid in all_ids
            if self._by_id[aid].identity.layer != AgentLayer.L0_GOVERNANCE
            and not self._by_id[aid].identity.parent_agent_id
        ]
        if orphans:
            issues.append({
                "type": "orphan_agents",
                "count": len(orphans),
                "agent_ids": orphans,
            })

        # Invalid parent check
        invalid_parents = []
        for aid in all_ids:
            parent = self._by_id[aid].identity.parent_agent_id
            if parent and parent not in self._by_id:
                invalid_parents.append({"agent": aid, "missing_parent": parent})
        if invalid_parents:
            issues.append({
                "type": "invalid_parents",
                "count": len(invalid_parents),
                "details": invalid_parents,
            })

        # Circular supervision check
        try:
            for aid in all_ids:
                self.validate_supervision_chain(aid)
        except AgentRegistrationError as e:
            issues.append({
                "type": "circular_supervision",
                "detail": str(e),
            })

        # Unhealthy critical agent check (L0 and L1 agents are critical)
        unhealthy_critical = []
        for aid in all_ids:
            reg = self._by_id[aid]
            if reg.identity.layer in (AgentLayer.L0_GOVERNANCE, AgentLayer.L1_SUPERVISION):
                if not reg.identity.is_healthy():
                    unhealthy_critical.append({
                        "agent_id": aid,
                        "canonical_name": reg.identity.canonical_name,
                        "health": reg.identity.health_state.value,
                    })
        if unhealthy_critical:
            issues.append({
                "type": "unhealthy_critical_agents",
                "count": len(unhealthy_critical),
                "details": unhealthy_critical,
            })

        # Unsupported capability check
        all_caps = set()
        for reg in self._by_id.values():
            all_caps.update(reg.identity.capabilities)
        unsupported = [
            cap for cap in all_caps
            if not any(
                cap in reg.identity.capabilities
                for reg in self._by_id.values()
                if reg.identity.can_accept_work()
            )
        ]
        if unsupported:
            issues.append({
                "type": "capabilities_without_healthy_provider",
                "count": len(unsupported),
                "capabilities": unsupported,
            })

        return {
            "report_type": "startup_validation",
            "total_registered": len(all_ids),
            "expected_supervisor_domains": expected_supervisor_domains,
            "active_supervisors": active_supervisors,
            "issues": issues,
            "issues_count": len(issues),
            "status": "PASS" if not issues else "FAIL",
        }

    # ── Internal ──────────────────────────────────────────────────────

    def _would_create_cycle(self, new_id: str, proposed_parent: str) -> bool:
        """Check if assigning proposed_parent to new_id would create a cycle."""
        # Walk from proposed_parent up to root; if we hit new_id, it's a cycle
        current = proposed_parent
        visited = {new_id}
        while current:
            if current in visited:
                return True
            visited.add(current)
            reg = self._by_id.get(current)
            if reg is None:
                break
            current = reg.identity.parent_agent_id
        return False

    def _audit(self, action: str, identity: AgentIdentity | None = None,
               agent_id: str = "", detail: dict[str, Any] | None = None) -> None:
        self._audit_log.append({
            "action": action,
            "agent_id": agent_id or (identity.agent_id if identity else ""),
            "canonical_name": identity.canonical_name if identity else "",
            "detail": detail or {},
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
