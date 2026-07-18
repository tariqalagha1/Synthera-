"""Phase 1: Duplicate Detector — Content-Addressable Operation Fingerprints.

Prevents duplicate operations using content-addressable fingerprints:
  fingerprint = hash(target_engine + normalized_subject + action_type
                      + parameter_hash + evidence_context_hash)

Also tracks:
- Repeated investigation of the same target
- Repeated use of the same evidence
- Semantically equivalent hypotheses
- Repeated asset designs with cosmetic variation
- Cross-engine scientific ping-pong
- Recursive same-engine duplication

Phase 3a (A2, A3): Semantic-equivalence classification for collision prevention.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


# ═══════════════════════════════════════════════════════════════════════
# Semantic Similarity Classification (A2)
# ═══════════════════════════════════════════════════════════════════════

class SimilarityClass:
    """Classification of the relationship between two findings/hypotheses."""
    EXACT_DUPLICATE = "EXACT_DUPLICATE"
    SEMANTIC_DUPLICATE = "SEMANTIC_DUPLICATE"
    DISTINCT_REFINEMENT = "DISTINCT_REFINEMENT"
    COMPETING_HYPOTHESIS = "COMPETING_HYPOTHESIS"
    CONTRADICTORY_HYPOTHESIS = "CONTRADICTORY_HYPOTHESIS"
    INDEPENDENT_HYPOTHESIS = "INDEPENDENT_HYPOTHESIS"


@dataclass
class SimilarityResult:
    """Result of semantic similarity classification between two hypotheses/findings.

    Each classification includes: reason, compared IDs, compared fields,
    confidence, and classifier version.
    """
    classification: str  # One of SimilarityClass values
    reason: str
    compared_ids: tuple[str, str]
    compared_fields: list[str]
    confidence: float  # 0.0 - 1.0
    classifier_version: str = "1.0.0"
    detail: dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict:
        return {
            "classification": self.classification,
            "reason": self.reason,
            "compared_ids": list(self.compared_ids),
            "compared_fields": self.compared_fields,
            "confidence": self.confidence,
            "classifier_version": self.classifier_version,
            "detail": self.detail,
            "timestamp": self.timestamp,
        }


def _make_fingerprint(
    target_engine: str,
    normalized_subject: str,
    action_type: str,
    structured_parameters: dict[str, Any],
    evidence_references: list[str],
) -> str:
    """Generate a content-addressable operation fingerprint.

    Uses SHA-256 over a deterministic serialization of the five components.
    The fingerprint is the same regardless of ordering within dicts/lists.
    """
    material = json.dumps({
        "target_engine": target_engine,
        "normalized_subject": normalized_subject,
        "action_type": action_type,
        "structured_parameters": structured_parameters,
        "evidence_references": sorted(evidence_references),
    }, sort_keys=True)
    return hashlib.sha256(material.encode()).hexdigest()[:16]


def _make_idempotency_key(
    mission_id: str,
    chain_id: str,
    parent_finding_id: str,
    fingerprint: str,
) -> str:
    """Generate an idempotency key for duplicate event rejection."""
    material = f"{mission_id}:{chain_id}:{parent_finding_id}:{fingerprint}"
    return hashlib.sha256(material.encode()).hexdigest()[:12]


@dataclass
class DuplicateDetector:
    """Tracks operation fingerprints to prevent duplicate dispatch.

    Enforces:
    - max_exact_operation_repeats: same fingerprint = duplicate (default 1)
    - max_distinct_operations_per_subject: different actions on same subject (default 5)
    - Cross-engine ping-pong detection: A→B→A→B with same subject
    - Same-engine recursion: same engine + same subject (must be materially distinct)

    Phase 3a: Adds semantic-equivalence classification for collision prevention.
    """

    max_exact_operation_repeats: int = 1
    max_distinct_operations_per_subject: int = 5

    # Tracking
    _fingerprints: set[str] = field(default_factory=set)
    _fingerprint_counts: dict[str, int] = field(default_factory=dict)
    _subject_operation_counts: dict[str, int] = field(default_factory=dict)
    _engine_transitions: list[tuple[str, str, str]] = field(default_factory=list)
    _audit_log: list[dict] = field(default_factory=list)

    # Semantic similarity history (Phase 3a A2)
    _similarity_history: list[SimilarityResult] = field(default_factory=list)
    _recorded_subjects: list[dict[str, Any]] = field(default_factory=list)

    def check_and_record(
        self,
        target_engine: str,
        normalized_subject: str,
        action_type: str,
        structured_parameters: dict[str, Any],
        evidence_references: list[str],
        source_engine: str = "",
        mission_id: str = "",
        chain_id: str = "",
        parent_finding_id: str = "",
    ) -> tuple[bool, str, str]:
        """Check for duplicates and record the operation.

        Returns:
            (allowed, idempotency_key, fingerprint)

        If allowed is False, the operation is a duplicate and should be rejected.
        """
        fp = _make_fingerprint(
            target_engine, normalized_subject, action_type,
            structured_parameters, evidence_references,
        )
        idem_key = _make_idempotency_key(
            mission_id, chain_id, parent_finding_id, fp,
        )

        # ── Check 1: Exact duplicate ──
        if fp in self._fingerprints:
            count = self._fingerprint_counts.get(fp, 0) + 1
            self._fingerprint_counts[fp] = count
            if count > self.max_exact_operation_repeats:
                self._audit_log.append({
                    "event": "DUPLICATE_REJECTED",
                    "reason": "EXACT_OPERATION_REPEAT",
                    "fingerprint": fp,
                    "count": count,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                })
                return False, idem_key, fp
        else:
            self._fingerprints.add(fp)
            self._fingerprint_counts[fp] = 1

        # ── Check 2: Subject operation count ──
        subject_key = f"{target_engine}:{normalized_subject}"
        current = self._subject_operation_counts.get(subject_key, 0)
        self._subject_operation_counts[subject_key] = current + 1
        if current >= self.max_distinct_operations_per_subject:
            self._audit_log.append({
                "event": "DUPLICATE_REJECTED",
                "reason": "MAX_DISTINCT_OPERATIONS_PER_SUBJECT",
                "subject_key": subject_key,
                "count": current + 1,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })
            return False, idem_key, fp

        # ── Check 3: Cross-engine ping-pong ──
        if source_engine and source_engine != target_engine:
            transition = (source_engine, target_engine, normalized_subject)
            # Look for the reverse transition already in history
            reverse = (target_engine, source_engine, normalized_subject)
            if reverse in self._engine_transitions:
                # Check if this is the same subject bouncing back
                self._audit_log.append({
                    "event": "DUPLICATE_REJECTED",
                    "reason": "CROSS_ENGINE_PING_PONG",
                    "transition": transition,
                    "reverse": reverse,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                })
                return False, idem_key, fp
            self._engine_transitions.append(transition)

        # ── Record subject for semantic classification ──
        self._recorded_subjects.append({
            "target_engine": target_engine,
            "normalized_subject": normalized_subject,
            "action_type": action_type,
            "structured_parameters": structured_parameters,
            "fingerprint": fp,
            "idempotency_key": idem_key,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

        # ── Allowed ──
        self._audit_log.append({
            "event": "OPERATION_ALLOWED",
            "fingerprint": fp,
            "idempotency_key": idem_key,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        return True, idem_key, fp

    def is_duplicate_event(self, idempotency_key: str) -> bool:
        """Check whether an idempotency key has been seen before.

        For duplicate event delivery prevention: if the same event arrives
        twice, this returns True on the second call.
        """
        tag = f"_event:{idempotency_key}"
        if tag in self._fingerprints:
            return True
        self._fingerprints.add(tag)
        return False

    # ── Semantic Similarity Classification (A2, A3) ──

    def classify_similarity(
        self,
        hypothesis_a: dict[str, Any],
        hypothesis_b: dict[str, Any],
    ) -> SimilarityResult:
        """Classify the semantic relationship between two hypotheses/findings.

        Uses structured field comparison + optional keyword overlap check.
        Classification tiers:
        - EXACT_DUPLICATE: fingerprints match or all structured fields identical
        - SEMANTIC_DUPLICATE: same target, same action, same evidence, minor param diffs
        - DISTINCT_REFINEMENT: same target, different action type
        - COMPETING_HYPOTHESIS: same target, different evidence/mechanism
        - CONTRADICTORY_HYPOTHESIS: same target, opposing conclusion fields
        - INDEPENDENT_HYPOTHESIS: no significant overlap

        Returns:
            SimilarityResult with classification, reason, compared fields, confidence.
        """
        id_a = hypothesis_a.get("hypothesis_id") or hypothesis_a.get("node_id") or hypothesis_a.get("fingerprint", "A")
        id_b = hypothesis_b.get("hypothesis_id") or hypothesis_b.get("node_id") or hypothesis_b.get("fingerprint", "B")

        # Extract structured fields for comparison
        target_a = hypothesis_a.get("target_engine") or hypothesis_a.get("normalized_subject", "")
        target_b = hypothesis_b.get("target_engine") or hypothesis_b.get("normalized_subject", "")
        action_a = hypothesis_a.get("action_type", "")
        action_b = hypothesis_b.get("action_type", "")
        params_a = hypothesis_a.get("structured_parameters") or {}
        params_b = hypothesis_b.get("structured_parameters") or {}
        evidence_a = sorted(hypothesis_a.get("evidence_references") or [])
        evidence_b = sorted(hypothesis_b.get("evidence_references") or [])
        title_a = hypothesis_a.get("title", "")
        title_b = hypothesis_b.get("title", "")

        compared_fields = [
            "target", "action_type", "structured_parameters",
            "evidence_references", "title",
        ]

        # ── Check 1: Exact duplicate (fingerprint match) ──
        fp_a = hypothesis_a.get("fingerprint", "")
        fp_b = hypothesis_b.get("fingerprint", "")
        if fp_a and fp_b and fp_a == fp_b:
            result = SimilarityResult(
                classification=SimilarityClass.EXACT_DUPLICATE,
                reason="Identical content-addressable fingerprints",
                compared_ids=(str(id_a), str(id_b)),
                compared_fields=compared_fields,
                confidence=1.0,
            )
            self._similarity_history.append(result)
            return result

        # Exact duplicate via structured field comparison
        if (
            target_a == target_b
            and action_a == action_b
            and params_a == params_b
            and evidence_a == evidence_b
        ):
            result = SimilarityResult(
                classification=SimilarityClass.EXACT_DUPLICATE,
                reason="All structured fields identical (target, action, params, evidence)",
                compared_ids=(str(id_a), str(id_b)),
                compared_fields=compared_fields,
                confidence=1.0,
            )
            self._similarity_history.append(result)
            return result

        # ── Check 2: Same target with different action → DISTINCT_REFINEMENT ──
        if target_a == target_b and target_a:
            if action_a != action_b and action_a and action_b:
                result = SimilarityResult(
                    classification=SimilarityClass.DISTINCT_REFINEMENT,
                    reason=f"Same target '{target_a}' with different actions: {action_a} vs {action_b}",
                    compared_ids=(str(id_a), str(id_b)),
                    compared_fields=compared_fields,
                    confidence=0.9,
                )
                self._similarity_history.append(result)
                return result

        # ── Check 3: Semantic duplicate (same target + action, minor param diffs) ──
        if target_a == target_b and action_a == action_b:
            # Compute parameter similarity
            param_overlap = self._dict_overlap_ratio(params_a, params_b)
            evidence_overlap = self._list_overlap_ratio(evidence_a, evidence_b)

            if param_overlap >= 0.6 and evidence_overlap >= 0.6:
                result = SimilarityResult(
                    classification=SimilarityClass.SEMANTIC_DUPLICATE,
                    reason=(
                        f"Same target/action with high overlap: "
                        f"param_overlap={param_overlap:.2f}, evidence_overlap={evidence_overlap:.2f}"
                    ),
                    compared_ids=(str(id_a), str(id_b)),
                    compared_fields=compared_fields,
                    confidence=min(param_overlap, evidence_overlap),
                )
                self._similarity_history.append(result)
                return result

        # ── Check 4: Contradictory hypothesis (same target, opposing conclusions) ──
        if target_a == target_b and target_a:
            # Look for contradiction indicators in titles/descriptions
            contradiction_terms = ["not", "contradict", "oppose", "refute", "falsify", "invalid"]
            has_contra = any(
                term in str(title_a).lower() or term in str(title_b).lower()
                for term in contradiction_terms
            )
            opposite_fields = self._has_opposing_fields(hypothesis_a, hypothesis_b)

            if has_contra or opposite_fields:
                result = SimilarityResult(
                    classification=SimilarityClass.CONTRADICTORY_HYPOTHESIS,
                    reason=(
                        f"Same target '{target_a}' with contradictory indicators: "
                        f"contradiction_terms={has_contra}, opposing_fields={opposite_fields}"
                    ),
                    compared_ids=(str(id_a), str(id_b)),
                    compared_fields=compared_fields,
                    confidence=0.75 if opposite_fields else 0.5,
                )
                self._similarity_history.append(result)
                return result

        # ── Check 5: Competing hypothesis (same target, same action, but low overlap) ──
        if target_a == target_b and target_a and action_a == action_b:
            po = self._dict_overlap_ratio(params_a, params_b)
            eo = self._list_overlap_ratio(evidence_a, evidence_b)
            result = SimilarityResult(
                classification=SimilarityClass.COMPETING_HYPOTHESIS,
                reason=(
                    f"Same target '{target_a}' with same action '{action_a}' but "
                    f"param_overlap={po:.2f}, evidence_overlap={eo:.2f}"
                ),
                compared_ids=(str(id_a), str(id_b)),
                compared_fields=compared_fields,
                confidence=0.6,
            )
            self._similarity_history.append(result)
            return result

        # ── Check 6: Independent ──
        result = SimilarityResult(
            classification=SimilarityClass.INDEPENDENT_HYPOTHESIS,
            reason=f"Different targets: '{target_a}' vs '{target_b}'",
            compared_ids=(str(id_a), str(id_b)),
            compared_fields=compared_fields,
            confidence=1.0,
        )
        self._similarity_history.append(result)
        return result

    def classify_similarity_findings(
        self,
        finding_a: dict[str, Any],
        finding_b: dict[str, Any],
    ) -> SimilarityResult:
        """Convenience method to classify two findings represented as dicts.

        This is the same as classify_similarity() but named explicitly for findings.
        """
        return self.classify_similarity(finding_a, finding_b)

    def get_similarity_history(self) -> list[dict]:
        """Return all similarity classification history."""
        return [r.to_dict() for r in self._similarity_history]

    # ── Helper methods ──

    @staticmethod
    def _dict_overlap_ratio(a: dict, b: dict) -> float:
        """Compute key overlap ratio between two dicts."""
        if not a and not b:
            return 1.0
        keys_a = set(a.keys())
        keys_b = set(b.keys())
        if not keys_a and not keys_b:
            return 1.0
        if not keys_a or not keys_b:
            return 0.0
        intersection = keys_a & keys_b
        union = keys_a | keys_b
        return len(intersection) / len(union)

    @staticmethod
    def _list_overlap_ratio(a: list, b: list) -> float:
        """Compute element overlap ratio between two lists."""
        if not a and not b:
            return 1.0
        set_a = set(a)
        set_b = set(b)
        if not set_a or not set_b:
            return 0.0
        intersection = set_a & set_b
        union = set_a | set_b
        return len(intersection) / len(union)

    @staticmethod
    def _has_opposing_fields(a: dict, b: dict) -> bool:
        """Check for opposing conclusion fields like status_enums."""
        opposing_pairs = [
            ("VALIDATED", "FALSIFIED"),
            ("SUPPORTED", "NOT_SUPPORTED"),
            ("APPROVED", "REJECTED"),
            ("ACTIVE", "TERMINATED"),
            ("COMPLETED", "FAILED"),
        ]
        # Check status-related fields
        status_fields = [
            "status", "scientific_status", "authorization_status",
            "disposition_status", "validation_status",
        ]
        for field in status_fields:
            val_a = str(a.get(field, "")).upper()
            val_b = str(b.get(field, "")).upper()
            if val_a and val_b:
                for opp_a, opp_b in opposing_pairs:
                    if val_a == opp_a and val_b == opp_b:
                        return True
                    if val_a == opp_b and val_b == opp_a:
                        return True
        return False

    def reset(self):
        """Reset all tracking state."""
        self._fingerprints.clear()
        self._fingerprint_counts.clear()
        self._subject_operation_counts.clear()
        self._engine_transitions.clear()
        self._audit_log.clear()
        self._similarity_history.clear()
        self._recorded_subjects.clear()

    def get_stats(self) -> dict:
        """Return current detection statistics."""
        return {
            "total_operations": len(self._fingerprints),
            "exact_duplicates_prevented": sum(
                max(0, c - self.max_exact_operation_repeats)
                for c in self._fingerprint_counts.values()
            ),
            "subjects_tracked": len(self._subject_operation_counts),
            "engine_transitions": len(self._engine_transitions),
            "similarity_classifications": len(self._similarity_history),
        }

    def get_audit_log(self) -> list[dict]:
        return list(self._audit_log)
