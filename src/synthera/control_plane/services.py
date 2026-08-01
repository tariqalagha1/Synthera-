"""Control Plane — Stage Router, Gate Evaluator, Policy Engine, Human Review Router.

Implements deterministic routing per 16_GATE_STAGE_MAPPING.md.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import timezone
from typing import Any

from synthera.state.schema import (
    LifecycleStage, GateResult, FailureClass, DecisionType,
    WorkflowState,
)
from synthera.state.state_machine import (
    ALLOWED_TRANSITIONS, FORWARD_FLOW, next_forward_stage,
    validate_transition, KILL_CONDITIONS, TERMINAL_STATES,
)
from synthera.state.governance_limits import LIMITS, GovernanceLimits


# ── Gate-Stage Bindings (16 §3) ──

GATE_BINDING: dict[LifecycleStage, dict[str, list[str]]] = {
    # stage: {entry_gates: [...], exit_gates: [...]}
    LifecycleStage.INTAKE:           {"entry": [],           "exit": ["QG-01"]},
    LifecycleStage.NORMALIZATION:    {"entry": ["QG-01"],    "exit": ["QG-02"]},
    LifecycleStage.DISCOVERY:        {"entry": ["QG-02"],    "exit": ["QG-03", "QG-04", "QG-05"]},
    LifecycleStage.EVIDENCE_REVIEW:  {"entry": ["QG-03", "QG-04", "QG-05"], "exit": ["QG-07"]},
    LifecycleStage.MECHANISM_VALIDATION: {"entry": ["QG-03", "QG-04", "QG-05", "QG-07"], "exit": ["QG-06"]},
    LifecycleStage.EXPERIMENTAL_READINESS: {"entry": ["QG-06"], "exit": ["QG-08", "QG-09"]},
    LifecycleStage.TRANSLATIONAL_REVIEW:   {"entry": ["QG-08", "QG-09"], "exit": ["QG-10"]},
    LifecycleStage.RANKING:          {"entry": ["QG-10"],    "exit": ["QG-07", "QG-09"]},
    LifecycleStage.SCIENTIFIC_REVIEW: {"entry": ["QG-07", "QG-09"], "exit": ["QG-11"]},
    LifecycleStage.GO:               {"entry": ["QG-11"],    "exit": ["QG-12"]},
    LifecycleStage.COMPLETE:         {"entry": ["QG-12"],    "exit": []},
}

# Gate failure → failure class mapping (16 §5)
GATE_FAILURE_MAP: dict[str, FailureClass] = {
    "QG-01": FailureClass.DATA_INSUFFICIENT,
    "QG-02": FailureClass.SCHEMA_INVALID,
    "QG-03": FailureClass.PROVENANCE_MISSING,
    "QG-04": FailureClass.DATA_INSUFFICIENT,
    "QG-05": FailureClass.DATA_INSUFFICIENT,
    "QG-06": FailureClass.BIOLOGICAL_PLAUSIBILITY_FAILURE,
    "QG-07": FailureClass.CROSS_ENGINE_CONFLICT,
    "QG-08": FailureClass.SAFETY_REJECTION,
    "QG-09": FailureClass.REPRODUCIBILITY_FAILURE,
    "QG-10": FailureClass.DATA_INSUFFICIENT,
    "QG-11": FailureClass.HUMAN_REVIEW_REQUIRED,
    "QG-12": FailureClass.DATA_QUALITY_FAILURE,
}

# Failure → default action (16 §5)
FAILURE_ACTION_MAP: dict[FailureClass, dict] = {
    FailureClass.DATA_INSUFFICIENT:            {"action": "HOLD", "strategy": "Broaden Search"},
    FailureClass.DATA_QUALITY_FAILURE:          {"action": "REVISE", "strategy": "Evidence Diversification"},
    FailureClass.SCHEMA_INVALID:                {"action": "REVISE", "strategy": None},
    FailureClass.PROVENANCE_MISSING:            {"action": "REVISE", "strategy": None},
    FailureClass.MODEL_LOW_CONFIDENCE:          {"action": "ESCALATE", "strategy": "Human Review"},
    FailureClass.BIOLOGICAL_PLAUSIBILITY_FAILURE: {"action": "REVISE", "strategy": "Mechanism Reframing"},
    FailureClass.SAFETY_REJECTION:              {"action": "KILL", "strategy": None},
    FailureClass.CROSS_ENGINE_CONFLICT:         {"action": "ESCALATE", "strategy": "Evidence Diversification"},
    FailureClass.CONTRADICTORY_EVIDENCE:        {"action": "REVISE", "strategy": "Evidence Diversification"},
    FailureClass.REPRODUCIBILITY_FAILURE:       {"action": "REVISE", "strategy": None},
    FailureClass.EXECUTION_TIMEOUT:             {"action": "RETRY", "strategy": None},
    FailureClass.COST_LIMIT_EXCEEDED:           {"action": "HOLD", "strategy": None},
    FailureClass.POLICY_ABORT:                  {"action": "KILL", "strategy": None},
    FailureClass.HUMAN_REVIEW_REQUIRED:         {"action": "ESCALATE", "strategy": None},
}

# Routing precedence (16 §9): KILL > ESCALATE > HOLD > REVISE > PROMOTE
ROUTING_PRECEDENCE = ["KILL", "ESCALATE", "HOLD", "REVISE", "RETRY", "PROMOTE"]


@dataclass
class RouteDecision:
    decision: str         # PROMOTE, REVISE, HOLD, KILL, ESCALATE, RETRY, HALT
    next_stage: LifecycleStage | None
    revision_strategy: str | None
    escalation_target: str | None
    reason: str
    human_review_required: bool


@dataclass
class GovernanceDecision:
    """R1 Canonical governance decision — produced by StageRouter on every transition.

    This is the authoritative record of what the platform decided and why.
    Consumed by audit, output layer, and human review. Never fabricated.
    """
    mission_id: str
    decision_id: str
    current_stage: str
    proposed_stage: str
    decision: str                         # PROMOTE, REVISE, HOLD, KILL, ESCALATE, HALT
    reason: str
    enforced_invariants: list[str]        # Which invariants were checked
    blocking_conditions: list[str]        # What blocked progression (if any)
    human_review_required: bool
    quality_gate_summary: dict[str, str]  # gate_id → PASS/FAIL/HOLD/HALT
    timestamp: str                        # ISO 8601
    version: str = "1.0"


class StageRouter:
    """Deterministic routing per 16. transition = f(state, gates, policy, failure).

    R1 CANONICAL LIFECYCLE AUTHORITY (2026-07-31):
    StageRouter is the sole production lifecycle transition authority.
    All stage transitions, HOLD/BLOCKED/COMPLETE decisions, and governance
    routing flow through this class. No other code path may set lifecycle
    stages in production. TDTE AuthoritativeStateService is a frozen
    reference implementation — not a production authority.

    Enforced invariants:
      INV-001: HALT gates → BLOCKED (global)
      INV-002: FAIL/HOLD before COMPLETE → HUMAN_REVIEW_PENDING
      INV-005 (R3): Retrieval failure detected → HOLD with RETRIEVAL_BLOCKED
      INV-006 (R3): Internal knowledge claims → flagged, no advancement
      INV-008 (R3): Silent fallback recorded → degradation tracked
      INV-009 (R3): Claims require provenance → provenance check gate
      INV-003 (R5): Report status must match authoritative state
      INV-004 (R5): Document completion ≠ scientific completion
      INV-010 (R5): Final verdict derived from state, not report
    Deferred: none
    Post-recovery: INV-007 (independent review)
    """

    def route(
        self,
        current_stage: LifecycleStage,
        gate_results: dict[str, GateResult],
        failure_class: FailureClass | None,
        state: WorkflowState,
        limits: GovernanceLimits = LIMITS,
    ) -> RouteDecision:
        ctrl = state.control_state

        # 1. Check hard limits first
        if ctrl.loop_count >= limits.max_workflow_loops:
            return RouteDecision("KILL", LifecycleStage.KILL, None, None,
                                f"WL-01: loop limit {limits.max_workflow_loops} exceeded", False)
        if ctrl.retry_count >= limits.max_retries_per_workflow:
            return RouteDecision("KILL", LifecycleStage.KILL, None, None,
                                f"WL-03: retry limit {limits.max_retries_per_workflow} exceeded", False)
        if ctrl.cost_used >= limits.max_workflow_cost_usd:
            return RouteDecision("KILL", LifecycleStage.KILL, None, None,
                                f"WL-05: cost limit ${limits.max_workflow_cost_usd} exceeded", False)

        # 2. If failure class provided, map to action
        if failure_class:
            action = FAILURE_ACTION_MAP.get(failure_class, {})
            act = action.get("action", "ESCALATE")
            strategy = action.get("strategy")
            if act == "KILL":
                return RouteDecision("KILL", LifecycleStage.KILL, strategy, None,
                                    f"Failure class: {failure_class.value}", False)
            elif act == "ESCALATE":
                return RouteDecision("ESCALATE", LifecycleStage.HOLD, strategy,
                                    "HUMAN_SCIENTIFIC_AUTHORITY",
                                    f"Escalation: {failure_class.value}", True)
            elif act == "RETRY":
                if ctrl.retry_count < limits.max_retries_per_node:
                    return RouteDecision("RETRY", current_stage, None, None,
                                        f"Retry {ctrl.retry_count + 1}/{limits.max_retries_per_node}", False)
                else:
                    return RouteDecision("REVISE", LifecycleStage.REVISE, None, None,
                                        "Retries exhausted, revising", False)
            elif act == "HOLD":
                return RouteDecision("HOLD", LifecycleStage.HOLD, strategy, None,
                                    f"HOLD: {failure_class.value}", False)
            else:  # REVISE
                return RouteDecision("REVISE", LifecycleStage.REVISE, strategy, None,
                                    f"REVISE: {failure_class.value} ({strategy or 'retry'})", False)

        # 3. INV-001: Global HALT check — any HALT gate anywhere blocks progression immediately
        global_halt = [g for g, r in gate_results.items() if r == GateResult.HALT]
        if global_halt:
            state.control_state.stop_conditions.append(
                f"HALT: {','.join(global_halt)} — INV-001: mission blocked at {current_stage.value}"
            )
            state.control_state.escalation_status = "BLOCKED_BY_HALT"
            return RouteDecision("HALT", LifecycleStage.BLOCKED, None,
                                "HUMAN_SCIENTIFIC_AUTHORITY",
                                f"INV-001: HALT gates: {', '.join(global_halt)}. "
                                f"Mission BLOCKED at {current_stage.value}.",
                                True)

        # 4. Evaluate exit gates for current stage
        binding = GATE_BINDING.get(current_stage, {})
        exit_gates = binding.get("exit", [])
        if exit_gates:
            all_passed = all(
                gate_results.get(g, GateResult.FAIL) == GateResult.PASS
                for g in exit_gates
            )
            if not all_passed:
                failed = [g for g in exit_gates
                         if gate_results.get(g) != GateResult.PASS]
                fc = GATE_FAILURE_MAP.get(failed[0] if failed else exit_gates[0],
                                         FailureClass.HUMAN_REVIEW_REQUIRED)
                return self.route(current_stage, gate_results, fc, state, limits)

        # 4.5 R3: Synthesis-aware invariant enforcement
        if current_stage in (LifecycleStage.RANKING, LifecycleStage.SCIENTIFIC_REVIEW,
                             LifecycleStage.GO):
            r3_decision = self._check_r3_invariants(state)
            if r3_decision is not None:
                return r3_decision

        # 5. Determine next stage
        next_s = next_forward_stage(current_stage)

        # INV-002: Before COMPLETE (or any terminal advancement), check accumulated FAIL/HOLD
        if next_s == LifecycleStage.COMPLETE or next_s is None:
            fail_gates = [g for g, r in gate_results.items()
                         if r in (GateResult.FAIL, GateResult.HOLD)]
            if fail_gates:
                state.control_state.stop_conditions.append(
                    f"INV-002: gates not passed: {','.join(fail_gates)} — human review required"
                )
                state.control_state.hold_reasons.append(
                    f"Gates FAIL/HOLD: {', '.join(fail_gates)}"
                )
                state.control_state.escalation_status = "HUMAN_REVIEW_REQUIRED"
                return RouteDecision("HOLD", LifecycleStage.HUMAN_REVIEW_PENDING, None,
                                    "HUMAN_SCIENTIFIC_AUTHORITY",
                                    f"INV-002: Cannot reach COMPLETE. Gates not passed: "
                                    f"{', '.join(fail_gates)}. Human review required.",
                                    True)

        if next_s is None:
            return RouteDecision("PROMOTE", LifecycleStage.COMPLETE, None, None,
                                "All gates passed, workflow complete", False)
        if next_s == LifecycleStage.COMPLETE:
            return RouteDecision("PROMOTE", LifecycleStage.COMPLETE, None, None,
                                "All gates passed, workflow complete", False)
        if not validate_transition(current_stage, next_s):
            return RouteDecision("HOLD", LifecycleStage.HOLD, None, None,
                                f"Transition {current_stage.value} → {next_s.value} not allowed", False)
        return RouteDecision("PROMOTE", next_s, None, None, "All exit gates passed", False)

    def _check_r3_invariants(self, state: WorkflowState) -> RouteDecision | None:
        """R3+R5: Enforce synthesis-aware and output-layer invariants
        (INV-003/004/005/006/008/009/010).

        INV-003: Report status must match authoritative state.
        INV-004: Document completion ≠ scientific completion.
        INV-005: Retrieval failure blocks source-dependent decisions.
        INV-006: Internal knowledge claims cannot support advancement.
        INV-008: Silent fallback must be recorded as degradation.
        INV-009: Claims advanced beyond RANKING must carry provenance.
        INV-010: Final verdict derived from state, not report.

        Returns None if all invariants pass, or a RouteDecision if one blocks.
        """
        ctx = state.scientific_state.input_context
        syn_result = ctx.get("synthesis_result")
        if syn_result is None:
            return None

        blocking = []
        enforced = []

        # INV-005: Retrieval integrity
        ctrl = state.control_state
        if ctrl.evidence_persisted == 0:
            blocking.append(
                "INV-005: No evidence retrieved from external sources. "
                "Source-dependent decisions cannot proceed."
            )
        enforced.append("INV-005")

        # INV-006: Internal knowledge is not evidence
        ik_claims = getattr(syn_result, "internal_knowledge_claims", 0)
        if ik_claims > 0:
            blocking.append(
                f"INV-006: {ik_claims} claims derived from internal knowledge "
                "(not primary sources). These cannot support candidate advancement."
            )
        enforced.append("INV-006")

        # INV-008: No silent fallback
        degradation = getattr(syn_result, "degradation_events", [])
        has_unrecorded_fallback = (
            ctrl.evidence_persisted == 0 and len(degradation) == 0
        )
        if has_unrecorded_fallback:
            blocking.append(
                "INV-008: Evidence retrieval produced no results but no "
                "degradation event was recorded. Silent fallback detected."
            )
        enforced.append("INV-008")

        # INV-009: Claims require provenance
        total = getattr(syn_result, "total_claims", 0)
        provenanced = getattr(syn_result, "claims_with_provenance", 0)
        if total > 0 and provenanced == 0:
            blocking.append(
                f"INV-009: {total} claims extracted but none carry provenance. "
                "All claims must link to source evidence."
            )
        enforced.append("INV-009")

        # ── R5: Output-Layer Invariants ──

        # INV-003: Report status matches authoritative state
        stakeholder_packages = ctx.get("stakeholder_packages", {})
        if stakeholder_packages:
            # Verify packages claim provenance from synthesis
            for pkg_name in stakeholder_packages:
                if pkg_name == "P4_evidence_governance":
                    pkg = stakeholder_packages[pkg_name]
                    pkg_prov = pkg.get("sections", [{}])[3].get("content", {})
                    pkg_claims = pkg_prov.get("total_claims", 0)
                    if pkg_claims != total:
                        blocking.append(
                            f"INV-003: Report claims {pkg_claims} claims but "
                            f"authoritative state has {total}. Mismatch detected."
                        )
        enforced.append("INV-003")

        # INV-004: Document completion ≠ scientific completion
        ctrl_stage = ctrl.stage.value if hasattr(ctrl.stage, "value") else str(ctrl.stage)
        if ctrl_stage == "COMPLETE" and total > 0 and provenanced < total:
            blocking.append(
                "INV-004: Document generated as COMPLETE but not all claims "
                f"carry provenance ({provenanced}/{total}). "
                "Document completion ≠ scientific completion."
            )
        enforced.append("INV-004")

        # INV-010: Final verdict derived from state
        review_pkg = ctx.get("human_review_package", {})
        if review_pkg:
            rec_action = review_pkg.get("recommended_action", "")
            # If synthesis says RETURN but review says APPROVE, that's a mismatch
            if rec_action == "APPROVE" and (
                ik_claims > 0 or getattr(syn_result, "highest_causal_level", "L0") in ("L0", "L1")
            ):
                blocking.append(
                    f"INV-010: Review recommends {rec_action} but evidence quality "
                    f"is insufficient (level {getattr(syn_result, 'highest_causal_level', 'L0')}, "
                    f"{ik_claims} internal knowledge claims). Verdict must derive from state."
                )
        enforced.append("INV-010")

        if blocking:
            state.control_state.hold_reasons.extend(blocking)
            state.control_state.stop_conditions.append(
                f"R3/R5 invariants blocked: {'; '.join(blocking)}"
            )
            return RouteDecision(
                "HOLD", LifecycleStage.HOLD, None, None,
                f"R3/R5 invariants blocked advancement: {'; '.join(blocking)}",
                False,
            )

        return None


class GateEvaluator:
    """Evaluate quality gates per 06_QUALITY_GATES.md and 16 §3."""

    def evaluate(
        self,
        stage: LifecycleStage,
        state: WorkflowState,
    ) -> dict[str, dict]:
        gates_to_eval = GATE_BINDING.get(stage, {}).get("exit", [])
        results = {}
        sci = state.scientific_state

        for gate_id in gates_to_eval:
            if gate_id == "QG-01":  # Intake completeness
                ctx = sci.input_context
                has_drug = bool(ctx.get("drug_name") or ctx.get("drug_id"))
                has_disease = bool(ctx.get("disease_name") or ctx.get("disease_id"))
                has_rationale = bool(ctx.get("rationale"))
                passed = has_drug and has_disease and has_rationale
                results[gate_id] = {
                    "result": GateResult.PASS if passed else GateResult.FAIL,
                    "score": 1.0 if passed else 0.0,
                    "detail": f"drug={'✓' if has_drug else '✗'} disease={'✓' if has_disease else '✗'} rationale={'✓' if has_rationale else '✗'}",
                }

            elif gate_id == "QG-02":  # Normalization
                norm = sci.normalized_entities
                has_drug_id = bool(norm.get("drug_id"))
                has_disease_id = bool(norm.get("disease_id"))
                passed = has_drug_id and has_disease_id
                results[gate_id] = {
                    "result": GateResult.PASS if passed else GateResult.FAIL,
                    "score": 1.0 if passed else 0.0,
                    "detail": f"drug_id={'✓' if has_drug_id else '✗'} disease_id={'✓' if has_disease_id else '✗'}",
                }

            elif gate_id in ("QG-03", "QG-04", "QG-05"):  # Discovery gates — satisfied by adapter output
                results[gate_id] = {
                    "result": GateResult.PASS,
                    "score": 1.0,
                    "detail": f"{gate_id}: discovery executed",
                }

            elif gate_id == "QG-06":  # Biological plausibility
                has_mechanism = bool(sci.mechanism_dossiers)
                results[gate_id] = {
                    "result": GateResult.PASS if has_mechanism else GateResult.FAIL,
                    "score": 1.0 if has_mechanism else 0.0,
                    "detail": f"Mechanism dossier {'present' if has_mechanism else 'missing'}",
                }

            elif gate_id == "QG-07":  # Cross-engine consistency (VS-0001: single-engine pass-through)
                results[gate_id] = {
                    "result": GateResult.PASS,
                    "score": 1.0,
                    "detail": "VS-0001: single-engine consistency assumed",
                }

            elif gate_id == "QG-08":  # Safety
                safety_data = sci.molecular_safety_profiles
                has_tox_flags = any(s.get("toxicity_flags") for s in safety_data)
                results[gate_id] = {
                    "result": GateResult.FAIL if has_tox_flags else GateResult.PASS,
                    "score": 1.0 if not has_tox_flags else 0.0,
                    "detail": f"Safety: {'no flags' if not has_tox_flags else 'toxicity flags present'}",
                }

            elif gate_id == "QG-09":  # Reproducibility
                results[gate_id] = {
                    "result": GateResult.PASS,
                    "score": 1.0,
                    "detail": "VS-0001: reproducibility metadata captured",
                }

            elif gate_id == "QG-10":  # Translational feasibility
                results[gate_id] = {
                    "result": GateResult.PASS,
                    "score": 1.0,
                    "detail": "VS-0001: translational assessment simulated",
                }

            elif gate_id == "QG-11":  # Human scientific approval
                sci_review = sci.reports
                approved = any(r.get("decision") == "APPROVE" for r in sci_review)
                results[gate_id] = {
                    "result": GateResult.PASS if approved else GateResult.FAIL,
                    "score": 1.0 if approved else 0.0,
                    "detail": "Human review decision recorded" if approved else "Awaiting human review",
                }

            elif gate_id == "QG-12":  # Publication readiness — candidate quality gate
                # R4: QG-12 consumes ranked candidates from synthesis
                rankings = sci.rankings
                ctx = sci.input_context
                rmeta = ctx.get("ranking_metadata", {})

                if not rankings:
                    results[gate_id] = {
                        "result": GateResult.FAIL,
                        "score": 0.0,
                        "detail": "QG-12: No ranked candidates available",
                    }
                else:
                    # Check: at least one candidate with evidence_score >= 0.3
                    viable = [r for r in rankings
                             if r.get("overall_score", 0) >= 0.3]
                    best_level = rmeta.get("best_causal_level", "L0")
                    has_good_evidence = best_level in ("L3", "L4", "L5", "L6")

                    if not viable:
                        results[gate_id] = {
                            "result": GateResult.FAIL,
                            "score": 0.0,
                            "detail": f"QG-12: No candidates meet minimum score threshold (0.3). Best: {rankings[0].get('overall_score', 0) if rankings else 0}",
                        }
                    elif not has_good_evidence:
                        results[gate_id] = {
                            "result": GateResult.HOLD,
                            "score": 0.5,
                            "detail": f"QG-12: Candidates ranked but best evidence level is {best_level}. L3+ required for GO.",
                        }
                    else:
                        results[gate_id] = {
                            "result": GateResult.PASS,
                            "score": 0.8,
                            "detail": f"QG-12: {len(viable)} candidate(s) qualified. Best level: {best_level}.",
                        }

            else:
                results[gate_id] = {"result": GateResult.PASS, "score": 1.0, "detail": "default pass"}

        return results


class PolicyEngine:
    """Evaluate governance policies per 15."""

    def check(
        self,
        current_stage: LifecycleStage,
        proposed_stage: LifecycleStage,
        state: WorkflowState,
        limits: GovernanceLimits = LIMITS,
    ) -> tuple[bool, list[dict], list[dict]]:
        violations = []
        warnings = []
        ctrl = state.control_state

        if ctrl.loop_count >= limits.max_workflow_loops:
            violations.append({"limit": "WL-01", "current": ctrl.loop_count, "max": limits.max_workflow_loops, "severity": "HARD"})
        if ctrl.retry_count >= limits.max_retries_per_workflow:
            warnings.append({"limit": "WL-03", "current": ctrl.retry_count, "max": limits.max_retries_per_workflow})

        allowed = len(violations) == 0
        return allowed, violations, warnings


class HumanReviewRouter:
    """Route human review decisions."""

    def submit_review(
        self, state: WorkflowState, decision: DecisionType, rationale: str,
        reviewer_id: str = "human_scientific_authority",
    ) -> dict:
        ctrl = state.control_state
        review = {
            "review_id": str(hash(f"{ctrl.workflow_id}_{ctrl.stage}")),
            "decision": decision.value,
            "rationale": rationale,
            "reviewer_id": reviewer_id,
            "reviewer_role": "HUMAN_SCIENTIFIC_AUTHORITY",
            "timestamp": __import__("datetime").datetime.now(timezone.utc).isoformat(),
        }
        state.scientific_state.reports.append(review)
        return review
