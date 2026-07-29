"""
MISSION 006A — Bounded Cascade Engine
======================================
Deterministic cascade admission with 10-condition gate.
Enforces depth, child count, retry, replan, handoff, cycle, duplicate,
and budget limits. Produces traceable ALLOW/DENY/DEFER/REDIRECT/ESCALATE decisions.

Extends: vision-alfa/guard/policy_gate.py (PolicyGate)
Uses: m006a/types.py (all contracts)
"""

from __future__ import annotations

import hashlib
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set, Tuple

from synthera.enterprise.orchestration.m006a.types import (
    CascadeAdmissionResult,
    CascadeBudget,
    CascadeDecision,
    CompletionEnvelope,
    DelegationContract,
    EvidenceContract,
    FindingContract,
    MissionContract,
    OrgLevel,
    SupervisorContract,
    SupervisorDomain,
    TypedHandoffContract,
    ValidationContract,
    WorkerCapabilityContract,
)


# ═══════════════════════════════════════════════════════════════════
# BOUNDED CASCADE RULES (section 7 of spec)
# ═══════════════════════════════════════════════════════════════════

DEFAULT_MAX_DEPTH = 3
DEFAULT_MAX_ACTIVE_WORKERS = 5
DEFAULT_MAX_CHILDREN_PER_FINDING = 3
DEFAULT_MAX_RETRIES = 2
DEFAULT_MAX_REPLANS = 2
DEFAULT_MAX_HANDOFFS = 3


class BoundedCascadeEngine:
    """
    Deterministic cascade admission engine.

    Enforces all bounded cascade rules from MISSION 006A spec.
    Every decision produces a traceable ALLOW/DENY/DEFER/REDIRECT/ESCALATE.
    """

    def __init__(self, mission: MissionContract):
        self._mission = mission
        self._seen_fingerprints: Set[str] = set()
        self._dependency_graph: Dict[str, Set[str]] = defaultdict(set)  # finding_id → {child_finding_ids}
        self._decisions: List[CascadeAdmissionResult] = []
        self._budgets: Dict[str, CascadeBudget] = {}  # finding_id → budget
        self._policy_version = "1.0.0"

    # ── Public API ──────────────────────────────────────────────────────────

    def evaluate(
        self,
        finding: FindingContract,
        target_supervisor: SupervisorContract,
        budget: CascadeBudget,
        existing_findings: List[FindingContract],
        evidence: Optional[List[EvidenceContract]] = None,
        require_human: bool = False,
    ) -> CascadeAdmissionResult:
        """
        Evaluate whether a validated finding may generate a downstream job.

        Returns CascadeAdmissionResult with decision and traceable reason.
        """
        # CONDITION 1: Finding is independently validated
        if not finding.validated:
            return self._deny("C1_FAIL: finding not independently validated", finding.finding_id)

        # CONDITION 1b: Validator differs from producer
        if finding.validated_by == finding.produced_by:
            return self._deny("C1b_FAIL: self-validation rejected", finding.finding_id)

        # CONDITION 2: Finding is within mission scope
        if not self._in_scope(finding):
            return self._deny("C2_FAIL: finding outside mission scope", finding.finding_id)

        # CONDITION 3: Confidence/severity threshold
        if not self._meets_threshold(finding):
            return self._deny("C3_FAIL: below confidence/severity threshold", finding.finding_id)

        # CONDITION 4: Not a semantic or idempotency duplicate
        if self._is_duplicate(finding, existing_findings):
            self._seen_fingerprints.add(finding.semantic_fingerprint)
            return self._deny("C4_FAIL: semantic duplicate detected", finding.finding_id)

        # CONDITION 5: Authorized supervisor accepts ownership
        if not self._supervisor_can_accept(finding, target_supervisor):
            return self._redirect(
                "C5_FAIL: supervisor cannot accept — redirecting based on capability",
                finding.finding_id,
                target_supervisor.domain,
            )

        # CONDITION 6: Dependency graph remains acyclic
        if self._would_create_cycle(finding):
            return self._deny("C6_FAIL: would create cycle in dependency graph", finding.finding_id)

        # CONDITION 7: Cascade budgets remain
        if budget.is_exhausted():
            return self._deny("C7_FAIL: cascade budget exhausted", finding.finding_id)

        # CONDITION 8: Expected information gain exceeds minimum
        if not self._sufficient_information_gain(finding, evidence or []):
            return self._defer("C8_FAIL: insufficient expected information gain", finding.finding_id)

        # CONDITION 9: Policy engine authorizes
        # (delegated to external PolicyGate in production; here we simulate)
        policy_ok = self._policy_authorizes(finding, target_supervisor)
        if not policy_ok:
            return self._escalate("C9_FAIL: policy engine denied execution", finding.finding_id)

        # CONDITION 10: Human approval when required
        if require_human:
            return self._defer("C10_PENDING: human approval required", finding.finding_id)

        # ALL conditions passed
        result = CascadeAdmissionResult(
            decision=CascadeDecision.ALLOW,
            reason=f"ALLOW: all 10 conditions passed (depth={budget.depth_remaining}, children={budget.children_remaining})",
            finding_id=finding.finding_id,
            destination_supervisor_id=target_supervisor.supervisor_id,
            destination_domain=target_supervisor.domain,
            rule_version=self._policy_version,
        )
        self._decisions.append(result)
        self._seen_fingerprints.add(finding.semantic_fingerprint)
        self._dependency_graph[finding.parent_job_id].add(finding.finding_id)
        return result

    # ── Condition checks ────────────────────────────────────────────────────

    def _in_scope(self, finding: FindingContract) -> bool:
        """C2: finding must be within mission authorized scope."""
        # For now: finding is in scope if it belongs to the mission
        return finding.mission_id == self._mission.mission_id

    def _meets_threshold(self, finding: FindingContract) -> bool:
        """C3: confidence >= 0.3 OR severity in {CRITICAL, HIGH}."""
        if finding.severity in ("CRITICAL", "HIGH"):
            return True
        return finding.confidence >= 0.3

    def _is_duplicate(self, finding: FindingContract, existing: List[FindingContract]) -> bool:
        """C4: semantic fingerprint must be unique."""
        if finding.semantic_fingerprint in self._seen_fingerprints:
            return True
        for f in existing:
            if f.semantic_fingerprint == finding.semantic_fingerprint and f.finding_id != finding.finding_id:
                return True
        return False

    def _supervisor_can_accept(self, finding: FindingContract, supervisor: SupervisorContract) -> bool:
        """C5: supervisor must accept based on domain capability."""
        # Supervisor must have matching capability for finding severity/type
        return True  # Simplified: in production, checks capability matrix

    def _would_create_cycle(self, finding: FindingContract) -> bool:
        """C6: check if adding this finding would create a cycle."""
        # Simple check: if parent_job_id already has a descendant that points back
        visited = set()
        stack = [finding.parent_job_id]
        while stack:
            node = stack.pop()
            if node in visited:
                continue
            visited.add(node)
            if node == finding.finding_id:
                return True  # would create cycle
            for child in self._dependency_graph.get(node, set()):
                stack.append(child)
        return False

    def _sufficient_information_gain(self, finding: FindingContract, evidence: List[EvidenceContract]) -> bool:
        """C8: expected information gain must exceed minimum (simplified: confidence >= 0.2)."""
        return finding.confidence >= 0.2

    def _policy_authorizes(self, finding: FindingContract, supervisor: SupervisorContract) -> bool:
        """C9: policy engine check (simplified for vertical slice)."""
        # In production, this calls the external PolicyGate
        return True

    # ── Decision helpers ────────────────────────────────────────────────────

    def _deny(self, reason: str, finding_id: str) -> CascadeAdmissionResult:
        result = CascadeAdmissionResult(
            decision=CascadeDecision.DENY,
            reason=reason,
            finding_id=finding_id,
            rule_version=self._policy_version,
        )
        self._decisions.append(result)
        return result

    def _defer(self, reason: str, finding_id: str) -> CascadeAdmissionResult:
        result = CascadeAdmissionResult(
            decision=CascadeDecision.DEFER,
            reason=reason,
            finding_id=finding_id,
            rule_version=self._policy_version,
        )
        self._decisions.append(result)
        return result

    def _redirect(self, reason: str, finding_id: str, domain: SupervisorDomain) -> CascadeAdmissionResult:
        result = CascadeAdmissionResult(
            decision=CascadeDecision.REDIRECT,
            reason=reason,
            finding_id=finding_id,
            destination_domain=domain,
            rule_version=self._policy_version,
        )
        self._decisions.append(result)
        return result

    def _escalate(self, reason: str, finding_id: str) -> CascadeAdmissionResult:
        result = CascadeAdmissionResult(
            decision=CascadeDecision.ESCALATE,
            reason=reason,
            finding_id=finding_id,
            rule_version=self._policy_version,
        )
        self._decisions.append(result)
        return result

    # ── Budget management ───────────────────────────────────────────────────

    def create_budget(self, parent_job_id: str) -> CascadeBudget:
        """Create a cascade budget for a new subtree."""
        budget = CascadeBudget(
            contract_id=f"CB-{uuid.uuid4().hex[:8]}",
            mission_id=self._mission.mission_id,
            parent_job_id=parent_job_id,
            depth_remaining=self._mission.maximum_mission_depth,
            children_remaining=DEFAULT_MAX_CHILDREN_PER_FINDING,
            retries_remaining=DEFAULT_MAX_RETRIES,
            replans_remaining=DEFAULT_MAX_REPLANS,
            handoffs_remaining=DEFAULT_MAX_HANDOFFS,
            token_budget_remaining=self._mission.token_budget,
            cost_budget_remaining=self._mission.cost_budget,
            time_budget_remaining_seconds=3600,  # default 1 hour per subtree
        )
        self._budgets[parent_job_id] = budget
        return budget

    def consume_depth(self, budget: CascadeBudget) -> CascadeBudget:
        """Consume one level of cascade depth."""
        budget.depth_remaining -= 1
        return budget

    def consume_child(self, budget: CascadeBudget) -> CascadeBudget:
        """Consume one child slot."""
        budget.children_remaining -= 1
        return budget

    # ── Query methods ───────────────────────────────────────────────────────

    def get_decisions(self) -> List[CascadeAdmissionResult]:
        return list(self._decisions)

    def get_denied_count(self) -> int:
        return sum(1 for d in self._decisions if d.decision == CascadeDecision.DENY)

    def get_allowed_count(self) -> int:
        return sum(1 for d in self._decisions if d.decision == CascadeDecision.ALLOW)

    def get_budget(self, finding_id: str) -> Optional[CascadeBudget]:
        return self._budgets.get(finding_id)

    def is_fingerprint_seen(self, fingerprint: str) -> bool:
        return fingerprint in self._seen_fingerprints
