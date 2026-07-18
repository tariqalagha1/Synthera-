"""Phase 2C: Scientific Chain Controller — Continuation & State Management.

Coordinates existing components (ScientificRouter, FindingReEntryBridge,
result normalizers, budget tracker, duplicate detector) without duplicating
their internal logic.

Implements:
- ChainState tracking
- ContinuationDecision after each result
- Parallel sibling continuation (independent only)
- Sequential dependent hop enforcement
- Termination coordination
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from synthera.enterprise.findings.engine_adapters import Engine, EngineResult
from synthera.enterprise.findings.result_normalizer import (
    ScientificFindingNode, FindingType, normalize_result,
)
from synthera.enterprise.findings.scientific_router import (
    ScientificRouter, RouteCandidate,
)
from synthera.enterprise.findings.finding_reentry import (
    FindingReEntryBridge, ReEntryResult,
)
from synthera.enterprise.findings.finding_types import AuthorizationStatus


# ═══════════════════════════════════════════════════════════════════════
# Continuation Decision Types
# ═══════════════════════════════════════════════════════════════════════

class ContinuationDecision(str, Enum):
    CONTINUE = "CONTINUE"
    CONTINUE_PARALLEL = "CONTINUE_PARALLEL"
    WAIT_FOR_ACTIVE_SIBLINGS = "WAIT_FOR_ACTIVE_SIBLINGS"
    TERMINATE_BRANCH = "TERMINATE_BRANCH"
    TERMINATE_CHAIN = "TERMINATE_CHAIN"
    REQUIRE_HUMAN_REVIEW = "REQUIRE_HUMAN_REVIEW"
    NO_ACTIONABLE_ROUTE = "NO_ACTIONABLE_ROUTE"


@dataclass
class ContinuationResult:
    """Result of a continuation evaluation."""
    decision: ContinuationDecision = ContinuationDecision.NO_ACTIONABLE_ROUTE
    reason_code: str = ""
    eligible_findings: list[ScientificFindingNode] = field(default_factory=list)
    eligible_hypotheses: list[ReEntryResult] = field(default_factory=list)
    rejected_candidates: list[dict] = field(default_factory=list)
    next_depth: int = 0
    budget_snapshot: dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


# ═══════════════════════════════════════════════════════════════════════
# Chain State
# ═══════════════════════════════════════════════════════════════════════

@dataclass
class ChainState:
    """Complete state of a discovery chain."""
    mission_id: str = ""
    chain_id: str = field(default_factory=lambda: str(uuid4()))
    root_finding_id: str = ""

    # Depth
    current_depth: int = 0
    maximum_depth_reached: int = 0

    # Branch tracking
    active_branches: list[str] = field(default_factory=list)
    completed_branches: list[str] = field(default_factory=list)
    terminated_branches: list[str] = field(default_factory=list)

    # Counts
    total_findings: int = 0
    total_candidates: int = 0
    total_hypotheses: int = 0
    total_authorized: int = 0
    total_rejected: int = 0
    total_dispatches: int = 0
    total_engine_failures: int = 0

    # Assets
    active_assets: list[str] = field(default_factory=list)
    backup_assets: list[str] = field(default_factory=list)
    terminated_assets: list[str] = field(default_factory=list)

    # Issues
    contradictions: list[str] = field(default_factory=list)
    pending_human_reviews: list[str] = field(default_factory=list)

    # Termination
    terminal_status: str = ""

    # Budget
    consumed_budget: dict[str, Any] = field(default_factory=dict)
    budget_snapshot: dict[str, Any] = field(default_factory=dict)

    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = ""

    def to_dict(self) -> dict:
        return {
            "mission_id": self.mission_id,
            "chain_id": self.chain_id,
            "root_finding_id": self.root_finding_id,
            "current_depth": self.current_depth,
            "maximum_depth_reached": self.maximum_depth_reached,
            "active_branches": self.active_branches,
            "completed_branches": self.completed_branches,
            "terminated_branches": self.terminated_branches,
            "total_findings": self.total_findings,
            "total_candidates": self.total_candidates,
            "total_hypotheses": self.total_hypotheses,
            "total_authorized": self.total_authorized,
            "total_rejected": self.total_rejected,
            "total_dispatches": self.total_dispatches,
            "total_engine_failures": self.total_engine_failures,
            "active_assets": self.active_assets,
            "backup_assets": self.backup_assets,
            "terminated_assets": self.terminated_assets,
            "contradictions": self.contradictions,
            "pending_human_reviews": self.pending_human_reviews,
            "terminal_status": self.terminal_status,
            "consumed_budget": self.consumed_budget,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


# ═══════════════════════════════════════════════════════════════════════
# Scientific Chain Controller
# ═══════════════════════════════════════════════════════════════════════

class ScientificChainController:
    """Coordinates finding→dispatch→normalize→re-enter loop.

    Delegates to existing components:
    - ScientificRouter for matching and dispatch
    - FindingReEntryBridge for re-entry
    - result_normalizer for normalization
    - ChainBudgetTracker for budget enforcement
    - DuplicateDetector for duplicate prevention

    Does NOT duplicate their internal logic.
    """

    def __init__(
        self,
        router: ScientificRouter,
        bridge: FindingReEntryBridge,
    ):
        self.router = router
        self.bridge = bridge
        self.state: ChainState | None = None

        # Execution log
        self._execution_log: list[dict] = []

    def initialize_chain(
        self,
        root_finding: ScientificFindingNode,
        mission_id: str = "",
    ) -> ChainState:
        """Initialize a new chain from a root finding."""
        self.state = ChainState(
            mission_id=mission_id or root_finding.mission_id,
            root_finding_id=root_finding.finding_id,
            current_depth=root_finding.depth,
            maximum_depth_reached=root_finding.depth,
            total_findings=1,
        )
        self._execution_log.append({
            "event": "CHAIN_INITIALIZED",
            "chain_id": self.state.chain_id,
            "root_finding_id": root_finding.finding_id,
            "source_engine": root_finding.source_engine,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        return self.state

    def evaluate_continuation(
        self,
        findings: list[ScientificFindingNode],
        current_depth: int,
    ) -> ContinuationResult:
        """Evaluate whether and how the chain should continue.

        After each normalized result, determines:
        - Did the result create actionable findings?
        - Has a termination condition been reached?
        - Is depth/budget available?
        - Is the next operation a duplicate?
        - Should work continue sequentially or in parallel?

        Args:
            findings: New findings from the last engine execution.
            current_depth: Current depth in the chain.

        Returns:
            ContinuationResult with decision and eligible hypotheses.
        """
        result = ContinuationResult(next_depth=current_depth)

        # ── Update state ──
        if self.state:
            self.state.total_findings += len(findings)
            self.state.current_depth = current_depth
            self.state.maximum_depth_reached = max(
                self.state.maximum_depth_reached, current_depth,
            )
            self.state.budget_snapshot = self.router.budget.get_report()

        result.budget_snapshot = self.router.budget.get_report()

        # ── Check kill switch ──
        kill_reason = self.router.kill_switch_reason()
        if kill_reason:
            if "BUDGET" in kill_reason or "MISSION" in kill_reason:
                return self._decide(ContinuationDecision.TERMINATE_CHAIN,
                                    f"KILL_SWITCH: {kill_reason}", result)
            if "DEPTH" in kill_reason:
                return self._decide(ContinuationDecision.TERMINATE_BRANCH,
                                    f"KILL_SWITCH: {kill_reason}", result)

        # ── Check depth explicitly (router checks it at dispatch, we check here for continuation) ──
        ok_depth, depth_reason = self.router.budget.check_depth(current_depth)
        if not ok_depth:
            return self._decide(ContinuationDecision.TERMINATE_BRANCH,
                                f"DEPTH_LIMIT: {depth_reason}", result)

        # ── No findings = no action ──
        if not findings:
            return self._decide(ContinuationDecision.NO_ACTIONABLE_ROUTE,
                                "No findings produced", result)

        # ── Check each finding for actionability ──
        actionable = []
        for f in findings:
            if f.finding_type in (FindingType.NO_INFORMATION, FindingType.ENGINE_FAILURE):
                continue
            actionable.append(f)

        if not actionable:
            return self._decide(ContinuationDecision.NO_ACTIONABLE_ROUTE,
                                "No actionable findings", result)

        # ── Re-enter each actionable finding ──
        eligible_hypotheses: list[ReEntryResult] = []
        for f in actionable:
            re_entry = self.bridge.re_enter(f, authorize_candidates=True)
            if not re_entry.no_route and re_entry.authorized_candidates:
                # Authorize candidates for dispatch
                for c in re_entry.authorized_candidates:
                    c.authorization_status = AuthorizationStatus.APPROVED.value
                eligible_hypotheses.append(re_entry)
            elif re_entry.no_route:
                result.rejected_candidates.append({
                    "finding_id": f.finding_id,
                    "reason": re_entry.termination_reason,
                })

        result.eligible_findings = actionable
        result.eligible_hypotheses = eligible_hypotheses

        if not eligible_hypotheses:
            return self._decide(ContinuationDecision.NO_ACTIONABLE_ROUTE,
                                "No eligible hypotheses after re-entry", result)

        # ── Determine sequential vs parallel ──
        if len(eligible_hypotheses) > 1:
            # Check if siblings are independent
            independent = self._are_siblings_independent(eligible_hypotheses)
            if independent:
                return self._decide(ContinuationDecision.CONTINUE_PARALLEL,
                                    f"{len(eligible_hypotheses)} independent siblings",
                                    result)
            else:
                return self._decide(ContinuationDecision.CONTINUE,
                                    f"{len(eligible_hypotheses)} dependent siblings — sequential",
                                    result)

        # Single eligible hypothesis
        return self._decide(ContinuationDecision.CONTINUE,
                            "Single eligible hypothesis", result)

    def _are_siblings_independent(
        self, hypotheses: list[ReEntryResult],
    ) -> bool:
        """Check if sibling hypotheses are independent enough for parallel dispatch.

        NOT independent if:
        - They target the same engine with the same subject
        - One may invalidate another
        - They mutate the same asset state
        - They are semantic duplicates
        """
        if len(hypotheses) <= 1:
            return True

        # Check for same engine + same subject
        engines_subjects = set()
        for h in hypotheses:
            key = (h.finding.source_engine, h.finding.scientific_subject)
            if key in engines_subjects:
                return False  # Same engine on same subject — dependent
            engines_subjects.add(key)

        # Check for cross-engine dependency (e.g., EVIDENCE→MECHANISM and EVIDENCE→ASSET on same finding)
        # If both come from the same parent finding, they may be interdependent
        parent_ids = set(h.finding.parent_finding_id for h in hypotheses)
        if len(parent_ids) == 1 and len(hypotheses) > 1:
            # Same parent, different targets — could be independent
            # but conservative: treat as sequential if both modify the same subject
            return False

        return True

    def _decide(
        self,
        decision: ContinuationDecision,
        reason: str,
        result: ContinuationResult,
    ) -> ContinuationResult:
        result.decision = decision
        result.reason_code = reason
        if self.state:
            self.state.updated_at = datetime.now(timezone.utc).isoformat()
            if decision in (ContinuationDecision.TERMINATE_BRANCH,
                           ContinuationDecision.TERMINATE_CHAIN):
                self.state.terminal_status = decision.value
        return result

    def execute_continuation(
        self,
        continuation: ContinuationResult,
    ) -> list[tuple[EngineResult | None, str]]:
        """Execute all eligible hypotheses from a continuation decision.

        Dispatches sequentially or in parallel depending on the decision.
        """
        all_results: list[tuple[EngineResult | None, str]] = []

        for re_entry in continuation.eligible_hypotheses:
            depth = continuation.next_depth
            results = self.bridge.dispatch_authorized(
                re_entry=re_entry,
                chain_id=self.state.chain_id if self.state else "",
                branch_id=re_entry.finding.finding_id,
                parent_hypothesis_id=re_entry.finding.parent_hypothesis_id,
            )
            # Update depth for each dispatch
            for engine_result, reason in results:
                if engine_result:
                    self.state.total_dispatches += 1
                    if engine_result.status == "FAILED":
                        self.state.total_engine_failures += 1
                else:
                    self.state.total_rejected += 1

            all_results.extend(results)

        return all_results

    def normalize_and_continue(
        self,
        dispatch_results: list[tuple[EngineResult | None, str]],
        dispatch_contexts: list[dict[str, Any]],
        current_depth: int,
    ) -> tuple[list[ScientificFindingNode], ContinuationResult]:
        """Full cycle: normalize results, evaluate continuation.

        Returns (new_findings, continuation_decision).
        """
        all_findings: list[ScientificFindingNode] = []

        for (engine_result, reason), context in zip(
            dispatch_results, dispatch_contexts,
        ):
            if engine_result:
                findings = normalize_result(engine_result, {
                    **context,
                    "depth": current_depth + 1,
                })
                all_findings.extend(findings)
            else:
                # Rejected dispatch — create a terminal finding
                all_findings.append(ScientificFindingNode(
                    mission_id=context.get("mission_id", ""),
                    chain_id=context.get("chain_id", ""),
                    parent_finding_id=context.get("parent_finding_id", ""),
                    source_engine=context.get("target_engine", ""),
                    triggering_engine=context.get("source_engine", ""),
                    finding_type=FindingType.NO_INFORMATION,
                    scientific_subject=context.get("normalized_subject", ""),
                    title=f"Dispatch rejected: {reason}",
                    description=f"Dispatch was rejected: {reason}",
                    depth=current_depth + 1,
                ))

        # Evaluate continuation
        continuation = self.evaluate_continuation(
            all_findings, current_depth + 1,
        )

        return all_findings, continuation

    def run_chain_cycle(
        self,
        input_findings: list[ScientificFindingNode],
        current_depth: int,
        dispatch_contexts: list[dict[str, Any]] | None = None,
    ) -> tuple[list[ScientificFindingNode], ContinuationResult]:
        """Run one full chain cycle: normalize → re-enter → dispatch → normalize → evaluate.

        This is the main entry point for the continuous feedback loop.
        Call this in a while loop until termination.
        """
        if self.state is None:
            raise RuntimeError("Chain not initialized. Call initialize_chain() first.")

        # Step 1: Evaluate continuation from input findings
        continuation = self.evaluate_continuation(input_findings, current_depth)

        if continuation.decision in (
            ContinuationDecision.TERMINATE_BRANCH,
            ContinuationDecision.TERMINATE_CHAIN,
            ContinuationDecision.REQUIRE_HUMAN_REVIEW,
            ContinuationDecision.NO_ACTIONABLE_ROUTE,
        ):
            return input_findings, continuation

        # Step 2: Execute continuation (dispatch)
        dispatch_results = self.execute_continuation(continuation)

        # Step 3: Normalize results and evaluate next continuation
        contexts = dispatch_contexts or [{}] * len(dispatch_results)
        return self.normalize_and_continue(
            dispatch_results, contexts, current_depth,
        )

    def get_chain_report(self) -> dict:
        """Return comprehensive chain state report."""
        if not self.state:
            return {"error": "Chain not initialized"}
        return {
            "state": self.state.to_dict(),
            "router_report": self.router.get_report(),
            "execution_log": list(self._execution_log),
        }
