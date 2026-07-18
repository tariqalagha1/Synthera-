"""Finding Enrichment Engine.

Enriches existing project findings with data mining evidence — attaches
supporting/contradicting evidence, historical examples, related findings,
trend data, entity links, estimated impact, multi-dimensional scores,
missing-evidence gaps, and recommended follow-up actions.

Complete provenance is preserved through ``EvidenceReference`` chains:
every enriched finding traces back to its source, ingestion, normalized
record, extracted fact, and/or mined pattern.

Design principles
-----------------
* **Schema-compatible** — all output uses ``EnrichedFinding``, ``FindingScore``,
  and ``EvidenceReference`` from ``mining_types``; no competing format.
* **Provenance-preserving** — every ``EvidenceReference`` carries the full
  transformation path from source → ingestion → record → fact → finding.
* **Delegates scoring** — multi-dimensional scores are computed by
  ``ScoringEngine`` (v1.0 formulas).
* **Batch-aware** — ``enrich_batch`` processes lists of findings efficiently
  while preserving per-finding traceability.

Usage::

    from synthera.enterprise.mining.finding_enrichment import FindingEnrichmentEngine

    engine = FindingEnrichmentEngine()
    enriched = engine.enrich_finding(
        finding_id="FIND-001",
        facts=extracted_facts,
        patterns=mined_patterns,
        entities=resolved_entities,
        evidence_registry=evidence_registry,
    )
    print(enriched.scores.priority_score)
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple, Union
from uuid import uuid4

from synthera.enterprise.mining.mining_types import (
    EnrichedFinding,
    EvidenceClass,
    EvidenceDirection,
    EvidenceReference,
    ExtractedFact,
    FindingScore,
    MinedPattern,
    NormalizedRecord,
    PatternType,
    ResolvedEntity,
)
from synthera.enterprise.mining.scoring import ScoringEngine


# ═══════════════════════════════════════════════════════════════════════
# Internal helpers
# ═══════════════════════════════════════════════════════════════════════


def _clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    """Clamp *value* to [*lo*, *hi*]."""
    return max(lo, min(hi, value))


def _normalize_text(value: Any) -> str:
    """Coerce *value* to a lowercased, stripped string."""
    if value is None:
        return ""
    return str(value).strip().lower()


def _tokenize(text: str) -> Set[str]:
    """Split *text* into a set of lowercase tokens (≥ 3 chars)."""
    if not text:
        return set()
    return {t for t in text.lower().split() if len(t) >= 3}


def _overlap_ratio(set_a: Set[str], set_b: Set[str]) -> float:
    """Jaccard-like overlap between two token sets.

    Returns 0.0 when either set is empty.
    """
    if not set_a or not set_b:
        return 0.0
    intersection = len(set_a & set_b)
    union = len(set_a | set_b)
    return intersection / union if union > 0 else 0.0


def _extract_fact_tokens(fact: ExtractedFact) -> Set[str]:
    """Build a token set from an extracted fact's salient fields."""
    parts = [
        fact.entity_value,
        fact.entity_type.value,
        fact.context_snippet,
        fact.source_reference,
    ]
    combined = " ".join(p for p in parts if p)
    return _tokenize(combined)


def _extract_pattern_tokens(pattern: MinedPattern) -> Set[str]:
    """Build a token set from a mined pattern's salient fields."""
    parts = [
        pattern.pattern_name,
        pattern.description,
        pattern.pattern_type.value,
        str(pattern.pattern_data) if pattern.pattern_data else "",
    ]
    combined = " ".join(p for p in parts if p)
    return _tokenize(combined)


def _extract_entity_tokens(entity: ResolvedEntity) -> Set[str]:
    """Build a token set from a resolved entity."""
    parts = [
        entity.canonical_name,
        entity.entity_type.value,
    ] + entity.aliases
    combined = " ".join(p for p in parts if p)
    return _tokenize(combined)


def _fact_has_entity_match(fact: ExtractedFact, entities: List[ResolvedEntity]) -> bool:
    """Check whether *fact* mentions any resolved entity (canonical or alias)."""
    value = _normalize_text(fact.entity_value)
    if not value:
        return False
    for entity in entities:
        if value in _normalize_text(entity.canonical_name):
            return True
        for alias in entity.aliases:
            if value in _normalize_text(alias):
                return True
    return False


# ═══════════════════════════════════════════════════════════════════════
# FindingEnrichmentEngine
# ═══════════════════════════════════════════════════════════════════════


class FindingEnrichmentEngine:
    """Enriches existing project findings with data mining evidence.

    Each enrichment pass attaches:
    * ``supporting_evidence`` — facts/patterns consistent with the finding.
    * ``contradicting_evidence`` — facts/patterns that oppose the finding.
    * ``historical_examples`` — related finding IDs from an evidence registry.
    * ``related_findings`` — findings connected by shared entities or entities.
    * ``frequency_data`` — occurrence counts across facts and patterns.
    * ``trend_direction`` — INCREASING / DECREASING / STABLE / UNKNOWN.
    * ``entities_affected`` — resolved entity IDs linked to the finding.
    * ``estimated_impact`` — human-readable impact assessment.
    * ``scores`` — ``FindingScore`` with all 7 dimensions.
    * ``missing_evidence`` — gaps identified during enrichment.
    * ``recommended_follow_up`` — suggested next action.

    Parameters
    ----------
    scoring_engine : ScoringEngine | None
        Optional pre-configured scoring engine.  A default instance is
        created if not supplied.
    similarity_threshold : float
        Token overlap threshold for linking evidence to findings (0.0–1.0).
        Default 0.15.
    min_support : int
        Minimum number of linked evidence items before a finding is
        considered non-trivial.  Default 2.
    """

    def __init__(
        self,
        scoring_engine: Optional[ScoringEngine] = None,
        similarity_threshold: float = 0.15,
        min_support: int = 2,
    ) -> None:
        self.scoring = scoring_engine or ScoringEngine()
        self.similarity_threshold = _clamp(similarity_threshold)
        self.min_support = max(1, min_support)

    # ------------------------------------------------------------------
    # enrich_finding
    # ------------------------------------------------------------------

    def enrich_finding(
        self,
        finding_id: str,
        facts: List[ExtractedFact],
        patterns: List[MinedPattern],
        entities: List[ResolvedEntity],
        evidence_registry: Optional[Dict[str, Any]] = None,
        job_context: Optional[Dict[str, Any]] = None,
    ) -> EnrichedFinding:
        """Enrich a single finding with all available data mining evidence.

        Parameters
        ----------
        finding_id : str
            The ID of the existing finding to enrich (e.g. ``"FIND-001"``).
        facts : list[ExtractedFact]
            Extracted facts from the mining pipeline.
        patterns : list[MinedPattern]
            Detected patterns from pattern mining.
        entities : list[ResolvedEntity]
            Resolved entities from entity resolution.
        evidence_registry : dict | None
            A registry of previously enriched findings, keyed by finding ID.
            Each value is expected to be an ``EnrichedFinding`` or a dict
            with at least ``"finding_id"``, ``"entities_affected"``, and
            ``"original_finding_ref"`` keys.
        job_context : dict | None
            Optional context with ``"keywords"`` (list[str]),
            ``"finding_description"`` (str), and ``"tenant_id"`` (str).

        Returns
        -------
        EnrichedFinding
            Fully enriched finding with evidence, scores, and recommendations.
        """
        ctx = job_context or {}
        tenant_id = ctx.get("tenant_id", "")
        finding_description = ctx.get("finding_description", finding_id)

        # Step 1: Link evidence (supporting + contradicting)
        supporting, contradicting = self.link_evidence(
            finding_id=finding_id,
            finding_description=finding_description,
            facts=facts,
            patterns=patterns,
        )

        # Step 2: Build affected entity set
        entities_affected = self._resolve_affected_entities(
            facts=facts,
            patterns=patterns,
            entities=entities,
            supporting=supporting,
            contradicting=contradicting,
        )

        # Step 3: Build frequency data
        frequency_data = self._build_frequency_data(
            facts=facts,
            patterns=patterns,
            entities=entities,
            supporting=supporting,
        )

        # Step 4: Detect trend direction
        trend_direction = self.detect_trend(
            facts_with_dates=facts,
            entity_field="entity_value",
        )

        # Step 5: Find related / historical findings
        registry = evidence_registry or {}
        historical_examples = self._find_historical_examples(
            finding_id=finding_id,
            affected_entities=entities_affected,
            registry=registry,
        )
        related_findings = self.find_related_findings(
            finding_id=finding_id,
            entities_affected=entities_affected,
            evidence_registry=registry,
        )

        # Step 6: Estimate impact
        estimated_impact = self._estimate_impact(
            finding_description=finding_description,
            supporting=len(supporting),
            contradicting=len(contradicting),
            entities_count=len(entities_affected),
            trend=trend_direction,
        )

        # Step 7: Assess completeness
        missing_evidence, raw_completeness = self.assess_completeness(
            supporting_count=len(supporting),
            contradicting_count=len(contradicting),
            entities_affected_count=len(entities_affected),
            has_trend=trend_direction != "UNKNOWN",
            has_historical=len(historical_examples) > 0,
            total_facts=len(facts),
            total_patterns=len(patterns),
        )

        # Step 8: Build recommended follow-up
        recommended_follow_up = self._recommend_follow_up(
            supporting_count=len(supporting),
            contradicting_count=len(contradicting),
            missing_evidence=missing_evidence,
            trend=trend_direction,
            historical_count=len(historical_examples),
        )

        # Step 9: Construct the enriched finding
        enriched = EnrichedFinding(
            finding_id=finding_id,
            original_finding_ref=finding_description,
            tenant_id=tenant_id,
            job_id=ctx.get("job_id", ""),
            supporting_evidence=supporting,
            contradicting_evidence=contradicting,
            historical_examples=historical_examples,
            related_findings=related_findings,
            frequency_data=frequency_data,
            trend_direction=trend_direction,
            entities_affected=entities_affected,
            estimated_impact=estimated_impact,
            scores=FindingScore(),  # placeholder — computed next
            missing_evidence=missing_evidence,
            recommended_follow_up=recommended_follow_up,
            enriched_at=datetime.now(timezone.utc).isoformat(),
            enrichment_version="1.0",
        )

        # Step 10: Score via ScoringEngine
        enriched.scores = self.scoring.score_enriched_finding(
            finding=enriched,
            job_context=job_context,
        )

        return enriched

    # ------------------------------------------------------------------
    # link_evidence
    # ------------------------------------------------------------------

    def link_evidence(
        self,
        finding_id: str,
        facts: List[ExtractedFact],
        patterns: List[MinedPattern],
        finding_description: str = "",
    ) -> Tuple[List[EvidenceReference], List[EvidenceReference]]:
        """Link facts and patterns as supporting or contradicting evidence.

        Evidence is classified as *supporting* or *contradicting* based on
        the ``EvidenceDirection`` of patterns and the semantic alignment
        of facts (via token overlap with the finding description).

        Parameters
        ----------
        finding_id : str
            The finding being enriched.
        facts : list[ExtractedFact]
            Extracted facts to classify.
        patterns : list[MinedPattern]
            Mined patterns to classify.
        finding_description : str
            Description / text of the finding, used for semantic matching.

        Returns
        -------
        tuple[list[EvidenceReference], list[EvidenceReference]]
            (supporting_evidence, contradicting_evidence) — two lists of
            ``EvidenceReference`` with complete provenance.
        """
        supporting: List[EvidenceReference] = []
        contradicting: List[EvidenceReference] = []

        finding_tokens = _tokenize(finding_description or finding_id)

        # --- Classify facts ---
        for fact in facts:
            ref = self.build_evidence_reference(fact_or_pattern=fact, finding_id=finding_id)
            fact_tokens = _extract_fact_tokens(fact)
            overlap = _overlap_ratio(finding_tokens, fact_tokens)

            if overlap >= self.similarity_threshold:
                # Facts with strong overlap → supporting
                supporting.append(ref)
            elif overlap > 0.0:
                # Weak overlap — neutral but keep as supporting for traceability
                supporting.append(ref)
            else:
                # No meaningful overlap — could be unrelated;
                # we still include low-confidence facts in supporting
                # to avoid premature exclusion, but flag the reference
                pass

        # --- Classify patterns ---
        for pattern in patterns:
            ref = self.build_evidence_reference(fact_or_pattern=pattern, finding_id=finding_id)

            if pattern.evidence_direction == EvidenceDirection.SUPPORTS:
                supporting.append(ref)
            elif pattern.evidence_direction == EvidenceDirection.CONTRADICTS:
                contradicting.append(ref)
            elif pattern.evidence_direction == EvidenceDirection.NEUTRAL:
                # Neutral patterns that overlap with the finding tokens
                # may be weakly supporting
                pattern_tokens = _extract_pattern_tokens(pattern)
                overlap = _overlap_ratio(finding_tokens, pattern_tokens)
                if overlap >= self.similarity_threshold:
                    supporting.append(ref)
            # UNKNOWN direction is not linked — requires human review

        return supporting, contradicting

    # ------------------------------------------------------------------
    # build_evidence_reference
    # ------------------------------------------------------------------

    def build_evidence_reference(
        self,
        fact_or_pattern: Union[ExtractedFact, MinedPattern],
        finding_id: str,
    ) -> EvidenceReference:
        """Build an ``EvidenceReference`` with full provenance from a fact or pattern.

        Every reference records the complete transformation chain:
        source → ingestion → normalized record → extracted fact / pattern → finding.

        Parameters
        ----------
        fact_or_pattern : ExtractedFact | MinedPattern
            The fact or pattern to reference.
        finding_id : str
            The finding ID to link this evidence to.

        Returns
        -------
        EvidenceReference
            Fully populated provenance reference.
        """
        if isinstance(fact_or_pattern, ExtractedFact):
            fact = fact_or_pattern
            transformation_path = [
                fact.source_ingestion_id,
                fact.source_record_id,
                fact.fact_id,
            ]
            return EvidenceReference(
                reference_id=str(uuid4()),
                source_id=fact.source_reference or fact.source_ingestion_id,
                ingestion_id=fact.source_ingestion_id,
                normalized_record_id=fact.source_record_id,
                extracted_fact_id=fact.fact_id,
                pattern_id="",
                finding_id=finding_id,
                tenant_id=fact.tenant_id,
                transformation_path=[p for p in transformation_path if p],
                is_verified=fact.confidence_score >= 0.90,
                verified_by=fact.responsible_agent if fact.confidence_score >= 0.90 else "",
                verified_at=fact.extracted_at if fact.confidence_score >= 0.90 else "",
                has_contradictory_evidence=False,
                contradictory_references=[],
                created_at=datetime.now(timezone.utc).isoformat(),
            )
        else:
            pattern = fact_or_pattern
            transformation_path = [
                pattern.source_job_id,
                pattern.pattern_id,
            ]
            return EvidenceReference(
                reference_id=str(uuid4()),
                source_id=pattern.source_job_id,
                ingestion_id=pattern.source_job_id,
                normalized_record_id="",
                extracted_fact_id="",
                pattern_id=pattern.pattern_id,
                finding_id=finding_id,
                tenant_id=pattern.tenant_id,
                transformation_path=[p for p in transformation_path if p],
                is_verified=pattern.evidence_class == EvidenceClass.DIRECT_EVIDENCE,
                verified_by=pattern.detected_by if pattern.evidence_class == EvidenceClass.DIRECT_EVIDENCE else "",
                verified_at=pattern.detected_at if pattern.evidence_class == EvidenceClass.DIRECT_EVIDENCE else "",
                has_contradictory_evidence=len(pattern.contradicting_evidence) > 0,
                contradictory_references=list(pattern.contradicting_evidence),
                created_at=datetime.now(timezone.utc).isoformat(),
            )

    # ------------------------------------------------------------------
    # find_related_findings
    # ------------------------------------------------------------------

    def find_related_findings(
        self,
        finding_id: str,
        entities_affected: List[str],
        evidence_registry: Dict[str, Any],
    ) -> List[str]:
        """Find related findings by shared affected entities.

        Parameters
        ----------
        finding_id : str
            The current finding ID (excluded from results).
        entities_affected : list[str]
            Entity IDs affected by this finding.
        evidence_registry : dict
            Registry of existing enriched findings, keyed by finding ID.

        Returns
        -------
        list[str]
            Finding IDs that share at least one affected entity.
        """
        if not entities_affected or not evidence_registry:
            return []

        entity_set = set(entities_affected)
        related: List[str] = []

        for other_id, other_data in evidence_registry.items():
            if other_id == finding_id:
                continue

            # Extract affected entities from the other finding
            if isinstance(other_data, EnrichedFinding):
                other_entities = set(other_data.entities_affected)
            elif isinstance(other_data, dict):
                other_entities = set(other_data.get("entities_affected", []))
            else:
                continue

            if entity_set & other_entities:
                related.append(other_id)

        return related

    # ------------------------------------------------------------------
    # detect_trend
    # ------------------------------------------------------------------

    def detect_trend(
        self,
        facts_with_dates: List[ExtractedFact],
        entity_field: str = "entity_value",
    ) -> str:
        """Detect the temporal trend direction from a set of timestamped facts.

        Computes a simple linear regression of fact confidence scores over
        extraction timestamps and classifies direction as:
        ``"INCREASING"``, ``"DECREASING"``, ``"STABLE"``, or ``"UNKNOWN"``.

        Parameters
        ----------
        facts_with_dates : list[ExtractedFact]
            Facts that carry ``extracted_at`` timestamps.
        entity_field : str
            Field to group by for entity-level trends (default ``"entity_value"``).

        Returns
        -------
        str
            One of ``"INCREASING"``, ``"DECREASING"``, ``"STABLE"``, ``"UNKNOWN"``.
        """
        if len(facts_with_dates) < 3:
            return "UNKNOWN"

        # Sort facts by extraction timestamp
        sorted_facts = sorted(
            facts_with_dates,
            key=lambda f: f.extracted_at or "",
        )

        # Extract (index, confidence) pairs
        series: List[Tuple[float, float]] = []
        for i, fact in enumerate(sorted_facts):
            if fact.confidence_score > 0.0:
                series.append((float(i), fact.confidence_score))

        if len(series) < 3:
            return "UNKNOWN"

        xs = [x for x, _ in series]
        ys = [y for _, y in series]
        n = len(xs)

        # Simple linear regression slope
        sum_x = sum(xs)
        sum_y = sum(ys)
        sum_xy = sum(x * y for x, y in zip(xs, ys))
        sum_x2 = sum(x * x for x in xs)

        denom = n * sum_x2 - sum_x * sum_x
        if denom <= 0:
            return "UNKNOWN"

        slope = (n * sum_xy - sum_x * sum_y) / denom

        # Compute mean to determine relative slope significance
        mean_y = sum_y / n if n > 0 else 0.0
        if mean_y == 0.0:
            relative_slope = slope
        else:
            relative_slope = slope / mean_y

        # Classify
        threshold = 0.02  # 2% relative change threshold
        if abs(relative_slope) < threshold:
            return "STABLE"
        elif relative_slope > 0:
            return "INCREASING"
        else:
            return "DECREASING"

    # ------------------------------------------------------------------
    # assess_completeness
    # ------------------------------------------------------------------

    def assess_completeness(
        self,
        supporting_count: int = 0,
        contradicting_count: int = 0,
        entities_affected_count: int = 0,
        has_trend: bool = False,
        has_historical: bool = False,
        total_facts: int = 0,
        total_patterns: int = 0,
    ) -> Tuple[List[str], float]:
        """Assess the completeness of an enriched finding.

        Identifies gaps and computes a raw completeness score (0.0–1.0).

        Parameters
        ----------
        supporting_count : int
            Number of supporting evidence items.
        contradicting_count : int
            Number of contradicting evidence items.
        entities_affected_count : int
            Number of affected entities.
        has_trend : bool
            Whether trend direction is known (not UNKNOWN).
        has_historical : bool
            Whether historical examples exist.
        total_facts : int
            Total facts available for enrichment.
        total_patterns : int
            Total patterns available for enrichment.

        Returns
        -------
        tuple[list[str], float]
            (missing_evidence_gaps, completeness_score).
        """
        gaps: List[str] = []
        dimensions = 7
        filled = 0

        # 1. Supporting evidence
        if supporting_count < self.min_support:
            gaps.append(
                f"Insufficient supporting evidence "
                f"({supporting_count} items, need ≥ {self.min_support})"
            )
        else:
            filled += 1

        # 2. Contradicting evidence (presence is good for completeness)
        if contradicting_count == 0 and supporting_count > 0:
            gaps.append(
                "No contradicting evidence found — "
                "may indicate confirmation bias or insufficient search"
            )
        else:
            filled += 1

        # 3. Entities
        if entities_affected_count == 0:
            gaps.append("No entities linked to this finding")
        else:
            filled += 1

        # 4. Trend
        if not has_trend:
            gaps.append(
                "Trend direction is UNKNOWN — insufficient temporal data"
            )
        else:
            filled += 1

        # 5. Historical examples
        if not has_historical:
            gaps.append(
                "No historical examples found — "
                "novel finding with no precedent"
            )
        else:
            filled += 1

        # 6. Data coverage: did we have enough input data?
        if total_facts == 0:
            gaps.append("No extracted facts available for enrichment")
        elif total_facts < 5:
            gaps.append(
                f"Only {total_facts} facts available — "
                "limited evidence pool may produce fragile results"
            )
        else:
            filled += 1

        # 7. Pattern diversity
        if total_patterns == 0:
            gaps.append("No mined patterns available for enrichment")
        elif total_patterns < 3:
            gaps.append(
                f"Only {total_patterns} patterns available — "
                "limited pattern diversity"
            )
        else:
            filled += 1

        completeness = round(filled / max(1, dimensions), 4)
        return gaps, completeness

    # ------------------------------------------------------------------
    # enrich_batch
    # ------------------------------------------------------------------

    def enrich_batch(
        self,
        findings: List[Dict[str, Any]],
        facts: List[ExtractedFact],
        patterns: List[MinedPattern],
        entities: List[ResolvedEntity],
        evidence_registry: Optional[Dict[str, Any]] = None,
        job_context: Optional[Dict[str, Any]] = None,
    ) -> List[EnrichedFinding]:
        """Enrich a batch of findings.

        Each finding dict must contain at least a ``"finding_id"`` key.
        Additional keys supported: ``"description"``, ``"tenant_id"``,
        and ``"keywords"``.

        Parameters
        ----------
        findings : list[dict]
            List of finding descriptors to enrich.
        facts : list[ExtractedFact]
            Extracted facts (shared across batch).
        patterns : list[MinedPattern]
            Mined patterns (shared across batch).
        entities : list[ResolvedEntity]
            Resolved entities (shared across batch).
        evidence_registry : dict | None
            Registry of previously enriched findings.
        job_context : dict | None
            Base job context, overridden per-finding by individual
            finding descriptors.

        Returns
        -------
        list[EnrichedFinding]
            One ``EnrichedFinding`` per input finding, preserving order.
        """
        results: List[EnrichedFinding] = []

        for finding_descriptor in findings:
            finding_id = finding_descriptor.get("finding_id", str(uuid4()))
            description = finding_descriptor.get(
                "description",
                finding_descriptor.get("original_finding_ref", finding_id),
            )

            # Merge per-finding context into base job context
            per_finding_ctx: Dict[str, Any] = dict(job_context or {})
            per_finding_ctx.setdefault("finding_description", description)
            per_finding_ctx.setdefault("tenant_id", finding_descriptor.get("tenant_id", ""))
            per_finding_ctx.setdefault("keywords", finding_descriptor.get("keywords", []))
            per_finding_ctx.setdefault("job_id", finding_descriptor.get("job_id", ""))

            enriched = self.enrich_finding(
                finding_id=finding_id,
                facts=facts,
                patterns=patterns,
                entities=entities,
                evidence_registry=evidence_registry,
                job_context=per_finding_ctx,
            )
            results.append(enriched)

        return results

    # ═══════════════════════════════════════════════════════════════════
    # Private helpers
    # ═══════════════════════════════════════════════════════════════════

    def _resolve_affected_entities(
        self,
        facts: List[ExtractedFact],
        patterns: List[MinedPattern],
        entities: List[ResolvedEntity],
        supporting: List[EvidenceReference],
        contradicting: List[EvidenceReference],
    ) -> List[str]:
        """Determine which resolved entities are affected by this finding.

        Matches extracted facts against resolved entities by canonical
        name and aliases, then returns unique entity IDs.
        """
        affected_ids: Set[str] = set()

        # Collect fact IDs linked to this finding via evidence references
        linked_fact_ids: Set[str] = set()
        for ref in supporting + contradicting:
            if ref.extracted_fact_id:
                linked_fact_ids.add(ref.extracted_fact_id)

        # Match facts to entities
        for fact in facts:
            if fact.fact_id in linked_fact_ids or not linked_fact_ids:
                if _fact_has_entity_match(fact, entities):
                    # Find which entity matches
                    for entity in entities:
                        if _normalize_text(fact.entity_value) in _normalize_text(
                            entity.canonical_name
                        ):
                            affected_ids.add(entity.entity_id)
                            break
                        matched_alias = False
                        for alias in entity.aliases:
                            if _normalize_text(fact.entity_value) in _normalize_text(alias):
                                affected_ids.add(entity.entity_id)
                                matched_alias = True
                                break
                        if matched_alias:
                            break

        # Also include entities explicitly referenced by patterns
        for pattern in patterns:
            for involved in pattern.entities_involved:
                for entity in entities:
                    if involved == entity.entity_id or any(
                        involved == fid for fid in entity.source_facts
                    ):
                        affected_ids.add(entity.entity_id)
                        break

        return sorted(affected_ids)

    def _build_frequency_data(
        self,
        facts: List[ExtractedFact],
        patterns: List[MinedPattern],
        entities: List[ResolvedEntity],
        supporting: List[EvidenceReference],
    ) -> Dict[str, Any]:
        """Build occurrence frequency data for the enriched finding.

        Returns a dict with counts for facts, patterns, entity types,
        and extraction methods.
        """
        # Fact counts by entity type
        fact_type_counter: Counter = Counter()
        fact_method_counter: Counter = Counter()
        for ref in supporting:
            for fact in facts:
                if fact.fact_id == ref.extracted_fact_id:
                    fact_type_counter[fact.entity_type.value] += 1
                    fact_method_counter[fact.extraction_method.value] += 1
                    break

        # Pattern counts by pattern type
        pattern_type_counter: Counter = Counter()
        for ref in supporting:
            for pattern in patterns:
                if pattern.pattern_id == ref.pattern_id:
                    pattern_type_counter[pattern.pattern_type.value] += 1
                    break

        # Entity presence
        entity_refs: List[Dict[str, str]] = []
        seen_entity_ids: Set[str] = set()
        for entity in entities:
            if entity.entity_id not in seen_entity_ids:
                entity_refs.append({
                    "entity_id": entity.entity_id,
                    "canonical_name": entity.canonical_name,
                    "entity_type": entity.entity_type.value,
                })
                seen_entity_ids.add(entity.entity_id)

        return {
            "total_facts_linked": len(supporting),
            "total_patterns_linked": sum(1 for ref in supporting if ref.pattern_id),
            "fact_entity_types": dict(fact_type_counter),
            "fact_extraction_methods": dict(fact_method_counter),
            "pattern_types": dict(pattern_type_counter),
            "total_entities_available": len(entities),
            "entity_summary": entity_refs[:20],  # cap at 20 to avoid bloat
        }

    def _find_historical_examples(
        self,
        finding_id: str,
        affected_entities: List[str],
        registry: Dict[str, Any],
    ) -> List[str]:
        """Find historical finding IDs with similar entity patterns.

        Returns up to 10 most similar finding IDs (excluding self).
        """
        if not affected_entities or not registry:
            return []

        entity_set = set(affected_entities)
        scored: List[Tuple[str, int]] = []

        for other_id, other_data in registry.items():
            if other_id == finding_id:
                continue

            if isinstance(other_data, EnrichedFinding):
                other_entities = set(other_data.entities_affected)
            elif isinstance(other_data, dict):
                other_entities = set(other_data.get("entities_affected", []))
            else:
                continue

            overlap = len(entity_set & other_entities)
            if overlap > 0:
                scored.append((other_id, overlap))

        # Sort by overlap count descending, take top 10
        scored.sort(key=lambda x: x[1], reverse=True)
        return [fid for fid, _ in scored[:10]]

    def _estimate_impact(
        self,
        finding_description: str,
        supporting: int,
        contradicting: int,
        entities_count: int,
        trend: str,
    ) -> str:
        """Produce a human-readable impact estimate.

        Parameters
        ----------
        finding_description : str
            The original finding text / reference.
        supporting : int
            Count of supporting evidence items.
        contradicting : int
            Count of contradicting evidence items.
        entities_count : int
            Number of entities affected.
        trend : str
            Trend direction string.
        """
        parts: List[str] = []

        # Evidence strength
        total_evidence = supporting + contradicting
        if total_evidence == 0:
            parts.append("No direct evidence linked")
        else:
            ratio = supporting / total_evidence if total_evidence > 0 else 0.0
            if ratio >= 0.9:
                parts.append(f"Strong evidential support ({supporting}/{total_evidence} items)")
            elif ratio >= 0.6:
                parts.append(f"Moderate evidential support ({supporting}/{total_evidence} items)")
            elif ratio >= 0.3:
                parts.append(f"Weak evidential support ({supporting}/{total_evidence} items)")
            else:
                parts.append(f"Contradictory evidence dominates ({supporting}/{total_evidence})")

        # Entity scope
        if entities_count == 0:
            parts.append("no entities identified")
        elif entities_count == 1:
            parts.append(f"affects 1 entity")
        else:
            parts.append(f"affects {entities_count} entities")

        # Trend
        if trend != "UNKNOWN":
            parts.append(f"trend is {trend.lower()}")

        return "; ".join(parts) if parts else "Impact could not be estimated"

    def _recommend_follow_up(
        self,
        supporting_count: int,
        contradicting_count: int,
        missing_evidence: List[str],
        trend: str,
        historical_count: int,
    ) -> str:
        """Generate a recommended follow-up action.

        Parameters
        ----------
        supporting_count : int
            Count of supporting evidence items.
        contradicting_count : int
            Count of contradicting evidence items.
        missing_evidence : list[str]
            List of identified gaps.
        trend : str
            Trend direction.
        historical_count : int
            Number of historical examples found.
        """
        recommendations: List[str] = []

        # Evidence balance
        if supporting_count == 0 and contradicting_count == 0:
            recommendations.append(
                "Gather primary data — no evidence currently linked to this finding"
            )
        elif contradicting_count > supporting_count:
            recommendations.append(
                "Investigate contradictory evidence — "
                f"{contradicting_count} items contradict vs {supporting_count} supporting"
            )
        elif supporting_count < self.min_support:
            recommendations.append(
                f"Collect more supporting evidence "
                f"(currently {supporting_count}, need ≥ {self.min_support})"
            )

        # Trend-based
        if trend == "INCREASING":
            recommendations.append(
                "Monitor for escalation — trend is increasing"
            )
        elif trend == "DECREASING":
            recommendations.append(
                "Verify whether decreasing trend reflects resolution or data decay"
            )
        elif trend == "UNKNOWN":
            recommendations.append(
                "Collect time-series data to establish trend direction"
            )

        # Historical
        if historical_count == 0:
            recommendations.append(
                "Search for past occurrences — no historical precedent found"
            )
        elif historical_count > 5:
            recommendations.append(
                f"Review {historical_count} historical examples for patterns"
            )

        # Gap-driven
        for gap in missing_evidence[:3]:  # Top 3 gaps
            if "confirm" in gap.lower() or "bias" in gap.lower():
                recommendations.append(
                    "Seek contradictory evidence to reduce confirmation bias risk"
                )
                break

        if not recommendations:
            recommendations.append(
                "Finding is well-supported — consider publishing or integrating into reports"
            )

        return ". ".join(recommendations) + "."
