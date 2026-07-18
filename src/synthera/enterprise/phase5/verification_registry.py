"""Phase 5C: Verification Registry — append-only store for verification bundles."""

from __future__ import annotations

from collections import OrderedDict

from .claim_types import ClaimRecord, ClaimStatus
from .claim_rules import ClaimRuleEngine
from .verification_types import VerificationBundle, VerificationVerdict


class VerificationRegistry:
    """Append-only registry for verification bundles.

    Supports registration, lookup, historical record preservation,
    and claim-status integration. New verifications never delete
    older results.
    """

    def __init__(self, rule_engine: ClaimRuleEngine | None = None):
        self._bundles: OrderedDict[str, VerificationBundle] = OrderedDict()
        # Per-claim history: claim_id → list of bundle_ids
        self._claim_history: dict[str, list[str]] = {}
        self._rule_engine = rule_engine or ClaimRuleEngine()

    # ── Registration ──────────────────────────────────────────────────

    def register(self, bundle: VerificationBundle) -> VerificationBundle:
        """Register a verification bundle. Appends to claim history."""
        if bundle.bundle_id in self._bundles:
            raise ValueError(f"Bundle '{bundle.bundle_id}' already registered")

        self._bundles[bundle.bundle_id] = bundle

        # Track claim history
        cid = bundle.claim_id
        if cid not in self._claim_history:
            self._claim_history[cid] = []
        self._claim_history[cid].append(bundle.bundle_id)

        return bundle

    # ── Lookup ────────────────────────────────────────────────────────

    def get(self, bundle_id: str) -> VerificationBundle:
        if bundle_id not in self._bundles:
            raise KeyError(f"Bundle '{bundle_id}' not found")
        return self._bundles[bundle_id]

    def get_latest(self, claim_id: str) -> VerificationBundle | None:
        """Most recent verification for a claim."""
        history = self._claim_history.get(claim_id, [])
        if not history:
            return None
        return self._bundles[history[-1]]

    def get_history(self, claim_id: str) -> list[VerificationBundle]:
        """All verifications for a claim, in chronological order."""
        history = self._claim_history.get(claim_id, [])
        return [self._bundles[bid] for bid in history if bid in self._bundles]

    def list_by_verdict(self, verdict: str) -> list[VerificationBundle]:
        """Bundles with a given final adjudication verdict."""
        return [
            b for b in self._bundles.values()
            if b.adjudication and b.adjudication.final_verdict == verdict
        ]

    def list_by_independence(self, classification: str) -> list[VerificationBundle]:
        """Bundles with a given independence classification."""
        return [
            b for b in self._bundles.values()
            if b.independent and b.independent.independence_classification == classification
        ]

    def list_escalated(self) -> list[VerificationBundle]:
        """Bundles requiring human review."""
        return [
            b for b in self._bundles.values()
            if b.adjudication and b.adjudication.requires_human_review
        ]

    def list_unresolved_contradictions(self) -> list[VerificationBundle]:
        """Bundles with material unresolved contradictions."""
        return [
            b for b in self._bundles.values()
            if b.adjudication and b.adjudication.unresolved_material_contradictions
        ]

    def list_all(self) -> list[VerificationBundle]:
        return list(self._bundles.values())

    # ── Claim status integration ──────────────────────────────────────

    def apply_verdict_to_claim(
        self,
        bundle: VerificationBundle,
        claim: ClaimRecord,
        actor: str = "verification-system",
    ) -> ClaimRecord:
        """Apply the final adjudication verdict to a claim's status.

        Only transitions through a completed adjudication record.
        Uses the administrative path (Phase 5C verification-driven).
        """
        if not bundle.adjudication_completed or not bundle.adjudication:
            raise ValueError("Cannot apply verdict: adjudication not completed")

        ad = bundle.adjudication

        # Map verdict to claim status
        status_map = {
            VerificationVerdict.CONFIRMED.value: ClaimStatus.SUPPORTED.value,
            VerificationVerdict.PROVISIONALLY_SUPPORTED.value: ClaimStatus.SUPPORTED.value,
            VerificationVerdict.REFUTED.value: ClaimStatus.REFUTED.value,
            VerificationVerdict.CONTESTED.value: ClaimStatus.CONTESTED.value,
            VerificationVerdict.UNRESOLVED.value: ClaimStatus.UNRESOLVED.value,
            VerificationVerdict.INSUFFICIENT_EVIDENCE.value: ClaimStatus.UNRESOLVED.value,
            VerificationVerdict.INVALID_FOR_VERIFICATION.value: ClaimStatus.INVALID.value,
        }

        new_status = status_map.get(ad.final_verdict, ClaimStatus.UNRESOLVED.value)

        # Execute transition via rule engine (administrative for SUPPORTED/REFUTED)
        is_admin = new_status in (ClaimStatus.SUPPORTED.value, ClaimStatus.REFUTED.value)

        self._rule_engine.execute_transition(
            claim, new_status,
            reason=f"Verification {bundle.bundle_id}: {ad.final_verdict}",
            actor=actor,
            administrative=is_admin,
        )

        # Record verification reference in claim warnings
        claim.warnings.append(
            f"Verification applied: {bundle.bundle_id} → {new_status}"
        )
        claim.recalculate_fingerprints()

        return claim

    # ── Inspection ────────────────────────────────────────────────────

    def count(self) -> int:
        return len(self._bundles)

    def bundle_ids(self) -> list[str]:
        return list(self._bundles.keys())

    def clear(self) -> None:
        self._bundles.clear()
        self._claim_history.clear()

    def __len__(self) -> int:
        return len(self._bundles)

    def __contains__(self, bundle_id: str) -> bool:
        return bundle_id in self._bundles
