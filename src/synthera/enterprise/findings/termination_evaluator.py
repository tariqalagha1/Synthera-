"""Phase 2D: Termination Evaluator.

Implements all 18 explicit termination states as structured evaluation
rules. Termination is based on evidence and state — not free-text.

Every branch must end with an explicit terminal or paused status.
Branch termination does NOT always terminate the whole mission.

Key distinction: one branch may terminate while others continue.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from synthera.enterprise.findings.result_normalizer import (
    ScientificFindingNode, FindingType, SafetyLevel, IPLevel,
    CommercialLevel, ContradictionStatus, InformationValue,
)
from synthera.enterprise.findings.chain_controller import ChainState
from synthera.enterprise.findings.engine_adapters import Engine


# ═══════════════════════════════════════════════════════════════════════
# Termination States
# ═══════════════════════════════════════════════════════════════════════

class TerminationState(str, Enum):
    """All 18 explicit termination states."""
    SUPPORTED_FOR_FURTHER_VALIDATION = "SUPPORTED_FOR_FURTHER_VALIDATION"
    PROMOTED_TO_LEAD_ASSET = "PROMOTED_TO_LEAD_ASSET"
    PROMOTED_TO_BACKUP_ASSET = "PROMOTED_TO_BACKUP_ASSET"
    CONVERTED_TO_DIAGNOSTIC_PRODUCT = "CONVERTED_TO_DIAGNOSTIC_PRODUCT"
    CONVERTED_TO_DATA_PRODUCT = "CONVERTED_TO_DATA_PRODUCT"
    CONVERTED_TO_SERVICE_OFFERING = "CONVERTED_TO_SERVICE_OFFERING"
    LICENSING_PACKAGE_READY = "LICENSING_PACKAGE_READY"
    PARTNERSHIP_REQUIRED = "PARTNERSHIP_REQUIRED"
    EXPERIMENT_REQUIRED = "EXPERIMENT_REQUIRED"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    MECHANISTICALLY_INVALID = "MECHANISTICALLY_INVALID"
    SAFETY_BLOCKED = "SAFETY_BLOCKED"
    IP_BLOCKED = "IP_BLOCKED"
    COMMERCIALLY_WEAK = "COMMERCIALLY_WEAK"
    DUPLICATE_OR_NONDIFFERENTIATED = "DUPLICATE_OR_NONDIFFERENTIATED"
    OUT_OF_SCOPE = "OUT_OF_SCOPE"
    BUDGET_EXHAUSTED = "BUDGET_EXHAUSTED"
    DEPTH_LIMIT_REACHED = "DEPTH_LIMIT_REACHED"
    HUMAN_DECISION_REQUIRED = "HUMAN_DECISION_REQUIRED"


@dataclass
class TerminationAssessment:
    """Structured termination decision for a finding or branch."""
    finding_id: str = ""
    branch_id: str = ""
    state: TerminationState = TerminationState.SUPPORTED_FOR_FURTHER_VALIDATION
    is_terminal: bool = False
    terminates_mission: bool = False
    triggering_finding: str = ""
    evidence_references: list[str] = field(default_factory=list)
    confidence: str = ""
    responsible_evaluator: str = "TerminationEvaluator"
    lead_asset_status: str = ""
    backup_asset_status: str = ""
    can_other_branches_continue: bool = True
    rationale: str = ""
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict:
        return {
            "finding_id": self.finding_id,
            "branch_id": self.branch_id,
            "state": self.state.value,
            "is_terminal": self.is_terminal,
            "terminates_mission": self.terminates_mission,
            "triggering_finding": self.triggering_finding,
            "evidence_references": self.evidence_references,
            "confidence": self.confidence,
            "responsible_evaluator": self.responsible_evaluator,
            "lead_asset_status": self.lead_asset_status,
            "backup_asset_status": self.backup_asset_status,
            "can_other_branches_continue": self.can_other_branches_continue,
            "rationale": self.rationale,
            "created_at": self.created_at,
        }


# ═══════════════════════════════════════════════════════════════════════
# Termination Evaluator
# ═══════════════════════════════════════════════════════════════════════

class TerminationEvaluator:
    """Evaluates findings against structured termination rules.

    Evaluation order: safety first (BLOCKER = immediate), then
    scientific validity, then commercial/IP, then budget/depth.
    """

    def evaluate(
        self,
        finding: ScientificFindingNode,
        chain_state: ChainState | None = None,
    ) -> TerminationAssessment:
        """Evaluate whether a finding triggers a termination state.

        Args:
            finding: The finding to evaluate.
            chain_state: Optional chain state for context (depth, budget, assets).

        Returns:
            TerminationAssessment with the determined state.
        """
        assessment = TerminationAssessment(
            finding_id=finding.finding_id,
            branch_id=finding.branch_id or finding.finding_id,
            triggering_finding=finding.title,
            evidence_references=finding.evidence_references,
            confidence=finding.confidence,
        )

        # ── 1. Engine failure ──
        if finding.finding_type == FindingType.ENGINE_FAILURE:
            return self._assess(assessment, TerminationState.INSUFFICIENT_EVIDENCE,
                                f"Engine failure: {finding.error_state}")

        # ── 2. No information ──
        if finding.finding_type == FindingType.NO_INFORMATION:
            return self._assess(assessment, TerminationState.INSUFFICIENT_EVIDENCE,
                                "No actionable information produced")

        # ── 3. Safety BLOCKER (highest priority — mission-level) ──
        if finding.safety_relevance == SafetyLevel.BLOCKER:
            return self._assess(assessment, TerminationState.SAFETY_BLOCKED,
                                f"Safety blocker: {finding.title}",
                                is_terminal=True, terminates_mission=True)

        # ── 4. IP BLOCKER ──
        if finding.ip_relevance == IPLevel.BLOCKER:
            return self._assess(assessment, TerminationState.IP_BLOCKED,
                                f"IP blocked: {finding.title}",
                                is_terminal=True)

        # ── 5. Mechanistic contradiction ──
        if finding.finding_type == FindingType.CONTRADICTION:
            return self._assess(assessment, TerminationState.MECHANISTICALLY_INVALID,
                                f"Mechanism contradicted: {finding.title}",
                                is_terminal=True)

        # ── 6. Commercial weakness ──
        if (finding.commercial_relevance == CommercialLevel.NONE and
            finding.ip_relevance == IPLevel.NONE and
            finding.source_engine == Engine.ASSET):
            return self._assess(assessment, TerminationState.COMMERCIALLY_WEAK,
                                "No commercial or IP relevance — commercially weak",
                                is_terminal=True)

        # ── 7. Low information value ──
        if finding.expected_information_value == InformationValue.NEGLIGIBLE:
            return self._assess(assessment, TerminationState.INSUFFICIENT_EVIDENCE,
                                "Information value negligible")

        # ── 8. Duplicate or non-differentiated ──
        if finding.finding_type == FindingType.IP_FINDING:
            desc_lower = finding.description.lower()
            if any(w in desc_lower for w in ["non-differentiated", "duplicate",
                                              "crowded", "undifferentiated"]):
                return self._assess(
                    assessment, TerminationState.DUPLICATE_OR_NONDIFFERENTIATED,
                    "Non-differentiated or duplicate concept", is_terminal=True,
                )

        # ── 9. Asset promotion checks ──
        if finding.source_engine == Engine.ASSET:
            if finding.finding_type in (FindingType.RECOMMENDATION,
                                       FindingType.COMMERCIAL_FINDING):
                if finding.confidence == "HIGH":
                    return self._assess(
                        assessment, TerminationState.PROMOTED_TO_LEAD_ASSET,
                        f"Lead asset: {finding.title}",
                    )
                else:
                    return self._assess(
                        assessment, TerminationState.PROMOTED_TO_BACKUP_ASSET,
                        f"Backup asset: {finding.title}",
                    )

        # ── 10. Experiment required (mechanism predictions that need validation) ──
        if finding.finding_type == FindingType.PREDICTION:
            return self._assess(assessment, TerminationState.EXPERIMENT_REQUIRED,
                                f"Mechanism prediction requires experimental validation: {finding.title}")

        # ── 11. Safety HIGH (branch-level concern) ──
        if finding.safety_relevance == SafetyLevel.HIGH:
            return self._assess(assessment, TerminationState.EXPERIMENT_REQUIRED,
                                f"Safety concern requires further investigation: {finding.title}")

        # ── 12. Budget/depth checks from chain state ──
        if chain_state:
            if chain_state.terminal_status:
                return self._assess(assessment,
                                    TerminationState(chain_state.terminal_status),
                                    f"Chain already terminated: {chain_state.terminal_status}",
                                    is_terminal=True)

        # ── Default: supported for further validation ──
        return self._assess(assessment, TerminationState.SUPPORTED_FOR_FURTHER_VALIDATION,
                            "Finding supports continued investigation")

    def evaluate_after_dispatch(
        self,
        findings: list[ScientificFindingNode],
        chain_state: ChainState,
        dispatch_succeeded: bool,
    ) -> list[TerminationAssessment]:
        """Evaluate all findings after a dispatch cycle.

        Returns one assessment per finding. The first terminal assessment
        that terminates the mission takes precedence.
        """
        assessments: list[TerminationAssessment] = []

        # Check budget/depth first
        if chain_state.terminal_status:
            for f in findings:
                state = TerminationState(chain_state.terminal_status) if chain_state.terminal_status in TerminationState.__members__ else TerminationState.BUDGET_EXHAUSTED
                assessments.append(TerminationAssessment(
                    finding_id=f.finding_id,
                    state=state,
                    is_terminal=True,
                    terminates_mission=True,
                    rationale=f"Chain terminated: {chain_state.terminal_status}",
                ))
            return assessments

        # Check for dispatch failure
        if not dispatch_succeeded:
            for f in findings:
                assessments.append(TerminationAssessment(
                    finding_id=f.finding_id,
                    state=TerminationState.INSUFFICIENT_EVIDENCE,
                    is_terminal=True,
                    rationale="Dispatch failed — insufficient evidence",
                ))
            return assessments

        # Evaluate each finding
        for f in findings:
            assessment = self.evaluate(f, chain_state)
            assessments.append(assessment)

        return assessments

    def _assess(
        self,
        assessment: TerminationAssessment,
        state: TerminationState,
        rationale: str,
        is_terminal: bool = False,
        terminates_mission: bool = False,
    ) -> TerminationAssessment:
        assessment.state = state
        assessment.rationale = rationale
        assessment.is_terminal = is_terminal
        assessment.terminates_mission = terminates_mission
        return assessment

    def has_terminal_finding(
        self, assessments: list[TerminationAssessment],
    ) -> bool:
        """Check if any assessment is terminal."""
        return any(a.is_terminal for a in assessments)

    def get_mission_terminal(
        self, assessments: list[TerminationAssessment],
    ) -> TerminationAssessment | None:
        """Get the assessment that terminates the mission, if any."""
        for a in assessments:
            if a.terminates_mission:
                return a
        return None
