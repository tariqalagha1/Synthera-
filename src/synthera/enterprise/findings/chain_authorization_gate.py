"""Hermes Governed Finding-Chaining Engine — Authorization Gate.

Implements Section 3 (Pre-Execution Integration) and Section 14 (Decision Gates).

Every hypothesis must pass 15 authorization gates before execution.
No hypothesis may become an executable task until evidence, scope,
authorization, safety, expected output, cost, responsible owner,
and stop conditions are approved.

Drift detection prevents mission creep into teaching, research-paper,
generic literature, unnecessary architecture, excessive governance,
report-only, forced asset, unsupported financial, and unrelated consulting.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from .finding_types import (
    FindingNode,
    ChainHypothesis,
    PreExecutionStatus,
    ConfidenceClass,
    EvidenceQuality,
    AuthorizationStatus,
    HypothesisStatus,
)


# ── Gate Names (Section 14: Decision Gates) ──────────────────────────

GATE_NAMES: list[str] = [
    "GATE_01_MISSION_ALIGNMENT",
    "GATE_02_INSTRUCTION_CONSISTENCY",
    "GATE_03_FINAL_USABLE_OUTCOME",
    "GATE_04_AVAILABLE_EVIDENCE",
    "GATE_05_MISSING_EVIDENCE_ACKNOWLEDGED",
    "GATE_06_EXPLICIT_ASSUMPTIONS",
    "GATE_07_PROHIBITED_CLAIMS",
    "GATE_08_STOP_CONDITIONS",
    "GATE_09_DRIFT_DETECTION",
    "GATE_10_AUTHORIZATION",
    "GATE_11_SAFETY_VALIDATION",
    "GATE_12_RESOURCE_AVAILABILITY",
    "GATE_13_RESPONSIBLE_OWNER",
    "GATE_14_SCOPE_BOUNDARY",
    "GATE_15_FALSIFICATION_TEST",
]


# ── Drift categories (Section 3: Pre-Execution Integration) ──────────

DRIFT_PATTERNS: dict[str, list[str]] = {
    "teaching": [
        "teach", "educational", "training material", "how to",
        "guide for", "tutorial", "lesson", "curriculum", "pedagog",
        "instruct the", "explain to beginners",
    ],
    "research_paper": [
        "research paper", "publication", "journal", "manuscript",
        "peer review", "conference paper", "submission", "citation",
        "literature review", "systematic review", "meta-analysis",
    ],
    "generic_literature": [
        "general overview", "background review", "state of the art",
        "broad survey", "comprehensive review", "overview of",
        "all known", "everything about",
    ],
    "unnecessary_architecture": [
        "architecture diagram", "system design", "platform architecture",
        "microservices", "deployment topology", "infrastructure",
        "container orchestration", "scaling strategy",
    ],
    "excessive_governance": [
        "governance framework", "governance model", "approval workflow",
        "compliance framework", "regulatory framework", "policy document",
        "standard operating procedure",
    ],
    "report_only": [
        "report on", "summary of", "executive summary", "dashboard",
        "presentation deck", "slide deck", "briefing document",
        "status update", "progress report",
    ],
    "forced_asset": [
        "commercialize", "monetize", "spin out", "spin-off",
        "revenue model", "business model canvas", "market sizing",
        "pricing strategy",
    ],
    "unsupported_financial": [
        "revenue projection", "ROI", "return on investment",
        "market cap", "valuation", "fundraising", "investment round",
    ],
    "unrelated_consulting": [
        "consulting engagement", "advisory", "workshop facilitation",
        "stakeholder interview", "change management", "org design",
    ],
}


# ── Prohibited claim patterns ────────────────────────────────────────

PROHIBITED_CLAIM_PATTERNS: list[str] = [
    "guaranteed", "certain", "proven", "definitive",
    "treatment recommendation", "clinical guideline",
    "diagnostic test", "approved therapy",
    "patentable invention", "trade secret",
    "regulatory approval", "FDA", "EMA",
    "market authorization",
]


# ── PreExecutionResult ────────────────────────────────────────────────


@dataclass
class PreExecutionResult:
    """Detailed result from a pre-execution check."""
    status: str = PreExecutionStatus.READY_TO_EXECUTE.value
    gates_passed: int = 0
    gates_total: int = 15
    gate_results: dict[str, dict[str, Any]] = field(default_factory=dict)
    issues: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    blocked: bool = False
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


# ══════════════════════════════════════════════════════════════════════
# ChainAuthorizationGate
# ══════════════════════════════════════════════════════════════════════


class ChainAuthorizationGate:
    """Pre-execution authorization gate for finding-chain hypotheses.

    Implements Section 3 (Pre-Execution Integration) and Section 14
    (Decision Gates). Every hypothesis must clear all 15 gates
    before becoming executable.
    """

    # ── Top-level pre_execution_check (Section 3) ─────────────────

    def pre_execution_check(
        self,
        hypothesis: ChainHypothesis,
        finding: FindingNode,
        mission_state: dict[str, Any] | None = None,
        instructions: dict[str, Any] | None = None,
    ) -> PreExecutionResult:
        """Run comprehensive pre-execution check.

        Checks: mission objective alignment, instruction consistency,
        final usable outcome, available evidence, missing evidence,
        explicit assumptions, prohibited claims, stop conditions,
        and drift detection.

        Returns a PreExecutionResult with detailed gate-by-gate analysis.
        """
        mission_state = mission_state or {}
        instructions = instructions or {}

        result = PreExecutionResult()
        gate_results: dict[str, dict[str, Any]] = {}

        # GATE 01: Mission objective alignment
        gate_results["GATE_01_MISSION_ALIGNMENT"] = self._check_mission_alignment(
            hypothesis, finding, mission_state
        )

        # GATE 02: Instruction consistency
        gate_results["GATE_02_INSTRUCTION_CONSISTENCY"] = self._check_instruction_consistency(
            hypothesis, finding, instructions
        )

        # GATE 03: Final usable outcome
        gate_results["GATE_03_FINAL_USABLE_OUTCOME"] = self._check_final_outcome(
            hypothesis, finding
        )

        # GATE 04: Available evidence
        gate_results["GATE_04_AVAILABLE_EVIDENCE"] = self._check_available_evidence(
            hypothesis, finding
        )

        # GATE 05: Missing evidence acknowledged
        gate_results["GATE_05_MISSING_EVIDENCE_ACKNOWLEDGED"] = self._check_missing_evidence(
            hypothesis, finding
        )

        # GATE 06: Explicit assumptions
        gate_results["GATE_06_EXPLICIT_ASSUMPTIONS"] = self._check_explicit_assumptions(
            hypothesis, finding
        )

        # GATE 07: Prohibited claims
        gate_results["GATE_07_PROHIBITED_CLAIMS"] = self._check_prohibited_claims(
            hypothesis, finding
        )

        # GATE 08: Stop conditions
        gate_results["GATE_08_STOP_CONDITIONS"] = self._check_stop_conditions(
            hypothesis, finding
        )

        # GATE 09: Drift detection
        gate_results["GATE_09_DRIFT_DETECTION"] = self._check_drift(
            hypothesis, finding, mission_state
        )

        # GATE 10: Authorization
        gate_results["GATE_10_AUTHORIZATION"] = self._check_authorization(
            hypothesis, finding
        )

        # GATE 11: Safety validation
        gate_results["GATE_11_SAFETY_VALIDATION"] = self._check_safety(
            hypothesis, finding
        )

        # GATE 12: Resource availability
        gate_results["GATE_12_RESOURCE_AVAILABILITY"] = self._check_resources(
            hypothesis, finding, mission_state
        )

        # GATE 13: Responsible owner
        gate_results["GATE_13_RESPONSIBLE_OWNER"] = self._check_owner(
            hypothesis, finding
        )

        # GATE 14: Scope boundary
        gate_results["GATE_14_SCOPE_BOUNDARY"] = self._check_scope(
            hypothesis, finding, mission_state
        )

        # GATE 15: Falsification test
        gate_results["GATE_15_FALSIFICATION_TEST"] = self._check_falsification(
            hypothesis, finding
        )

        # ── Aggregate ──────────────────────────────────────────────

        result.gate_results = gate_results

        failed_gates: list[str] = []
        warning_gates: list[str] = []

        for gate_name, gate in gate_results.items():
            if gate.get("passed"):
                result.gates_passed += 1
            else:
                failed_gates.append(gate_name)
                result.issues.append(f"{gate_name}: {gate.get('reason', 'No reason given')}")

            if gate.get("warning"):
                warning_gates.append(gate_name)
                result.warnings.append(gate.get("warning", ""))

        # Determine overall status
        critical_gates = {"GATE_07_PROHIBITED_CLAIMS", "GATE_09_DRIFT_DETECTION",
                          "GATE_10_AUTHORIZATION", "GATE_11_SAFETY_VALIDATION"}

        if any(g in failed_gates for g in critical_gates):
            result.status = PreExecutionStatus.BLOCKED.value
            result.blocked = True
        elif failed_gates:
            result.status = PreExecutionStatus.REQUIRES_CORRECTION_BEFORE_EXECUTION.value
        elif warning_gates:
            result.status = PreExecutionStatus.READY_TO_EXECUTE_CONDITIONALLY.value
        else:
            result.status = PreExecutionStatus.READY_TO_EXECUTE.value

        return result

    # ── check_all_gates (Section 14) ──────────────────────────────

    def check_all_gates(
        self,
        hypothesis: ChainHypothesis,
        finding: FindingNode,
        mission_scope: dict[str, Any] | None = None,
        instructions: dict[str, Any] | None = None,
        authorization: dict[str, Any] | None = None,
        resources: dict[str, Any] | None = None,
    ) -> dict[str, dict[str, Any]]:
        """Check all 15 authorization gates.

        Returns {gate_name: {"passed": bool, "reason": str}} for all 15 gates.
        """
        mission_scope = mission_scope or {}
        instructions = instructions or {}
        authorization = authorization or {}
        resources = resources or {}

        mission_state = {
            "scope": mission_scope,
            "authorization": authorization,
            "resources": resources,
        }

        result = self.pre_execution_check(
            hypothesis, finding, mission_state, instructions
        )
        return result.gate_results

    # ── detect_drift (Section 3) ─────────────────────────────────

    def detect_drift(
        self,
        hypothesis: ChainHypothesis,
        mission_objective: str,
    ) -> bool:
        """Detect mission drift in the hypothesis.

        Returns True if drift is detected (hypothesis diverges from mission).

        Detects: teaching, research-paper, generic literature,
        unnecessary architecture, excessive governance, report-only,
        forced asset, unsupported financial, unrelated consulting.
        """
        combined_text = " ".join([
            hypothesis.title or "",
            hypothesis.rationale or "",
            hypothesis.hypothesis_class or "",
            hypothesis.proposed_method or "",
            hypothesis.scientific_value or "",
            hypothesis.commercial_value_hypothesis or "",
            hypothesis.expected_information_gain or "",
            hypothesis.expected_observation or "",
        ]).lower()

        detected_drifts: list[str] = []

        for drift_category, patterns in DRIFT_PATTERNS.items():
            for pattern in patterns:
                if pattern.lower() in combined_text:
                    detected_drifts.append(drift_category)
                    break  # One match per category is enough

        # Also check if the hypothesis has no meaningful alignment
        # with the mission objective
        if mission_objective:
            mission_keywords = self._extract_keywords(mission_objective)
            hypothesis_keywords = self._extract_keywords(combined_text)

            if mission_keywords and hypothesis_keywords:
                overlap = mission_keywords & hypothesis_keywords
                if not overlap:
                    detected_drifts.append("no_mission_overlap")

        return len(detected_drifts) > 0

    # ═════════════════════════════════════════════════════════════
    # Private gate implementations
    # ═════════════════════════════════════════════════════════════

    def _check_mission_alignment(
        self,
        hypothesis: ChainHypothesis,
        finding: FindingNode,
        mission_state: dict[str, Any],
    ) -> dict[str, Any]:
        """GATE 01: Verify hypothesis aligns with mission objectives."""
        scope = mission_state.get("scope", {})
        mission_objective = scope.get("objective", "")
        mission_domains = scope.get("domains", [])
        mission_entities = scope.get("entities", [])

        if not mission_objective and not mission_domains:
            return {"passed": True, "reason": "No mission constraints defined — allowed by default"}

        # Check domain alignment
        hyp_domain = hypothesis.target_domain or ""
        if mission_domains and hyp_domain:
            domain_match = any(
                d.lower() in hyp_domain.lower() or hyp_domain.lower() in d.lower()
                for d in mission_domains
            )
            if not domain_match:
                return {
                    "passed": False,
                    "reason": f"Hypothesis domain '{hyp_domain}' not in mission domains: {mission_domains}",
                }

        # Check entity alignment
        hyp_entity = hypothesis.target_entity or ""
        if mission_entities and hyp_entity:
            entity_match = any(
                e.lower() in hyp_entity.lower() or hyp_entity.lower() in e.lower()
                for e in mission_entities
            )
            if not entity_match:
                return {
                    "passed": False,
                    "reason": f"Hypothesis entity '{hyp_entity}' not in mission entities: {mission_entities}",
                }

        return {"passed": True, "reason": "Hypothesis aligns with mission objectives"}

    def _check_instruction_consistency(
        self,
        hypothesis: ChainHypothesis,
        finding: FindingNode,
        instructions: dict[str, Any],
    ) -> dict[str, Any]:
        """GATE 02: Verify hypothesis follows instructions."""
        if not instructions:
            return {"passed": True, "reason": "No instructions provided — allowed by default"}

        prohibited_methods = instructions.get("prohibited_methods", [])
        hyp_method = hypothesis.proposed_method or ""

        if prohibited_methods and hyp_method:
            for pm in prohibited_methods:
                if pm.lower() in hyp_method.lower():
                    return {
                        "passed": False,
                        "reason": f"Proposed method '{hyp_method}' matches prohibited: '{pm}'",
                    }

        return {"passed": True, "reason": "Hypothesis consistent with instructions"}

    def _check_final_outcome(
        self,
        hypothesis: ChainHypothesis,
        finding: FindingNode,
    ) -> dict[str, Any]:
        """GATE 03: Verify hypothesis produces a usable outcome."""
        expected = hypothesis.expected_observation or ""
        if not expected.strip():
            return {
                "passed": False,
                "reason": "No expected observation defined — outcome is not specified",
            }

        # Outcome must be actionable, not just "more information"
        vague_outcomes = ["learn more", "understand better", "get more data",
                          "explore", "investigate", "look into"]
        if any(vo in expected.lower() for vo in vague_outcomes):
            return {
                "passed": False,
                "reason": f"Expected observation is vague/non-actionable: '{expected}'",
            }

        return {"passed": True, "reason": "Usable final outcome is defined"}

    def _check_available_evidence(
        self,
        hypothesis: ChainHypothesis,
        finding: FindingNode,
    ) -> dict[str, Any]:
        """GATE 04: Verify sufficient evidence is available."""
        evidence_ids = finding.evidence_ids or []
        source_refs = finding.source_references or []
        published_obs = finding.published_observation or ""

        if not evidence_ids and not source_refs and not published_obs:
            return {
                "passed": False,
                "reason": "No evidence IDs, source references, or published observations available",
            }

        if finding.evidence_quality == EvidenceQuality.UNVERIFIED.value:
            return {
                "passed": True,
                "warning": "Evidence quality is UNVERIFIED — higher risk of false conclusions",
                "reason": "Evidence available but quality is unverified",
            }

        return {"passed": True, "reason": f"Evidence available ({len(evidence_ids)} IDs, {len(source_refs)} refs)"}

    def _check_missing_evidence(
        self,
        hypothesis: ChainHypothesis,
        finding: FindingNode,
    ) -> dict[str, Any]:
        """GATE 05: Verify missing evidence is acknowledged."""
        missing = hypothesis.expected_evidence or []
        critical_assumption = hypothesis.critical_unproven_assumption or ""

        if critical_assumption:
            return {
                "passed": True,
                "reason": f"Critical unproven assumption acknowledged: '{critical_assumption[:100]}'",
            }

        if not missing and finding.evidence_quality in (
            EvidenceQuality.LOW_QUALITY_INDIRECT.value,
            EvidenceQuality.UNVERIFIED.value,
        ):
            return {
                "passed": False,
                "reason": "No missing evidence acknowledged despite low/unverified evidence quality",
            }

        return {"passed": True, "reason": "Missing evidence appropriately acknowledged"}

    def _check_explicit_assumptions(
        self,
        hypothesis: ChainHypothesis,
        finding: FindingNode,
    ) -> dict[str, Any]:
        """GATE 06: Verify assumptions are explicitly stated."""
        assumption_ids = finding.assumption_ids or []
        critical_assumption = hypothesis.critical_unproven_assumption or ""

        if not assumption_ids and not critical_assumption:
            return {
                "passed": True,
                "warning": "No explicit assumptions listed — implicit assumptions may exist",
                "reason": "No assumptions found, but may still be valid for low-risk hypotheses",
            }

        return {"passed": True, "reason": f"Assumptions explicitly listed ({len(assumption_ids)} assumption IDs)"}

    def _check_prohibited_claims(
        self,
        hypothesis: ChainHypothesis,
        finding: FindingNode,
    ) -> dict[str, Any]:
        """GATE 07: Verify no prohibited claims are present."""
        combined = " ".join([
            hypothesis.title or "",
            hypothesis.rationale or "",
            hypothesis.expected_observation or "",
            hypothesis.scientific_value or "",
            hypothesis.commercial_value_hypothesis or "",
            finding.description or "",
        ]).lower()

        violations: list[str] = []
        for pattern in PROHIBITED_CLAIM_PATTERNS:
            if pattern.lower() in combined:
                violations.append(pattern)

        if violations:
            return {
                "passed": False,
                "reason": f"Prohibited claims detected: {violations}",
                "violations": violations,
            }

        return {"passed": True, "reason": "No prohibited claims detected"}

    def _check_stop_conditions(
        self,
        hypothesis: ChainHypothesis,
        finding: FindingNode,
    ) -> dict[str, Any]:
        """GATE 08: Verify stop conditions are defined."""
        falsification_test = hypothesis.falsification_test or ""
        termination_result = hypothesis.termination_result or ""

        if not falsification_test:
            return {
                "passed": False,
                "reason": "No falsification test defined — cannot determine when to stop",
            }

        if not termination_result:
            return {
                "passed": True,
                "warning": "Falsification test exists but termination result not explicitly described",
                "reason": "Falsification test defined but termination criteria could be clearer",
            }

        return {"passed": True, "reason": "Stop conditions defined with falsification test and termination result"}

    def _check_drift(
        self,
        hypothesis: ChainHypothesis,
        finding: FindingNode,
        mission_state: dict[str, Any],
    ) -> dict[str, Any]:
        """GATE 09: Check for mission drift."""
        scope = mission_state.get("scope", {})
        mission_objective = scope.get("objective", "")

        combined = " ".join([
            hypothesis.title or "",
            hypothesis.rationale or "",
            hypothesis.proposed_method or "",
            hypothesis.scientific_value or "",
        ]).lower()

        detected: list[str] = []
        for drift_category, patterns in DRIFT_PATTERNS.items():
            for pattern in patterns:
                if pattern.lower() in combined:
                    detected.append(drift_category)
                    break

        if detected:
            return {
                "passed": False,
                "reason": f"Mission drift detected: {detected}",
                "drift_categories": detected,
            }

        return {"passed": True, "reason": "No mission drift detected"}

    def _check_authorization(
        self,
        hypothesis: ChainHypothesis,
        finding: FindingNode,
    ) -> dict[str, Any]:
        """GATE 10: Verify authorization is in place."""
        auth_status = finding.authorization_status or ""

        if auth_status in (AuthorizationStatus.BLOCKED.value, AuthorizationStatus.REJECTED.value):
            return {
                "passed": False,
                "reason": f"Finding authorization status is {auth_status}",
            }

        if auth_status == AuthorizationStatus.PENDING.value:
            return {
                "passed": True,
                "warning": "Finding authorization is PENDING — may block execution later",
                "reason": "Authorization pending — not yet blocked or rejected",
            }

        # Check if hypothesis has required authorization impact noted
        if hypothesis.authorization_impact and "BLOCKED" in hypothesis.authorization_impact.upper():
            return {
                "passed": False,
                "reason": f"Hypothesis authorization impact indicates blockage: {hypothesis.authorization_impact}",
            }

        return {"passed": True, "reason": "Authorization status allows progression"}

    def _check_safety(
        self,
        hypothesis: ChainHypothesis,
        finding: FindingNode,
    ) -> dict[str, Any]:
        """GATE 11: Verify safety validation."""
        if hypothesis.risk_level and hypothesis.risk_level.upper() in ("HIGH", "CRITICAL", "EXTREME"):
            if not hypothesis.safe_validation_available:
                return {
                    "passed": False,
                    "reason": f"High risk ({hypothesis.risk_level}) but no safe validation method available",
                }

        if hypothesis.safe_validation_available:
            return {"passed": True, "reason": "Safe validation method available"}

        return {"passed": True, "reason": "No safety concerns identified"}

    def _check_resources(
        self,
        hypothesis: ChainHypothesis,
        finding: FindingNode,
        mission_state: dict[str, Any],
    ) -> dict[str, Any]:
        """GATE 12: Verify resource availability."""
        resources = mission_state.get("resources", {})

        if not resources:
            return {
                "passed": True,
                "warning": "No resource constraints defined — may be unbounded",
                "reason": "No resource constraints specified",
            }

        # Check if hypothesis resource impact matches available resources
        resource_impact = hypothesis.resource_impact or ""
        if resource_impact and "EXCEEDS" in resource_impact.upper():
            return {
                "passed": False,
                "reason": f"Hypothesis resource impact exceeds available: {resource_impact}",
            }

        return {"passed": True, "reason": "Resources appear sufficient"}

    def _check_owner(
        self,
        hypothesis: ChainHypothesis,
        finding: FindingNode,
    ) -> dict[str, Any]:
        """GATE 13: Verify responsible owner is assigned."""
        if hypothesis.responsible_owner:
            return {"passed": True, "reason": f"Responsible owner assigned: {hypothesis.responsible_owner}"}

        if finding.approving_manager_id:
            return {
                "passed": True,
                "warning": "No hypothesis-specific owner; defaulting to finding approving manager",
                "reason": f"Falling back to finding approving manager: {finding.approving_manager_id}",
            }

        return {
            "passed": False,
            "reason": "No responsible owner assigned to hypothesis and no finding approving manager",
        }

    def _check_scope(
        self,
        hypothesis: ChainHypothesis,
        finding: FindingNode,
        mission_state: dict[str, Any],
    ) -> dict[str, Any]:
        """GATE 14: Verify hypothesis is within scope boundaries."""
        scope = mission_state.get("scope", {})
        scope_boundaries = scope.get("boundaries", [])
        scope_exclusions = scope.get("exclusions", [])

        if not scope_boundaries and not scope_exclusions:
            return {"passed": True, "reason": "No scope boundaries defined — allowed by default"}

        combined = " ".join([
            hypothesis.title or "",
            hypothesis.rationale or "",
            hypothesis.target_domain or "",
        ]).lower()

        for exclusion in scope_exclusions:
            if exclusion.lower() in combined:
                return {
                    "passed": False,
                    "reason": f"Hypothesis falls within explicit scope exclusion: '{exclusion}'",
                }

        return {"passed": True, "reason": "Hypothesis is within mission scope boundaries"}

    def _check_falsification(
        self,
        hypothesis: ChainHypothesis,
        finding: FindingNode,
    ) -> dict[str, Any]:
        """GATE 15: Verify falsification criteria are meaningful."""
        falsification_test = hypothesis.falsification_test or ""

        if not falsification_test:
            return {"passed": True, "reason": "No falsification test — may be observational only"}

        # Falsification test must be specific, not trivial
        trivial_tests = ["not observed", "no effect", "nothing happens",
                         "none found", "any result", "whatever"]

        if any(tt == falsification_test.strip().lower() for tt in trivial_tests):
            return {
                "passed": False,
                "reason": f"Falsification test is trivial/non-specific: '{falsification_test}'",
            }

        return {"passed": True, "reason": "Meaningful falsification test defined"}

    # ── Helpers ───────────────────────────────────────────────────

    @staticmethod
    def _extract_keywords(text: str) -> set[str]:
        """Extract meaningful keywords from text for overlap detection."""
        if not text:
            return set()

        stopwords = {"the", "a", "an", "is", "are", "was", "were", "be", "been",
                     "being", "have", "has", "had", "do", "does", "did", "will",
                     "would", "could", "should", "may", "might", "can", "shall",
                     "to", "of", "in", "for", "on", "with", "at", "by", "from",
                     "as", "into", "through", "during", "before", "after", "and",
                     "or", "but", "not", "no", "this", "that", "these", "those",
                     "it", "its", "we", "our", "they", "their", "he", "she"}

        words = text.lower().split()
        return {w.strip(".,;:!?()[]{}'\"") for w in words
                if len(w.strip(".,;:!?()[]{}'\"")) > 2
                and w.strip(".,;:!?()[]{}'\"") not in stopwords}
