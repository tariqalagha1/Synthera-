"""
R4: Human Review Package Generator

When a mission reaches HOLD or HUMAN_REVIEW_PENDING, generates a structured
review package containing all information needed for a domain expert to make
a decision: mission summary, evidence summary, unresolved gates, contradictory
findings, candidates requiring review, and recommended action.

BREAK 5 REPAIR: Governance → Human Review.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4
from typing import Any

from synthera.state.schema import WorkflowState, LifecycleStage, GateResult


@dataclass
class HumanReviewPackage:
    """Complete review package for human decision-maker."""
    package_id: str = field(default_factory=lambda: str(uuid4()))
    mission_id: str = ""
    generated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    # Mission context
    drug_name: str = ""
    disease_name: str = ""
    mission_type: str = ""

    # Current state
    current_stage: str = ""
    hold_reasons: list[str] = field(default_factory=list)

    # Evidence summary
    total_evidence: int = 0
    total_claims: int = 0
    claims_with_provenance: int = 0
    internal_knowledge_claims: int = 0
    best_causal_level: str = "L0"
    degradation_events: list[dict] = field(default_factory=list)

    # Gate status
    passed_gates: list[str] = field(default_factory=list)
    failed_gates: list[str] = field(default_factory=list)
    hold_gates: list[str] = field(default_factory=list)

    # Contradictions
    contradiction_count: int = 0
    contradictions: list[dict] = field(default_factory=list)

    # Candidates
    ranked_candidates: list[dict] = field(default_factory=list)
    top_candidate: dict | None = None

    # Recommendation
    recommended_action: str = ""  # APPROVE, RETURN, REJECT, TERMINATE
    action_rationale: str = ""
    reviewer_instructions: list[str] = field(default_factory=list)


class HumanReviewGenerator:
    """Generate structured human review packages from workflow state."""

    @staticmethod
    def generate(state: WorkflowState) -> HumanReviewPackage:
        """Generate a review package from the current workflow state.

        Args:
            state: Current WorkflowState at HOLD or HUMAN_REVIEW_PENDING.

        Returns:
            HumanReviewPackage with all information for reviewer.
        """
        sci = state.scientific_state
        ctrl = state.control_state
        ctx = sci.input_context

        pkg = HumanReviewPackage(
            mission_id=ctrl.workflow_id,
            drug_name=ctx.get("drug_name", sci.normalized_entities.get("drug_name", "")),
            disease_name=ctx.get("disease_name", sci.normalized_entities.get("disease_name", "")),
            mission_type=ctx.get("mission_type", ""),
            current_stage=ctrl.stage.value if hasattr(ctrl.stage, "value") else str(ctrl.stage),
        )

        # Hold reasons
        pkg.hold_reasons = list(ctrl.hold_reasons) if hasattr(ctrl, "hold_reasons") else []

        # Evidence summary from synthesis result
        syn_result = ctx.get("synthesis_result")
        if syn_result:
            pkg.total_evidence = getattr(syn_result, "total_evidence", 0)
            pkg.total_claims = getattr(syn_result, "total_claims", 0)
            pkg.claims_with_provenance = getattr(syn_result, "claims_with_provenance", 0)
            pkg.internal_knowledge_claims = getattr(syn_result, "internal_knowledge_claims", 0)
            pkg.best_causal_level = getattr(syn_result, "highest_causal_level", "L0")
            pkg.degradation_events = getattr(syn_result, "degradation_events", [])
            pkg.contradiction_count = len(getattr(syn_result, "contradictions", []))
            pkg.contradictions = [
                {
                    "id": c.contradiction_id if hasattr(c, "contradiction_id") else "",
                    "weight": c.weight if hasattr(c, "weight") else 0,
                    "impact": c.decision_impact if hasattr(c, "decision_impact") else "",
                }
                for c in getattr(syn_result, "contradictions", [])
            ][:5]

        # Gate status
        gate_results = ctrl.gate_results if hasattr(ctrl, "gate_results") else {}
        if isinstance(gate_results, dict):
            for gate_id, result in gate_results.items():
                result_str = result.value if hasattr(result, "value") else str(result)
                if result_str == "PASS":
                    pkg.passed_gates.append(gate_id)
                elif result_str == "FAIL":
                    pkg.failed_gates.append(gate_id)
                elif result_str in ("HOLD", "HALT"):
                    pkg.hold_gates.append(gate_id)

        # Ranked candidates
        rankings = sci.rankings if hasattr(sci, "rankings") else []
        pkg.ranked_candidates = list(rankings[:5]) if rankings else []
        if pkg.ranked_candidates:
            pkg.top_candidate = pkg.ranked_candidates[0]

        # Recommendation
        pkg.recommended_action, pkg.action_rationale = (
            HumanReviewGenerator._recommend(pkg)
        )

        # Reviewer instructions
        pkg.reviewer_instructions = HumanReviewGenerator._instructions(pkg)

        return pkg

    @staticmethod
    def _recommend(pkg: HumanReviewPackage) -> tuple[str, str]:
        """Generate recommended action based on evidence quality and gates."""
        # If no evidence at all
        if pkg.total_evidence == 0:
            return ("RETURN_FOR_CORRECTION",
                    "No evidence retrieved. Mission cannot be evaluated.")

        # If evidence exists but quality is low
        if pkg.best_causal_level in ("L0", "L1"):
            return ("RETURN_FOR_CORRECTION",
                    f"Best evidence level is {pkg.best_causal_level}. "
                    "L2+ required for meaningful evaluation.")

        # If there are internal knowledge claims
        if pkg.internal_knowledge_claims > 0:
            return ("APPROVE_WITH_CONDITIONS",
                    f"{pkg.internal_knowledge_claims} claims from internal knowledge. "
                    "Primary source verification recommended before advancement.")

        # If evidence is good but gates failed
        if pkg.failed_gates:
            return ("RETURN_FOR_CORRECTION",
                    f"Failed gates: {', '.join(pkg.failed_gates)}. "
                    "Address gate failures before resubmission.")

        # If evidence good, gates passed
        if pkg.claims_with_provenance >= pkg.total_claims * 0.8:
            return ("APPROVE",
                    f"Strong evidence: {pkg.claims_with_provenance}/{pkg.total_claims} "
                    f"claims provenanced at level {pkg.best_causal_level}.")

        return ("APPROVE_WITH_CONDITIONS",
                "Evidence exists but provenance or quality gaps remain. "
                "Conditional advancement with monitoring.")

    @staticmethod
    def _instructions(pkg: HumanReviewPackage) -> list[str]:
        """Generate reviewer instructions."""
        instructions = [
            "1. Review the evidence quality and causal levels assigned to each claim.",
            "2. Examine contradictions between supporting and opposing evidence.",
        ]

        if pkg.internal_knowledge_claims > 0:
            instructions.append(
                f"3. WARNING: {pkg.internal_knowledge_claims} claims lack primary "
                "source verification. Verify against published literature before relying on them."
            )

        if pkg.failed_gates:
            instructions.append(
                f"4. Address failed quality gates: {', '.join(pkg.failed_gates)}"
            )

        if pkg.hold_gates:
            instructions.append(
                f"5. Held gates require disposition: {', '.join(pkg.hold_gates)}"
            )

        instructions.append(
            f"6. Decision: {pkg.recommended_action}. "
            f"Rationale: {pkg.action_rationale}"
        )

        return instructions

    @staticmethod
    def to_dict(pkg: HumanReviewPackage) -> dict:
        """Serialize to dictionary for state storage."""
        return {
            "package_id": pkg.package_id,
            "mission_id": pkg.mission_id,
            "generated_at": pkg.generated_at,
            "drug_name": pkg.drug_name,
            "disease_name": pkg.disease_name,
            "mission_type": pkg.mission_type,
            "current_stage": pkg.current_stage,
            "hold_reasons": pkg.hold_reasons,
            "total_evidence": pkg.total_evidence,
            "total_claims": pkg.total_claims,
            "claims_with_provenance": pkg.claims_with_provenance,
            "internal_knowledge_claims": pkg.internal_knowledge_claims,
            "best_causal_level": pkg.best_causal_level,
            "degradation_events": pkg.degradation_events,
            "passed_gates": pkg.passed_gates,
            "failed_gates": pkg.failed_gates,
            "hold_gates": pkg.hold_gates,
            "contradiction_count": pkg.contradiction_count,
            "contradictions": pkg.contradictions,
            "ranked_candidates": pkg.ranked_candidates,
            "top_candidate": pkg.top_candidate,
            "recommended_action": pkg.recommended_action,
            "action_rationale": pkg.action_rationale,
            "reviewer_instructions": pkg.reviewer_instructions,
        }
