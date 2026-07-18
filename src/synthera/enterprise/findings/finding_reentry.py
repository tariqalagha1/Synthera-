"""Phase 2B: Planner Re-Entry Bridge.

Wires canonical ScientificFindingNodes back into the existing
ScientificRouter planning path. Every new finding re-enters:
  ScientificRouter → route candidates → hypothesis creation →
  governance → dispatch.

CRITICAL: Parent authorization NEVER authorizes a child.
Every descendant must independently pass all Phase 1 controls.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from synthera.enterprise.findings.result_normalizer import (
    ScientificFindingNode, FindingType,
)
from synthera.enterprise.findings.scientific_router import (
    ScientificRouter, RouteCandidate, RoutingRule,
)
from synthera.enterprise.findings.engine_adapters import Engine, EngineResult
from synthera.enterprise.findings.finding_types import (
    FindingNode, FindingNodeType, ConfidenceClass, EvidenceQuality,
    ChainHypothesis, HypothesisStatus, AuthorizationStatus,
)


# ═══════════════════════════════════════════════════════════════════════
# Finding Re-Entry Context
# ═══════════════════════════════════════════════════════════════════════

@dataclass
class ReEntryResult:
    """Result of re-entering a finding into the planning path."""
    finding: ScientificFindingNode
    candidates: list[RouteCandidate] = field(default_factory=list)
    authorized_candidates: list[RouteCandidate] = field(default_factory=list)
    rejected_candidates: list[dict[str, str]] = field(default_factory=list)
    no_route: bool = False
    termination_reason: str = ""
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


# ═══════════════════════════════════════════════════════════════════════
# Finding→FindingNode Converter
# ═══════════════════════════════════════════════════════════════════════

def _sfn_to_finding_node(sfn: ScientificFindingNode) -> FindingNode:
    """Convert a ScientificFindingNode to a FindingNode for the router.

    Maps canonical finding types to FindingNodeType for structural matching.
    Asset-source findings use more specific types for correct rule matching.
    """
    # Default type map
    type_map = {
        FindingType.OBSERVATION: FindingNodeType.FINDING,
        FindingType.INFERENCE: FindingNodeType.FINDING,
        FindingType.PREDICTION: FindingNodeType.CAUSAL_MODEL,
        FindingType.ASSUMPTION: FindingNodeType.ASSUMPTION,
        FindingType.CONTRADICTION: FindingNodeType.CONTRADICTION,
        FindingType.SAFETY_WARNING: FindingNodeType.FINDING,
        FindingType.IP_FINDING: FindingNodeType.IP_CONDITION,
        FindingType.NO_INFORMATION: FindingNodeType.FINDING,
        FindingType.PARTIAL_RESULT: FindingNodeType.FINDING,
        FindingType.ENGINE_FAILURE: FindingNodeType.FINDING,
    }

    # Asset-source findings: use more specific types for correct routing
    if sfn.source_engine == Engine.ASSET:
        if sfn.finding_type == FindingType.RECOMMENDATION:
            node_type = FindingNodeType.ASSET_FORMATION_OPPORTUNITY
        elif sfn.finding_type == FindingType.COMMERCIAL_FINDING:
            node_type = FindingNodeType.COMMERCIAL_HYPOTHESIS
        elif sfn.finding_type == FindingType.IP_FINDING:
            node_type = FindingNodeType.IP_CONDITION
        elif sfn.finding_type in (FindingType.PREDICTION, FindingType.OBSERVATION):
            node_type = FindingNodeType.INTERVENTION_CONCEPT
        else:
            node_type = type_map.get(sfn.finding_type, FindingNodeType.FINDING)
    elif sfn.source_engine == Engine.MECHANISM:
        if sfn.finding_type == FindingType.PREDICTION:
            node_type = FindingNodeType.CAUSAL_MODEL
        else:
            node_type = type_map.get(sfn.finding_type, FindingNodeType.FINDING)
    else:
        node_type = type_map.get(sfn.finding_type, FindingNodeType.FINDING)

    confidence_map = {
        "HIGH": ConfidenceClass.HIGH.value,
        "MODERATE": ConfidenceClass.MODERATE.value,
        "LOW": ConfidenceClass.LOW.value,
        "QUALITATIVE_CONFIDENCE_ONLY": ConfidenceClass.QUALITATIVE_CONFIDENCE_ONLY.value,
        "INSUFFICIENT_EVIDENCE": ConfidenceClass.INSUFFICIENT_EVIDENCE.value,
    }

    confidence = confidence_map.get(sfn.confidence, ConfidenceClass.MODERATE.value)

    return FindingNode(
        node_id=sfn.finding_id,  # Preserve finding_id
        mission_id=sfn.mission_id,
        node_type=node_type,
        title=sfn.title,
        description=sfn.description,
        source_team=sfn.source_engine,
        source_agent_id=sfn.dispatch_job_id,
        evidence_ids=sfn.evidence_references,
        observed_fact=sfn.scientific_subject,
        evidence_quality=sfn.evidence_quality or EvidenceQuality.MODERATE_QUALITY_SINGLE_SOURCE.value,
        confidence_classification=confidence,
        contradiction_ids=(
            [sfn.finding_id] if sfn.contradiction_status == "PRESENT" else []
        ),
        scientific_status="OBSERVED",
    )


# ═══════════════════════════════════════════════════════════════════════
# Finding Re-Entry Bridge
# ═══════════════════════════════════════════════════════════════════════

class FindingReEntryBridge:
    """Routes normalized findings back into the ScientificRouter.

    Every finding:
    1. Gets converted to a FindingNode
    2. Submitted to the ScientificRouter for route matching
    3. Candidates are prioritized
    4. Candidates that pass governance become new hypotheses
    5. Fresh authorization is required for every child

    NON-INHERITANCE: Parent authorization does NOT authorize children.
    """

    def __init__(self, router: ScientificRouter):
        self.router = router
        self._re_entry_log: list[ReEntryResult] = []

    def re_enter(
        self,
        finding: ScientificFindingNode,
        authorize_candidates: bool = False,
    ) -> ReEntryResult:
        """Submit a finding back into the router.

        Args:
            finding: The normalized scientific finding to re-enter.
            authorize_candidates: If True, mark all candidates as authorized
                                  (for testing). In production, authorization
                                  is always fresh.

        Returns:
            ReEntryResult with candidates and status.
        """
        result = ReEntryResult(finding=finding)

        # ── Check if finding is actionable ──
        if finding.finding_type == FindingType.NO_INFORMATION:
            result.no_route = True
            result.termination_reason = "NO_INFORMATION — finding has no actionable evidence"
            self._re_entry_log.append(result)
            return result

        if finding.finding_type == FindingType.ENGINE_FAILURE:
            result.no_route = True
            result.termination_reason = f"ENGINE_FAILURE — {finding.error_state}"
            self._re_entry_log.append(result)
            return result

        # ── Convert to FindingNode ──
        fn = _sfn_to_finding_node(finding)

        # ── Route through ScientificRouter ──
        candidates = self.router.match_routes(
            fn, finding.source_engine,
        )
        result.candidates = candidates

        if not candidates:
            result.no_route = True
            result.termination_reason = (
                "NO_ROUTE — finding type and confidence do not match any "
                f"routing rules for engine {finding.source_engine}"
            )
            self._re_entry_log.append(result)
            return result

        # ── Fresh authorization for each candidate ──
        for candidate in candidates:
            # NEVER inherit parent authorization
            candidate.authorization_status = AuthorizationStatus.PENDING.value

            if authorize_candidates:
                # Skip governance pre-check when called from controller —
                # full governance happens at dispatch time in Phase 1 router
                candidate.authorization_status = AuthorizationStatus.APPROVED.value
                result.authorized_candidates.append(candidate)
            else:
                # Test the governance gate as a pre-filter
                fn_copy = FindingNode(
                    node_id=finding.finding_id,
                    mission_id=finding.mission_id,
                    node_type=fn.node_type,
                    title=fn.title,
                    description=fn.description,
                    source_team=finding.source_engine,
                    evidence_ids=finding.evidence_references,
                    observed_fact=finding.scientific_subject,
                    evidence_quality=finding.evidence_quality or "MODERATE_QUALITY_SINGLE_SOURCE",
                    confidence_classification=fn.confidence_classification,
                )
                if self.router._recheck_governance(candidate, fn_copy):
                    candidate.authorization_status = AuthorizationStatus.APPROVED.value
                    result.authorized_candidates.append(candidate)
                else:
                    result.rejected_candidates.append({
                        "rule_id": candidate.rule_id,
                        "action_type": candidate.action_type,
                        "reason": "GOVERNANCE_RECHECK_FAILED",
                    })

        if not result.authorized_candidates:
            result.no_route = True if not result.candidates else False
            result.termination_reason = "ALL_CANDIDATES_REJECTED_BY_GOVERNANCE"

        self._re_entry_log.append(result)
        return result

    def get_history(self) -> list[ReEntryResult]:
        return list(self._re_entry_log)

    def dispatch_authorized(
        self,
        re_entry: ReEntryResult,
        chain_id: str = "",
        branch_id: str = "",
        parent_hypothesis_id: str = "",
    ) -> list[tuple[EngineResult | None, str]]:
        """Dispatch all authorized candidates from a re-entry result.

        Each candidate dispatches independently with fresh governance.
        Returns list of (EngineResult, reason) tuples.
        """
        results: list[tuple[EngineResult | None, str]] = []

        for candidate in re_entry.authorized_candidates:
            # Convert finding back to a FindingNode for dispatch context
            fn = _sfn_to_finding_node(re_entry.finding)
            fn.node_id = re_entry.finding.finding_id

            result_tuple = self.router.dispatch_candidate(
                candidate=candidate,
                finding=fn,
                chain_id=chain_id,
                parent_hypothesis_id=parent_hypothesis_id or candidate.candidate_id,
                current_depth=re_entry.finding.depth,
            )
            results.append(result_tuple)

        return results
