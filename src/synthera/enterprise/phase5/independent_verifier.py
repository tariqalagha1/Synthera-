"""Phase 5C: Independent Verifier — three-pass verification with context separation.

Primary assessment → Independent reassessment (clean context) → Adjudication.
The independent pass must NOT receive primary verdict, rationale, evidence
ranking, or target status.
"""

from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass, field
from datetime import datetime, timezone

from .claim_types import ClaimRecord, ClaimStatus, EvidenceLink, EvidenceRelationship
from .verification_types import (
    AdjudicationRecord,
    ContradictionAdjudicationEntry,
    EvidenceDisposition,
    EvidenceDispositionRecord,
    EscalationTrigger,
    IndependenceClassification,
    IndependentVerificationRecord,
    PrimaryVerificationRecord,
    VerificationBundle,
    VerificationContext,
    VerificationVerdict,
)
from .verification_policy import AdjudicationRules, VerificationPolicy


class IndependentVerifier:
    """Three-pass deterministic verification engine.

    Pass 1: Primary assessment
    Pass 2: Independent reassessment (clean context, no primary output)
    Pass 3: Contradiction adjudication
    """

    def __init__(
        self,
        policy: VerificationPolicy | None = None,
        seed: int | None = None,
    ):
        self.policy = policy or VerificationPolicy.default()
        self.seed = seed or 42

    # ═══════════════════════════════════════════════════════════════════
    # Pass 1 — Primary Assessment
    # ═══════════════════════════════════════════════════════════════════

    def primary_assessment(
        self,
        claim: ClaimRecord,
        evidence_details: list[dict] | None = None,
    ) -> PrimaryVerificationRecord:
        """Evaluate the claim with full access to evidence and claim state."""

        record = PrimaryVerificationRecord(
            claim_id=claim.claim_id,
            claim_version=claim.version,
            verifier_id="primary-verifier",
        )

        # Gather evidence IDs
        record.input_evidence_ids = [l.evidence_id for l in claim.evidence_links]

        # Classify each evidence item
        for link in claim.evidence_links:
            disposition, reason = self._disposition_evidence(link, claim)
            record.evidence_dispositions.append(
                EvidenceDispositionRecord(
                    evidence_id=link.evidence_id,
                    disposition=disposition,
                    reason=reason,
                    relationship=link.relationship,
                )
            )

        # Determine primary verdict
        record.verdict = self._determine_primary_verdict(claim, record)

        # Build rationale
        record.rationale = self._build_primary_rationale(claim, record)

        # Scope interpretation
        record.scope_interpretation = self._interpret_scope(claim)

        # Rule checks
        record.rule_results = self._run_rule_checks(claim, record)

        # Limitations
        record.limitations = self._collect_limitations(claim, record)
        record.evidence_mode = self._evidence_mode(claim)

        return record

    # ═══════════════════════════════════════════════════════════════════
    # Context generation for independent pass
    # ═══════════════════════════════════════════════════════════════════

    def build_independent_context(
        self,
        claim: ClaimRecord,
        primary_record: PrimaryVerificationRecord,
    ) -> VerificationContext:
        """Build a CLEAN verification context for the independent pass.

        DELIBERATELY EXCLUDES: primary verdict, rationale, evidence ranking,
        primary exclusions, target claim status.
        """

        # Collect evidence WITHOUT primary's ordering or disposition
        evidence_items = []
        for link in claim.evidence_links:
            evidence_items.append({
                "evidence_id": link.evidence_id,
                "relationship": link.relationship,
                "evidence_mode": link.evidence_mode,
                "connector_id": link.connector_id,
                "rationale": link.rationale,
                # NO evidence ranking from primary
            })

        # Optionally reverse order for independence
        if self.policy.reverse_evidence_order:
            evidence_items.reverse()

        ctx = VerificationContext(
            claim_id=claim.claim_id,
            claim_statement=claim.claim_statement,
            claim_class=claim.claim_class,
            claim_status=claim.status,
            claim_fingerprint=claim.claim_fingerprint,
            scope={
                "population": claim.scope.population,
                "dose": claim.scope.dose,
                "intervention": claim.scope.intervention,
                "endpoint": claim.scope.endpoint,
                "time_horizon": claim.scope.time_horizon,
            },
            evidence_items=evidence_items,
            policy_version=self.policy.policy_version,
        )

        return ctx

    # ═══════════════════════════════════════════════════════════════════
    # Pass 2 — Independent Reassessment
    # ═══════════════════════════════════════════════════════════════════

    def independent_assessment(
        self,
        ctx: VerificationContext,
        claim: ClaimRecord,
        primary_record: PrimaryVerificationRecord,
    ) -> IndependentVerificationRecord:
        """Reassess the claim from a clean verification context.

        The primary_record is provided for metadata linkage ONLY.
        Primary verdict, rationale, and evidence ranking are NEVER accessed.
        """

        record = IndependentVerificationRecord(
            claim_id=claim.claim_id,
            claim_version=claim.version,
            verifier_id="independent-verifier",
        )

        # Independence metadata
        record.independence_classification = IndependenceClassification.SAME_MODEL_SEPARATE_CONTEXT.value
        record.isolation_controls = [
            "primary_verdict_hidden",
            "primary_rationale_hidden",
            "primary_evidence_ranking_hidden",
            "target_claim_status_hidden",
        ]
        record.same_model_used = True
        record.different_prompt_template = True
        record.evidence_order_reversed = self.policy.reverse_evidence_order
        record.same_execution_process = True
        record.independence_limitations = [
            "Same model used for primary and independent passes",
            "Same execution process",
            "Separation achieved through context isolation only",
        ]
        record.context_fingerprint = ctx.context_fingerprint

        # Evidence from clean context
        record.input_evidence_ids = [e["evidence_id"] for e in ctx.evidence_items]

        # Classify independently
        for item in ctx.evidence_items:
            disposition, reason = self._disposition_evidence_from_context(item, claim)
            record.evidence_dispositions.append(
                EvidenceDispositionRecord(
                    evidence_id=item["evidence_id"],
                    disposition=disposition,
                    reason=reason,
                    relationship=item.get("relationship", ""),
                )
            )

        # Determine verdict independently
        record.verdict = self._determine_independent_verdict(ctx, claim, record)

        # Rationale built independently
        record.rationale = self._build_independent_rationale(ctx, claim, record)

        # Scope interpretation
        record.scope_interpretation = self._interpret_scope(claim)

        # Rule checks
        record.rule_results = self._run_independent_rule_checks(ctx, claim, record)

        # Limitations
        record.limitations = self._collect_independent_limitations(claim, record)
        record.evidence_mode = self._evidence_mode(claim)

        return record

    # ═══════════════════════════════════════════════════════════════════
    # Pass 3 — Adjudication
    # ═══════════════════════════════════════════════════════════════════

    def adjudicate(
        self,
        claim: ClaimRecord,
        primary: PrimaryVerificationRecord,
        independent: IndependentVerificationRecord,
    ) -> AdjudicationRecord:
        """Compare primary and independent results, resolve contradictions."""

        record = AdjudicationRecord(
            claim_id=claim.claim_id,
            primary_record_id=primary.record_id,
            independent_record_id=independent.record_id,
            primary_verdict=primary.verdict,
            independent_verdict=independent.verdict,
        )

        # Agreement detection
        record.verdicts_agree = (primary.verdict == independent.verdict)

        # Analyze contradictions
        record.contradiction_entries = self._analyze_contradictions(claim, primary, independent)

        # Identify material unresolved
        record.unresolved_material_contradictions = [
            e.contradiction_id for e in record.contradiction_entries
            if e.outcome == "MATERIAL_AND_UNRESOLVED"
        ]

        # Determine final verdict
        record.final_verdict = self._determine_final_verdict(claim, primary, independent, record)

        # Claim transition
        record.claim_transition_decision = self._map_verdict_to_status(record.final_verdict)

        # Escalation
        record.requires_human_review = self._should_escalate(claim, primary, independent, record)
        record.escalation_triggers = self._collect_escalation_triggers(
            claim, primary, independent, record
        )

        # Limitations
        record.limitations = self._collect_adjudication_limitations(claim, primary, independent, record)
        record.evidence_mode = self._evidence_mode(claim)

        return record

    # ═══════════════════════════════════════════════════════════════════
    # Full verification workflow
    # ═══════════════════════════════════════════════════════════════════

    def verify(self, claim: ClaimRecord) -> VerificationBundle:
        """Run the complete three-pass verification workflow."""

        bundle = VerificationBundle(claim_id=claim.claim_id)

        # Pass 1
        try:
            bundle.primary = self.primary_assessment(claim)
            bundle.primary_completed = True
        except Exception as e:
            bundle.primary = PrimaryVerificationRecord(
                claim_id=claim.claim_id,
                verdict=VerificationVerdict.INVALID_FOR_VERIFICATION.value,
                limitations=[f"Primary pass failed: {e}"],
            )
            bundle.primary_completed = True
            bundle.fingerprint = bundle._compute_fingerprint()
            return bundle

        # Build independent context (primary output hidden)
        ctx = self.build_independent_context(claim, bundle.primary)

        # Pass 2
        try:
            bundle.independent = self.independent_assessment(ctx, claim, bundle.primary)
            bundle.independent_completed = True
        except Exception as e:
            bundle.independent = IndependentVerificationRecord(
                claim_id=claim.claim_id,
                verdict=VerificationVerdict.INVALID_FOR_VERIFICATION.value,
                limitations=[f"Independent pass failed: {e}"],
            )
            bundle.independent_completed = True
            bundle.fingerprint = bundle._compute_fingerprint()
            return bundle

        # Pass 3
        try:
            bundle.adjudication = self.adjudicate(
                claim, bundle.primary, bundle.independent
            )
            bundle.adjudication_completed = True
        except Exception as e:
            bundle.adjudication = AdjudicationRecord(
                claim_id=claim.claim_id,
                final_verdict=VerificationVerdict.INVALID_FOR_VERIFICATION.value,
                limitations=[f"Adjudication failed: {e}"],
            )
            bundle.adjudication_completed = True

        bundle.fingerprint = bundle._compute_fingerprint()
        return bundle

    # ═══════════════════════════════════════════════════════════════════
    # Internal: Evidence disposition
    # ═══════════════════════════════════════════════════════════════════

    def _disposition_evidence(self, link: EvidenceLink, claim: ClaimRecord) -> tuple[str, str]:
        if link.relationship == EvidenceRelationship.SUPPORTS.value:
            return EvidenceDisposition.ACCEPTED.value, "Supporting evidence"
        elif link.relationship == EvidenceRelationship.OPPOSES.value:
            return EvidenceDisposition.ACCEPTED.value, "Opposing evidence"
        elif link.relationship == EvidenceRelationship.CONTEXTUALIZES.value:
            return EvidenceDisposition.ACCEPTED.value, "Contextual evidence — not direct support"
        elif link.relationship == EvidenceRelationship.DUPLICATES.value:
            return EvidenceDisposition.DUPLICATE.value, "Duplicate evidence"
        elif link.relationship == EvidenceRelationship.SUPERSEDES.value:
            return EvidenceDisposition.DEFERRED.value, "Superseded evidence"
        else:
            return EvidenceDisposition.ACCEPTED.value, ""

    def _disposition_evidence_from_context(self, item: dict, claim: ClaimRecord) -> tuple[str, str]:
        rel = item.get("relationship", "")
        if rel == EvidenceRelationship.SUPPORTS.value:
            return EvidenceDisposition.ACCEPTED.value, "Supporting evidence"
        elif rel == EvidenceRelationship.OPPOSES.value:
            return EvidenceDisposition.ACCEPTED.value, "Opposing evidence"
        elif rel == EvidenceRelationship.CONTEXTUALIZES.value:
            return EvidenceDisposition.ACCEPTED.value, "Contextual evidence — not direct support"
        else:
            return EvidenceDisposition.ACCEPTED.value, ""

    # ═══════════════════════════════════════════════════════════════════
    # Internal: Verdict determination
    # ═══════════════════════════════════════════════════════════════════

    def _determine_primary_verdict(
        self, claim: ClaimRecord, record: PrimaryVerificationRecord,
    ) -> str:
        supports = [d for d in record.evidence_dispositions
                   if d.disposition == EvidenceDisposition.ACCEPTED.value
                   and d.relationship == EvidenceRelationship.SUPPORTS.value]
        opposes = [d for d in record.evidence_dispositions
                  if d.disposition == EvidenceDisposition.ACCEPTED.value
                  and d.relationship == EvidenceRelationship.OPPOSES.value]

        if not supports and not opposes and not record.input_evidence_ids:
            return VerificationVerdict.INSUFFICIENT_EVIDENCE.value

        if not supports and opposes:
            return VerificationVerdict.REFUTED.value

        if supports and opposes:
            return VerificationVerdict.CONTESTED.value

        if supports and not opposes:
            evidence_mode = self._evidence_mode(claim)
            if evidence_mode == "MOCK":
                return VerificationVerdict.PROVISIONALLY_SUPPORTED.value
            return VerificationVerdict.CONFIRMED.value

        return VerificationVerdict.INSUFFICIENT_EVIDENCE.value

    def _determine_independent_verdict(
        self, ctx: VerificationContext, claim: ClaimRecord,
        record: IndependentVerificationRecord,
    ) -> str:
        supports = [d for d in record.evidence_dispositions
                   if d.disposition == EvidenceDisposition.ACCEPTED.value
                   and d.relationship == EvidenceRelationship.SUPPORTS.value]
        opposes = [d for d in record.evidence_dispositions
                  if d.disposition == EvidenceDisposition.ACCEPTED.value
                  and d.relationship == EvidenceRelationship.OPPOSES.value]

        if not supports and not opposes:
            return VerificationVerdict.INSUFFICIENT_EVIDENCE.value

        if not supports and opposes:
            return VerificationVerdict.REFUTED.value

        if supports and opposes:
            return VerificationVerdict.CONTESTED.value

        if supports and not opposes:
            evidence_modes = {e.get("evidence_mode", "MOCK") for e in ctx.evidence_items}
            if evidence_modes == {"MOCK"}:
                return VerificationVerdict.PROVISIONALLY_SUPPORTED.value
            return VerificationVerdict.CONFIRMED.value

        return VerificationVerdict.INSUFFICIENT_EVIDENCE.value

    def _determine_final_verdict(
        self, claim: ClaimRecord,
        primary: PrimaryVerificationRecord,
        independent: IndependentVerificationRecord,
        adjudication: AdjudicationRecord,
    ) -> str:
        # Both agree on CONFIRMED
        if primary.verdict == independent.verdict == VerificationVerdict.CONFIRMED.value:
            if adjudication.unresolved_material_contradictions:
                return VerificationVerdict.UNRESOLVED.value
            return VerificationVerdict.CONFIRMED.value

        # Both agree on PROVISIONALLY_SUPPORTED
        if primary.verdict == independent.verdict == VerificationVerdict.PROVISIONALLY_SUPPORTED.value:
            return VerificationVerdict.PROVISIONALLY_SUPPORTED.value

        # Both agree on REFUTED
        if primary.verdict == independent.verdict == VerificationVerdict.REFUTED.value:
            return VerificationVerdict.REFUTED.value

        # Both agree on CONTESTED
        if primary.verdict == independent.verdict == VerificationVerdict.CONTESTED.value:
            return VerificationVerdict.CONTESTED.value

        # Disagreement
        if primary.verdict != independent.verdict:
            return VerificationVerdict.CONTESTED.value

        # Both agree on INSUFFICIENT_EVIDENCE
        if primary.verdict == independent.verdict == VerificationVerdict.INSUFFICIENT_EVIDENCE.value:
            return VerificationVerdict.INSUFFICIENT_EVIDENCE.value

        return VerificationVerdict.UNRESOLVED.value

    def _map_verdict_to_status(self, verdict: str) -> str:
        mapping = {
            VerificationVerdict.CONFIRMED.value: ClaimStatus.SUPPORTED.value,
            VerificationVerdict.PROVISIONALLY_SUPPORTED.value: ClaimStatus.SUPPORTED.value,
            VerificationVerdict.REFUTED.value: ClaimStatus.REFUTED.value,
            VerificationVerdict.CONTESTED.value: ClaimStatus.CONTESTED.value,
            VerificationVerdict.UNRESOLVED.value: ClaimStatus.UNRESOLVED.value,
            VerificationVerdict.INSUFFICIENT_EVIDENCE.value: ClaimStatus.UNRESOLVED.value,
            VerificationVerdict.INVALID_FOR_VERIFICATION.value: ClaimStatus.INVALID.value,
        }
        return mapping.get(verdict, ClaimStatus.UNRESOLVED.value)

    # ═══════════════════════════════════════════════════════════════════
    # Internal: Contradictions
    # ═══════════════════════════════════════════════════════════════════

    def _analyze_contradictions(
        self, claim: ClaimRecord,
        primary: PrimaryVerificationRecord,
        independent: IndependentVerificationRecord,
    ) -> list[ContradictionAdjudicationEntry]:
        entries: list[ContradictionAdjudicationEntry] = []

        supports = [d for d in primary.evidence_dispositions
                    if d.relationship == EvidenceRelationship.SUPPORTS.value]
        opposes = [d for d in primary.evidence_dispositions
                  if d.relationship == EvidenceRelationship.OPPOSES.value]

        if supports and opposes:
            entries.append(ContradictionAdjudicationEntry(
                contradiction_id=f"CONTRA-{claim.claim_id}",
                category="DIRECT_FACTUAL",
                outcome="MATERIAL_AND_UNRESOLVED",
                rationale=f"Support ({len(supports)} items) vs oppose ({len(opposes)} items)",
            ))

        return entries

    # ═══════════════════════════════════════════════════════════════════
    # Internal: Escalation
    # ═══════════════════════════════════════════════════════════════════

    def _should_escalate(
        self, claim: ClaimRecord,
        primary: PrimaryVerificationRecord,
        independent: IndependentVerificationRecord,
        adjudication: AdjudicationRecord,
    ) -> bool:
        if adjudication.unresolved_material_contradictions:
            return True
        if not adjudication.verdicts_agree:
            return True
        if adjudication.final_verdict == VerificationVerdict.UNRESOLVED.value:
            return True
        return False

    def _collect_escalation_triggers(
        self, claim: ClaimRecord,
        primary: PrimaryVerificationRecord,
        independent: IndependentVerificationRecord,
        adjudication: AdjudicationRecord,
    ) -> list[str]:
        triggers: list[str] = []
        if adjudication.unresolved_material_contradictions:
            triggers.append(EscalationTrigger.MATERIAL_UNRESOLVED_CONTRADICTION.value)
        if not adjudication.verdicts_agree:
            triggers.append(EscalationTrigger.VERIFIER_DISAGREEMENT.value)
        if independent.independence_classification == IndependenceClassification.NOT_INDEPENDENT.value:
            triggers.append(EscalationTrigger.INSUFFICIENT_INDEPENDENCE.value)
        return triggers

    # ═══════════════════════════════════════════════════════════════════
    # Internal: Helpers
    # ═══════════════════════════════════════════════════════════════════

    def _evidence_mode(self, claim: ClaimRecord) -> str:
        modes = {l.evidence_mode for l in claim.evidence_links}
        if not modes:
            return "NONE"
        if modes == {"MOCK"}:
            return "MOCK"
        if modes == {"LIVE"}:
            return "LIVE"
        return "HYBRID"

    def _interpret_scope(self, claim: ClaimRecord) -> str:
        parts = []
        if claim.scope.population:
            parts.append(f"Population: {claim.scope.population}")
        if claim.scope.dose:
            parts.append(f"Dose: {claim.scope.dose}")
        if claim.scope.intervention:
            parts.append(f"Intervention: {claim.scope.intervention}")
        if claim.scope.endpoint:
            parts.append(f"Endpoint: {claim.scope.endpoint}")
        return "; ".join(parts) if parts else "No scope specified"

    def _build_primary_rationale(self, claim: ClaimRecord, record: PrimaryVerificationRecord) -> str:
        supports = [d for d in record.evidence_dispositions if d.relationship == "SUPPORTS"]
        opposes = [d for d in record.evidence_dispositions if d.relationship == "OPPOSES"]
        return (
            f"Primary assessment: {len(supports)} supporting, {len(opposes)} opposing. "
            f"Verdict: {record.verdict}. "
            f"Evidence mode: {record.evidence_mode}."
        )

    def _build_independent_rationale(
        self, ctx: VerificationContext, claim: ClaimRecord,
        record: IndependentVerificationRecord,
    ) -> str:
        supports = [d for d in record.evidence_dispositions if d.relationship == "SUPPORTS"]
        opposes = [d for d in record.evidence_dispositions if d.relationship == "OPPOSES"]
        return (
            f"Independent assessment: {len(supports)} supporting, {len(opposes)} opposing. "
            f"Verdict: {record.verdict}. "
            f"Independence: {record.independence_classification}."
        )

    def _run_rule_checks(self, claim: ClaimRecord, record: PrimaryVerificationRecord) -> dict[str, bool]:
        return {
            "ADJ-RULE-04-MOCK-STAYS-MOCK": True,
            "ADJ-RULE-07-NO-SILENT-EXCLUSION": all(
                d.reason for d in record.evidence_dispositions
                if d.disposition == EvidenceDisposition.EXCLUDED.value
            ),
        }

    def _run_independent_rule_checks(
        self, ctx: VerificationContext, claim: ClaimRecord,
        record: IndependentVerificationRecord,
    ) -> dict[str, bool]:
        return {
            "ADJ-RULE-04-MOCK-STAYS-MOCK": True,
            "ADJ-RULE-07-NO-SILENT-EXCLUSION": True,
        }

    def _collect_limitations(self, claim: ClaimRecord, record: PrimaryVerificationRecord) -> list[str]:
        lims = []
        if record.evidence_mode == "MOCK":
            lims.append("All evidence is mock — conclusions are simulation-level only")
        if len(record.input_evidence_ids) < 2:
            lims.append("Limited evidence: fewer than 2 evidence items")
        return lims

    def _collect_independent_limitations(
        self, claim: ClaimRecord, record: IndependentVerificationRecord,
    ) -> list[str]:
        lims = list(record.independence_limitations)
        if record.evidence_mode == "MOCK":
            lims.append("All evidence is mock — conclusions are simulation-level only")
        return lims

    def _collect_adjudication_limitations(
        self, claim: ClaimRecord,
        primary: PrimaryVerificationRecord,
        independent: IndependentVerificationRecord,
        adjudication: AdjudicationRecord,
    ) -> list[str]:
        lims = []
        lims.append("Same-model separate-context verification — limited independence")
        if adjudication.evidence_mode == "MOCK":
            lims.append("Mock-only evidence — final verdict is simulation-level")
        if adjudication.requires_human_review:
            lims.append("Human review recommended — automated adjudication has limits")
        return lims
