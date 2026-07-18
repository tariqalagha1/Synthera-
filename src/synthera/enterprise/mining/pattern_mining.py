"""Pattern & Trend Mining Engine.

Detects patterns, trends, correlations, anomalies, and co-occurrence
relationships in structured and extracted data.  Provides a single
``PatternMiningEngine`` with composable mining methods and a convenience
``mine_all`` entry point.

Design principles
-----------------
* **No external libraries** — all statistics (mean, stdev, z-score, Pearson r)
  are implemented inline with pure-Python math.
* **Correlation ≠ causation** — ``PatternType.CORRELATION`` is always assigned
  ``EvidenceClass.STATISTICAL_ASSOCIATION`` and never presented as direct
  causal evidence unless the caller supplies independent causal proof.
* **Provenance** — every `MinedPattern` records which entities / facts / records
  contributed, the detection method, and an evidence class appropriate to the
  strength of the method.
* **Composability** — individual miners return ``list[MinedPattern]`` and can
  be called independently or through ``mine_all``.

Evidence-class rules
--------------------
+------------------------------+--------------------------------------------+
| Detection method             | Assigned ``EvidenceClass``                 |
+==============================+============================================+
| Direct observation / counts  | ``STATISTICAL_ASSOCIATION``                |
| Statistical summary          | ``STATISTICAL_ASSOCIATION``                |
| Correlation (Pearson r)      | ``STATISTICAL_ASSOCIATION``                |
| Z-score outlier              | ``STATISTICAL_ASSOCIATION``                |
| Co-occurrence (simple count) | ``STATISTICAL_ASSOCIATION``                |
| Sequence / ordering          | ``MODEL_INFERENCE``                        |
| Heuristic / threshold-based  | ``MODEL_INFERENCE``                        |
| Caller-provided causal proof | (set by caller) ``DIRECT_EVIDENCE``        |
+------------------------------+--------------------------------------------+

``AGENT_HYPOTHESIS`` is reserved for patterns injected by an LLM agent that
lacks statistical corroboration.
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Any, Optional, Sequence, Tuple, Union
from uuid import uuid4

from synthera.enterprise.mining.mining_types import (
    EvidenceClass,
    EvidenceDirection,
    ExtractedFact,
    MinedPattern,
    NormalizedRecord,
    PatternType,
)


# ═══════════════════════════════════════════════════════════════════════
# Pure-Python statistical helpers
# ═══════════════════════════════════════════════════════════════════════


def _mean(values: Sequence[float]) -> float:
    """Arithmetic mean. Returns 0.0 for empty sequences."""
    if not values:
        return 0.0
    return sum(values) / len(values)


def _stdev(values: Sequence[float], ddof: int = 0) -> float:
    """Sample or population standard deviation (pure Python).

    *ddof* = 0  → population stdev (default).
    *ddof* = 1  → sample stdev.
    """
    n = len(values)
    if n < 2:
        return 0.0
    m = _mean(values)
    variance = sum((x - m) ** 2 for x in values) / max(1, n - ddof)
    return math.sqrt(variance)


def _z_score(value: float, mean_: float, stdev_: float) -> float:
    """Standard (z) score.  Returns 0.0 when *stdev_* is zero."""
    if stdev_ == 0.0:
        return 0.0
    return (value - mean_) / stdev_


def _pearson_r(xs: Sequence[float], ys: Sequence[float]) -> float:
    """Pearson product-moment correlation coefficient (pure Python).

    Returns 0.0 when either list has fewer than 2 elements or when
    the variance of either list is zero.
    """
    n = len(xs)
    if n != len(ys) or n < 2:
        return 0.0

    sum_x = sum(xs)
    sum_y = sum(ys)
    sum_xy = sum(x * y for x, y in zip(xs, ys))
    sum_x2 = sum(x * x for x in xs)
    sum_y2 = sum(y * y for y in ys)

    numerator = n * sum_xy - sum_x * sum_y
    denom_x = n * sum_x2 - sum_x * sum_x
    denom_y = n * sum_y2 - sum_y * sum_y

    if denom_x <= 0 or denom_y <= 0:
        return 0.0

    return numerator / math.sqrt(denom_x * denom_y)


def _clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    """Clamp *value* to [*lo*, *hi*]."""
    return max(lo, min(hi, value))


def _interpret_r(r: float) -> Tuple[str, float]:
    """Return a human-readable description and absolute strength."""
    abs_r = abs(r)
    if abs_r >= 0.8:
        desc = "very strong"
    elif abs_r >= 0.6:
        desc = "strong"
    elif abs_r >= 0.4:
        desc = "moderate"
    elif abs_r >= 0.2:
        desc = "weak"
    else:
        desc = "negligible"
    direction = "positive" if r >= 0 else "negative"
    return f"{desc} {direction} correlation (r={r:.4f})", abs_r


# ═══════════════════════════════════════════════════════════════════════
# Helpers — field access & value extraction
# ═══════════════════════════════════════════════════════════════════════


def _get_field(obj: Union[dict, ExtractedFact, NormalizedRecord, Any], field: str) -> Any:
    """Extract a field value from a dict, ExtractedFact, or NormalizedRecord."""
    if isinstance(obj, ExtractedFact):
        return getattr(obj, field, None)
    if isinstance(obj, NormalizedRecord):
        # Prefer normalized_record, fall back to original_record
        val = obj.normalized_record.get(field)
        if val is None:
            val = obj.original_record.get(field)
        return val
    if isinstance(obj, dict):
        return obj.get(field)
    return getattr(obj, field, None)


def _get_entity_value(obj: Union[dict, ExtractedFact, NormalizedRecord, Any], field: str) -> str:
    """Extract a field value and coerce it to a lowercase string."""
    val = _get_field(obj, field)
    if val is None:
        return ""
    return str(val).strip().lower()


def _get_numeric(obj: Union[dict, ExtractedFact, NormalizedRecord, Any], field: str) -> Optional[float]:
    """Try to extract a numeric value from a field."""
    val = _get_field(obj, field)
    if val is None:
        return None
    if isinstance(val, (int, float)):
        return float(val)
    if isinstance(val, str):
        try:
            return float(val)
        except (ValueError, TypeError):
            return None
    return None


def _get_record_dict(record: Union[dict, NormalizedRecord, ExtractedFact]) -> dict:
    """Normalise a record-like object into a plain dict for field access."""
    if isinstance(record, NormalizedRecord):
        d = dict(record.normalized_record)
        d.update(record.original_record)
        return d
    if isinstance(record, ExtractedFact):
        return record.to_dict()
    if isinstance(record, dict):
        return record
    return {}


def _make_pattern(
    pattern_type: PatternType,
    pattern_name: str,
    description: str,
    evidence_class: EvidenceClass = EvidenceClass.STATISTICAL_ASSOCIATION,
    evidence_direction: EvidenceDirection = EvidenceDirection.NEUTRAL,
    confidence: float = 0.0,
    statistical_significance: float = 0.0,
    entities_involved: Optional[list[str]] = None,
    pattern_data: Optional[dict] = None,
    tenant_id: str = "",
    source_job_id: str = "",
    detected_by: str = "PatternMiningEngine",
    supporting_evidence: Optional[list[str]] = None,
) -> MinedPattern:
    """Factory for ``MinedPattern`` with sensible defaults."""
    return MinedPattern(
        pattern_id=str(uuid4()),
        pattern_type=pattern_type,
        pattern_name=pattern_name,
        description=description,
        entities_involved=entities_involved or [],
        evidence_direction=evidence_direction,
        evidence_class=evidence_class,
        statistical_significance=statistical_significance,
        confidence=_clamp(confidence),
        supporting_evidence=supporting_evidence or [],
        contradicting_evidence=[],
        pattern_data=pattern_data or {},
        source_job_id=source_job_id,
        tenant_id=tenant_id,
        detected_at=datetime.now(timezone.utc).isoformat(),
        detected_by=detected_by,
        version=1,
    )


# ═══════════════════════════════════════════════════════════════════════
# PatternMiningEngine
# ═══════════════════════════════════════════════════════════════════════


class PatternMiningEngine:
    """Pattern and trend mining engine for structured / extracted data.

    Each public ``mine_*`` method returns a ``list[MinedPattern]``.
    All methods are independent — call them individually or use
    ``mine_all`` for a full pass.

    Parameters
    ----------
    min_support : int
        Minimum absolute frequency for a pattern to be reported (default 2).
    anomaly_threshold : float
        Default z-score threshold for outlier/anomaly detection (default 2.0).
    top_n : int
        Default number of top items returned by frequency miners (default 10).
    """

    def __init__(
        self,
        min_support: int = 2,
        anomaly_threshold: float = 2.0,
        top_n: int = 10,
    ) -> None:
        self.min_support = max(1, min_support)
        self.anomaly_threshold = max(0.5, anomaly_threshold)
        self.top_n = max(1, top_n)

    # ------------------------------------------------------------------
    # mine_frequency
    # ------------------------------------------------------------------

    def mine_frequency(
        self,
        facts_or_records: Sequence[Union[ExtractedFact, NormalizedRecord, dict]],
        field: str,
    ) -> list[MinedPattern]:
        """Count occurrences of values in *field* and return top-N frequency patterns.

        Parameters
        ----------
        facts_or_records : list
            ExtractedFact, NormalizedRecord, or plain dict objects.
        field : str
            The field to aggregate (e.g. ``"entity_value"``, ``"entity_type"``).

        Returns
        -------
        list[MinedPattern]
            One ``FREQUENCY`` pattern per top-N value, plus an aggregate
            summary pattern.
        """
        if not facts_or_records:
            return []

        counter: Counter = Counter()
        total_items = 0
        collected_entities: list[str] = []

        for item in facts_or_records:
            val = _get_entity_value(item, field)
            if val:
                counter[val] += 1
                total_items += 1
                eid = _get_field(item, "fact_id") or _get_field(item, "record_id") or ""
                if eid:
                    collected_entities.append(eid)

        if not counter:
            return []

        top_items = counter.most_common(self.top_n)
        patterns: list[MinedPattern] = []

        for rank, (value, count) in enumerate(top_items, start=1):
            pct = (count / total_items) if total_items else 0.0
            confidence = min(1.0, count / max(1, len(facts_or_records)))
            patterns.append(
                _make_pattern(
                    pattern_type=PatternType.FREQUENCY,
                    pattern_name=f"Frequent '{field}': {value}",
                    description=(
                        f"'{value}' appears {count} times in field '{field}' "
                        f"({pct:.1%} of {total_items} non-empty values). "
                        f"Rank #{rank} of {len(top_items)}."
                    ),
                    evidence_class=EvidenceClass.STATISTICAL_ASSOCIATION,
                    evidence_direction=EvidenceDirection.NEUTRAL,
                    confidence=confidence,
                    pattern_data={
                        "field": field,
                        "value": value,
                        "count": count,
                        "total_non_empty": total_items,
                        "percentage": round(pct, 4),
                        "rank": rank,
                    },
                )
            )

        # Aggregate summary
        patterns.append(
            _make_pattern(
                pattern_type=PatternType.FREQUENCY,
                pattern_name=f"Frequency summary for '{field}'",
                description=(
                    f"Field '{field}' has {len(counter)} distinct values "
                    f"across {total_items} non-empty entries. "
                    f"Top value: '{top_items[0][0]}' ({top_items[0][1]} occurrences)."
                ),
                evidence_class=EvidenceClass.STATISTICAL_ASSOCIATION,
                evidence_direction=EvidenceDirection.NEUTRAL,
                confidence=0.9,
                entities_involved=list(set(collected_entities))[:50],
                pattern_data={
                    "field": field,
                    "distinct_count": len(counter),
                    "total_non_empty": total_items,
                    "top_n": [{"value": v, "count": c} for v, c in top_items],
                },
            )
        )

        return patterns

    # ------------------------------------------------------------------
    # mine_temporal
    # ------------------------------------------------------------------

    def mine_temporal(
        self,
        records: Sequence[Union[NormalizedRecord, dict]],
        date_field: str,
        value_field: str,
    ) -> list[MinedPattern]:
        """Detect temporal trends (increasing / decreasing / cyclic).

        Sorts records by *date_field*, extracts numeric *value_field*, and
        fits a simple linear regression slope to determine direction.
        Also reports recurring events when values repeat cyclically.

        Parameters
        ----------
        records : list
            NormalizedRecord or dict objects.
        date_field : str
            Field containing a date / sortable key.
        value_field : str
            Numeric field to track over time.

        Returns
        -------
        list[MinedPattern]
            ``TEMPORAL_TREND`` and optionally ``RECURRING_EVENT`` patterns.
        """
        if len(records) < 2:
            return []

        # Collect and sort
        time_series: list[Tuple[str, float]] = []
        for rec in records:
            date_val = str(_get_field(rec, date_field) or "")
            num_val = _get_numeric(rec, value_field)
            if date_val and num_val is not None:
                time_series.append((date_val, num_val))

        if len(time_series) < 2:
            return []

        # Sort by date string (lexicographic works for ISO dates)
        time_series.sort(key=lambda x: x[0])

        values = [v for _, v in time_series]
        x_indices = list(range(len(values)))

        # Simple linear regression
        r = _pearson_r([float(i) for i in x_indices], values)
        slope = 0.0
        n = len(values)
        sum_x = sum(x_indices)
        sum_y = sum(values)
        sum_xy = sum(i * v for i, v in zip(x_indices, values))
        sum_x2 = sum(i * i for i in x_indices)
        denom = n * sum_x2 - sum_x * sum_x
        if denom > 0:
            slope = (n * sum_xy - sum_x * sum_y) / denom

        # Determine direction
        mean_val = _mean(values)
        if mean_val > 0:
            slope_rel = slope / mean_val  # relative slope
        else:
            slope_rel = slope

        abs_r = abs(r)
        if abs_slope := abs(slope_rel) < 0.01:
            direction = "stable"
        elif slope_rel > 0:
            direction = "increasing"
        else:
            direction = "decreasing"

        patterns: list[MinedPattern] = []

        # Main trend pattern
        patterns.append(
            _make_pattern(
                pattern_type=PatternType.TEMPORAL_TREND,
                pattern_name=f"Temporal trend: {value_field} over {date_field}",
                description=(
                    f"'{value_field}' shows a {direction} trend over '{date_field}' "
                    f"(slope={slope_rel:.6f}, Pearson r={r:.4f}, "
                    f"{abs_r:.1%} correlation with time index). "
                    f"Mean={mean_val:.2f}, stdev={_stdev(values):.2f}, "
                    f"n={n} data points."
                ),
                evidence_class=EvidenceClass.STATISTICAL_ASSOCIATION,
                evidence_direction=EvidenceDirection.NEUTRAL,
                confidence=_clamp(abs_r),
                statistical_significance=0.0,
                pattern_data={
                    "date_field": date_field,
                    "value_field": value_field,
                    "direction": direction,
                    "slope": round(slope, 6),
                    "slope_relative": round(slope_rel, 6),
                    "pearson_r": round(r, 4),
                    "abs_r": round(abs_r, 4),
                    "mean": round(mean_val, 4),
                    "stdev": round(_stdev(values), 4),
                    "n": n,
                    "date_range": [time_series[0][0], time_series[-1][0]],
                },
            )
        )

        # Recurring event detection — look for cyclic repetition
        recurring = self._detect_recurring(values)
        if recurring:
            patterns.append(
                _make_pattern(
                    pattern_type=PatternType.RECURRING_EVENT,
                    pattern_name=f"Recurring pattern in {value_field}",
                    description=(
                        f"'{value_field}' shows {recurring['cycles']} potential "
                        f"cycles with period ~{recurring['period']} data points "
                        f"(autocorrelation at lag {recurring['period']}: "
                        f"r={recurring['autocorr']:.4f})."
                    ),
                    evidence_class=EvidenceClass.MODEL_INFERENCE,
                    evidence_direction=EvidenceDirection.NEUTRAL,
                    confidence=_clamp(recurring["autocorr"]),
                    pattern_data=recurring,
                )
            )

        return patterns

    def _detect_recurring(self, values: list[float]) -> Optional[dict]:
        """Heuristic cycle detection via autocorrelation at lags 2..len//2."""
        n = len(values)
        if n < 6:
            return None

        best_lag = 0
        best_autocorr = 0.0
        max_lag = min(n // 2, 20)

        for lag in range(2, max_lag + 1):
            xs = values[:-lag]
            ys = values[lag:]
            ac = _pearson_r(xs, ys)
            if abs(ac) > abs(best_autocorr) and abs(ac) > 0.3:
                best_autocorr = ac
                best_lag = lag

        if best_lag == 0 or abs(best_autocorr) < 0.3:
            return None

        # Count roughly how many complete cycles fit
        cycles = n // best_lag if best_lag else 0
        return {
            "period": best_lag,
            "autocorr": round(best_autocorr, 4),
            "cycles": cycles,
            "n": n,
        }

    # ------------------------------------------------------------------
    # mine_correlations
    # ------------------------------------------------------------------

    def mine_correlations(
        self,
        records: Sequence[Union[NormalizedRecord, dict]],
        field_pairs: Sequence[Tuple[str, str]],
    ) -> list[MinedPattern]:
        """Compute Pearson correlations between pairs of numeric fields.

        **CRITICAL**: All CORRELATION patterns are assigned
        ``EvidenceClass.STATISTICAL_ASSOCIATION``.
        Correlation is **never** presented as causation without independent
        supporting evidence provided by the caller.

        Parameters
        ----------
        records : list
            NormalizedRecord or dict objects.
        field_pairs : list[Tuple[str, str]]
            Pairs of field names to correlate, e.g. ``[("revenue", "profit")]``.

        Returns
        -------
        list[MinedPattern]
            One ``CORRELATION`` pattern per field pair.
        """
        if not records or not field_pairs:
            return []

        patterns: list[MinedPattern] = []

        for field_a, field_b in field_pairs:
            xs: list[float] = []
            ys: list[float] = []
            for rec in records:
                a = _get_numeric(rec, field_a)
                b = _get_numeric(rec, field_b)
                if a is not None and b is not None:
                    xs.append(a)
                    ys.append(b)

            if len(xs) < 3:
                patterns.append(
                    _make_pattern(
                        pattern_type=PatternType.CORRELATION,
                        pattern_name=f"Correlation: {field_a} vs {field_b}",
                        description=(
                            f"Insufficient paired data for correlation "
                            f"between '{field_a}' and '{field_b}' "
                            f"(only {len(xs)} valid pairs)."
                        ),
                        evidence_class=EvidenceClass.STATISTICAL_ASSOCIATION,
                        evidence_direction=EvidenceDirection.NEUTRAL,
                        confidence=0.0,
                        pattern_data={
                            "field_a": field_a,
                            "field_b": field_b,
                            "n_pairs": len(xs),
                            "error": "insufficient_data",
                        },
                    )
                )
                continue

            r = _pearson_r(xs, ys)
            desc, abs_r = _interpret_r(r)

            # CRITICAL: correlation is NEVER causation
            explanation = (
                f"{desc.capitalize()} between '{field_a}' and '{field_b}' "
                f"(r={r:.4f}, n={len(xs)} pairs). "
                f"Mean {field_a}={_mean(xs):.2f}±{_stdev(xs):.2f}, "
                f"Mean {field_b}={_mean(ys):.2f}±{_stdev(ys):.2f}. "
                f"**IMPORTANT**: This is a statistical association only — "
                f"correlation does NOT imply causation."
            )

            patterns.append(
                _make_pattern(
                    pattern_type=PatternType.CORRELATION,
                    pattern_name=f"Correlation: {field_a} vs {field_b}",
                    description=explanation,
                    evidence_class=EvidenceClass.STATISTICAL_ASSOCIATION,
                    evidence_direction=EvidenceDirection.NEUTRAL,
                    confidence=abs_r,
                    pattern_data={
                        "field_a": field_a,
                        "field_b": field_b,
                        "pearson_r": round(r, 4),
                        "abs_r": round(abs_r, 4),
                        "strength": desc,
                        "n_pairs": len(xs),
                        "mean_a": round(_mean(xs), 4),
                        "stdev_a": round(_stdev(xs), 4),
                        "mean_b": round(_mean(ys), 4),
                        "stdev_b": round(_stdev(ys), 4),
                        "causality_warning": (
                            "CORRELATION IS NOT CAUSATION. "
                            "EvidenceClass is STATISTICAL_ASSOCIATION."
                        ),
                    },
                )
            )

        return patterns

    # ------------------------------------------------------------------
    # mine_anomalies
    # ------------------------------------------------------------------

    def mine_anomalies(
        self,
        records: Sequence[Union[NormalizedRecord, dict]],
        field: str,
        threshold: Optional[float] = None,
    ) -> list[MinedPattern]:
        """Detect statistical outliers and anomalies using z-score.

        A z-score above *threshold* (default: ``self.anomaly_threshold``)
        is flagged as an **OUTLIER**.  Values more than 1.5× threshold
        are additionally flagged as **ANOMALY**.

        Parameters
        ----------
        records : list
            NormalizedRecord or dict objects.
        field : str
            Numeric field to examine.
        threshold : float | None
            Z-score threshold.  If None, uses ``self.anomaly_threshold``.

        Returns
        -------
        list[MinedPattern]
            Individual OUTLIER/ANOMALY patterns for each flagged value,
            plus an aggregate summary.
        """
        thresh = threshold if threshold is not None else self.anomaly_threshold
        thresh = max(0.5, thresh)

        if len(records) < 3:
            return []

        # Extract values with record identifiers
        entries: list[Tuple[Any, float, str]] = []  # (record, value, record_id)
        for rec in records:
            val = _get_numeric(rec, field)
            if val is not None:
                rid = _get_field(rec, "record_id") or _get_field(rec, "fact_id") or ""
                entries.append((rec, val, rid))

        if len(entries) < 3:
            return []

        values = [e[1] for e in entries]
        mu = _mean(values)
        sigma = _stdev(values, ddof=0)

        if sigma == 0.0:
            # No variance — nothing is anomalous
            return [
                _make_pattern(
                    pattern_type=PatternType.ANOMALY,
                    pattern_name=f"Anomaly check: {field}",
                    description=(
                        f"No variance in '{field}' (all {len(values)} values "
                        f"equal {mu:.4f}) — no anomalies possible."
                    ),
                    evidence_class=EvidenceClass.STATISTICAL_ASSOCIATION,
                    evidence_direction=EvidenceDirection.NEUTRAL,
                    confidence=1.0,
                    pattern_data={
                        "field": field,
                        "n": len(values),
                        "mean": mu,
                        "stdev": 0.0,
                        "outliers_found": 0,
                    },
                )
            ]

        patterns: list[MinedPattern] = []
        outlier_count = 0
        anomaly_count = 0
        anomaly_thresh = thresh * 1.5

        for rec, val, rid in entries:
            z = _z_score(val, mu, sigma)
            abs_z = abs(z)

            if abs_z < thresh:
                continue

            if abs_z >= anomaly_thresh:
                ptype = PatternType.ANOMALY
                anomaly_count += 1
                label = "ANOMALY"
                ec = EvidenceClass.STATISTICAL_ASSOCIATION
                conf = _clamp(min(1.0, abs_z / (anomaly_thresh * 2)))
            else:
                ptype = PatternType.OUTLIER
                outlier_count += 1
                label = "OUTLIER"
                ec = EvidenceClass.STATISTICAL_ASSOCIATION
                conf = _clamp(min(1.0, abs_z / (thresh * 2)))

            dir_sign = "above" if z > 0 else "below"

            patterns.append(
                _make_pattern(
                    pattern_type=ptype,
                    pattern_name=f"{label} in '{field}': {val:.4f}",
                    description=(
                        f"Value {val:.4f} is {abs_z:.2f} standard deviations "
                        f"{dir_sign} the mean ({mu:.4f} ± {sigma:.4f}) "
                        f"for field '{field}'.  Flagged as {label}."
                    ),
                    evidence_class=ec,
                    evidence_direction=EvidenceDirection.NEUTRAL,
                    confidence=conf,
                    entities_involved=[rid] if rid else [],
                    pattern_data={
                        "field": field,
                        "value": val,
                        "z_score": round(z, 4),
                        "abs_z": round(abs_z, 4),
                        "mean": round(mu, 4),
                        "stdev": round(sigma, 4),
                        "threshold": thresh,
                        "anomaly_threshold": anomaly_thresh,
                        "label": label,
                    },
                )
            )

        # Summary pattern
        total_flagged = outlier_count + anomaly_count
        if total_flagged == 0:
            summary_desc = (
                f"No outliers or anomalies detected in '{field}' "
                f"(n={len(values)}, μ={mu:.4f}, σ={sigma:.4f})."
            )
        else:
            summary_desc = (
                f"Field '{field}': {outlier_count} outlier(s) and "
                f"{anomaly_count} anomaly(ies) detected out of {len(values)} "
                f"values (μ={mu:.4f}, σ={sigma:.4f}, "
                f"outlier threshold z>{thresh}, anomaly threshold z>{anomaly_thresh:.1f})."
            )

        patterns.append(
            _make_pattern(
                pattern_type=PatternType.ANOMALY,
                pattern_name=f"Anomaly summary: {field}",
                description=summary_desc,
                evidence_class=EvidenceClass.STATISTICAL_ASSOCIATION,
                evidence_direction=EvidenceDirection.NEUTRAL,
                confidence=1.0,
                pattern_data={
                    "field": field,
                    "n": len(values),
                    "mean": round(mu, 4),
                    "stdev": round(sigma, 4),
                    "outliers_found": outlier_count,
                    "anomalies_found": anomaly_count,
                    "threshold": thresh,
                    "anomaly_threshold": anomaly_thresh,
                },
            )
        )

        return patterns

    # ------------------------------------------------------------------
    # mine_cooccurrence
    # ------------------------------------------------------------------

    def mine_cooccurrence(
        self,
        facts: Sequence[ExtractedFact],
        max_pairs: int = 50,
    ) -> list[MinedPattern]:
        """Identify entities that co-occur within the same source record.

        Two ``ExtractedFact`` objects "co-occur" when they share the same
        ``source_record_id``.  Returns the top *max_pairs* co-occurring
        entity pairs ranked by frequency.

        Parameters
        ----------
        facts : list[ExtractedFact]
            Extracted facts with ``source_record_id`` and ``entity_value``.
        max_pairs : int
            Maximum number of co-occurrence pairs to return (default 50).

        Returns
        -------
        list[MinedPattern]
            One ``CO_OCCURRENCE`` pattern per pair, plus a summary.
        """
        if len(facts) < 2:
            return []

        # Group facts by source_record_id
        groups: dict[str, list[ExtractedFact]] = defaultdict(list)
        for f in facts:
            rid = f.source_record_id or f.fact_id  # fallback to fact_id
            groups[rid].append(f)

        # Count co-occurrence pairs
        pair_counter: Counter = Counter()
        for rid, fact_list in groups.items():
            if len(fact_list) < 2:
                continue
            # Get unique entity values within this record
            values = list({f.entity_value.lower().strip() for f in fact_list if f.entity_value})
            for i in range(len(values)):
                for j in range(i + 1, len(values)):
                    pair = tuple(sorted([values[i], values[j]]))
                    pair_counter[pair] += 1

        if not pair_counter:
            return []

        # Filter by min_support
        top_pairs = [
            (pair, count)
            for pair, count in pair_counter.most_common(max_pairs)
            if count >= self.min_support
        ]

        if not top_pairs:
            return []

        patterns: list[MinedPattern] = []
        total_pairs = len(top_pairs)

        for rank, ((a, b), count) in enumerate(top_pairs, start=1):
            confidence = _clamp(count / max(1, len(groups)))
            patterns.append(
                _make_pattern(
                    pattern_type=PatternType.CO_OCCURRENCE,
                    pattern_name=f"Co-occurrence: {a} ↔ {b}",
                    description=(
                        f"'{a}' and '{b}' appear together in {count} record(s) "
                        f"({confidence:.1%} of records with at least 2 facts). "
                        f"Rank #{rank} of {total_pairs}."
                    ),
                    evidence_class=EvidenceClass.STATISTICAL_ASSOCIATION,
                    evidence_direction=EvidenceDirection.SUPPORTS,
                    confidence=confidence,
                    pattern_data={
                        "entity_a": a,
                        "entity_b": b,
                        "co_occurrence_count": count,
                        "rank": rank,
                        "total_pairs_found": total_pairs,
                    },
                )
            )

        # Summary
        patterns.append(
            _make_pattern(
                pattern_type=PatternType.CO_OCCURRENCE,
                pattern_name="Co-occurrence summary",
                description=(
                    f"Found {total_pairs} significant co-occurrence pairs "
                    f"across {len(groups)} source records "
                    f"(min support={self.min_support})."
                ),
                evidence_class=EvidenceClass.STATISTICAL_ASSOCIATION,
                evidence_direction=EvidenceDirection.NEUTRAL,
                confidence=0.9,
                pattern_data={
                    "total_pairs": total_pairs,
                    "total_records": len(groups),
                    "min_support": self.min_support,
                    "top_pairs": [
                        {"a": a, "b": b, "count": c} for (a, b), c in top_pairs[:20]
                    ],
                },
            )
        )

        return patterns

    # ------------------------------------------------------------------
    # mine_sequences
    # ------------------------------------------------------------------

    def mine_sequences(
        self,
        records: Sequence[Union[NormalizedRecord, dict]],
        order_field: str,
        group_field: str,
    ) -> list[MinedPattern]:
        """Detect ordered sequences of values within groups.

        Records are grouped by *group_field* and sorted by *order_field*.
        The engine reports the most common transitions (A → B) across groups.

        Parameters
        ----------
        records : list
            NormalizedRecord or dict objects.
        order_field : str
            Field used to sort records within each group (e.g. ``"timestamp"``).
        group_field : str
            Field used to group records (e.g. ``"session_id"``).

        Returns
        -------
        list[MinedPattern]
            ``SEQUENCE`` patterns for common transitions plus a summary.
        """
        if len(records) < 2:
            return []

        # Determine which field holds the "value" — prefer a common name
        value_candidates = ["entity_value", "value", "event", "action", "status", "state", "outcome"]
        value_field = None
        for cand in value_candidates:
            for rec in records[:3]:
                if _get_field(rec, cand) is not None:
                    value_field = cand
                    break
            if value_field:
                break

        if value_field is None:
            # Fall back to order_field itself
            value_field = order_field

        # Group and sort
        groups: dict[str, list[Any]] = defaultdict(list)
        for rec in records:
            gk = str(_get_field(rec, group_field) or "")
            ok = str(_get_field(rec, order_field) or "")
            v = str(_get_field(rec, value_field) or "")
            if gk and ok and v:
                groups[gk].append((ok, v))

        # Sort each group by order_field
        transition_counter: Counter = Counter()
        total_transitions = 0
        for gk, items in groups.items():
            items.sort(key=lambda x: x[0])
            for i in range(len(items) - 1):
                transition = (items[i][1], items[i + 1][1])
                transition_counter[transition] += 1
                total_transitions += 1

        if not transition_counter:
            return []

        top_transitions = [
            (t, c)
            for t, c in transition_counter.most_common(self.top_n)
            if c >= self.min_support
        ]

        if not top_transitions:
            return []

        patterns: list[MinedPattern] = []

        for rank, ((src, dst), count) in enumerate(top_transitions, start=1):
            confidence = _clamp(count / max(1, total_transitions))
            patterns.append(
                _make_pattern(
                    pattern_type=PatternType.SEQUENCE,
                    pattern_name=f"Sequence: {src} → {dst}",
                    description=(
                        f"Transition '{src}' → '{dst}' observed {count} times "
                        f"({confidence:.1%} of {total_transitions} transitions "
                        f"across {len(groups)} groups). Rank #{rank}."
                    ),
                    evidence_class=EvidenceClass.MODEL_INFERENCE,
                    evidence_direction=EvidenceDirection.NEUTRAL,
                    confidence=confidence,
                    pattern_data={
                        "from": src,
                        "to": dst,
                        "count": count,
                        "total_transitions": total_transitions,
                        "num_groups": len(groups),
                        "rank": rank,
                        "order_field": order_field,
                        "group_field": group_field,
                        "value_field": value_field,
                    },
                )
            )

        # Summary
        patterns.append(
            _make_pattern(
                pattern_type=PatternType.SEQUENCE,
                pattern_name=f"Sequence summary ({group_field})",
                description=(
                    f"Found {len(top_transitions)} significant transitions "
                    f"across {len(groups)} groups ({total_transitions} total "
                    f"transitions).  Sorted by '{order_field}' within each "
                    f"'{group_field}'."
                ),
                evidence_class=EvidenceClass.MODEL_INFERENCE,
                evidence_direction=EvidenceDirection.NEUTRAL,
                confidence=0.8,
                pattern_data={
                    "group_field": group_field,
                    "order_field": order_field,
                    "value_field": value_field,
                    "num_groups": len(groups),
                    "total_transitions": total_transitions,
                    "significant_transitions": len(top_transitions),
                    "top_transitions": [
                        {"from": s, "to": d, "count": c} for (s, d), c in top_transitions[:20]
                    ],
                },
            )
        )

        return patterns

    # ------------------------------------------------------------------
    # mine_emerging_themes
    # ------------------------------------------------------------------

    def mine_emerging_themes(
        self,
        facts_new: Sequence[ExtractedFact],
        facts_baseline: Sequence[ExtractedFact],
        field: str = "entity_value",
    ) -> list[MinedPattern]:
        """Detect themes that appear in *facts_new* but are absent (or rare)
        in *facts_baseline*.

        Parameters
        ----------
        facts_new : list[ExtractedFact]
            Recent / current-period facts.
        facts_baseline : list[ExtractedFact]
            Historical / baseline facts.
        field : str
            Field to compare (default ``"entity_value"``).

        Returns
        -------
        list[MinedPattern]
            ``EMERGING_THEME`` patterns for newly appearing values.
        """
        baseline_values: set[str] = {
            _get_entity_value(f, field)
            for f in facts_baseline
            if _get_entity_value(f, field)
        }

        new_counter: Counter = Counter()
        for f in facts_new:
            val = _get_entity_value(f, field)
            if val:
                new_counter[val] += 1

        emerging = [
            (val, count)
            for val, count in new_counter.most_common()
            if val not in baseline_values and count >= self.min_support
        ]

        if not emerging:
            return []

        patterns: list[MinedPattern] = []
        for rank, (theme, count) in enumerate(emerging[: self.top_n], start=1):
            confidence = _clamp(count / max(1, len(facts_new)))
            patterns.append(
                _make_pattern(
                    pattern_type=PatternType.EMERGING_THEME,
                    pattern_name=f"Emerging theme: {theme}",
                    description=(
                        f"'{theme}' appears {count} times in current data but was "
                        f"absent from the baseline ({len(facts_baseline)} records). "
                        f"Rank #{rank}."
                    ),
                    evidence_class=EvidenceClass.MODEL_INFERENCE,
                    evidence_direction=EvidenceDirection.SUPPORTS,
                    confidence=confidence,
                    pattern_data={
                        "theme": theme,
                        "current_count": count,
                        "baseline_count": 0,
                        "current_total": len(facts_new),
                        "baseline_total": len(facts_baseline),
                        "rank": rank,
                    },
                )
            )

        # Summary
        patterns.append(
            _make_pattern(
                pattern_type=PatternType.EMERGING_THEME,
                pattern_name="Emerging themes summary",
                description=(
                    f"Detected {len(emerging)} emerging themes from "
                    f"{len(facts_new)} current records vs {len(facts_baseline)} "
                    f"baseline records."
                ),
                evidence_class=EvidenceClass.MODEL_INFERENCE,
                evidence_direction=EvidenceDirection.NEUTRAL,
                confidence=0.8,
                pattern_data={
                    "emerging_count": len(emerging),
                    "current_total": len(facts_new),
                    "baseline_total": len(facts_baseline),
                    "themes": [{"theme": v, "count": c} for v, c in emerging[:20]],
                },
            )
        )

        return patterns

    # ------------------------------------------------------------------
    # mine_behavior_change
    # ------------------------------------------------------------------

    def mine_behavior_change(
        self,
        records: Sequence[Union[NormalizedRecord, dict]],
        field: str,
        date_field: str,
        split_point: Optional[str] = None,
    ) -> list[MinedPattern]:
        """Detect shifts in an established pattern by comparing distributions
        before and after a *split_point*.

        Uses a simple comparison of means (z-test heuristic) and reports
        whether the change is statistically notable.

        Parameters
        ----------
        records : list
            NormalizedRecord or dict objects.
        field : str
            Numeric field to analyze.
        date_field : str
            Sortable date field.
        split_point : str | None
            Value of *date_field* at which to split into before/after.
            If None, uses the median date.

        Returns
        -------
        list[MinedPattern]
            ``BEHAVIOR_CHANGE`` patterns.
        """
        if len(records) < 4:
            return []

        # Collect and sort
        entries: list[Tuple[str, float]] = []
        for rec in records:
            dv = str(_get_field(rec, date_field) or "")
            nv = _get_numeric(rec, field)
            if dv and nv is not None:
                entries.append((dv, nv))

        if len(entries) < 4:
            return []

        entries.sort(key=lambda x: x[0])

        # Determine split point
        if split_point is None:
            mid = len(entries) // 2
            split_point = entries[mid][0]

        before = [v for d, v in entries if d < split_point]
        after = [v for d, v in entries if d >= split_point]

        if len(before) < 2 or len(after) < 2:
            return []

        mu_before = _mean(before)
        mu_after = _mean(after)
        sigma_before = _stdev(before)
        sigma_after = _stdev(after)

        # Simplified z-test for difference in means
        pooled_se = math.sqrt(
            (sigma_before**2 / len(before)) + (sigma_after**2 / len(after))
        )
        z_diff = abs(mu_after - mu_before) / pooled_se if pooled_se > 0 else 0.0

        change_pct = (
            ((mu_after - mu_before) / abs(mu_before)) * 100
            if mu_before != 0
            else 0.0
        )

        direction = "increase" if mu_after > mu_before else "decrease"
        confidence = _clamp(min(1.0, z_diff / 3.0))  # z=3 → very confident

        patterns: list[MinedPattern] = []

        patterns.append(
            _make_pattern(
                pattern_type=PatternType.BEHAVIOR_CHANGE,
                pattern_name=f"Behavior change in '{field}' at {split_point}",
                description=(
                    f"'{field}' shows a {direction} of {abs(change_pct):.1f}% "
                    f"after {split_point}: mean {mu_before:.2f} → {mu_after:.2f} "
                    f"(z={z_diff:.2f}).  Before: n={len(before)}, "
                    f"σ={sigma_before:.2f}.  After: n={len(after)}, "
                    f"σ={sigma_after:.2f}."
                ),
                evidence_class=EvidenceClass.STATISTICAL_ASSOCIATION,
                evidence_direction=EvidenceDirection.NEUTRAL,
                confidence=confidence,
                statistical_significance=min(0.99, max(0.01, 1.0 - confidence)),
                pattern_data={
                    "field": field,
                    "date_field": date_field,
                    "split_point": split_point,
                    "direction": direction,
                    "change_pct": round(change_pct, 2),
                    "mean_before": round(mu_before, 4),
                    "mean_after": round(mu_after, 4),
                    "stdev_before": round(sigma_before, 4),
                    "stdev_after": round(sigma_after, 4),
                    "n_before": len(before),
                    "n_after": len(after),
                    "z_diff": round(z_diff, 4),
                },
            )
        )

        return patterns

    # ------------------------------------------------------------------
    # mine_cause_outcome
    # ------------------------------------------------------------------

    def mine_cause_outcome(
        self,
        facts: Sequence[ExtractedFact],
        cause_field: str = "entity_value",
        outcome_field: str = "entity_value",
        cause_entity_type: Optional[str] = None,
        outcome_entity_type: Optional[str] = None,
    ) -> list[MinedPattern]:
        """Identify repeated cause → outcome chains from extracted facts.

        Groups facts that share a ``source_record_id`` and looks for pairs
        where one fact's entity type matches ``cause_entity_type`` and another
        matches ``outcome_entity_type``.

        **CRITICAL**: These are associational, not causal.  The
        ``EvidenceClass`` is ``STATISTICAL_ASSOCIATION`` unless the caller
        upgrades it with independent causal evidence.

        Parameters
        ----------
        facts : list[ExtractedFact]
            Extracted facts.
        cause_field : str
            Field for the cause value (default ``"entity_value"``).
        outcome_field : str
            Field for the outcome value (default ``"entity_value"``).
        cause_entity_type : str | None
            Filter cause facts to this ``EntityType`` value.
        outcome_entity_type : str | None
            Filter outcome facts to this ``EntityType`` value.

        Returns
        -------
        list[MinedPattern]
            ``REPEATED_CAUSE`` and ``REPEATED_OUTCOME`` patterns.
        """
        if len(facts) < 2:
            return []

        # Group by source_record_id
        groups: dict[str, list[ExtractedFact]] = defaultdict(list)
        for f in facts:
            rid = f.source_record_id or f.fact_id
            groups[rid].append(f)

        cause_counter: Counter = Counter()
        outcome_counter: Counter = Counter()
        chain_counter: Counter = Counter()

        for rid, flist in groups.items():
            # Identify causes and outcomes within this record
            causes: list[str] = []
            outcomes: list[str] = []
            for f in flist:
                et = f.entity_type.value if hasattr(f.entity_type, 'value') else str(f.entity_type)
                val = _get_field(f, cause_field) if cause_field == outcome_field else (
                    _get_field(f, cause_field) if cause_field else f.entity_value
                )
                if val:
                    val = str(val).strip().lower()
                    if cause_entity_type is None or et == cause_entity_type:
                        causes.append(val)
                        cause_counter[val] += 1
                    if outcome_entity_type is None or et == outcome_entity_type:
                        outcomes.append(val)
                        outcome_counter[val] += 1

            # Record chains
            for c in causes:
                for o in outcomes:
                    chain_counter[(c, o)] += 1

        patterns: list[MinedPattern] = []

        # Top repeated causes
        top_causes = cause_counter.most_common(self.top_n)
        for rank, (cause, count) in enumerate(top_causes, start=1):
            if count < self.min_support:
                continue
            confidence = _clamp(count / max(1, len(facts)))
            patterns.append(
                _make_pattern(
                    pattern_type=PatternType.REPEATED_CAUSE,
                    pattern_name=f"Repeated cause: {cause}",
                    description=(
                        f"'{cause}' appears as a potential cause in {count} "
                        f"records ({confidence:.1%}).  Rank #{rank}."
                    ),
                    evidence_class=EvidenceClass.STATISTICAL_ASSOCIATION,
                    evidence_direction=EvidenceDirection.SUPPORTS,
                    confidence=confidence,
                    pattern_data={
                        "cause": cause,
                        "count": count,
                        "rank": rank,
                        "causality_warning": (
                            "ASSOCIATION ONLY — not proven causation."
                        ),
                    },
                )
            )

        # Top repeated outcomes
        top_outcomes = outcome_counter.most_common(self.top_n)
        for rank, (outcome, count) in enumerate(top_outcomes, start=1):
            if count < self.min_support:
                continue
            confidence = _clamp(count / max(1, len(facts)))
            patterns.append(
                _make_pattern(
                    pattern_type=PatternType.REPEATED_OUTCOME,
                    pattern_name=f"Repeated outcome: {outcome}",
                    description=(
                        f"'{outcome}' appears as a potential outcome in {count} "
                        f"records ({confidence:.1%}).  Rank #{rank}."
                    ),
                    evidence_class=EvidenceClass.STATISTICAL_ASSOCIATION,
                    evidence_direction=EvidenceDirection.SUPPORTS,
                    confidence=confidence,
                    pattern_data={
                        "outcome": outcome,
                        "count": count,
                        "rank": rank,
                        "causality_warning": (
                            "ASSOCIATION ONLY — not proven causation."
                        ),
                    },
                )
            )

        # Top cause→outcome chains
        top_chains = [
            (pair, count) for pair, count in chain_counter.most_common(self.top_n)
            if count >= self.min_support
        ]
        for rank, ((cause, outcome), count) in enumerate(top_chains, start=1):
            confidence = _clamp(count / max(1, len(groups)))
            patterns.append(
                _make_pattern(
                    pattern_type=PatternType.REPEATED_CAUSE,
                    pattern_name=f"Cause-effect chain: {cause} → {outcome}",
                    description=(
                        f"'{cause}' → '{outcome}' observed in {count} record(s) "
                        f"({confidence:.1%} of records).  "
                        f"**IMPORTANT**: Associational only — not proven causal chain."
                    ),
                    evidence_class=EvidenceClass.STATISTICAL_ASSOCIATION,
                    evidence_direction=EvidenceDirection.SUPPORTS,
                    confidence=confidence,
                    pattern_data={
                        "cause": cause,
                        "outcome": outcome,
                        "co_occurrence_count": count,
                        "rank": rank,
                        "causality_warning": (
                            "ASSOCIATION ONLY — not proven causation."
                        ),
                    },
                )
            )

        return patterns

    # ------------------------------------------------------------------
    # mine_clusters (simple similarity-based grouping)
    # ------------------------------------------------------------------

    def mine_clusters(
        self,
        records: Sequence[Union[NormalizedRecord, dict]],
        fields: Sequence[str],
        max_clusters: int = 10,
    ) -> list[MinedPattern]:
        """Group records into clusters based on normalized field similarity.

        Uses a simple Jaccard-like similarity on the string values of
        *fields*.  Not a full clustering algorithm — designed for small-to-
        medium datasets and quick exploratory analysis.

        Parameters
        ----------
        records : list
            NormalizedRecord or dict objects.
        fields : list[str]
            Fields used for similarity comparison.
        max_clusters : int
            Maximum number of clusters to report.

        Returns
        -------
        list[MinedPattern]
            ``CLUSTER`` patterns.
        """
        if len(records) < 2 or not fields:
            return []

        # Build fingerprint for each record
        fingerprints: list[Tuple[str, Any]] = []
        for rec in records:
            parts: list[str] = []
            for f in fields:
                val = str(_get_field(rec, f) or "")
                if val:
                    parts.append(val.lower().strip()[:100])
            fp = "|".join(parts)
            if fp:
                fingerprints.append((fp, rec))

        if len(fingerprints) < 2:
            return []

        # Crude leader-based clustering
        clusters: dict[int, list[Any]] = {}
        leaders: list[str] = []

        for fp, rec in fingerprints:
            assigned = False
            for ci, leader in enumerate(leaders):
                sim = self._jaccard_sim(fp, leader)
                if sim > 0.5:
                    clusters[ci].append(rec)
                    assigned = True
                    break
            if not assigned and len(leaders) < max_clusters:
                ci = len(leaders)
                leaders.append(fp)
                clusters[ci] = [rec]

        patterns: list[MinedPattern] = []

        for ci, leader in enumerate(leaders):
            members = clusters.get(ci, [])
            if len(members) < self.min_support:
                continue
            pattern_name = f"Cluster {ci + 1}: {len(members)} records"
            sample = leader[:80]
            patterns.append(
                _make_pattern(
                    pattern_type=PatternType.CLUSTER,
                    pattern_name=pattern_name,
                    description=(
                        f"Cluster #{ci + 1} contains {len(members)} records "
                        f"with similar values across fields {fields}. "
                        f"Representative: '{sample}...'"
                    ),
                    evidence_class=EvidenceClass.MODEL_INFERENCE,
                    evidence_direction=EvidenceDirection.NEUTRAL,
                    confidence=_clamp(len(members) / max(1, len(records))),
                    pattern_data={
                        "cluster_id": ci + 1,
                        "size": len(members),
                        "representative": sample,
                        "fields": fields,
                        "total_records": len(records),
                    },
                )
            )

        # Summary
        patterns.append(
            _make_pattern(
                pattern_type=PatternType.CLUSTER,
                pattern_name="Cluster summary",
                description=(
                    f"Formed {len(leaders)} cluster(s) from {len(records)} "
                    f"records across fields {fields}."
                ),
                evidence_class=EvidenceClass.MODEL_INFERENCE,
                evidence_direction=EvidenceDirection.NEUTRAL,
                confidence=0.7,
                pattern_data={
                    "num_clusters": len(leaders),
                    "total_records": len(records),
                    "fields": fields,
                    "cluster_sizes": [
                        {"cluster": ci + 1, "size": len(clusters.get(ci, []))}
                        for ci in range(len(leaders))
                    ],
                },
            )
        )

        return patterns

    @staticmethod
    def _jaccard_sim(a: str, b: str) -> float:
        """Simple token-level Jaccard similarity."""
        set_a = set(a.split("|"))
        set_b = set(b.split("|"))
        if not set_a or not set_b:
            return 0.0
        intersection = set_a & set_b
        union = set_a | set_b
        return len(intersection) / len(union) if union else 0.0

    # ------------------------------------------------------------------
    # mine_all — convenient full pass
    # ------------------------------------------------------------------

    def mine_all(
        self,
        facts: Optional[list[ExtractedFact]] = None,
        records: Optional[list[Union[NormalizedRecord, dict]]] = None,
        config: Optional[dict] = None,
    ) -> list[MinedPattern]:
        """Run all applicable mining methods on the provided data.

        Parameters
        ----------
        facts : list[ExtractedFact] | None
            Extracted facts for frequency, co-occurrence, cause/outcome, and
            emerging-theme analysis.
        records : list[NormalizedRecord | dict] | None
            Normalized records for temporal, correlation, anomaly, sequence,
            cluster, and behavior-change analysis.
        config : dict | None
            Configuration overrides.  Recognised keys:
            - ``frequency_field`` (str, default ``"entity_value"``)
            - ``temporal_date_field`` (str, default ``"date"``)
            - ``temporal_value_field`` (str, default ``"value"``)
            - ``correlation_pairs`` (list[tuple], default [])
            - ``anomaly_field`` (str, default ``"value"``)
            - ``anomaly_threshold`` (float, overrides engine default)
            - ``sequence_order_field`` (str, default ``"timestamp"``)
            - ``sequence_group_field`` (str, default ``"session_id"``)
            - ``cluster_fields`` (list[str], default [])
            - ``behavior_field`` (str, default ``"value"``)
            - ``behavior_date_field`` (str, default ``"date"``)
            - ``baseline_facts`` (list[ExtractedFact], for emerging themes)
            - ``cause_entity_type`` (str | None)
            - ``outcome_entity_type`` (str | None)
            - ``tenant_id`` (str)
            - ``job_id`` (str)

        Returns
        -------
        list[MinedPattern]
            Concatenated results of all applicable miners.
        """
        cfg = config or {}
        facts = facts or []
        records = records or []
        tenant_id = str(cfg.get("tenant_id", ""))
        job_id = str(cfg.get("job_id", ""))

        results: list[MinedPattern] = []

        # --- Frequency ---
        if facts:
            freq_field = cfg.get("frequency_field", "entity_value")
            results.extend(self.mine_frequency(facts, field=freq_field))

        # --- Temporal ---
        if records:
            t_date = cfg.get("temporal_date_field", "date")
            t_val = cfg.get("temporal_value_field", "value")
            if t_date and t_val:
                results.extend(self.mine_temporal(records, t_date, t_val))

        # --- Correlations ---
        if records:
            corr_pairs = cfg.get("correlation_pairs", [])
            if corr_pairs:
                results.extend(self.mine_correlations(records, corr_pairs))

        # --- Anomalies ---
        if records:
            anom_field = cfg.get("anomaly_field", "value")
            anom_thresh = cfg.get("anomaly_threshold", None)
            if anom_field:
                results.extend(self.mine_anomalies(records, anom_field, anom_thresh))

        # --- Co-occurrence ---
        if facts:
            max_pairs = cfg.get("cooccurrence_max_pairs", 50)
            results.extend(self.mine_cooccurrence(facts, max_pairs=max_pairs))

        # --- Sequences ---
        if records:
            seq_order = cfg.get("sequence_order_field", "timestamp")
            seq_group = cfg.get("sequence_group_field", "session_id")
            if seq_order and seq_group:
                results.extend(self.mine_sequences(records, seq_order, seq_group))

        # --- Clusters ---
        if records:
            cluster_fields = cfg.get("cluster_fields", [])
            if cluster_fields:
                max_cl = cfg.get("cluster_max_clusters", 10)
                results.extend(self.mine_clusters(records, cluster_fields, max_cl))

        # --- Emerging themes ---
        baseline = cfg.get("baseline_facts", None)
        if facts and baseline:
            ef = cfg.get("frequency_field", "entity_value")
            results.extend(self.mine_emerging_themes(facts, baseline, field=ef))

        # --- Behavior change ---
        if records:
            bh_field = cfg.get("behavior_field", "value")
            bh_date = cfg.get("behavior_date_field", "date")
            bh_split = cfg.get("behavior_split_point", None)
            if bh_field and bh_date:
                results.extend(self.mine_behavior_change(records, bh_field, bh_date, bh_split))

        # --- Cause / outcome ---
        if facts:
            cause_et = cfg.get("cause_entity_type", None)
            outcome_et = cfg.get("outcome_entity_type", None)
            results.extend(
                self.mine_cause_outcome(
                    facts,
                    cause_entity_type=cause_et,
                    outcome_entity_type=outcome_et,
                )
            )

        # --- Stamp tenant / job ---
        for p in results:
            if not p.tenant_id and tenant_id:
                p.tenant_id = tenant_id
            if not p.source_job_id and job_id:
                p.source_job_id = job_id

        return results


# ═══════════════════════════════════════════════════════════════════════
# Module-level convenience function
# ═══════════════════════════════════════════════════════════════════════


def mine_patterns(
    facts: Optional[list[ExtractedFact]] = None,
    records: Optional[list[Union[NormalizedRecord, dict]]] = None,
    config: Optional[dict] = None,
    *,
    min_support: int = 2,
    anomaly_threshold: float = 2.0,
    top_n: int = 10,
) -> list[MinedPattern]:
    """One-shot pattern mining with a default ``PatternMiningEngine``.

    Equivalent to::

        engine = PatternMiningEngine(min_support, anomaly_threshold, top_n)
        return engine.mine_all(facts, records, config)
    """
    engine = PatternMiningEngine(
        min_support=min_support,
        anomaly_threshold=anomaly_threshold,
        top_n=top_n,
    )
    return engine.mine_all(facts=facts, records=records, config=config)
