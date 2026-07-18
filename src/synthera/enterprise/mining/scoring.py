"""Multi-Dimensional Scoring Engine for Data Mining Findings.

Implements Section 6 of the Discovery Engine specification: a versioned,
explainable scoring model that assesses mined findings across seven
independent dimensions and computes a composite priority score.

Scoring dimensions (all in [0.0, 1.0]):
  confidence_score         — How confident are we in this finding?
  relevance_score          — How relevant is this to the current job/mission?
  source_reliability_score — How reliable is the data source?
  source_diversity_score   — How many independent sources support this?
  impact_score             — What is the estimated business/scientific impact?
  novelty_score            — How novel is this finding?
  completeness_score       — How complete is the data?

Priority formula (Section 6):
  priority_score = relevance × confidence × impact × source_reliability

Every score includes an explanation via `score_explanations` dict.
All formulas are versioned as "1.0".
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from synthera.enterprise.mining.mining_types import (
    EnrichedFinding,
    EvidenceClass,
    EvidenceDirection,
    ExtractionMethod,
    ExtractedFact,
    FindingScore,
    MinedPattern,
    NormalizedRecord,
    EntityType,
    PatternType,
)


# ═══════════════════════════════════════════════════════════════════════
# Extraction Method Reliability Weights (v1.0)
# ═══════════════════════════════════════════════════════════════════════

_EXTRACTION_METHOD_RELIABILITY: dict[ExtractionMethod, float] = {
    ExtractionMethod.STRUCTURED_FIELD: 0.95,
    ExtractionMethod.REGEX: 0.85,
    ExtractionMethod.NAMED_ENTITY: 0.80,
    ExtractionMethod.ML_MODEL: 0.75,
    ExtractionMethod.PATTERN_MATCH: 0.70,
    ExtractionMethod.KEYWORD_MATCH: 0.65,
    ExtractionMethod.HEURISTIC: 0.50,
}

# ═══════════════════════════════════════════════════════════════════════
# Entity Type → Impact Weight Mapping (v1.0)
# ═══════════════════════════════════════════════════════════════════════

_ENTITY_IMPACT_WEIGHTS: dict[EntityType, float] = {
    EntityType.RISK: 0.90,
    EntityType.OPPORTUNITY: 0.90,
    EntityType.DECISION: 0.90,
    EntityType.OUTCOME: 0.85,
    EntityType.DEPENDENCY: 0.80,
    EntityType.PERFORMANCE_INDICATOR: 0.80,
    EntityType.EVENT: 0.70,
    EntityType.PROCESS: 0.70,
    EntityType.PERSON: 0.60,
    EntityType.ORGANIZATION: 0.60,
    EntityType.PRODUCT: 0.50,
    EntityType.SERVICE: 0.50,
    EntityType.THEME: 0.50,
    EntityType.DOMAIN_SPECIFIC: 0.50,
    EntityType.LOCATION: 0.40,
    EntityType.DATE: 0.30,
    EntityType.AMOUNT: 0.30,
}

# ═══════════════════════════════════════════════════════════════════════
# Pattern Type → Impact Weight Mapping (v1.0)
# ═══════════════════════════════════════════════════════════════════════

_PATTERN_IMPACT_WEIGHTS: dict[PatternType, float] = {
    PatternType.ANOMALY: 0.95,
    PatternType.OUTLIER: 0.90,
    PatternType.BEHAVIOR_CHANGE: 0.85,
    PatternType.EMERGING_THEME: 0.85,
    PatternType.REPEATED_CAUSE: 0.80,
    PatternType.REPEATED_OUTCOME: 0.80,
    PatternType.DEPENDENCY: 0.80,
    PatternType.CORRELATION: 0.70,
    PatternType.TEMPORAL_TREND: 0.70,
    PatternType.CLUSTER: 0.60,
    PatternType.SEQUENCE: 0.60,
    PatternType.CO_OCCURRENCE: 0.55,
    PatternType.RECURRING_EVENT: 0.55,
    PatternType.FREQUENCY: 0.50,
}

# ═══════════════════════════════════════════════════════════════════════
# Evidence Class → Confidence Weight Mapping (v1.0)
# ═══════════════════════════════════════════════════════════════════════

_EVIDENCE_CLASS_CONFIDENCE: dict[EvidenceClass, float] = {
    EvidenceClass.DIRECT_EVIDENCE: 0.95,
    EvidenceClass.STATISTICAL_ASSOCIATION: 0.75,
    EvidenceClass.MODEL_INFERENCE: 0.60,
    EvidenceClass.AGENT_HYPOTHESIS: 0.40,
}


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    """Clamp a float value to [low, high]."""
    return max(low, min(high, value))


def _field_completeness(obj: Any, fields: list[str]) -> float:
    """Compute completeness as fraction of non-empty/non-default fields."""
    if not fields:
        return 0.0
    filled = 0
    for fname in fields:
        val = getattr(obj, fname, None)
        if val is not None:
            # Treat empty strings, empty lists, empty dicts, 0.0 as not filled
            # (depending on context — for numeric 0.0 may be valid)
            if isinstance(val, str) and val:
                filled += 1
            elif isinstance(val, (list, dict)) and len(val) > 0:
                filled += 1
            elif isinstance(val, bool):
                filled += 1  # False is a valid set value
            elif isinstance(val, (int, float)) and val != 0.0:
                filled += 1
            elif val is not None and not isinstance(val, (str, list, dict, bool, int, float)):
                filled += 1
    return _clamp(filled / len(fields))


def _keyword_relevance(
    text_fields: list[str],
    job_context_keywords: list[str],
) -> float:
    """Compute a simple keyword-match relevance score.

    Returns 0.0 if no keywords are provided; otherwise returns the fraction
    of keywords matched across the supplied text fields (capped at 1.0).
    """
    if not job_context_keywords:
        return 0.5  # neutral — no keyword guidance provided

    combined = " ".join(t.lower() for t in text_fields if t)
    if not combined:
        return 0.0

    matched = sum(
        1 for kw in job_context_keywords if kw.lower() in combined
    )
    return _clamp(matched / len(job_context_keywords))


def _entity_type_relevance(
    entity_type: EntityType,
    job_context_keywords: list[str],
) -> float:
    """Check whether the entity type name matches any job-context keyword."""
    if not job_context_keywords:
        return 0.5
    type_name = entity_type.value.lower()
    matched = any(kw.lower() in type_name for kw in job_context_keywords)
    return 0.8 if matched else 0.3


# ═══════════════════════════════════════════════════════════════════════
# ScoringEngine
# ═══════════════════════════════════════════════════════════════════════


class ScoringEngine:
    """Multi-dimensional scoring engine for data mining findings.

    Produces a `FindingScore` with seven independent dimensions plus a
    composite priority score.  Every dimension is clamped to [0.0, 1.0]
    and accompanied by a human-readable explanation.

    Default formulas are versioned as ``"1.0"``.

    Usage::

        engine = ScoringEngine()
        score = engine.score_fact(
            fact=extracted_fact,
            source_reliability=0.85,
            job_context={"keywords": ["revenue", "churn"]},
        )
        print(score.priority_score)
        print(score.score_explanations)
    """

    SCORING_VERSION: str = "1.0"

    # ------------------------------------------------------------------
    # Fact scoring
    # ------------------------------------------------------------------

    def score_fact(
        self,
        fact: ExtractedFact,
        source_reliability: float,
        job_context: dict | None = None,
        evidence_registry: set[str] | None = None,
    ) -> FindingScore:
        """Score a single extracted fact.

        Parameters
        ----------
        fact : ExtractedFact
            The extracted fact to score.
        source_reliability : float
            Reliability score of the originating source [0.0, 1.0].
        job_context : dict | None
            Optional context with a ``"keywords"`` list for relevance
            matching and a ``"domain"`` string for domain alignment.
        evidence_registry : set[str] | None
            Set of fingerprints for facts already registered as evidence.
            Used to determine novelty.

        Returns
        -------
        FindingScore
            Complete multi-dimensional score with explanations.
        """
        ctx = job_context or {}
        keywords: list[str] = ctx.get("keywords", [])

        explanations: dict[str, str] = {}

        # ----- confidence_score -----
        method_reliability = _EXTRACTION_METHOD_RELIABILITY.get(
            fact.extraction_method, 0.50
        )
        confidence = (fact.confidence_score * 0.6) + (method_reliability * 0.4)
        confidence = _clamp(confidence)
        explanations["confidence_score"] = (
            f"Extraction confidence {fact.confidence_score:.2f} × 0.6 "
            f"+ method ({fact.extraction_method.value}) reliability "
            f"{method_reliability:.2f} × 0.4 = {confidence:.4f}"
        )

        # ----- relevance_score -----
        text_fields = [
            fact.entity_value,
            fact.entity_type.value,
            fact.context_snippet,
        ]
        kw_rel = _keyword_relevance(text_fields, keywords)
        et_rel = _entity_type_relevance(fact.entity_type, keywords)
        relevance = (kw_rel * 0.7) + (et_rel * 0.3)
        relevance = _clamp(relevance)
        explanations["relevance_score"] = (
            f"Keyword relevance {kw_rel:.2f} × 0.7 "
            f"+ entity-type relevance {et_rel:.2f} × 0.3 = {relevance:.4f}"
        )

        # ----- source_reliability_score -----
        src_rel = _clamp(source_reliability)
        explanations["source_reliability_score"] = (
            f"Source reliability = {src_rel:.4f}"
        )

        # ----- source_diversity_score -----
        # A single fact from a single source → low diversity.
        # If we know the source ingestion id, we count distinct sources.
        diversity = 0.2  # base for single source
        explanations["source_diversity_score"] = (
            f"Single-source fact; base diversity = {diversity:.2f}"
        )

        # ----- impact_score -----
        impact = _ENTITY_IMPACT_WEIGHTS.get(fact.entity_type, 0.50)
        explanations["impact_score"] = (
            f"Entity type '{fact.entity_type.value}' → impact weight = {impact:.2f}"
        )

        # ----- novelty_score -----
        if evidence_registry is not None:
            fingerprint = fact.compute_fingerprint()
            if fingerprint in evidence_registry:
                novelty = 0.0
                explanations["novelty_score"] = (
                    "Fact fingerprint found in evidence registry; "
                    "not novel (0.0)"
                )
            else:
                novelty = 1.0
                explanations["novelty_score"] = (
                    "Fact fingerprint not found in evidence registry; "
                    "fully novel (1.0)"
                )
        else:
            novelty = 0.5
            explanations["novelty_score"] = (
                "No evidence registry provided; default novelty = 0.5"
            )

        # ----- completeness_score -----
        fact_fields = [
            "entity_value",
            "entity_type",
            "source_ingestion_id",
            "source_record_id",
            "source_reference",
            "location_within_source",
            "extraction_method",
            "confidence_score",
            "context_snippet",
            "responsible_agent",
        ]
        completeness = _field_completeness(fact, fact_fields)
        explanations["completeness_score"] = (
            f"Field completeness ({fact_fields}) = {completeness:.4f}"
        )

        scores = FindingScore(
            confidence_score=round(confidence, 4),
            relevance_score=round(relevance, 4),
            source_reliability_score=round(src_rel, 4),
            source_diversity_score=round(diversity, 4),
            impact_score=round(impact, 4),
            novelty_score=round(novelty, 4),
            completeness_score=round(completeness, 4),
            score_explanations=explanations,
            scoring_version=self.SCORING_VERSION,
        )
        scores.compute_priority()
        return scores

    # ------------------------------------------------------------------
    # Pattern scoring
    # ------------------------------------------------------------------

    def score_pattern(
        self,
        pattern: MinedPattern,
        sources: list[dict] | None = None,
        evidence_registry: set[str] | None = None,
    ) -> FindingScore:
        """Score a mined pattern.

        Parameters
        ----------
        pattern : MinedPattern
            The detected pattern to score.
        sources : list[dict] | None
            List of source metadata dicts, each with a ``reliability`` key
            (float, 0.0–1.0).  Used for reliability and diversity scoring.
        evidence_registry : set[str] | None
            Set of fingerprints for known patterns.  Used for novelty.

        Returns
        -------
        FindingScore
            Complete multi-dimensional score with explanations.
        """
        explanations: dict[str, str] = {}
        source_list = sources or []

        # ----- confidence_score -----
        evidence_weight = _EVIDENCE_CLASS_CONFIDENCE.get(
            pattern.evidence_class, 0.40
        )
        # Blend evidence-class weight with pattern's self-reported confidence
        confidence = (pattern.confidence * 0.5) + (evidence_weight * 0.5)
        # Bonus for statistical significance when present
        if pattern.statistical_significance > 0.0:
            sig_boost = _clamp(1.0 - pattern.statistical_significance)  # p-value
            confidence = (confidence * 0.8) + (sig_boost * 0.2)
        confidence = _clamp(confidence)
        explanations["confidence_score"] = (
            f"Pattern confidence {pattern.confidence:.2f} × 0.5 "
            f"+ evidence class ({pattern.evidence_class.value}) weight "
            f"{evidence_weight:.2f} × 0.5"
        )
        if pattern.statistical_significance > 0.0:
            explanations["confidence_score"] += (
                f" + sig boost ({pattern.statistical_significance:.4f}) × 0.2"
            )
        explanations["confidence_score"] += f" = {confidence:.4f}"

        # ----- relevance_score -----
        # Relevance for patterns is based on pattern type significance
        # Combined with evidence direction
        if pattern.evidence_direction == EvidenceDirection.SUPPORTS:
            direction_weight = 0.9
        elif pattern.evidence_direction == EvidenceDirection.CONTRADICTS:
            direction_weight = 0.85  # contradictory evidence is also relevant
        elif pattern.evidence_direction == EvidenceDirection.NEUTRAL:
            direction_weight = 0.5
        else:
            direction_weight = 0.3  # UNKNOWN
        relevance = _clamp(
            (_PATTERN_IMPACT_WEIGHTS.get(pattern.pattern_type, 0.50) * 0.4)
            + (direction_weight * 0.3)
            + 0.3  # base relevance
        )
        explanations["relevance_score"] = (
            f"Pattern type '{pattern.pattern_type.value}' relevance "
            f"+ direction '{pattern.evidence_direction.value}' "
            f"= {relevance:.4f}"
        )

        # ----- source_reliability_score -----
        if source_list:
            src_rel = _clamp(
                sum(s.get("reliability", 0.5) for s in source_list)
                / len(source_list)
            )
        else:
            src_rel = 0.5
        explanations["source_reliability_score"] = (
            f"Average source reliability ({len(source_list)} sources) "
            f"= {src_rel:.4f}"
        )

        # ----- source_diversity_score -----
        if source_list:
            # Count distinct source IDs (or names)
            distinct = len({
                s.get("source_id", s.get("source_name", id(s)))
                for s in source_list
            })
            diversity = _clamp(min(distinct, 5) / 5.0)
            distinct_str = str(distinct)
        else:
            distinct_str = "0"
            diversity = 0.2
        explanations["source_diversity_score"] = (
            f"Distinct sources: {distinct_str} "
            f"(capped at 5) → diversity = {diversity:.4f}"
        )

        # ----- impact_score -----
        impact = _PATTERN_IMPACT_WEIGHTS.get(pattern.pattern_type, 0.50)
        # Boost impact for patterns with more supporting evidence
        evidence_count = len(pattern.supporting_evidence)
        if evidence_count >= 3:
            impact = _clamp(impact + 0.10)
        explanations["impact_score"] = (
            f"Pattern type '{pattern.pattern_type.value}' → impact = {impact:.2f}"
        )

        # ----- novelty_score -----
        if evidence_registry is not None:
            fingerprint = pattern.compute_fingerprint()
            if fingerprint in evidence_registry:
                novelty = 0.0
                explanations["novelty_score"] = (
                    "Pattern fingerprint found in evidence registry; "
                    "not novel (0.0)"
                )
            else:
                novelty = 1.0
                explanations["novelty_score"] = (
                    "Pattern fingerprint not in evidence registry; "
                    "fully novel (1.0)"
                )
        else:
            novelty = 0.5
            explanations["novelty_score"] = (
                "No evidence registry provided; default novelty = 0.5"
            )

        # ----- completeness_score -----
        pattern_fields = [
            "pattern_name",
            "description",
            "entities_involved",
            "evidence_direction",
            "evidence_class",
            "supporting_evidence",
            "pattern_data",
            "detected_by",
        ]
        completeness = _field_completeness(pattern, pattern_fields)
        explanations["completeness_score"] = (
            f"Field completeness = {completeness:.4f}"
        )

        scores = FindingScore(
            confidence_score=round(confidence, 4),
            relevance_score=round(relevance, 4),
            source_reliability_score=round(src_rel, 4),
            source_diversity_score=round(diversity, 4),
            impact_score=round(impact, 4),
            novelty_score=round(novelty, 4),
            completeness_score=round(completeness, 4),
            score_explanations=explanations,
            scoring_version=self.SCORING_VERSION,
        )
        scores.compute_priority()
        return scores

    # ------------------------------------------------------------------
    # Enriched finding scoring
    # ------------------------------------------------------------------

    def score_enriched_finding(
        self,
        finding: EnrichedFinding,
        job_context: dict | None = None,
    ) -> FindingScore:
        """Score an enriched finding.

        Parameters
        ----------
        finding : EnrichedFinding
            The enriched finding with evidence references and metadata.
        job_context : dict | None
            Optional context with ``"keywords"`` list for relevance matching.

        Returns
        -------
        FindingScore
            Complete multi-dimensional score with explanations.
        """
        ctx = job_context or {}
        keywords: list[str] = ctx.get("keywords", [])
        explanations: dict[str, str] = {}

        # ----- confidence_score -----
        n_supporting = len(finding.supporting_evidence)
        n_contradicting = len(finding.contradicting_evidence)
        total_evidence = n_supporting + n_contradicting
        if total_evidence == 0:
            confidence = 0.3
            explanations["confidence_score"] = (
                "No evidence references; default confidence = 0.3"
            )
        else:
            ratio = n_supporting / total_evidence
            # Scale: ratio 1.0 → 0.95, ratio 0.0 → 0.1, midpoint 0.5 → 0.5
            confidence = 0.1 + (ratio * 0.85)
            confidence = _clamp(confidence)
            explanations["confidence_score"] = (
                f"Supporting {n_supporting} / {total_evidence} evidence "
                f"→ ratio {ratio:.2f} → confidence {confidence:.4f}"
            )

        # ----- relevance_score -----
        text_fields = [
            finding.original_finding_ref,
            finding.estimated_impact,
            finding.trend_direction,
            finding.recommended_follow_up,
        ] + finding.entities_affected
        kw_rel = _keyword_relevance(text_fields, keywords)
        # Also boost relevance if trend data exists
        trend_boost = 0.1 if finding.trend_direction else 0.0
        relevance = _clamp(kw_rel + trend_boost)
        explanations["relevance_score"] = (
            f"Keyword relevance {kw_rel:.2f}"
            + (f" + trend boost 0.1" if trend_boost else "")
            + f" = {relevance:.4f}"
        )

        # ----- source_reliability_score -----
        # Aggregate reliability from evidence references
        all_evidence = finding.supporting_evidence + finding.contradicting_evidence
        if all_evidence:
            # Each EvidenceReference doesn't have a direct reliability,
            # but verified references are more reliable.
            verified = sum(1 for e in all_evidence if e.is_verified)
            src_rel = _clamp(verified / len(all_evidence))
            verified_str = str(verified)
        else:
            verified_str = "0"
            src_rel = 0.3
        explanations["source_reliability_score"] = (
            f"Verified references: {verified_str}"
            f"/{len(all_evidence)} → reliability = {src_rel:.4f}"
        )

        # ----- source_diversity_score -----
        if all_evidence:
            distinct_sources = len({
                e.source_id for e in all_evidence if e.source_id
            })
            diversity = _clamp(min(distinct_sources, 5) / 5.0)
        else:
            distinct_sources = 0
            diversity = 0.1
        explanations["source_diversity_score"] = (
            f"Distinct sources: {distinct_sources} (capped at 5) "
            f"→ diversity = {diversity:.4f}"
        )

        # ----- impact_score -----
        # Based on estimated_impact string and entities_affected count
        impact = 0.5  # base
        impact_text = finding.estimated_impact.lower() if finding.estimated_impact else ""
        high_impact_terms = ["critical", "high", "major", "significant", "severe"]
        medium_impact_terms = ["moderate", "medium", "notable"]
        if any(t in impact_text for t in high_impact_terms):
            impact += 0.30
        elif any(t in impact_text for t in medium_impact_terms):
            impact += 0.15
        elif finding.estimated_impact:
            impact += 0.05  # has impact text but no recognized intensity

        # More affected entities → higher impact
        n_entities = len(finding.entities_affected)
        impact += min(n_entities * 0.05, 0.20)
        impact = _clamp(impact)
        explanations["impact_score"] = (
            f"Impact text '{finding.estimated_impact}' + "
            f"{n_entities} entities affected → impact = {impact:.4f}"
        )

        # ----- novelty_score -----
        if finding.historical_examples:
            novelty = _clamp(1.0 - min(len(finding.historical_examples) * 0.2, 1.0))
            explanations["novelty_score"] = (
                f"{len(finding.historical_examples)} historical examples "
                f"→ novelty = {novelty:.4f}"
            )
        else:
            novelty = 1.0
            explanations["novelty_score"] = (
                "No historical examples; fully novel (1.0)"
            )

        # ----- completeness_score -----
        finding_fields = [
            "original_finding_ref",
            "supporting_evidence",
            "contradicting_evidence",
            "historical_examples",
            "related_findings",
            "frequency_data",
            "trend_direction",
            "entities_affected",
            "estimated_impact",
            "recommended_follow_up",
        ]
        completeness = _field_completeness(finding, finding_fields)
        # Penalize for explicit missing_evidence
        penalty = min(len(finding.missing_evidence) * 0.1, 0.5)
        completeness = _clamp(completeness - penalty)
        explanations["completeness_score"] = (
            f"Field completeness {completeness + penalty:.4f} "
            f"− missing-evidence penalty {penalty:.2f} = {completeness:.4f}"
        )

        scores = FindingScore(
            confidence_score=round(confidence, 4),
            relevance_score=round(relevance, 4),
            source_reliability_score=round(src_rel, 4),
            source_diversity_score=round(diversity, 4),
            impact_score=round(impact, 4),
            novelty_score=round(novelty, 4),
            completeness_score=round(completeness, 4),
            score_explanations=explanations,
            scoring_version=self.SCORING_VERSION,
        )
        scores.compute_priority()
        return scores

    # ------------------------------------------------------------------
    # Priority computation
    # ------------------------------------------------------------------

    def compute_priority(self, scores: FindingScore) -> float:
        """Compute or re-compute the priority score on an existing
        ``FindingScore``.

        Formula (Section 6):
            priority = relevance × confidence × impact × source_reliability

        Returns
        -------
        float
            Priority score in [0.0, 1.0].
        """
        return scores.compute_priority()

    # ------------------------------------------------------------------
    # Explain scores
    # ------------------------------------------------------------------

    def explain_scores(self, scores: FindingScore) -> dict[str, str]:
        """Return the human-readable explanations for each score dimension.

        Returns
        -------
        dict[str, str]
            A copy of ``scores.score_explanations``.
        """
        return dict(scores.score_explanations)

    # ------------------------------------------------------------------
    # Bulk / batch scoring helpers
    # ------------------------------------------------------------------

    def score_facts_batch(
        self,
        facts: list[ExtractedFact],
        source_reliabilities: list[float],
        job_context: dict | None = None,
        evidence_registry: set[str] | None = None,
    ) -> list[FindingScore]:
        """Score a batch of facts.

        ``source_reliabilities`` must be the same length as ``facts``.
        """
        if len(facts) != len(source_reliabilities):
            raise ValueError(
                f"Mismatched lengths: {len(facts)} facts vs "
                f"{len(source_reliabilities)} reliabilities"
            )
        return [
            self.score_fact(f, r, job_context, evidence_registry)
            for f, r in zip(facts, source_reliabilities)
        ]

    def score_patterns_batch(
        self,
        patterns: list[MinedPattern],
        sources_per_pattern: list[list[dict]] | None = None,
        evidence_registry: set[str] | None = None,
    ) -> list[FindingScore]:
        """Score a batch of patterns.

        ``sources_per_pattern``, if provided, must have one entry per pattern.
        """
        src_iter = sources_per_pattern or ([None] * len(patterns))
        return [
            self.score_pattern(p, s, evidence_registry)
            for p, s in zip(patterns, src_iter)
        ]
