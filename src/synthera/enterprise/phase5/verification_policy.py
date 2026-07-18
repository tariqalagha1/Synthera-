"""Phase 5C: Verification Policy — policy config and 10 adjudication rules."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class VerificationPolicy:
    """Configuration for verification behavior and rule enforcement."""

    policy_version: str = "1.0.0"

    # Evidence requirements
    min_evidence_items: int = 1
    min_evidence_sources: int = 1
    require_independent_sources: bool = False

    # Evidence quality
    allow_mock_only_confirmation: bool = False
    mock_confirmation_is_simulation: bool = True

    # Independence
    allow_same_model_verification: bool = True
    require_independent_model: bool = False
    reverse_evidence_order: bool = True

    # Contradiction handling
    material_contradiction_blocks_confirmation: bool = True
    require_scope_resolution_for_contradiction: bool = True

    # Adjudication
    force_consensus: bool = False
    preserve_disagreement: bool = True

    # Escalation
    auto_escalate_unresolved: bool = True
    auto_escalate_disagreement: bool = True

    # Modes
    is_deterministic: bool = True

    @classmethod
    def default(cls) -> VerificationPolicy:
        return cls()

    @classmethod
    def strict(cls) -> VerificationPolicy:
        """Strict policy requiring independent sources."""
        return cls(
            min_evidence_items=2,
            min_evidence_sources=2,
            require_independent_sources=True,
            allow_mock_only_confirmation=False,
            require_independent_model=True,
        )

    @classmethod
    def permissive_mock(cls) -> VerificationPolicy:
        """Permissive policy for mock-only testing."""
        return cls(
            min_evidence_items=1,
            allow_mock_only_confirmation=False,
            mock_confirmation_is_simulation=True,
            allow_same_model_verification=True,
        )


# ═══════════════════════════════════════════════════════════════════════
# Adjudication Rules (10)
# ═══════════════════════════════════════════════════════════════════════


class AdjudicationRules:
    """10 adjudication rules enforced during contradiction analysis."""

    RULES = [
        "ADJ-RULE-01-WEAK-EVIDENCE-NO-CONFIRM",
        "ADJ-RULE-02-SOURCE-MAJORITY-NOT-DECISIVE",
        "ADJ-RULE-03-NEWEST-NOT-AUTOMATICALLY-SUPERIOR",
        "ADJ-RULE-04-MOCK-STAYS-MOCK",
        "ADJ-RULE-05-SAME-MODEL-LIMITED-INDEPENDENCE",
        "ADJ-RULE-06-MATERIAL-CONTRADICTION-BLOCKS-CONFIRM",
        "ADJ-RULE-07-NO-SILENT-EVIDENCE-EXCLUSION",
        "ADJ-RULE-08-SCOPE-RESOLUTION-REQUIRES-FIELDS",
        "ADJ-RULE-09-VERIFICATION-MUST-BE-REPRODUCIBLE",
        "ADJ-RULE-10-FAILED-ADJUDICATION-FAILS-CLOSED",
    ]

    @staticmethod
    def check_rule_01(primary_verdict: str, independent_verdict: str,
                      evidence_count: int, evidence_mode: str) -> tuple[bool, str]:
        """Agreement alone does not justify confirmation with weak evidence."""
        if primary_verdict == independent_verdict == "CONFIRMED":
            if evidence_count < 2:
                return False, "CONFIRMED requires ≥2 evidence items even with agreement"
            if evidence_mode == "MOCK":
                return False, "Agreement on mock-only evidence cannot produce CONFIRMED"
        return True, ""

    @staticmethod
    def check_rule_04(verdict: str, evidence_mode: str) -> tuple[bool, str]:
        """Mock evidence cannot establish live validation."""
        if verdict == "CONFIRMED" and evidence_mode == "MOCK":
            return False, "CONFIRMED on mock evidence must be qualified as simulation-level"
        return True, ""

    @staticmethod
    def check_rule_05(independence_class: str) -> tuple[bool, str]:
        """Same-model review is limited independence."""
        if independence_class == "NOT_INDEPENDENT":
            return False, "Cannot proceed with NOT_INDEPENDENT classification"
        return True, ""

    @staticmethod
    def check_rule_06(has_material_unresolved: bool, verdict: str) -> tuple[bool, str]:
        """Material contradictions block confirmation."""
        if has_material_unresolved and verdict == "CONFIRMED":
            return False, "Material unresolved contradiction blocks CONFIRMED"
        return True, ""

    @staticmethod
    def check_rule_07(dispositions: list) -> tuple[bool, str]:
        """No silent evidence exclusion."""
        for d in dispositions:
            dispo = getattr(d, 'disposition', d.get('disposition', ''))
            reason = getattr(d, 'reason', d.get('reason', ''))
            if dispo == "EXCLUDED" and not reason:
                return False, f"Evidence excluded without reason"
        return True, ""

    @staticmethod
    def check_rule_10(verdict: str, claim_transitioned: bool) -> tuple[bool, str]:
        """Failed adjudication changes no status."""
        if verdict in ("INVALID_FOR_VERIFICATION",) and claim_transitioned:
            return False, "Invalid verification must not change claim status"
        return True, ""
