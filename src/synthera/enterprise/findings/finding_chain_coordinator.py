"""Finding Chain Coordinator — Management Workflow Integration.

Implements Section 15: routes findings through the complete management
workflow from detection to final disposition. Coordinates all specialist,
manager, QA, and supervisor roles.

Integrates with existing:
- FindingsGraph for persistent state
- FindingChainPlanner for hypothesis generation
- ChainAuthorizationGate for pre-execution validation
- ChainClaimClassifier for claim integrity
- ChainAssetGate for asset/financial validation
"""
from __future__ import annotations
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from synthera.enterprise.findings.finding_types import (
    ChainEvent, ChainEventType, ChainHypothesis,
    FindingNode, FindingNodeType, HypothesisStatus,
    PreExecutionStatus, AuthorizationStatus, ValidationStatus,
    DispositionStatus, FunctionPerspective,
    TargetedFollowUpRequest, FindingChainImpact, ConfidenceClass,
)
from synthera.enterprise.findings.findings_graph import FindingsGraph
from synthera.enterprise.findings.finding_chain_planner import FindingChainPlanner
from synthera.enterprise.findings.chain_authorization_gate import ChainAuthorizationGate
from synthera.enterprise.findings.chain_claim_classifier import ChainClaimClassifier
from synthera.enterprise.findings.chain_asset_gate import ChainAssetGate


class FindingChainCoordinator:
    """Coordinates the complete finding-chaining management workflow.

    Routes: Specialist → Manager → Functions → Evidence → Program Manager →
    Pre-Execution Gate → Manager Approval → Director Authorization →
    Specialist Execution → QA Review → Graph Update → Impact Recalculation.
    """

    def __init__(self, mission_id: str = ""):
        self.mission_id = mission_id
        self.graph = FindingsGraph()
        self.planner = FindingChainPlanner()
        self.auth_gate = ChainAuthorizationGate()
        self.claim_classifier = ChainClaimClassifier()
        self.asset_gate = ChainAssetGate()

        # Management state
        self._manager_decisions: list[dict] = []
        self._supervisor_observations: list[dict] = []
        self._blocked_actions: list[dict] = []
        self._stop_conditions: list[dict] = []

    # ── Phase 1: Finding Registration ──

    def register_finding(
        self,
        title: str,
        description: str,
        node_type: FindingNodeType = FindingNodeType.FINDING,
        source_team: str = "",
        source_agent_id: str = "",
        evidence_ids: list[str] | None = None,
        observed_fact: str | None = None,
        evidence_quality: str = "",
        confidence: str = ConfidenceClass.QUALITATIVE_CONFIDENCE_ONLY.value,
        **kwargs,
    ) -> FindingNode:
        """Register a new finding in the graph (Specialist → Manager)."""
        finding = FindingNode(
            mission_id=self.mission_id,
            node_type=node_type,
            title=title,
            description=description,
            source_team=source_team,
            source_agent_id=source_agent_id,
            evidence_ids=list(evidence_ids or []),
            observed_fact=observed_fact,
            evidence_quality=evidence_quality,
            confidence_classification=confidence,
            **kwargs,
        )
        self.graph.register_finding(finding, self.mission_id)
        return finding

    # ── Phase 2: Manager Validation ──

    def manager_validate(self, finding: FindingNode, manager_id: str,
                         decision: str, reason: str = "") -> FindingNode:
        """Manager validates finding classification and status."""
        finding.approving_manager_id = manager_id
        finding.authorization_status = decision
        finding.updated_at = datetime.now(timezone.utc).isoformat()
        finding.version += 1

        self._manager_decisions.append({
            "finding_id": finding.node_id,
            "manager_id": manager_id,
            "decision": decision,
            "reason": reason,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        return finding

    # ── Phase 3: Cross-Functional Review ──

    def broadcast_to_functions(self, finding: FindingNode) -> dict[str, Any]:
        """Share finding with all materially affected functions (Section 8)."""
        perspectives = self.planner.determine_perspectives(finding)
        self.graph._emit(ChainEventType.FINDING_BROADCAST,
                         self.mission_id, finding_id=finding.node_id,
                         reason=f"Shared with {len(perspectives)} functions")

        reviews = {}
        for p in perspectives:
            reviews[p.value] = self._generate_perspective_review(finding, p)

        return {"finding_id": finding.node_id, "perspectives": reviews}

    def _generate_perspective_review(self, finding: FindingNode,
                                     perspective: FunctionPerspective) -> dict:
        """Generate a perspective review for one function."""
        desc = finding.description.lower()
        title = finding.title.lower()

        review = {"perspective": perspective.value, "relevant": True, "observations": []}

        if perspective == FunctionPerspective.CLINICAL:
            if any(w in desc for w in ["patient", "population", "clinical", "trial"]):
                review["observations"].append("Clinical population relevance identified")
            if any(w in desc for w in ["relapse", "progression", "burden"]):
                review["observations"].append("Residual clinical burden noted")
        elif perspective == FunctionPerspective.BIOLOGY:
            if any(w in desc for w in ["pathway", "mechanism", "cell", "tissue", "receptor"]):
                review["observations"].append("Biological mechanism identified")
            if any(w in desc for w in ["compensat", "escape", "residual"]):
                review["observations"].append("Compensation/escape biology possible")
        elif perspective == FunctionPerspective.CAUSAL_INFERENCE:
            review["observations"].append("Causal level assessment required")
        elif perspective == FunctionPerspective.CONTRADICTION:
            if any(w in desc for w in ["fail", "negative", "contradict", "oppos"]):
                review["observations"].append("Contradictory signal detected")
        elif perspective == FunctionPerspective.IP_OWNERSHIP:
            if any(w in title for w in ["asset", "own", "ip", "patent", "license"]):
                review["observations"].append("Ownership/IP question raised")
        elif perspective == FunctionPerspective.COMMERCIAL:
            if any(w in desc for w in ["commercial", "market", "revenue", "buyer", "partner"]):
                review["observations"].append("Commercial relevance detected")
        elif perspective == FunctionPerspective.FINANCIAL:
            if any(w in desc for w in ["$", "revenue", "cost", "value", "price", "income"]):
                review["observations"].append("Financial claim present")

        if not review["observations"]:
            review["observations"].append("No material impact detected")
            review["relevant"] = False

        return review

    # ── Phase 4: Hypothesis Generation ──

    def generate_hypotheses(
        self,
        finding: FindingNode,
        mission_scope: dict | None = None,
        instructions: dict | None = None,
        authorization: dict | None = None,
        resources: dict | None = None,
    ) -> list[ChainHypothesis]:
        """Generate bounded follow-up hypotheses from a finding."""
        return self.planner.generate_hypotheses(
            finding, self.graph,
            mission_scope or {}, instructions or {},
            authorization or {}, resources or {},
        )

    # ── Phase 5: Pre-Execution Review ──

    def pre_execution_review(
        self,
        hypothesis: ChainHypothesis,
        finding: FindingNode,
        mission_scope: dict | None = None,
        instructions: dict | None = None,
    ) -> dict:
        """Run all authorization gates against a hypothesis."""
        result = self.auth_gate.pre_execution_check(
            hypothesis, finding,
            mission_scope or {}, instructions or {},
        )
        gate_results = self.auth_gate.check_all_gates(
            hypothesis, finding,
            mission_scope or {}, instructions or {},
            {}, {},
        )

        return {
            "hypothesis_id": hypothesis.hypothesis_id,
            "pre_execution_status": result.value,
            "gate_results": gate_results,
            "can_execute": result in (
                PreExecutionStatus.READY_TO_EXECUTE,
                PreExecutionStatus.READY_TO_EXECUTE_CONDITIONALLY,
            ),
        }

    # ── Phase 6: Manager Approval ──

    def manager_approve_hypothesis(
        self, hypothesis: ChainHypothesis, manager_id: str,
        approved: bool, conditions: str = "",
    ) -> ChainHypothesis:
        """Manager approves or blocks a chain hypothesis."""
        if approved:
            hypothesis.status = HypothesisStatus.APPROVED.value
            self.graph._emit(ChainEventType.CHAIN_HYPOTHESIS_APPROVED,
                             self.mission_id, hypothesis_id=hypothesis.hypothesis_id)
        else:
            hypothesis.status = HypothesisStatus.REJECTED.value
            self.graph._emit(ChainEventType.CHAIN_HYPOTHESIS_REJECTED,
                             self.mission_id, hypothesis_id=hypothesis.hypothesis_id)

        hypothesis.reviewed_by.append(manager_id)
        hypothesis.decided_at = datetime.now(timezone.utc).isoformat()
        return hypothesis

    # ── Phase 7: Execution & Validation ──

    def execute_chain(self, hypothesis: ChainHypothesis) -> dict:
        """Execute an approved chain hypothesis (bounded validation)."""
        if hypothesis.status not in (
            HypothesisStatus.APPROVED.value,
            HypothesisStatus.APPROVED_CONDITIONALLY.value,
        ):
            return {"executed": False, "reason": f"Not approved (status: {hypothesis.status})"}

        hypothesis.status = HypothesisStatus.EXECUTED.value
        self.graph._emit(ChainEventType.CHAIN_VALIDATION_STARTED,
                         self.mission_id, hypothesis_id=hypothesis.hypothesis_id)

        # Claim integrity check
        parent_findings = [
            self.graph.get_finding(fid) for fid in hypothesis.parent_finding_ids
            if self.graph.get_finding(fid) is not None
        ]
        violations = []
        for pf in parent_findings:
            v = self.claim_classifier.detect_integrity_violations(pf)
            violations.extend(v)

        if violations:
            return {"executed": False, "reason": "Integrity violation", "violations": violations}

        # Asset/financial validation if applicable
        asset_issues = []
        for pf in parent_findings:
            if "asset" in pf.title.lower() or pf.asset_status != "NOT_AN_ASSET":
                result = self.asset_gate.validate_asset_claim(pf)
                if result.get("blocking_issues"):
                    asset_issues.extend(result["blocking_issues"])

        # Mark as validated
        hypothesis.status = HypothesisStatus.VALIDATED.value
        self.graph._emit(ChainEventType.CHAIN_VALIDATION_COMPLETED,
                         self.mission_id, hypothesis_id=hypothesis.hypothesis_id)

        return {
            "executed": True,
            "hypothesis_id": hypothesis.hypothesis_id,
            "asset_issues": asset_issues,
            "integrity_violations": violations,
        }

    # ── Phase 8: QA Review ──

    def qa_review(self, finding: FindingNode,
                  passed: bool, issues: list[str] | None = None) -> FindingNode:
        """QA reviews evidence and claims."""
        if passed:
            finding.validation_status = ValidationStatus.VALIDATED.value
            self.graph._emit(ChainEventType.CHAIN_QA_APPROVED,
                             self.mission_id, finding_id=finding.node_id)
        else:
            finding.validation_status = ValidationStatus.INCONCLUSIVE.value
            self.graph._emit(ChainEventType.CHAIN_QA_REWORK_REQUIRED,
                             self.mission_id, finding_id=finding.node_id,
                             reason="; ".join(issues or []))
        finding.updated_at = datetime.now(timezone.utc).isoformat()
        return finding

    # ── Phase 9: Impact Recalculation ──

    def recalculate_impact(self, chain_id: str) -> FindingChainImpact:
        """Recalculate chain-level impact after updates."""
        impact = self.graph.compute_impact(chain_id)
        self.graph._emit(ChainEventType.CHAIN_IMPACT_RECALCULATED,
                         self.mission_id, chain_id=chain_id)
        return impact

    # ── Supervisor Controls ──

    def supervisor_stop(self, hypothesis_id: str, reason: str) -> dict:
        """Supervisor stops an active chain task."""
        self._stop_conditions.append({
            "hypothesis_id": hypothesis_id,
            "reason": reason,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        self.graph.block_chain(hypothesis_id, reason, "SAFETY")
        return {"stopped": True, "hypothesis_id": hypothesis_id, "reason": reason}

    def supervisor_observe(self, observation: str, severity: str = "INFO") -> dict:
        """Supervisor records an observation."""
        obs = {
            "observation": observation,
            "severity": severity,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        self._supervisor_observations.append(obs)
        return obs

    # ── Disposition ──

    def finalize(self, disposition: str) -> dict:
        """Record final disposition for the mission's chains."""
        impact = self.graph.compute_impact(self.mission_id)
        self.graph._emit(ChainEventType.CHAIN_DISPOSITION_RECORDED,
                         self.mission_id, status=disposition)
        return {
            "mission_id": self.mission_id,
            "disposition": disposition,
            "total_nodes": len(self.graph._nodes),
            "total_edges": len(self.graph._edges),
            "total_events": len(self.graph._events),
            "impact": impact.to_dict() if impact else None,
        }

    # ── Export ──

    def export_state(self) -> dict:
        """Export complete coordinator state for serialization."""
        return {
            "mission_id": self.mission_id,
            "graph": self.graph.to_dict(),
            "manager_decisions": self._manager_decisions,
            "supervisor_observations": self._supervisor_observations,
            "blocked_actions": self._blocked_actions,
            "stop_conditions": self._stop_conditions,
        }
