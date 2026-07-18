"""Hermes Governed Finding-Chaining Engine — Chain Planner.

Implements HERMES-FINDING-CHAIN-001 Section 7: the FindingChainPlanner
that inspects a validated finding against the persistent findings graph
and generates bounded, evidence-linked, mission-relevant follow-up
hypotheses. No hypothesis may become an executable task until evidence,
scope, authorization, safety, expected output, cost, responsible owner,
and stop conditions are approved.

Architecture:
  - FindingChainPlanner is the orchestrator.
  - All methods are defensive: never force a therapeutic concept,
    never force a commercial asset, never assign unsupported valuations,
    never create work unrelated to mission outcome.
  - Hypothese generation inspects the graph for related causal models,
    contradictions, affected workstreams, treatment escape pathways,
    failed-asset rescue opportunities, asset-formation opportunities,
    ownership/patent/FTO questions, buyer/partner/market hypotheses,
    and determines whether the next step can be validated safely,
    requires physical experimentation, and is proportional.

Approved chaining patterns (Section 9):
  A: Residual Biology → Causal Hypothesis
  B: Contradictory Clinical Evidence → Model Revision
  C: Treatment Failure → Compensation Hypothesis
  D: Scientific Opportunity → Asset-Formation Hypothesis
  E: Failed Program → Rescue Opportunity
  F: Asset → Commercial Hypothesis
  G: Financial Estimate → Evidence Reconstruction
  H: New Evidence → Targeted Mission Refresh
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from synthera.enterprise.findings.finding_types import (
    AssetStatus,
    CausalLevel,
    ChainHypothesis,
    CommercialStatus,
    ConfidenceClass,
    EvidenceQuality,
    FindingEdgeType,
    FindingNode,
    FindingNodeType,
    FunctionPerspective,
    HypothesisStatus,
    ScientificStatus,
)


# ═══════════════════════════════════════════════════════════════════════
# Internal helpers
# ═══════════════════════════════════════════════════════════════════════

@dataclass
class ClaimClassification:
    """Internal result carrier for claim classification."""
    claim_class: str = ""            # fact / inference / hypothesis / simulation /
                                     # published_observation / internal_observation
    confidence: str = ""             # ConfidenceClass value
    causal_level: str = ""           # CausalLevel value or empty
    is_fact: bool = False
    is_inference: bool = False
    is_hypothesis: bool = False
    is_simulation: bool = False
    is_published_observation: bool = False
    is_internal_observation: bool = False
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "claim_class": self.claim_class,
            "confidence": self.confidence,
            "causal_level": self.causal_level,
            "is_fact": self.is_fact,
            "is_inference": self.is_inference,
            "is_hypothesis": self.is_hypothesis,
            "is_simulation": self.is_simulation,
            "is_published_observation": self.is_published_observation,
            "is_internal_observation": self.is_internal_observation,
            "warnings": self.warnings,
        }


@dataclass
class PrioritizedHypothesis:
    """A ChainHypothesis with priority annotation."""
    hypothesis: ChainHypothesis
    priority: int = 0                # 1 (highest) - 100 (lowest)
    priority_rationale: str = ""


# ═══════════════════════════════════════════════════════════════════════
# Chaining pattern constants
# ═══════════════════════════════════════════════════════════════════════

CHAIN_PATTERN_A = "A: Residual Biology → Causal Hypothesis"
CHAIN_PATTERN_B = "B: Contradictory Clinical Evidence → Model Revision"
CHAIN_PATTERN_C = "C: Treatment Failure → Compensation Hypothesis"
CHAIN_PATTERN_D = "D: Scientific Opportunity → Asset-Formation Hypothesis"
CHAIN_PATTERN_E = "E: Failed Program → Rescue Opportunity"
CHAIN_PATTERN_F = "F: Asset → Commercial Hypothesis"
CHAIN_PATTERN_G = "G: Financial Estimate → Evidence Reconstruction"
CHAIN_PATTERN_H = "H: New Evidence → Targeted Mission Refresh"
CHAIN_PATTERN_UNKNOWN = "UNKNOWN: No approved pattern applies"

# ── Pattern detection keywords ─────────────────────────────────────────

_RESIDUAL_BIOLOGY_KEYWORDS = [
    "unexplained", "residual", "remaining", "incomplete response",
    "partial response", "non-response", "escape", "bypass",
    "compensatory", "alternative pathway",
]

_CONTRADICTORY_KEYWORDS = [
    "contradicts", "contradiction", "inconsistent", "conflicting",
    "opposing", "discordant", "divergent", "does not match",
]

_TREATMENT_FAILURE_KEYWORDS = [
    "treatment failure", "failed treatment", "relapse", "refractory",
    "resistant", "non-responder", "drug resistance",
]

_SCIENTIFIC_OPPORTUNITY_KEYWORDS = [
    "novel target", "new mechanism", "previously unknown",
    "druggable", "ligandable", "crystallized", "cryo-em",
    "screen hit", "validated target",
]

_FAILED_PROGRAM_KEYWORDS = [
    "failed program", "discontinued", "halted", "terminated trial",
    "clinical hold", "safety signal", "phase ii failure",
    "phase iii failure",
]

_ASSET_KEYWORDS = [
    "asset", "lead series", "development candidate", "IND",
    "clinical candidate", "composition of matter", "patent",
    "method of use",
]

_FINANCIAL_KEYWORDS = [
    "cost", "price", "budget", "reimbursement", "revenue",
    "market size", "valuation", "deal", "transaction", "term sheet",
]

_NEW_EVIDENCE_KEYWORDS = [
    "new data", "new evidence", "recently published", "just reported",
    "breaking", "update", "fresh",
]


# ═══════════════════════════════════════════════════════════════════════
# FindingChainPlanner
# ═══════════════════════════════════════════════════════════════════════

class FindingChainPlanner:
    """Chain planner for the finding-chaining engine.

    Examines a validated finding against the persistent findings graph
    and generates hypotheses that are bounded, evidence-linked, and
    mission-relevant. All methods are defensive and will never force
    unsupported therapeutic or commercial conclusions.

    Principle: A hypothesis is a question worth asking, not a conclusion
              waiting to be confirmed.
    """

    def __init__(self):
        self._audit_log: list[dict] = []

    # ── Public API ─────────────────────────────────────────────────────

    def generate_hypotheses(
        self,
        finding: FindingNode,
        graph: Any,
        mission_scope: dict | None = None,
        approved_instructions: dict | None = None,
        authorization: dict | None = None,
        available_resources: dict | None = None,
    ) -> list[ChainHypothesis]:
        """Generate bounded, evidence-linked follow-up hypotheses.

        Examines the finding against the persistent graph and mission
        context. Considers what new entity became visible, what assumption
        can now be tested, whether the finding strengthens or weakens
        existing causal models, whether it contradicts prior conclusions,
        whether it affects other workstreams, and whether it exposes
        treatment-escape, asset-formation, or commercial pathways.

        Args:
            finding: The validated FindingNode to chain from.
            graph: The persistent findings graph (RelationshipGraph or
                   PersistentRelationshipGraph). Must support get_node(),
                   get_nodes_by_type() or iteration.
            mission_scope: Mission scope constraints (disease, population,
                           treatment classes, outcome targets).
            approved_instructions: Approved instruction version and rules.
            authorization: Authorization grants and constraints.
            available_resources: Available budget, staff, data access.

        Returns:
            List of zero or more ChainHypothesis objects.
        """
        hypotheses: list[ChainHypothesis] = []

        mission_scope = mission_scope or {}
        approved_instructions = approved_instructions or {}
        authorization = authorization or {}
        available_resources = available_resources or {}

        mission_id = finding.mission_id

        # ── Guard: only chain from active findings ─────────────────────
        if finding.disposition_status not in ("ACTIVE",):
            self._audit("generate_hypotheses_skipped_inactive", {
                "finding_id": finding.node_id,
                "disposition": finding.disposition_status,
            })
            return hypotheses

        # ── Classify the claim first ───────────────────────────────────
        claim = self.classify_claim(finding)

        # ── Determine pattern(s) that apply ────────────────────────────
        pattern = self.evaluate_chain_pattern(finding, graph)

        # ── Inspect graph neighbours ───────────────────────────────────
        neighbours = self._get_neighbouring_nodes(finding, graph)

        # ── Inspect contradictions in the graph ────────────────────────
        contradictions = self._find_contradictions(finding, neighbours)

        # ── Inspect causal model nodes ─────────────────────────────────
        causal_models = self._find_causal_models(finding, neighbours)

        # ── Inspect treatment escape / compensation nodes ──────────────
        treatment_escapes = self._find_treatment_escapes(finding, neighbours)

        # ── Check affected workstreams ─────────────────────────────────
        affected_workstreams = finding.affected_workstreams or []

        # ── Check asset-formation signals ──────────────────────────────
        asset_signals = self._detect_asset_signals(finding, neighbours)

        # ── Check ownership / patent / FTO signals ─────────────────────
        ip_signals = self._detect_ip_signals(finding, neighbours)

        # ── Check buyer / partner / market signals ─────────────────────
        commercial_signals = self._detect_commercial_signals(finding, neighbours)

        # ── 1. New entity visibility ───────────────────────────────────
        if finding.node_type in (
            FindingNodeType.OBSERVATION,
            FindingNodeType.PUBLISHED_EVIDENCE,
            FindingNodeType.INTERNAL_EVIDENCE,
            FindingNodeType.FINDING,
        ):
            hyp = self._build_new_entity_hypothesis(
                finding, claim, mission_id,
                pattern, neighbours,
            )
            if hyp:
                hypotheses.append(hyp)

        # ── 2. Assumption now testable ─────────────────────────────────
        if finding.assumption_ids or finding.node_type == FindingNodeType.ASSUMPTION:
            hyp = self._build_assumption_test_hypothesis(
                finding, claim, mission_id, pattern,
            )
            if hyp:
                hypotheses.append(hyp)

        # ── 3. Strengthening / weakening existing causal model ─────────
        if causal_models:
            for cm in causal_models:
                hyp = self._build_causal_model_update_hypothesis(
                    finding, claim, mission_id, cm, pattern,
                )
                if hyp:
                    hypotheses.append(hyp)

        # ── 4. Contradiction of earlier conclusion ─────────────────────
        if contradictions:
            hyp = self._build_contradiction_hypothesis(
                finding, claim, mission_id, contradictions, pattern,
            )
            if hyp:
                hypotheses.append(hyp)

        # ── 5. Affected workstream ─────────────────────────────────────
        if affected_workstreams:
            hyp = self._build_workstream_update_hypothesis(
                finding, claim, mission_id, affected_workstreams, pattern,
            )
            if hyp:
                hypotheses.append(hyp)

        # ── 6. Treatment escape / compensation pathway ─────────────────
        if treatment_escapes:
            hyp = self._build_treatment_escape_hypothesis(
                finding, claim, mission_id, treatment_escapes, pattern,
            )
            if hyp:
                hypotheses.append(hyp)

        # ── 7. Failed-asset rescue ─────────────────────────────────────
        if finding.asset_status == AssetStatus.NOT_AN_ASSET.value and finding.affected_assets:
            hyp = self._build_failed_asset_rescue_hypothesis(
                finding, claim, mission_id, pattern,
            )
            if hyp:
                hypotheses.append(hyp)

        # ── 8. Asset-formation opportunity ─────────────────────────────
        if asset_signals:
            hyp = self._build_asset_formation_hypothesis(
                finding, claim, mission_id, asset_signals, pattern,
            )
            if hyp:
                hypotheses.append(hyp)

        # ── 9. Ownership / patent / FTO question ───────────────────────
        if ip_signals:
            hyp = self._build_ip_hypothesis(
                finding, claim, mission_id, ip_signals, pattern,
            )
            if hyp:
                hypotheses.append(hyp)

        # ── 10. Buyer / partner / market hypothesis ────────────────────
        if commercial_signals:
            hyp = self._build_commercial_hypothesis(
                finding, claim, mission_id, commercial_signals, pattern,
            )
            if hyp:
                hypotheses.append(hyp)

        # ── 11. Validation safety check ────────────────────────────────
        for hyp in hypotheses:
            self._apply_safety_and_proportionality_checks(
                hyp, finding, available_resources, authorization,
            )

        # ── 12. Filter: mission-relevant only ──────────────────────────
        hypotheses = self._filter_mission_relevant(
            hypotheses, mission_scope, approved_instructions,
        )

        # ── 13. Ensure nothing is forced ───────────────────────────────
        hypotheses = self._ensure_no_forcing(hypotheses, finding)

        self._audit("generate_hypotheses_complete", {
            "finding_id": finding.node_id,
            "hypothesis_count": len(hypotheses),
        })

        return hypotheses

    def classify_claim(self, finding: FindingNode) -> dict:
        """Classify the nature of the claim made by a finding.

        Determines whether the finding represents a fact, inference,
        hypothesis, simulation, published observation, or internal
        observation.

        Blocks dangerous misclassifications:
          - hypothesis presented as fact
          - association presented as causality
          - simulation presented as observation

        Args:
            finding: The FindingNode to classify.

        Returns:
            Dict with keys: claim_class, confidence, causal_level,
            is_fact, is_inference, is_hypothesis, is_simulation,
            is_published_observation, is_internal_observation, warnings.
        """
        result = ClaimClassification()
        warnings: list[str] = []

        # ── Determine claim class from finding metadata ────────────────
        node_type = finding.node_type
        evidence_type = (finding.evidence_type or "").lower()
        evidence_quality = finding.evidence_quality or ""
        confidence = finding.confidence_classification or ""
        causal_level = finding.causal_level or ""

        # Direct observations
        if node_type in (
            FindingNodeType.OBSERVATION,
            FindingNodeType.PUBLISHED_EVIDENCE,
            FindingNodeType.INTERNAL_EVIDENCE,
        ):
            if node_type == FindingNodeType.PUBLISHED_EVIDENCE:
                result.claim_class = "published_observation"
                result.is_published_observation = True
            elif node_type == FindingNodeType.INTERNAL_EVIDENCE:
                result.claim_class = "internal_observation"
                result.is_internal_observation = True
            else:
                result.claim_class = "internal_observation"
                result.is_internal_observation = True

            # Check for simulation masquerading
            if "simulation" in evidence_type or "in silico" in evidence_type:
                warnings.append(
                    "BLOCK: simulation presented as observation — "
                    "finding classified as internal_observation but "
                    "evidence_type indicates simulation/in_silico"
                )
                result.is_simulation = True

        elif node_type == FindingNodeType.FINDING:
            # A synthesized finding — can be anything, inspect deeper
            if finding.inferred_meaning:
                result.claim_class = "inference"
                result.is_inference = True
            elif finding.observed_fact:
                result.claim_class = "fact"
                result.is_fact = True
            elif finding.published_observation:
                result.claim_class = "published_observation"
                result.is_published_observation = True
            elif finding.internal_observation:
                result.claim_class = "internal_observation"
                result.is_internal_observation = True
            else:
                result.claim_class = "inference"
                result.is_inference = True

        elif node_type == FindingNodeType.HYPOTHESIS:
            result.claim_class = "hypothesis"
            result.is_hypothesis = True

        elif node_type == FindingNodeType.ASSUMPTION:
            result.claim_class = "inference"
            result.is_inference = True
            warnings.append(
                "WARNING: assumption node treated as inference — "
                "unvalidated assumption should not be used as fact"
            )

        elif node_type in (FindingNodeType.CAUSAL_MODEL,):
            result.claim_class = "inference"
            result.is_inference = True

        else:
            result.claim_class = "inference"
            result.is_inference = True

        # ── BLOCK: hypothesis-as-fact ──────────────────────────────────
        if result.is_hypothesis and (finding.observed_fact or finding.published_observation):
            warnings.append(
                "BLOCK: hypothesis-as-fact — node is typed HYPOTHESIS "
                "but carries observed_fact or published_observation. "
                "Hypotheses must not be treated as established fact."
            )
            result.is_fact = False

        # ── BLOCK: association-as-causality ────────────────────────────
        if causal_level:
            try:
                cl = CausalLevel(causal_level)
                if cl in (CausalLevel.L0_OBSERVATION, CausalLevel.L1_ASSOCIATION):
                    if evidence_type in ("causal", "mechanistic") or \
                       "causal" in (finding.description or "").lower():
                        warnings.append(
                            "BLOCK: association-as-causality — finding "
                            f"at causal level {causal_level} but described "
                            "as causal/mechanistic. Association must not "
                            "be conflated with causation."
                        )
            except ValueError:
                pass  # Unknown causal level, skip check

        # ── BLOCK: simulation-as-observation ───────────────────────────
        if result.is_simulation and result.is_published_observation:
            warnings.append(
                "BLOCK: simulation-as-observation — simulation results "
                "must not be presented as published observation."
            )

        # ── Set confidence ─────────────────────────────────────────────
        if confidence:
            result.confidence = confidence
        elif evidence_quality == EvidenceQuality.HIGH_QUALITY_MULTI_SOURCE.value:
            result.confidence = ConfidenceClass.HIGH.value
        elif evidence_quality == EvidenceQuality.MODERATE_QUALITY_SINGLE_SOURCE.value:
            result.confidence = ConfidenceClass.MODERATE.value
        elif evidence_quality == EvidenceQuality.LOW_QUALITY_INDIRECT.value:
            result.confidence = ConfidenceClass.LOW.value
        else:
            result.confidence = ConfidenceClass.QUALITATIVE_CONFIDENCE_ONLY.value

        result.causal_level = causal_level
        result.warnings = warnings

        return result.to_dict()

    def prioritize_hypotheses(
        self,
        hypotheses: list[ChainHypothesis],
        mission_state: dict | None = None,
    ) -> list[dict]:
        """Prioritize hypotheses by expected decision value.

        Hypotheses that change major boundaries (association→causality,
        hypothesis→validated) receive highest priority. Priority never
        overrides evidence, authorization, safety, or ownership constraints.

        Args:
            hypotheses: List of ChainHypothesis to prioritize.
            mission_state: Current mission state (stage, urgency,
                           remaining budget, active workstreams).

        Returns:
            List of dicts with keys: hypothesis (as dict), priority (int),
            priority_rationale (str), sorted by priority (ascending: 1=highest).
        """
        mission_state = mission_state or {}

        if not hypotheses:
            return []

        prioritized: list[PrioritizedHypothesis] = []

        for hyp in hypotheses:
            priority = 50  # Default middle priority
            rationale_parts: list[str] = []

            # ── Boundary-changing hypotheses get higher priority ───────
            hypothesis_class = hyp.hypothesis_class.lower() if hyp.hypothesis_class else ""

            if any(kw in hypothesis_class for kw in [
                "causal", "causality", "mechanism",
            ]):
                priority -= 20
                rationale_parts.append("causal boundary change (+20)")

            if any(kw in hypothesis_class for kw in [
                "validate", "falsify", "test", "confirm",
            ]):
                priority -= 15
                rationale_parts.append("validation step (+15)")

            if any(kw in hypothesis_class for kw in [
                "contradiction", "revise", "model revision",
            ]):
                priority -= 18
                rationale_parts.append("model revision (+18)")

            if any(kw in hypothesis_class for kw in [
                "asset", "commercial", "buyer", "partner",
            ]):
                priority -= 10
                rationale_parts.append("commercial relevance (+10)")

            if any(kw in hypothesis_class for kw in [
                "safety", "toxic", "adverse",
            ]):
                priority -= 25
                rationale_parts.append("safety impact (+25)")

            # ── Constrained hypotheses get lower priority ──────────────
            if hyp.safe_validation_available is False:
                priority += 15
                rationale_parts.append("unsafe validation (-15)")

            if hyp.risk_level and hyp.risk_level.upper() in ("HIGH", "CRITICAL"):
                priority += 12
                rationale_parts.append(f"high risk ({hyp.risk_level}) (-12)")

            if hyp.status in (
                HypothesisStatus.BLOCKED_BY_AUTHORIZATION.value,
                HypothesisStatus.BLOCKED_BY_SAFETY.value,
                HypothesisStatus.BLOCKED_BY_RESOURCES.value,
            ):
                priority += 30
                rationale_parts.append("blocked status (-30)")

            # ── Resource proportionality ───────────────────────────────
            if hyp.resource_impact and hyp.resource_impact.upper() in ("HIGH", "EXTENSIVE"):
                priority += 8
                rationale_parts.append("high resource demand (-8)")

            # ── Mission urgency alignment ──────────────────────────────
            mission_urgency = mission_state.get("urgency", "")
            if mission_urgency.upper() in ("HIGH", "CRITICAL"):
                if "safety" in hypothesis_class.lower():
                    priority -= 5
                    rationale_parts.append("urgent mission + safety (+5)")

            # ── Ensure priority stays in valid range ───────────────────
            priority = max(1, min(100, priority))

            prioritized.append(PrioritizedHypothesis(
                hypothesis=hyp,
                priority=priority,
                priority_rationale="; ".join(rationale_parts) or "default priority",
            ))

        # Sort by priority ascending (1 = highest)
        prioritized.sort(key=lambda p: p.priority)

        return [
            {
                "hypothesis": p.hypothesis.to_dict(),
                "priority": p.priority,
                "priority_rationale": p.priority_rationale,
            }
            for p in prioritized
        ]

    def determine_perspectives(
        self,
        finding: FindingNode,
    ) -> list[FunctionPerspective]:
        """Determine which cross-functional perspectives are materially affected.

        Maps finding content and node type to the function perspectives
        that should review or be informed about the finding.

        Args:
            finding: The FindingNode to analyze.

        Returns:
            List of FunctionPerspective enums, ordered by materiality.
        """
        perspectives: list[FunctionPerspective] = []

        node_type = finding.node_type
        evidence_type = (finding.evidence_type or "").lower()
        description = (finding.description or "").lower()
        scientific_status = finding.scientific_status or ""
        asset_status = finding.asset_status or ""
        commercial_status = finding.commercial_status or ""
        affected_diseases = finding.affected_diseases or []
        affected_populations = finding.affected_populations or []
        affected_treatment_classes = finding.affected_treatment_classes or []

        # ── Evidence perspective (always, if the finding carries evidence) ──
        if finding.evidence_ids or finding.source_references:
            perspectives.append(FunctionPerspective.EVIDENCE)

        # ── Clinical perspective ───────────────────────────────────────
        if affected_diseases or affected_populations:
            perspectives.append(FunctionPerspective.CLINICAL)

        # ── Biology perspective ────────────────────────────────────────
        if any(kw in description for kw in [
            "pathway", "mechanism", "target", "receptor", "enzyme",
            "kinase", "signaling", "expression", "gene", "protein",
            "mutation", "knockout", "overexpression",
        ]) or node_type in (
            FindingNodeType.RESIDUAL_BIOLOGY_HUB,
            FindingNodeType.CAUSAL_MODEL,
        ):
            perspectives.append(FunctionPerspective.BIOLOGY)

        # ── Causal inference ───────────────────────────────────────────
        if node_type in (
            FindingNodeType.CAUSAL_MODEL,
            FindingNodeType.CONTRADICTION,
        ) or (finding.causal_level and finding.causal_level not in (
            CausalLevel.L0_OBSERVATION.value,
            CausalLevel.L1_ASSOCIATION.value,
        )):
            perspectives.append(FunctionPerspective.CAUSAL_INFERENCE)

        # ── Contradiction perspective ──────────────────────────────────
        if node_type == FindingNodeType.CONTRADICTION or finding.contradiction_ids:
            perspectives.append(FunctionPerspective.CONTRADICTION)

        # ── Therapeutics ───────────────────────────────────────────────
        if affected_treatment_classes or any(kw in description for kw in [
            "treatment", "therapy", "drug", "small molecule", "antibody",
            "sirna", "aso", "gene therapy", "cell therapy",
        ]) or node_type == FindingNodeType.THERAPEUTIC_FUNCTION:
            perspectives.append(FunctionPerspective.THERAPEUTICS)

        # ── PK/PD ──────────────────────────────────────────────────────
        if any(kw in description for kw in [
            "pk", "pd", "pharmacokinetic", "pharmacodynamic",
            "exposure", "auc", "cmax", "half-life", "clearance",
            "bioavailability", "dose-response",
        ]):
            perspectives.append(FunctionPerspective.PK_PD)

        # ── Delivery ───────────────────────────────────────────────────
        if any(kw in description for kw in [
            "delivery", "formulation", "nanoparticle", "liposome",
            "aav", "lnp", "vector", "conjugate",
        ]):
            perspectives.append(FunctionPerspective.DELIVERY)

        # ── Safety ─────────────────────────────────────────────────────
        if any(kw in description for kw in [
            "safety", "adverse", "toxicity", "toxic", "sae",
            "side effect", "tolerability",
        ]):
            perspectives.append(FunctionPerspective.SAFETY)

        # ── Experimental design ────────────────────────────────────────
        if node_type in (
            FindingNodeType.VALIDATION_TASK,
            FindingNodeType.EXPERIMENT,
        ) or any(kw in description for kw in [
            "assay", "screen", "model", "experiment", "study design",
            "endpoint", "biomarker", "surrogate",
        ]):
            perspectives.append(FunctionPerspective.EXPERIMENTAL_DESIGN)

        # ── IP / Ownership ─────────────────────────────────────────────
        if asset_status in (
            AssetStatus.PROTECTABLE_DIFFERENTIATION.value,
            AssetStatus.OWNERSHIP_PATH_ESTABLISHED.value,
            AssetStatus.OWNED_OR_CONTROLLED.value,
        ) or any(kw in description for kw in [
            "patent", "freedom to operate", "fto", "ip", "composition of matter",
            "method of use", "proprietary", "intellectual property",
            "ownership", "assignee",
        ]):
            perspectives.append(FunctionPerspective.IP_OWNERSHIP)

        # ── Commercial ─────────────────────────────────────────────────
        if commercial_status != CommercialStatus.NOT_COMMERCIAL.value or \
           any(kw in description for kw in [
               "market", "buyer", "partner", "deal", "term sheet",
               "revenue", "commercial", "competitive",
           ]):
            perspectives.append(FunctionPerspective.COMMERCIAL)

        # ── Financial ──────────────────────────────────────────────────
        if any(kw in description for kw in [
            "cost", "budget", "price", "valuation", "roi",
            "investment", "funding",
        ]):
            perspectives.append(FunctionPerspective.FINANCIAL)

        # ── Operations ─────────────────────────────────────────────────
        if node_type in (
            FindingNodeType.RESOURCE_BLOCKER,
            FindingNodeType.AUTHORIZATION_BLOCKER,
        ):
            perspectives.append(FunctionPerspective.OPERATIONS)

        # ── Quality ────────────────────────────────────────────────────
        if any(kw in description for kw in [
            "quality", "gmp", "glp", "audit", "validation",
            "assay qualification",
        ]) or evidence_type in ("quality control", "qc", "batch release"):
            perspectives.append(FunctionPerspective.QUALITY)

        # Deduplicate while preserving order
        seen: set[FunctionPerspective] = set()
        unique: list[FunctionPerspective] = []
        for p in perspectives:
            if p not in seen:
                seen.add(p)
                unique.append(p)

        self._audit("determine_perspectives", {
            "finding_id": finding.node_id,
            "perspectives": [p.value for p in unique],
        })

        return unique

    def evaluate_chain_pattern(
        self,
        finding: FindingNode,
        graph: Any,
    ) -> str:
        """Determine which approved chaining pattern applies.

        Evaluates the finding against the eight approved patterns (A-H).

        Args:
            finding: The FindingNode to classify.
            graph: The persistent findings graph.

        Returns:
            String identifier for the matching pattern (e.g.
            "A: Residual Biology → Causal Hypothesis") or
            "UNKNOWN: No approved pattern applies".
        """
        node_type = finding.node_type
        description = (finding.description or "").lower()
        title = (finding.title or "").lower()
        combined_text = f"{title} {description}"

        # ── Get neighbours for context ─────────────────────────────────
        neighbours = self._get_neighbouring_nodes(finding, graph)

        # ── Pattern A: Residual Biology → Causal Hypothesis ────────────
        if node_type in (
            FindingNodeType.OBSERVATION,
            FindingNodeType.FINDING,
            FindingNodeType.RESIDUAL_BIOLOGY_HUB,
        ):
            if any(kw in combined_text for kw in _RESIDUAL_BIOLOGY_KEYWORDS):
                return CHAIN_PATTERN_A
            # Also match if connected to residual biology hub
            for nb in neighbours:
                nb_text = (nb.get("label", "") + " " +
                           nb.get("description", "")).lower()
                if any(kw in nb_text for kw in _RESIDUAL_BIOLOGY_KEYWORDS):
                    return CHAIN_PATTERN_A

        # ── Pattern B: Contradictory Clinical Evidence → Model Revision ──
        if node_type == FindingNodeType.CONTRADICTION:
            return CHAIN_PATTERN_B
        if any(kw in combined_text for kw in _CONTRADICTORY_KEYWORDS):
            # Check if clinical context
            if finding.affected_diseases or finding.affected_populations:
                return CHAIN_PATTERN_B

        # ── Pattern C: Treatment Failure → Compensation Hypothesis ─────
        if node_type == FindingNodeType.TREATMENT_ESCAPE:
            return CHAIN_PATTERN_C
        if any(kw in combined_text for kw in _TREATMENT_FAILURE_KEYWORDS):
            return CHAIN_PATTERN_C

        # ── Pattern D: Scientific Opportunity → Asset-Formation Hyp ─────
        if node_type in (
            FindingNodeType.FINDING,
            FindingNodeType.OBSERVATION,
        ) and any(kw in combined_text for kw in _SCIENTIFIC_OPPORTUNITY_KEYWORDS):
            return CHAIN_PATTERN_D

        # ── Pattern E: Failed Program → Rescue Opportunity ─────────────
        if any(kw in combined_text for kw in _FAILED_PROGRAM_KEYWORDS):
            return CHAIN_PATTERN_E

        # ── Pattern F: Asset → Commercial Hypothesis ───────────────────
        if node_type == FindingNodeType.OWNED_ASSET:
            return CHAIN_PATTERN_F
        if finding.asset_status in (
            AssetStatus.OWNED_OR_CONTROLLED.value,
            AssetStatus.ACCESS_CONFIRMED.value,
            AssetStatus.PROTECTABLE_DIFFERENTIATION.value,
        ):
            return CHAIN_PATTERN_F

        # ── Pattern G: Financial Estimate → Evidence Reconstruction ────
        if any(kw in combined_text for kw in _FINANCIAL_KEYWORDS):
            return CHAIN_PATTERN_G
        if finding.node_type == FindingNodeType.FINANCIAL_EVIDENCE:
            return CHAIN_PATTERN_G

        # ── Pattern H: New Evidence → Targeted Mission Refresh ─────────
        if any(kw in combined_text for kw in _NEW_EVIDENCE_KEYWORDS):
            return CHAIN_PATTERN_H
        if node_type in (FindingNodeType.PUBLISHED_EVIDENCE,
                         FindingNodeType.INTERNAL_EVIDENCE):
            return CHAIN_PATTERN_H

        # ── Deeper inspection: look at neighbours ──────────────────────
        for nb in neighbours:
            nb_text = (nb.get("label", "") + " " +
                       nb.get("description", "")).lower()
            if any(kw in nb_text for kw in _RESIDUAL_BIOLOGY_KEYWORDS):
                return CHAIN_PATTERN_A
            if any(kw in nb_text for kw in _TREATMENT_FAILURE_KEYWORDS):
                return CHAIN_PATTERN_C
            if any(kw in nb_text for kw in _FAILED_PROGRAM_KEYWORDS):
                return CHAIN_PATTERN_E

        return CHAIN_PATTERN_UNKNOWN

    # ── Private graph inspection methods ───────────────────────────────

    def _get_neighbouring_nodes(
        self,
        finding: FindingNode,
        graph: Any,
    ) -> list[dict[str, Any]]:
        """Retrieve neighbouring nodes from the graph.

        Tries multiple graph API patterns to extract nodes related to
        the finding.
        """
        neighbours: list[dict[str, Any]] = []
        finding_id = finding.node_id

        try:
            # Try adjacency / edge traversal
            if hasattr(graph, "_adjacency") and finding_id in graph._adjacency:
                edge_ids = graph._adjacency[finding_id]
                for eid in edge_ids:
                    edge = graph._edges.get(eid)
                    if edge is None:
                        continue
                    # Determine the "other" node
                    other_id = (
                        edge.target_node_id
                        if edge.source_node_id == finding_id
                        else edge.source_node_id
                    )
                    try:
                        node = graph.get_node(other_id)
                        neighbours.append({"node_id": other_id,
                                           "label": node.label,
                                           "description": node.properties.get(
                                               "description", "")})
                    except Exception:
                        pass
        except Exception:
            pass

        # Try nodes referenced via contradiction_ids and assumption_ids
        for ref_id in (finding.contradiction_ids or []) + (finding.assumption_ids or []):
            try:
                node = graph.get_node(ref_id)
                neighbours.append({"node_id": ref_id,
                                   "label": node.label,
                                   "description": node.properties.get(
                                       "description", "")})
            except Exception:
                pass

        return neighbours

    def _find_contradictions(
        self,
        finding: FindingNode,
        neighbours: list[dict],
    ) -> list[dict[str, Any]]:
        """Find contradiction nodes among neighbours."""
        contradictions = []
        for nb in neighbours:
            label = (nb.get("label", "") + " " + nb.get("description", "")).lower()
            if any(kw in label for kw in _CONTRADICTORY_KEYWORDS):
                contradictions.append(nb)
        return contradictions

    def _find_causal_models(
        self,
        finding: FindingNode,
        neighbours: list[dict],
    ) -> list[dict[str, Any]]:
        """Find causal model nodes among neighbours."""
        models = []
        for nb in neighbours:
            label = (nb.get("label", "") + " " + nb.get("description", "")).lower()
            if any(kw in label for kw in ["causal model", "causality", "mechanism",
                                           "model revision"]):
                models.append(nb)
        return models

    def _find_treatment_escapes(
        self,
        finding: FindingNode,
        neighbours: list[dict],
    ) -> list[dict[str, Any]]:
        """Find treatment escape nodes among neighbours."""
        escapes = []
        for nb in neighbours:
            label = (nb.get("label", "") + " " + nb.get("description", "")).lower()
            if any(kw in label for kw in _TREATMENT_FAILURE_KEYWORDS +
                    ["escape", "compensation", "bypass"]):
                escapes.append(nb)
        return escapes

    def _detect_asset_signals(
        self,
        finding: FindingNode,
        neighbours: list[dict],
    ) -> bool:
        """Detect whether asset-formation signals are present."""
        description = (finding.description or "").lower()
        if finding.asset_status != AssetStatus.NOT_AN_ASSET.value:
            return True
        if any(kw in description for kw in _SCIENTIFIC_OPPORTUNITY_KEYWORDS):
            return True
        for nb in neighbours:
            label = (nb.get("label", "") + " " + nb.get("description", "")).lower()
            if any(kw in label for kw in _SCIENTIFIC_OPPORTUNITY_KEYWORDS):
                return True
        return False

    def _detect_ip_signals(
        self,
        finding: FindingNode,
        neighbours: list[dict],
    ) -> bool:
        """Detect whether IP/ownership/FTO signals are present."""
        description = (finding.description or "").lower()
        ip_keywords = ["patent", "fto", "freedom to operate",
                       "composition of matter", "intellectual property",
                       "proprietary", "ownership"]
        if any(kw in description for kw in ip_keywords):
            return True
        if finding.asset_status in (
            AssetStatus.PROTECTABLE_DIFFERENTIATION.value,
            AssetStatus.OWNERSHIP_PATH_ESTABLISHED.value,
            AssetStatus.OWNED_OR_CONTROLLED.value,
        ):
            return True
        return False

    def _detect_commercial_signals(
        self,
        finding: FindingNode,
        neighbours: list[dict],
    ) -> bool:
        """Detect whether buyer/partner/market signals are present."""
        description = (finding.description or "").lower()
        commercial_keywords = ["buyer", "partner", "market", "deal",
                               "term sheet", "revenue", "commercial",
                               "competitive landscape"]
        if any(kw in description for kw in commercial_keywords):
            return True
        if finding.commercial_status != CommercialStatus.NOT_COMMERCIAL.value:
            return True
        return False

    # ── Hypothesis builders ────────────────────────────────────────────

    def _build_new_entity_hypothesis(
        self,
        finding: FindingNode,
        claim: dict,
        mission_id: str,
        pattern: str,
        neighbours: list[dict],
    ) -> ChainHypothesis | None:
        """Build a hypothesis about a newly visible entity."""
        entity_label = finding.title or "newly visible entity"

        return ChainHypothesis(
            mission_id=mission_id,
            parent_finding_ids=[finding.node_id],
            title=f"Investigate {entity_label}",
            rationale=(
                f"A new {finding.node_type.value.lower()} ({entity_label}) "
                f"has become visible. Determining its properties, role, and "
                f"relationship to mission objectives may inform follow-up "
                f"actions."
            ),
            hypothesis_class="new_entity_investigation",
            expected_observation=f"Characterization of {entity_label} sufficient "
                                  "to determine mission relevance.",
            strongest_competing_explanation=(
                "The entity may be an artifact, noise, or irrelevant to "
                "mission outcomes."
            ),
            critical_unproven_assumption=(
                f"That {entity_label} is materially connected to the mission "
                "hypothesis."
            ),
            target_domain=finding.source_team or "",
            target_entity=entity_label,
            proposed_method="evidence review, characterization, graph integration",
            scientific_value="May clarify or refute an open scientific question.",
            risk_level="LOW",
            scope_impact="NONE — investigation is bounded to characterization.",
            safe_validation_available=True,
            safe_validation_description=(
                "Characterization review is desk-based; no wet-lab or "
                "human subject risk."
            ),
            falsification_test=(
                f"If {entity_label} is confirmed as artifact/noise by two "
                "independent reviewers, investigation terminates."
            ),
            termination_result=f"{entity_label} confirmed as artifact; "
                                "terminate chain.",
            continuation_result=f"{entity_label} confirmed as material; "
                                 "proceed to targeted follow-up.",
            proposed_by="FindingChainPlanner",
            status=HypothesisStatus.PROPOSED.value,
        )

    def _build_assumption_test_hypothesis(
        self,
        finding: FindingNode,
        claim: dict,
        mission_id: str,
        pattern: str,
    ) -> ChainHypothesis | None:
        """Build a hypothesis to test an assumption made visible by the finding."""
        assumption_refs = finding.assumption_ids or []
        assumption_label = (
            f"assumption(s) {', '.join(assumption_refs[:3])}"
            if assumption_refs else "underlying assumption"
        )

        return ChainHypothesis(
            mission_id=mission_id,
            parent_finding_ids=[finding.node_id],
            title=f"Test {assumption_label}",
            rationale=(
                f"The finding '{finding.title or finding.node_id}' surfaces "
                f"{assumption_label} that can now be tested. Validating or "
                "falsifying this assumption may materially change the "
                "confidence in related conclusions."
            ),
            hypothesis_class="assumption_validation",
            expected_observation=(
                "Evidence sufficient to confirm or refute the assumption "
                "with defined confidence."
            ),
            strongest_competing_explanation=(
                "The assumption may be irrelevant; the conclusion is robust "
                "without it."
            ),
            critical_unproven_assumption=(
                "That the assumption is actually testable with available "
                "evidence and methods."
            ),
            target_domain=finding.source_team or "",
            target_entity=assumption_label,
            proposed_method=(
                "Literature review, data re-analysis, or targeted experiment "
                "as appropriate."
            ),
            scientific_value=(
                "Reducing uncertainty about a key assumption strengthens "
                "all dependent conclusions."
            ),
            risk_level="LOW",
            scope_impact="NONE — bounded to assumption testing.",
            safe_validation_available=True,
            safe_validation_description="Desk-based review unless experiment required.",
            falsification_test=(
                "If assumption is falsified OR shown irrelevant to conclusion "
                "by two independent lines, terminate."
            ),
            termination_result="Assumption falsified or irrelevant; terminate chain.",
            continuation_result="Assumption validated; update dependent conclusions.",
            proposed_by="FindingChainPlanner",
            status=HypothesisStatus.PROPOSED.value,
        )

    def _build_causal_model_update_hypothesis(
        self,
        finding: FindingNode,
        claim: dict,
        mission_id: str,
        causal_model: dict,
        pattern: str,
    ) -> ChainHypothesis | None:
        """Build a hypothesis to update a causal model based on the finding."""
        model_label = causal_model.get("label", "causal model")

        strengthen = (
            finding.node_type not in (FindingNodeType.CONTRADICTION,)
        )

        direction = "strengthens" if strengthen else "weakens"

        return ChainHypothesis(
            mission_id=mission_id,
            parent_finding_ids=[finding.node_id],
            title=f"Update {model_label} — finding {direction} this model",
            rationale=(
                f"The finding '{finding.title or finding.node_id}' {direction} "
                f"the causal model '{model_label}'. The model should be "
                "revised to incorporate this evidence."
            ),
            hypothesis_class="causal_model_update",
            expected_observation=(
                f"Revised {model_label} that accounts for the new evidence."
            ),
            strongest_competing_explanation=(
                "The finding may not actually bear on this model; correlation "
                "may be spurious."
            ),
            critical_unproven_assumption=(
                "That the finding is causally connected to the modelled mechanism."
            ),
            target_domain="causal_inference",
            target_entity=model_label,
            proposed_method="Causal model revision with expert review.",
            scientific_value=(
                "Improved causal model accuracy improves all downstream "
                "decisions."
            ),
            risk_level="LOW",
            scope_impact="MODERATE — may revise scientific consensus.",
            safe_validation_available=True,
            safe_validation_description="Model revision is desk-based.",
            falsification_test=(
                f"If revised {model_label} fails to account for the finding "
                "better than the original, terminate."
            ),
            termination_result=(
                f"Revised {model_label} does not improve; retain original."
            ),
            continuation_result=(
                f"Revised {model_label} improves explanatory power; adopt."
            ),
            proposed_by="FindingChainPlanner",
            status=HypothesisStatus.PROPOSED.value,
        )

    def _build_contradiction_hypothesis(
        self,
        finding: FindingNode,
        claim: dict,
        mission_id: str,
        contradictions: list[dict],
        pattern: str,
    ) -> ChainHypothesis | None:
        """Build a hypothesis to investigate a contradiction."""
        if not contradictions:
            return None

        contra_label = contradictions[0].get("label", "contradictory finding")

        return ChainHypothesis(
            mission_id=mission_id,
            parent_finding_ids=[finding.node_id],
            title=f"Resolve contradiction: {finding.title or 'finding'} vs "
                  f"{contra_label}",
            rationale=(
                f"The finding '{finding.title or finding.node_id}' contradicts "
                f"'{contra_label}'. This contradiction must be resolved before "
                "either conclusion can be relied upon."
            ),
            hypothesis_class="contradiction_resolution",
            expected_observation=(
                "One of the contradictory findings is confirmed while the "
                "other is explained or falsified."
            ),
            strongest_competing_explanation=(
                "Both findings may be correct in different contexts; the "
                "apparent contradiction may be resolvable by context."
            ),
            critical_unproven_assumption=(
                "That the contradiction is real and not an artifact of "
                "measurement, data quality, or interpretation."
            ),
            target_domain="evidence_synthesis",
            target_entity=contra_label,
            proposed_method=(
                "Systematic comparison of evidence bases, methods, and "
                "contexts; reconciliation analysis."
            ),
            scientific_value=(
                "Resolving contradictions prevents cascading errors in "
                "the evidence chain."
            ),
            risk_level="MODERATE",
            scope_impact="MODERATE — may invalidate prior conclusions.",
            safe_validation_available=True,
            safe_validation_description="Desk-based reconciliation.",
            falsification_test=(
                "If both findings are confirmed under the same conditions, "
                "flag as unresolved paradox."
            ),
            termination_result=(
                "Contradiction resolved; adopt surviving conclusion."
            ),
            continuation_result=(
                "Contradiction persists; escalate to scientific governance."
            ),
            proposed_by="FindingChainPlanner",
            status=HypothesisStatus.PROPOSED.value,
        )

    def _build_workstream_update_hypothesis(
        self,
        finding: FindingNode,
        claim: dict,
        mission_id: str,
        workstreams: list[str],
        pattern: str,
    ) -> ChainHypothesis | None:
        """Build a hypothesis about impact on other workstreams."""
        ws_list = ", ".join(workstreams[:3])

        return ChainHypothesis(
            mission_id=mission_id,
            parent_finding_ids=[finding.node_id],
            title=f"Assess impact on workstream(s): {ws_list}",
            rationale=(
                f"The finding may materially affect workstream(s): {ws_list}. "
                "Assessing the impact ensures coordinated decision-making."
            ),
            hypothesis_class="workstream_impact_assessment",
            expected_observation=(
                "Determination of whether this finding changes assumptions, "
                "decisions, or resource allocations for affected workstreams."
            ),
            strongest_competing_explanation=(
                "The finding may have no material impact on the listed "
                "workstreams."
            ),
            critical_unproven_assumption=(
                "That the workstream owners have not already incorporated "
                "this information."
            ),
            target_domain="cross_functional",
            target_entity=ws_list,
            proposed_method="Cross-functional notification and impact review.",
            scientific_value=(
                "Prevents divergent decisions across workstreams."
            ),
            risk_level="LOW",
            scope_impact="LOW — notification and review only.",
            safe_validation_available=True,
            safe_validation_description="Desk-based cross-functional review.",
            falsification_test=(
                "If no workstream reports material impact within review "
                "window, terminate."
            ),
            termination_result="No material impact on workstreams; terminate.",
            continuation_result="Material impact confirmed; coordinate response.",
            proposed_by="FindingChainPlanner",
            status=HypothesisStatus.PROPOSED.value,
        )

    def _build_treatment_escape_hypothesis(
        self,
        finding: FindingNode,
        claim: dict,
        mission_id: str,
        escapes: list[dict],
        pattern: str,
    ) -> ChainHypothesis | None:
        """Build a hypothesis investigating a treatment escape / compensation pathway."""
        escape_label = escapes[0].get("label", "treatment escape pathway")

        return ChainHypothesis(
            mission_id=mission_id,
            parent_finding_ids=[finding.node_id],
            title=f"Characterize treatment escape: {escape_label}",
            rationale=(
                f"The finding suggests a treatment escape or compensation "
                f"pathway: '{escape_label}'. Understanding this mechanism is "
                "critical for restoring treatment effectiveness."
            ),
            hypothesis_class="treatment_escape_investigation",
            expected_observation=(
                f"Characterization of {escape_label} sufficient to propose "
                "counter-strategies or model revisions."
            ),
            strongest_competing_explanation=(
                "The apparent escape may be explained by patient heterogeneity "
                "or measurement artifact rather than a new pathway."
            ),
            critical_unproven_assumption=(
                "That the escape pathway is druggable or addressable within "
                "mission scope."
            ),
            target_domain="biology",
            target_entity=escape_label,
            proposed_method=(
                "Mechanistic studies, pathway analysis, or literature review "
                "of known escape mechanisms."
            ),
            scientific_value=(
                "Understanding treatment escape is essential for durable "
                "therapeutic response."
            ),
            risk_level="MODERATE",
            scope_impact="MODERATE — may redirect therapeutic strategy.",
            safe_validation_available=True,
            safe_validation_description="Initial desk-based characterization is safe.",
            falsification_test=(
                "If escape pathway is confirmed as measurement artifact, "
                "terminate."
            ),
            termination_result="Escape pathway not confirmed; terminate.",
            continuation_result="Escape pathway confirmed; propose counter-strategy.",
            proposed_by="FindingChainPlanner",
            status=HypothesisStatus.PROPOSED.value,
        )

    def _build_failed_asset_rescue_hypothesis(
        self,
        finding: FindingNode,
        claim: dict,
        mission_id: str,
        pattern: str,
    ) -> ChainHypothesis | None:
        """Build a hypothesis about rescuing a failed asset."""
        affected = finding.affected_assets or ["unknown asset"]

        return ChainHypothesis(
            mission_id=mission_id,
            parent_finding_ids=[finding.node_id],
            title=f"Evaluate rescue opportunity for: {', '.join(affected[:3])}",
            rationale=(
                f"The finding may suggest a rescue pathway for previously "
                f"discontinued or failed asset(s): {', '.join(affected[:3])}. "
                "Re-evaluating under new evidence is warranted if the original "
                "failure mode is now understood and addressable."
            ),
            hypothesis_class="failed_asset_rescue",
            expected_observation=(
                "Evidence that the original failure mode is addressed by new "
                "understanding or context."
            ),
            strongest_competing_explanation=(
                "The new evidence does not address the original failure mode; "
                "the asset remains non-viable."
            ),
            critical_unproven_assumption=(
                "That the original failure mode is understood and that the "
                "new finding materially changes the viability assessment."
            ),
            target_domain="therapeutics",
            target_entity=affected[0] if affected else "failed asset",
            proposed_method="Historical review of failure mode + new evidence assessment.",
            scientific_value=(
                "Rescuing a failed asset may be more efficient than starting "
                "a new program."
            ),
            risk_level="HIGH",
            scope_impact="HIGH — may resurrect a discontinued program.",
            safe_validation_available=True,
            safe_validation_description="Initial desk-based re-evaluation.",
            falsification_test=(
                "If original failure mode is confirmed as unaddressed by new "
                "evidence, terminate rescue evaluation."
            ),
            termination_result=(
                "Original failure mode not addressed; asset remains non-viable."
            ),
            continuation_result=(
                "New evidence addresses original failure mode; propose formal "
                "rescue evaluation."
            ),
            proposed_by="FindingChainPlanner",
            status=HypothesisStatus.PROPOSED.value,
        )

    def _build_asset_formation_hypothesis(
        self,
        finding: FindingNode,
        claim: dict,
        mission_id: str,
        asset_signals: bool,
        pattern: str,
    ) -> ChainHypothesis | None:
        """Build a hypothesis about an asset-formation opportunity.

        IMPORTANT: Never forces a commercial asset. Only flags the scientific
        opportunity for formal asset-formation review.
        """
        entity = finding.title or "scientific opportunity"

        return ChainHypothesis(
            mission_id=mission_id,
            parent_finding_ids=[finding.node_id],
            title=f"Asset-formation review: {entity}",
            rationale=(
                f"The finding '{entity}' exhibits characteristics that may "
                "qualify for asset-formation review. This hypothesis initiates "
                "a formal review process — it does NOT pre-judge the outcome "
                "as an asset."
            ),
            hypothesis_class="asset_formation_review",
            expected_observation=(
                "Determination of whether the scientific opportunity meets "
                "criteria for asset formation: protectable differentiation, "
                "feasible ownership path, sufficient evidence quality."
            ),
            strongest_competing_explanation=(
                "The opportunity may be scientifically interesting but not "
                "developable — e.g., undruggable target, no IP path, "
                "insufficient differentiation."
            ),
            critical_unproven_assumption=(
                "That the scientific finding translates to a developable "
                "therapeutic concept."
            ),
            target_domain="asset_formation",
            target_entity=entity,
            proposed_method="Formal asset-formation review per organizational policy.",
            scientific_value="May enable a new therapeutic development program.",
            commercial_value_hypothesis=None,  # No unsupported valuation
            risk_level="MODERATE",
            scope_impact="MODERATE — may initiate asset-formation process.",
            safe_validation_available=True,
            safe_validation_description="Desk-based review.",
            falsification_test=(
                "If asset review criteria not met (no protectable "
                "differentiation, no ownership path), terminate."
            ),
            termination_result="Does not meet asset-formation criteria; terminate.",
            continuation_result=(
                "Meets asset-formation criteria; proceed to formal asset review."
            ),
            proposed_by="FindingChainPlanner",
            status=HypothesisStatus.PROPOSED.value,
        )

    def _build_ip_hypothesis(
        self,
        finding: FindingNode,
        claim: dict,
        mission_id: str,
        ip_signals: bool,
        pattern: str,
    ) -> ChainHypothesis | None:
        """Build a hypothesis about an IP/ownership/FTO question."""
        entity = finding.title or "IP-sensitive finding"

        return ChainHypothesis(
            mission_id=mission_id,
            parent_finding_ids=[finding.node_id],
            title=f"IP/FTO assessment: {entity}",
            rationale=(
                f"The finding '{entity}' raises intellectual property or "
                "freedom-to-operate questions. Early assessment prevents "
                "downstream IP conflicts."
            ),
            hypothesis_class="ip_fto_assessment",
            expected_observation=(
                "Determination of IP landscape, freedom-to-operate status, "
                "and ownership path."
            ),
            strongest_competing_explanation=(
                "The IP landscape may be clear; no FTO concerns."
            ),
            critical_unproven_assumption=(
                "That available IP data is complete and current."
            ),
            target_domain="ip_ownership",
            target_entity=entity,
            proposed_method="IP landscape search and FTO analysis.",
            scientific_value=(
                "Establishing clear IP position is prerequisite to "
                "development and partnering."
            ),
            risk_level="MODERATE",
            scope_impact="LOW — assessment only.",
            safe_validation_available=True,
            safe_validation_description="Desk-based IP search.",
            falsification_test=(
                "If FTO is confirmed clear or IP position is confirmed "
                "established, terminate."
            ),
            termination_result="IP position clear; terminate assessment.",
            continuation_result="IP concerns identified; escalate to legal/IP team.",
            proposed_by="FindingChainPlanner",
            status=HypothesisStatus.PROPOSED.value,
        )

    def _build_commercial_hypothesis(
        self,
        finding: FindingNode,
        claim: dict,
        mission_id: str,
        commercial_signals: bool,
        pattern: str,
    ) -> ChainHypothesis | None:
        """Build a hypothesis about a buyer/partner/market opportunity.

        IMPORTANT: Never assigns unsupported valuations. Only flags the signal
        for formal commercial review.
        """
        entity = finding.title or "commercial opportunity"

        return ChainHypothesis(
            mission_id=mission_id,
            parent_finding_ids=[finding.node_id],
            title=f"Commercial hypothesis review: {entity}",
            rationale=(
                f"The finding '{entity}' has commercial relevance signals. "
                "This hypothesis initiates structured commercial review — "
                "it does NOT pre-judge commercial viability or assign value."
            ),
            hypothesis_class="commercial_hypothesis_review",
            expected_observation=(
                "Commercial context assessment: buyer/partner interest, "
                "market landscape, competitive positioning."
            ),
            strongest_competing_explanation=(
                "The signal may be weak or the market opportunity may be "
                "insufficient to justify commercial pursuit."
            ),
            critical_unproven_assumption=(
                "That there exists a commercial market for the underlying "
                "scientific finding."
            ),
            target_domain="commercial",
            target_entity=entity,
            proposed_method="Commercial landscape assessment per organizational policy.",
            scientific_value=(
                "Commercial viability may accelerate scientific development."
            ),
            commercial_value_hypothesis=None,  # No unsupported valuation
            risk_level="MODERATE",
            scope_impact="LOW — assessment only.",
            safe_validation_available=True,
            safe_validation_description="Desk-based commercial assessment.",
            falsification_test=(
                "If no credible buyer/partner/market signal within review "
                "window, terminate."
            ),
            termination_result="No credible commercial signal; terminate.",
            continuation_result="Credible commercial signal; proceed to formal review.",
            proposed_by="FindingChainPlanner",
            status=HypothesisStatus.PROPOSED.value,
        )

    # ── Safety, proportionality, and filtering ─────────────────────────

    def _apply_safety_and_proportionality_checks(
        self,
        hypothesis: ChainHypothesis,
        finding: FindingNode,
        available_resources: dict,
        authorization: dict,
    ) -> None:
        """Apply safety and proportionality checks to a hypothesis.

        Determines whether the next step can be validated safely,
        whether it requires physical experimentation, and whether
        the expected decision value is proportional to cost/risk.

        Updates the hypothesis in-place.
        """
        # ── Safety: determine if safe validation is available ──────────
        proposed_method = (hypothesis.proposed_method or "").lower()

        requires_physical = any(kw in proposed_method for kw in [
            "experiment", "wet-lab", "in vivo", "animal", "clinical",
            "human subject", "trial", "assay development", "screening",
        ])

        if requires_physical:
            hypothesis.safe_validation_available = False
            hypothesis.safe_validation_description = (
                "Follow-up requires physical experimentation. Cannot be "
                "fully validated by desk-based review alone."
            )
        elif hypothesis.safe_validation_available is None:
            # Default to True for desk-based reviews
            hypothesis.safe_validation_available = True

        # ── Proportionality: is the expected decision value proportional ──
        risk = (hypothesis.risk_level or "LOW").upper()
        if risk in ("HIGH", "CRITICAL"):
            # High-risk hypotheses should have proportionally high value
            scientific_value = (hypothesis.scientific_value or "").lower()
            if not scientific_value or scientific_value in (
                "none", "low", "minimal",
            ):
                hypothesis.status = HypothesisStatus.REQUIRES_ADDITIONAL_EVIDENCE.value

        # ── Smallest next action check ─────────────────────────────────
        hypothesis.expected_information_gain = (
            hypothesis.scientific_value or "information gain not specified"
        )

    def _filter_mission_relevant(
        self,
        hypotheses: list[ChainHypothesis],
        mission_scope: dict,
        approved_instructions: dict,
    ) -> list[ChainHypothesis]:
        """Filter hypotheses to ensure mission relevance.

        A hypothesis is mission-relevant if it addresses diseases, populations,
        treatment classes, or outcome targets within the mission scope.
        Hypotheses that are purely exploratory and unconnected to mission
        outcomes are filtered out.
        """
        if not mission_scope:
            # Without mission scope, keep all — caller assumes responsibility
            return hypotheses

        filtered: list[ChainHypothesis] = []

        mission_diseases = set(
            d.lower() for d in mission_scope.get("diseases", [])
        )
        mission_populations = set(
            p.lower() for p in mission_scope.get("populations", [])
        )
        mission_treatments = set(
            t.lower() for t in mission_scope.get("treatment_classes", [])
        )
        mission_targets = set(
            t.lower() for t in mission_scope.get("outcome_targets", [])
        )

        for hyp in hypotheses:
            rationale = (hyp.rationale or "").lower()
            target = (hyp.target_entity or "").lower()

            # Check if hypothesis rationale mentions mission scope elements
            in_scope = False
            if not mission_diseases and not mission_populations and \
               not mission_treatments and not mission_targets:
                # Empty scope = all relevant
                in_scope = True
            else:
                for d in mission_diseases:
                    if d in rationale or d in target:
                        in_scope = True
                        break
                if not in_scope:
                    for p in mission_populations:
                        if p in rationale or p in target:
                            in_scope = True
                            break
                if not in_scope:
                    for t in mission_treatments:
                        if t in rationale or t in target:
                            in_scope = True
                            break

            if in_scope:
                filtered.append(hyp)
            else:
                self._audit("filtered_out_of_scope", {
                    "hypothesis_id": hyp.hypothesis_id,
                    "title": hyp.title,
                })

        return filtered

    def _ensure_no_forcing(
        self,
        hypotheses: list[ChainHypothesis],
        finding: FindingNode,
    ) -> list[ChainHypothesis]:
        """Ensure no hypothesis forces unsupported conclusions.

        Checks:
          - No forced therapeutic concept on non-therapeutic findings
          - No forced commercial asset on non-asset findings
          - No unsupported valuations
          - No work unrelated to mission outcome
        """
        clean: list[ChainHypothesis] = []

        for hyp in hypotheses:
            # Check for forced therapeutic concept
            if hyp.hypothesis_class == "asset_formation_review":
                if finding.scientific_status not in (
                    ScientificStatus.VALIDATED.value,
                    ScientificStatus.PARTIALLY_VALIDATED.value,
                ):
                    # Downgrade asset-formation review if science not validated
                    hyp.hypothesis_class = "scientific_characterization"
                    hyp.rationale += (
                        " NOTE: Asset-formation review deferred — scientific "
                        "status is not yet validated."
                    )

            # Check for forced commercial asset
            if hyp.hypothesis_class == "commercial_hypothesis_review":
                if finding.asset_status == AssetStatus.NOT_AN_ASSET.value and \
                   finding.commercial_status == CommercialStatus.NOT_COMMERCIAL.value:
                    # No basis for commercial hypothesis — downgrade
                    hyp.hypothesis_class = "contextual_review"
                    hyp.rationale += (
                        " NOTE: Commercial review deferred — no asset or "
                        "commercial status established."
                    )

            # Never assign unsupported valuations
            if hyp.commercial_value_hypothesis:
                # Commercial valuation without basis is rejected
                hyp.commercial_value_hypothesis = None
                self._audit("removed_unsupported_valuation", {
                    "hypothesis_id": hyp.hypothesis_id,
                    "title": hyp.title,
                })

            clean.append(hyp)

        return clean

    # ── Audit ──────────────────────────────────────────────────────────

    def _audit(self, action: str, detail: dict) -> None:
        """Record an audit event."""
        self._audit_log.append({
            "action": action,
            "detail": detail,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

    def get_audit_log(self) -> list[dict]:
        """Return the full audit log."""
        return list(self._audit_log)
