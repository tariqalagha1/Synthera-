"""
MISSION 006A — Supervisor Registry & Capability-First Router
=============================================================
Deterministic supervisor routing with domain-based capability matching.
Enforces: workers cannot delegate, supervisors cannot exceed domain scope,
wrong-domain work gets typed redirect, cycle detection on handoffs.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set, Tuple

from synthera.enterprise.orchestration.m006a.types import (
    DelegationContract,
    OrgLevel,
    SupervisorContract,
    SupervisorDomain,
    SupervisorRegistryEntry,
    TypedHandoffContract,
    WorkerCapabilityContract,
)


# ── Capability-to-domain mapping ────────────────────────────────────────────

DOMAIN_CAPABILITIES: Dict[SupervisorDomain, List[str]] = {
    SupervisorDomain.ARCHITECTURE: ["system_design", "contract_review", "arch_decision"],
    SupervisorDomain.ENGINEERING: ["implementation", "code_review", "integration"],
    SupervisorDomain.DURABLE_EXECUTION: ["job_lifecycle", "checkpoint", "recovery", "lease"],
    SupervisorDomain.QUALITY_EVIDENCE: ["validation", "evidence_review", "certification"],
    SupervisorDomain.INFRASTRUCTURE: ["deployment", "scaling", "monitoring"],
    SupervisorDomain.PRODUCT_COMMERCIAL: ["pricing", "market_fit", "roadmap"],
    SupervisorDomain.SCIENTIFIC: ["hypothesis", "experiment", "analysis"],
    SupervisorDomain.SECURITY_DIRECTOR: ["sec_oversight", "risk_assessment", "compliance"],
    SupervisorDomain.APPLICATION_SECURITY: ["app_sec", "code_scan", "vuln_assessment"],
    SupervisorDomain.INFRASTRUCTURE_SECURITY: ["net_sec", "cloud_sec", "container_sec"],
    SupervisorDomain.IDENTITY_ACCESS: ["iam", "auth", "rbac", "mfa"],
    SupervisorDomain.DATA_PRIVACY: ["pii", "encryption", "data_classification"],
    SupervisorDomain.SUPPLY_CHAIN_SECURITY: ["dependency_scan", "sbom", "vendor_review"],
    SupervisorDomain.AI_AGENT_SECURITY: ["prompt_sec", "agent_boundary", "tool_sec"],
    SupervisorDomain.OFFENSIVE_VALIDATION: ["pentest", "red_team", "exploit_validation"],
}


class SupervisorRegistry:
    """
    Deterministic supervisor registry with capability-first routing.

    Enforces:
    - Workers cannot delegate or spawn (by default)
    - Supervisors cannot exceed domain or capability scope
    - Wrong-domain work produces typed redirect
    - Cycle detection on handoff graphs
    - Cannot approve own output
    """

    def __init__(self):
        self._supervisors: Dict[str, SupervisorRegistryEntry] = {}
        self._workers: Dict[str, WorkerCapabilityContract] = {}
        self._handoff_graph: Dict[str, Set[str]] = defaultdict(set)  # source → {destinations}
        self._active_delegations: Dict[str, DelegationContract] = {}  # idempotency_key → contract

    # ── Registration ────────────────────────────────────────────────────────

    def register_supervisor(self, contract: SupervisorContract) -> SupervisorRegistryEntry:
        """Register a supervisor. Rejects duplicate supervisor_id."""
        if contract.supervisor_id in self._supervisors:
            raise ValueError(f"Supervisor {contract.supervisor_id} already registered")
        entry = SupervisorRegistryEntry(contract=contract)
        self._supervisors[contract.supervisor_id] = entry
        return entry

    def register_worker(self, contract: WorkerCapabilityContract) -> WorkerCapabilityContract:
        """Register a worker. Rejects duplicate worker_id."""
        if contract.worker_id in self._workers:
            raise ValueError(f"Worker {contract.worker_id} already registered")
        if contract.supervisor_id not in self._supervisors:
            raise ValueError(f"Supervisor {contract.supervisor_id} not found for worker {contract.worker_id}")
        self._workers[contract.worker_id] = contract
        self._supervisors[contract.supervisor_id].active_workers += 1
        return contract

    # ── Capability-first routing ────────────────────────────────────────────

    def route_to_supervisor(
        self, required_capability: str
    ) -> Tuple[Optional[SupervisorContract], str]:
        """
        Find a supervisor with the required capability.
        Returns (supervisor_contract, reason).
        """
        matches = []
        for entry in self._supervisors.values():
            domain_caps = DOMAIN_CAPABILITIES.get(entry.contract.domain, [])
            if required_capability in domain_caps or required_capability in entry.contract.registered_capabilities:
                matches.append(entry)

        if not matches:
            return None, f"No supervisor found for capability: {required_capability}"

        if len(matches) == 1:
            entry = matches[0]
            if entry.can_accept_work():
                return entry.contract, f"Routed to {entry.contract.supervisor_id} ({entry.contract.domain.value})"
            else:
                return None, f"Supervisor {entry.contract.supervisor_id} at capacity"

        # Multiple matches: prefer the one with explicit capability registration
        for entry in matches:
            if required_capability in entry.contract.registered_capabilities and entry.can_accept_work():
                return entry.contract, f"Routed to {entry.contract.supervisor_id} (explicit capability match)"

        # Fall back to first available
        for entry in matches:
            if entry.can_accept_work():
                return entry.contract, f"Routed to {entry.contract.supervisor_id} (first available)"

        return None, "All matching supervisors at capacity"

    def validate_domain_routing(
        self, worker: WorkerCapabilityContract, requested_domain: SupervisorDomain
    ) -> Tuple[bool, str]:
        """
        Check if a worker is authorized for the requested domain.
        Workers cannot operate outside their registered domain.
        """
        if worker.domain != requested_domain:
            return False, f"REDIRECT: worker {worker.worker_id} domain={worker.domain.value}, requested={requested_domain.value}"
        return True, "Domain match"

    # ── Delegation enforcement ─────────────────────────────────────────────

    def validate_delegation(self, delegation: DelegationContract) -> Tuple[bool, str]:
        """
        Validate a delegation request against organizational rules.

        Returns (is_valid, reason).
        """
        # Rule: Workers cannot delegate by default
        source_worker = self._workers.get(delegation.source)
        if source_worker and not source_worker.can_delegate:
            return False, f"DENIED: worker {delegation.source} cannot delegate"

        # Rule: Workers cannot spawn
        if source_worker and not source_worker.can_spawn:
            # Workers can only return results, not create downstream work
            if delegation.parent_job_id:
                return False, f"DENIED: worker {delegation.source} cannot spawn child jobs"

        # Rule: Duplicate delegation (idempotency)
        if delegation.idempotency_key in self._active_delegations:
            return False, f"DENIED: duplicate delegation (idempotency key exists)"

        # Rule: Source supervisor must exist
        if delegation.source in self._supervisors:
            pass  # supervisor delegating — allowed
        elif source_worker:
            pass  # worker with can_delegate — allowed
        else:
            return False, f"DENIED: source {delegation.source} not found in registry"

        # Rule: Destination must exist
        if delegation.destination not in self._workers:
            return False, f"DENIED: destination worker {delegation.destination} not registered"

        self._active_delegations[delegation.idempotency_key] = delegation
        return True, "Delegation accepted"

    # ── Handoff enforcement ────────────────────────────────────────────────

    def validate_handoff(self, handoff: TypedHandoffContract) -> Tuple[bool, str]:
        """
        Validate a cross-supervisor handoff.

        Returns (is_valid, reason).
        """
        source = self._supervisors.get(handoff.source_supervisor_id)
        if not source:
            return False, f"DENIED: source supervisor {handoff.source_supervisor_id} not found"

        dest = self._supervisors.get(handoff.destination_supervisor_id)
        if not dest:
            return False, f"DENIED: destination supervisor {handoff.destination_supervisor_id} not found"

        # Rule: Source must be authorized to handoff to destination domain
        if not source.can_handoff_to(handoff.destination_domain):
            return False, f"DENIED: supervisor {handoff.source_supervisor_id} cannot handoff to {handoff.destination_domain.value}"

        # Rule: Cycle detection — check if destination already handed off to source
        dest_set = self._handoff_graph.get(handoff.destination_supervisor_id, set())
        if handoff.source_supervisor_id in dest_set:
            return False, f"DENIED: cycle detected — {handoff.source_supervisor_id} already handed off to {handoff.destination_supervisor_id}"

        # Rule: Handoff count limit (checked against supervisor's active_handoffs)
        if source.active_handoffs >= 3:
            return False, f"DENIED: supervisor {handoff.source_supervisor_id} exceeded maximum handoffs (3)"

        self._handoff_graph[handoff.source_supervisor_id].add(handoff.destination_supervisor_id)
        source.active_handoffs += 1
        return True, f"Handoff from {handoff.source_supervisor_id} to {handoff.destination_supervisor_id} accepted"

    # ── Self-validation enforcement ────────────────────────────────────────

    def validate_independence(self, producer_id: str, validator_id: str) -> Tuple[bool, str]:
        """Ensure validator differs from producer."""
        if producer_id == validator_id:
            return False, "DENIED: self-validation — validator must differ from producer"

        # Also check: validator must not be under same supervisor if producer is a worker
        producer_worker = self._workers.get(producer_id)
        validator_worker = self._workers.get(validator_id)

        if producer_worker and validator_worker:
            if producer_worker.supervisor_id == validator_worker.supervisor_id:
                return False, "DENIED: validator under same supervisor as producer"

        return True, "Independent validation confirmed"

    # ── Query methods ──────────────────────────────────────────────────────

    def get_supervisor(self, supervisor_id: str) -> Optional[SupervisorRegistryEntry]:
        return self._supervisors.get(supervisor_id)

    def get_worker(self, worker_id: str) -> Optional[WorkerCapabilityContract]:
        return self._workers.get(worker_id)

    def list_supervisors(self) -> List[SupervisorRegistryEntry]:
        return list(self._supervisors.values())

    def list_workers(self) -> List[WorkerCapabilityContract]:
        return list(self._workers.values())

    def get_handoff_count(self, supervisor_id: str) -> int:
        return len(self._handoff_graph.get(supervisor_id, set()))

    def get_active_delegations(self) -> int:
        return len(self._active_delegations)

    def has_cycle(self) -> bool:
        """Check if the handoff graph has any cycles."""
        visited = set()
        rec_stack = set()

        def dfs(node):
            visited.add(node)
            rec_stack.add(node)
            for neighbor in self._handoff_graph.get(node, set()):
                if neighbor not in visited:
                    if dfs(neighbor):
                        return True
                elif neighbor in rec_stack:
                    return True
            rec_stack.discard(node)
            return False

        for node in self._handoff_graph:
            if node not in visited:
                if dfs(node):
                    return True
        return False
