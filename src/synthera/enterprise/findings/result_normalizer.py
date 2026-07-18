"""Phase 2A: Canonical Result Normalization — ScientificFindingNode.

The symmetric normalization layer that converts the real output of each
engine into canonical ScientificFindingNode objects.

One normalizer per engine:
- EvidenceResultNormalizer
- MechanismResultNormalizer
- AssetResultNormalizer

All three produce the same canonical finding contract.

CRITICAL: Never convert an unsupported inference into a fact.
Preserve the distinction between observed evidence, derived inference,
model prediction, assumption, and recommendation.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from synthera.enterprise.findings.engine_adapters import Engine, EngineResult


# ═══════════════════════════════════════════════════════════════════════
# ScientificFindingNode — canonical finding contract
# ═══════════════════════════════════════════════════════════════════════

@dataclass
class ScientificFindingNode:
    """Canonical finding produced by normalizing an engine result.

    One engine result may produce zero, one, or multiple findings.
    Every finding carries full provenance, evidence quality, and
    distinction between observation/inference/assumption/recommendation.
    """

    finding_id: str = field(default_factory=lambda: str(uuid4()))

    # ── Chain identity ──
    mission_id: str = ""
    chain_id: str = ""
    branch_id: str = ""
    parent_finding_id: str = ""
    parent_hypothesis_id: str = ""
    parent_dispatch_id: str = ""

    # ── Engine provenance ──
    source_engine: str = ""          # Engine that produced this finding
    triggering_engine: str = ""      # Engine that triggered the dispatch

    # ── Classification ──
    finding_type: str = ""           # OBSERVATION | INFERENCE | PREDICTION |
                                     # ASSUMPTION | RECOMMENDATION | CONTRADICTION |
                                     # SAFETY_WARNING | IP_FINDING | COMMERCIAL_FINDING |
                                     # NO_INFORMATION | PARTIAL_RESULT | ENGINE_FAILURE

    # ── Scientific content ──
    scientific_subject: str = ""     # Normalized subject of the finding
    title: str = ""
    description: str = ""
    structured_payload: dict[str, Any] = field(default_factory=dict)

    # ── Evidence ──
    evidence_references: list[str] = field(default_factory=list)
    evidence_quality: str = ""       # EvidenceQuality enum value
    confidence: str = ""             # ConfidenceClass enum value
    uncertainty: str = ""            # Explicit statement of what is unknown

    # ── Status flags ──
    contradiction_status: str = ""   # NONE | PRESENT | RESOLVED | UNRESOLVED
    safety_relevance: str = ""       # NONE | LOW | MEDIUM | HIGH | BLOCKER
    ip_relevance: str = ""           # NONE | MONITOR | OPPORTUNITY | BLOCKER
    commercial_relevance: str = ""   # NONE | LOW | MEDIUM | HIGH | DIRECT

    # ── Value ──
    expected_information_value: str = ""  # HIGH | MEDIUM | LOW | NEGLIGIBLE

    # ── Dispatch trace ──
    dispatch_job_id: str = ""
    action_type: str = ""
    normalized_input_params: dict[str, Any] = field(default_factory=dict)
    engine_result_status: str = ""   # COMPLETED | FAILED | REJECTED | TIMED_OUT
    cost_consumed: dict[str, Any] = field(default_factory=dict)
    execution_duration_seconds: float = 0.0
    error_state: str = ""            # Empty if successful
    is_partial: bool = False

    # ── Versioning ──
    matrix_version: str = "1.0.0"
    rule_id: str = ""
    rule_revision: int = 1

    # ── Depth ──
    depth: int = 0

    # ── Timestamps ──
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict:
        return {
            "finding_id": self.finding_id,
            "mission_id": self.mission_id,
            "chain_id": self.chain_id,
            "branch_id": self.branch_id,
            "parent_finding_id": self.parent_finding_id,
            "parent_hypothesis_id": self.parent_hypothesis_id,
            "parent_dispatch_id": self.parent_dispatch_id,
            "source_engine": self.source_engine,
            "triggering_engine": self.triggering_engine,
            "finding_type": self.finding_type,
            "scientific_subject": self.scientific_subject,
            "title": self.title,
            "description": self.description,
            "structured_payload": self.structured_payload,
            "evidence_references": self.evidence_references,
            "evidence_quality": self.evidence_quality,
            "confidence": self.confidence,
            "uncertainty": self.uncertainty,
            "contradiction_status": self.contradiction_status,
            "safety_relevance": self.safety_relevance,
            "ip_relevance": self.ip_relevance,
            "commercial_relevance": self.commercial_relevance,
            "expected_information_value": self.expected_information_value,
            "dispatch_job_id": self.dispatch_job_id,
            "action_type": self.action_type,
            "normalized_input_params": self.normalized_input_params,
            "engine_result_status": self.engine_result_status,
            "cost_consumed": self.cost_consumed,
            "execution_duration_seconds": self.execution_duration_seconds,
            "error_state": self.error_state,
            "is_partial": self.is_partial,
            "matrix_version": self.matrix_version,
            "rule_id": self.rule_id,
            "rule_revision": self.rule_revision,
            "depth": self.depth,
            "created_at": self.created_at,
        }


# ═══════════════════════════════════════════════════════════════════════
# Finding classification constants
# ═══════════════════════════════════════════════════════════════════════

class FindingType:
    """Canonical finding type constants."""
    OBSERVATION = "OBSERVATION"
    INFERENCE = "INFERENCE"
    PREDICTION = "PREDICTION"
    ASSUMPTION = "ASSUMPTION"
    RECOMMENDATION = "RECOMMENDATION"
    CONTRADICTION = "CONTRADICTION"
    SAFETY_WARNING = "SAFETY_WARNING"
    IP_FINDING = "IP_FINDING"
    COMMERCIAL_FINDING = "COMMERCIAL_FINDING"
    NO_INFORMATION = "NO_INFORMATION"
    PARTIAL_RESULT = "PARTIAL_RESULT"
    ENGINE_FAILURE = "ENGINE_FAILURE"


class InformationValue:
    """Expected information value levels."""
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    NEGLIGIBLE = "NEGLIGIBLE"


class SafetyLevel:
    """Safety relevance levels."""
    NONE = "NONE"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    BLOCKER = "BLOCKER"


class IPLevel:
    """IP relevance levels."""
    NONE = "NONE"
    MONITOR = "MONITOR"
    OPPORTUNITY = "OPPORTUNITY"
    BLOCKER = "BLOCKER"


class CommercialLevel:
    """Commercial relevance levels."""
    NONE = "NONE"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    DIRECT = "DIRECT"


class ContradictionStatus:
    """Contradiction resolution status."""
    NONE = "NONE"
    PRESENT = "PRESENT"
    RESOLVED = "RESOLVED"
    UNRESOLVED = "UNRESOLVED"


# ═══════════════════════════════════════════════════════════════════════
# Abstract Base Normalizer
# ═══════════════════════════════════════════════════════════════════════

class BaseResultNormalizer(ABC):
    """Base normalizer with shared classification logic."""

    @abstractmethod
    def normalize(self, result: EngineResult, context: dict[str, Any]) -> list[ScientificFindingNode]:
        """Convert an engine result into zero or more canonical findings.

        Args:
            result: The engine result to normalize.
            context: Dispatch context including mission_id, chain_id, branch_id,
                     parent_finding_id, parent_hypothesis_id, depth, rule_id,
                     rule_revision, matrix_version, action_type, normalized_subject,
                     structured_parameters.

        Returns:
            List of ScientificFindingNode objects (may be empty).
        """
        ...

    def _base_finding(
        self,
        result: EngineResult,
        context: dict[str, Any],
        **overrides,
    ) -> ScientificFindingNode:
        """Create a finding with all context fields populated."""
        return ScientificFindingNode(
            mission_id=context.get("mission_id", ""),
            chain_id=context.get("chain_id", ""),
            branch_id=context.get("branch_id", ""),
            parent_finding_id=context.get("parent_finding_id", ""),
            parent_hypothesis_id=context.get("parent_hypothesis_id", ""),
            parent_dispatch_id=context.get("dispatch_job_id", result.job_id),
            source_engine=result.engine,
            triggering_engine=context.get("triggering_engine", ""),
            dispatch_job_id=result.job_id,
            action_type=context.get("action_type", ""),
            normalized_input_params=context.get("structured_parameters", {}),
            engine_result_status=result.status,
            cost_consumed={
                "external_requests": result.external_requests,
                "model_calls": result.model_calls,
                "agent_tasks": result.agent_tasks,
                "compute_jobs": result.compute_jobs,
                "estimated_cost_usd": result.estimated_monetary_cost_usd,
            },
            execution_duration_seconds=result.elapsed_runtime_seconds,
            matrix_version=context.get("matrix_version", "1.0.0"),
            rule_id=context.get("rule_id", ""),
            rule_revision=context.get("rule_revision", 1),
            depth=context.get("depth", 0),
            **overrides,
        )

    def _check_for_contradictions(
        self, payload: dict[str, Any], description: str,
    ) -> str:
        """Check if the finding contains contradictions."""
        desc_lower = description.lower()
        if any(w in desc_lower for w in ["contradict", "conflict", "inconsistent",
                                          "opposing", "discordant", "disagree"]):
            return ContradictionStatus.PRESENT
        if payload.get("contradiction") or payload.get("contradictions"):
            return ContradictionStatus.PRESENT
        return ContradictionStatus.NONE

    def _check_safety(
        self, payload: dict[str, Any], description: str,
    ) -> str:
        """Check for safety signals in the finding."""
        desc_lower = description.lower()
        if any(w in desc_lower for w in ["blocked", "contraindication", "lethal"]):
            return SafetyLevel.BLOCKER
        if any(w in desc_lower for w in ["toxicity", "safety", "adverse",
                                          "toxic", "hepatotox", "cardiotox",
                                          "nephrotox", "carcinogen"]):
            return SafetyLevel.HIGH
        if any(w in desc_lower for w in ["warning", "caution", "risk"]):
            return SafetyLevel.MEDIUM
        return SafetyLevel.NONE

    def _check_ip(self, payload: dict[str, Any], description: str) -> str:
        """Check for IP-relevant signals."""
        desc_lower = description.lower()
        if any(w in desc_lower for w in ["blocked", "infringement", "cannot patent"]):
            return IPLevel.BLOCKER
        if any(w in desc_lower for w in ["patent", "ip", "freedom to operate",
                                          "fto", "exclusivity", "prior art",
                                          "differentiation"]):
            return IPLevel.OPPORTUNITY
        return IPLevel.NONE

    def _check_commercial(self, payload: dict[str, Any], description: str) -> str:
        """Check for commercial relevance signals."""
        desc_lower = description.lower()
        if any(w in desc_lower for w in ["revenue", "market", "buyer", "licensing",
                                          "partner", "deal", "commercial"]):
            return CommercialLevel.HIGH
        if any(w in desc_lower for w in ["asset", "product", "diagnostic",
                                          "service", "platform"]):
            return CommercialLevel.MEDIUM
        return CommercialLevel.NONE

    def _compute_info_value(
        self, finding_type: str, payload: dict[str, Any], confidence: str,
    ) -> str:
        """Compute expected information value."""
        if finding_type == FindingType.NO_INFORMATION:
            return InformationValue.NEGLIGIBLE
        if finding_type == FindingType.ENGINE_FAILURE:
            return InformationValue.LOW
        if finding_type == FindingType.SAFETY_WARNING:
            return InformationValue.HIGH
        if finding_type == FindingType.CONTRADICTION:
            return InformationValue.HIGH
        if confidence in ("HIGH",):
            return InformationValue.HIGH
        if confidence in ("MODERATE",):
            return InformationValue.MEDIUM
        return InformationValue.LOW


# ═══════════════════════════════════════════════════════════════════════
# EvidenceResultNormalizer
# ═══════════════════════════════════════════════════════════════════════

class EvidenceResultNormalizer(BaseResultNormalizer):
    """Normalizes Evidence engine results into canonical findings.

    Evidence results contain literature search, patent, trial,
    and evidence-quality assessment outputs.
    """

    EVIDENCE_ACTIONS = {
        "TARGET_VALIDATION_SEARCH",
        "SAFETY_EVIDENCE_SEARCH",
        "CONTRADICTION_EXPANSION",
        "BIOMARKER_FEASIBILITY_SEARCH",
        "COMPETITOR_LANDSCAPE_REFRESH",
        "MODALITY_PRECEDENT_SEARCH",
        "LICENSING_LANDSCAPE_SEARCH",
        "PRIOR_ART_DEEP_DIVE",
        "CLINICAL_TRIAL_EXPANSION",
        "SOURCE_QUALITY_AUDIT",
    }

    def normalize(
        self, result: EngineResult, context: dict[str, Any],
    ) -> list[ScientificFindingNode]:
        """Normalize evidence engine results."""
        findings: list[ScientificFindingNode] = []

        # ── Guard: failed result ──
        if result.status == "FAILED":
            findings.append(self._base_finding(
                result, context,
                finding_type=FindingType.ENGINE_FAILURE,
                title=f"Evidence engine failure: {result.errors}",
                description=f"Evidence engine dispatch failed: {result.errors}",
                scientific_subject=context.get("normalized_subject", ""),
                error_state="; ".join(result.errors),
                uncertainty="Engine failure — no evidence produced",
                expected_information_value=InformationValue.LOW,
            ))
            return findings

        # ── Guard: no findings produced ──
        if not result.findings_produced:
            findings.append(self._base_finding(
                result, context,
                finding_type=FindingType.NO_INFORMATION,
                title="No evidence findings produced",
                description=(
                    f"Evidence engine dispatch completed successfully but "
                    f"produced no actionable findings. Action: "
                    f"{context.get('action_type', 'UNKNOWN')}"
                ),
                scientific_subject=context.get("normalized_subject", ""),
                uncertainty="No information — evidence search yielded no results",
                expected_information_value=InformationValue.NEGLIGIBLE,
            ))
            return findings

        # ── Normalize each produced finding ──
        for raw in result.findings_produced:
            title = raw.get("title", "Evidence finding")
            description = raw.get("description", "")
            action_type = raw.get("action_type", context.get("action_type", ""))
            claim_class = raw.get("claim_class", "")
            confidence = raw.get("confidence", "")

            # Classify the finding type
            if claim_class == "fact":
                finding_type = FindingType.OBSERVATION
            elif claim_class in ("inference", "inferred"):
                finding_type = FindingType.INFERENCE
            elif claim_class in ("hypothesis", "simulation"):
                finding_type = FindingType.PREDICTION
            else:
                finding_type = FindingType.OBSERVATION

            # Detect additional classifications from content
            if self._check_for_contradictions(raw, description) != ContradictionStatus.NONE:
                finding_type = FindingType.CONTRADICTION

            finding = self._base_finding(
                result, context,
                finding_type=finding_type,
                title=title,
                description=description,
                scientific_subject=raw.get("subject", context.get("normalized_subject", "")),
                structured_payload=raw,
                evidence_quality="MODERATE_QUALITY_SINGLE_SOURCE",
                confidence=confidence or "MODERATE",
                uncertainty=f"Evidence quality: single-source. Subject: {raw.get('subject', 'unknown')}",
                contradiction_status=self._check_for_contradictions(raw, description),
                safety_relevance=self._check_safety(raw, description),
                ip_relevance=self._check_ip(raw, description),
                commercial_relevance=self._check_commercial(raw, description),
                expected_information_value=self._compute_info_value(
                    finding_type, raw, confidence,
                ),
            )
            findings.append(finding)

        return findings


# ═══════════════════════════════════════════════════════════════════════
# MechanismResultNormalizer
# ═══════════════════════════════════════════════════════════════════════

class MechanismResultNormalizer(BaseResultNormalizer):
    """Normalizes Mechanism engine results into canonical findings.

    Mechanism results contain causal models, pathway analysis,
    biomarker identification, and safety-liability outputs.
    """

    def normalize(
        self, result: EngineResult, context: dict[str, Any],
    ) -> list[ScientificFindingNode]:
        """Normalize mechanism engine results."""
        findings: list[ScientificFindingNode] = []

        # ── Guard: failed result ──
        if result.status == "FAILED":
            findings.append(self._base_finding(
                result, context,
                finding_type=FindingType.ENGINE_FAILURE,
                title=f"Mechanism engine failure: {result.errors}",
                description=f"Mechanism engine dispatch failed: {result.errors}",
                scientific_subject=context.get("normalized_subject", ""),
                error_state="; ".join(result.errors),
                uncertainty="Engine failure — no mechanism analysis produced",
                expected_information_value=InformationValue.LOW,
            ))
            return findings

        # ── Guard: no findings ──
        if not result.findings_produced:
            findings.append(self._base_finding(
                result, context,
                finding_type=FindingType.NO_INFORMATION,
                title="No mechanism findings produced",
                description=(
                    f"Mechanism engine dispatch completed successfully but "
                    f"produced no actionable findings."
                ),
                scientific_subject=context.get("normalized_subject", ""),
                uncertainty="No information — mechanism analysis yielded no results",
                expected_information_value=InformationValue.NEGLIGIBLE,
            ))
            return findings

        # ── Normalize each finding ──
        for raw in result.findings_produced:
            title = raw.get("title", "Mechanism finding")
            description = raw.get("description", "")
            action_type = raw.get("action_type", context.get("action_type", ""))
            confidence = raw.get("confidence", "MODERATE")

            # Mechanism findings are typically predictions or causal models
            finding_type = FindingType.PREDICTION

            # Check for safety warnings
            safety = self._check_safety(raw, description)
            if safety in (SafetyLevel.HIGH, SafetyLevel.BLOCKER):
                finding_type = FindingType.SAFETY_WARNING

            # Check for contradictions
            if self._check_for_contradictions(raw, description) != ContradictionStatus.NONE:
                finding_type = FindingType.CONTRADICTION

            finding = self._base_finding(
                result, context,
                finding_type=finding_type,
                title=title,
                description=description,
                scientific_subject=raw.get("subject", context.get("normalized_subject", "")),
                structured_payload=raw,
                evidence_quality="MODERATE_QUALITY_SINGLE_SOURCE",
                confidence=confidence,
                uncertainty=(
                    f"Mechanism model — not experimentally validated. "
                    f"Action: {action_type}"
                ),
                contradiction_status=self._check_for_contradictions(raw, description),
                safety_relevance=safety,
                ip_relevance=self._check_ip(raw, description),
                commercial_relevance=self._check_commercial(raw, description),
                expected_information_value=self._compute_info_value(
                    finding_type, raw, confidence,
                ),
            )
            findings.append(finding)

        return findings


# ═══════════════════════════════════════════════════════════════════════
# AssetResultNormalizer
# ═══════════════════════════════════════════════════════════════════════

class AssetResultNormalizer(BaseResultNormalizer):
    """Normalizes Asset engine results into canonical findings.

    Asset results contain therapeutic concepts, modality selections,
    IP analysis, differentiation assessments, and commercial routes.
    """

    def normalize(
        self, result: EngineResult, context: dict[str, Any],
    ) -> list[ScientificFindingNode]:
        """Normalize asset engine results."""
        findings: list[ScientificFindingNode] = []

        # ── Guard: failed result ──
        if result.status == "FAILED":
            findings.append(self._base_finding(
                result, context,
                finding_type=FindingType.ENGINE_FAILURE,
                title=f"Asset engine failure: {result.errors}",
                description=f"Asset engine dispatch failed: {result.errors}",
                scientific_subject=context.get("normalized_subject", ""),
                error_state="; ".join(result.errors),
                uncertainty="Engine failure — no asset analysis produced",
                expected_information_value=InformationValue.LOW,
            ))
            return findings

        # ── Guard: no findings ──
        if not result.findings_produced:
            findings.append(self._base_finding(
                result, context,
                finding_type=FindingType.NO_INFORMATION,
                title="No asset findings produced",
                description=(
                    f"Asset engine dispatch completed successfully but "
                    f"produced no actionable findings."
                ),
                scientific_subject=context.get("normalized_subject", ""),
                uncertainty="No information — asset analysis yielded no results",
                expected_information_value=InformationValue.NEGLIGIBLE,
            ))
            return findings

        # ── Normalize each finding ──
        for raw in result.findings_produced:
            title = raw.get("title", "Asset finding")
            description = raw.get("description", "")
            action_type = raw.get("action_type", context.get("action_type", ""))
            asset_status = raw.get("asset_status", "")
            confidence = "MODERATE"

            # Asset findings are typically recommendations or IP findings
            finding_type = FindingType.RECOMMENDATION

            # Check for IP blockers
            ip = self._check_ip(raw, description)
            if ip == IPLevel.BLOCKER:
                finding_type = FindingType.IP_FINDING

            # Check for commercial findings
            commercial = self._check_commercial(raw, description)
            if commercial in (CommercialLevel.HIGH, CommercialLevel.DIRECT):
                finding_type = FindingType.COMMERCIAL_FINDING

            # Check for differentiation weakness
            if any(w in description.lower() for w in [
                "weak", "non-differentiated", "duplicate", "crowded",
                "undifferentiated", "commodity",
            ]):
                finding_type = FindingType.IP_FINDING

            finding = self._base_finding(
                result, context,
                finding_type=finding_type,
                title=title,
                description=description,
                scientific_subject=raw.get("subject", context.get("normalized_subject", "")),
                structured_payload=raw,
                evidence_quality="MODERATE_QUALITY_SINGLE_SOURCE",
                confidence=confidence,
                uncertainty=(
                    f"Asset concept — commercial viability not validated. "
                    f"Action: {action_type}"
                ),
                contradiction_status=ContradictionStatus.NONE,
                safety_relevance=SafetyLevel.NONE,
                ip_relevance=ip,
                commercial_relevance=commercial,
                expected_information_value=self._compute_info_value(
                    finding_type, raw, confidence,
                ),
            )
            findings.append(finding)

        return findings


# ═══════════════════════════════════════════════════════════════════════
# Normalizer Registry
# ═══════════════════════════════════════════════════════════════════════

_NORMALIZERS = {
    Engine.EVIDENCE: EvidenceResultNormalizer,
    Engine.MECHANISM: MechanismResultNormalizer,
    Engine.ASSET: AssetResultNormalizer,
}


def get_normalizer(engine: str) -> BaseResultNormalizer:
    """Return the appropriate normalizer for an engine."""
    if engine not in _NORMALIZERS:
        raise ValueError(f"Unknown engine: {engine}")
    return _NORMALIZERS[engine]()


def normalize_result(
    result: EngineResult,
    context: dict[str, Any],
) -> list[ScientificFindingNode]:
    """Normalize an engine result into canonical findings.

    Convenience function that routes to the correct normalizer.
    """
    normalizer = get_normalizer(result.engine)
    return normalizer.normalize(result, context)
