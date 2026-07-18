"""
Entity Resolution Engine — Section 3.5.

Determines when multiple records refer to the same real-world entity via
exact, normalized, fuzzy, alias, identifier, and contextual matching.

Merge decisions follow a confidence-threshold policy:
  - confidence >= 0.9 : AUTO_MERGED
  - 0.7 <= confidence < 0.9 : FLAGGED_FOR_REVIEW
  - confidence < 0.7 : KEPT_SEPARATE

Every merge is reversible: pre-merge entity data is stored in
``EntityMergeRecord.reversible_merge_data`` so that ``unmerge()`` can
restore the original resolved entities.

Usage::

    from synthera.enterprise.mining.entity_resolution import EntityResolutionEngine
    from synthera.enterprise.mining.mining_types import ExtractedFact

    engine = EntityResolutionEngine(tenant_id="t-1")
    resolved = engine.resolve(facts)
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
from collections import defaultdict
from copy import deepcopy
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional
from uuid import uuid4

from synthera.enterprise.mining.mining_types import (
    EntityMergeRecord,
    EntityType,
    ExtractedFact,
    MatchMethod,
    MergeDecision,
    ResolvedEntity,
)

# ═══════════════════════════════════════════════════════════════════
# String Utility: Levenshtein Distance (no external libraries)
# ═══════════════════════════════════════════════════════════════════


def levenshtein_distance(s1: str, s2: str) -> int:
    """Compute the Levenshtein (edit) distance between two strings.

    Uses the classic dynamic-programming algorithm with two-row
    memory optimisation — O(m·n) time, O(min(m,n)) space.

    Args:
        s1: First string.
        s2: Second string.

    Returns:
        Integer edit distance (insertions, deletions, substitutions).
    """
    if s1 == s2:
        return 0
    # Ensure s1 is the shorter string to minimise the row size.
    if len(s1) > len(s2):
        s1, s2 = s2, s1

    m, n = len(s1), len(s2)
    prev = list(range(m + 1))
    curr = [0] * (m + 1)

    for j in range(1, n + 1):
        curr[0] = j
        for i in range(1, m + 1):
            cost = 0 if s1[i - 1] == s2[j - 1] else 1
            curr[i] = min(
                curr[i - 1] + 1,       # insertion
                prev[i] + 1,           # deletion
                prev[i - 1] + cost,    # substitution
            )
        prev, curr = curr, prev

    return prev[m]


def levenshtein_similarity(s1: str, s2: str) -> float:
    """Normalised Levenshtein similarity in [0.0, 1.0].

    Returns 1.0 when strings are identical, approaching 0.0 as they
    diverge relative to the length of the longer string.

    Args:
        s1: First string.
        s2: Second string.

    Returns:
        Float similarity score in [0.0, 1.0].
    """
    if s1 == s2:
        return 1.0
    max_len = max(len(s1), len(s2))
    if max_len == 0:
        return 1.0
    dist = levenshtein_distance(s1, s2)
    return 1.0 - (dist / max_len)


# ═══════════════════════════════════════════════════════════════════
# String Utility: Jaro-Winkler Similarity (no external libraries)
# ═══════════════════════════════════════════════════════════════════


def jaro_similarity(s1: str, s2: str) -> float:
    """Compute Jaro similarity between two strings.

    Args:
        s1: First string.
        s2: Second string.

    Returns:
        Float similarity in [0.0, 1.0].
    """
    if s1 == s2:
        return 1.0

    len1, len2 = len(s1), len(s2)
    if len1 == 0 or len2 == 0:
        return 0.0

    # Matching window: floor(max(len1, len2) / 2) - 1
    match_distance = max(len1, len2) // 2 - 1
    if match_distance < 0:
        match_distance = 0

    s1_matches = [False] * len1
    s2_matches = [False] * len2

    matches = 0
    for i in range(len1):
        start = max(0, i - match_distance)
        end = min(i + match_distance + 1, len2)
        for j in range(start, end):
            if not s2_matches[j] and s1[i] == s2[j]:
                s1_matches[i] = True
                s2_matches[j] = True
                matches += 1
                break

    if matches == 0:
        return 0.0

    # Count transpositions
    transpositions = 0
    k = 0
    for i in range(len1):
        if s1_matches[i]:
            while not s2_matches[k]:
                k += 1
            if s1[i] != s2[k]:
                transpositions += 1
            k += 1

    transpositions //= 2

    return (
        matches / len1
        + matches / len2
        + (matches - transpositions) / matches
    ) / 3.0


def jaro_winkler_similarity(s1: str, s2: str, scaling: float = 0.1) -> float:
    """Compute Jaro-Winkler similarity between two strings.

    Boosts the Jaro score when the strings share a common prefix.

    Args:
        s1: First string.
        s2: Second string.
        scaling: Prefix scaling factor (default 0.1, max boost 0.25).

    Returns:
        Float similarity in [0.0, 1.0].
    """
    jaro = jaro_similarity(s1, s2)
    if jaro < 0.7:
        return jaro

    # Common prefix length (capped at 4)
    prefix_len = 0
    for c1, c2 in zip(s1, s2):
        if c1 == c2:
            prefix_len += 1
        else:
            break
    prefix_len = min(prefix_len, 4)

    return jaro + (prefix_len * scaling * (1.0 - jaro))


# ═══════════════════════════════════════════════════════════════════
# String Normalization
# ═══════════════════════════════════════════════════════════════════

_PUNCTUATION_RE = re.compile(r"[^\w\s]")
_MULTISPACE_RE = re.compile(r"\s+")


def normalize_string(value: str) -> str:
    """Normalize a string for comparison.

    Steps:
    1. Unicode NFKD normalisation (decompose accented chars).
    2. Convert to lowercase.
    3. Strip leading/trailing whitespace.
    4. Remove punctuation.
    5. Collapse multiple whitespace characters into a single space.

    Args:
        value: Raw input string.

    Returns:
        Normalized, comparison-ready string.
    """
    if not value:
        return ""
    value = unicodedata.normalize("NFKD", value)
    value = value.casefold()
    value = value.strip()
    value = _PUNCTUATION_RE.sub(" ", value)
    value = _MULTISPACE_RE.sub(" ", value)
    return value.strip()


# ═══════════════════════════════════════════════════════════════════
# Internal helper: match-scoring pair
# ═══════════════════════════════════════════════════════════════════


@dataclass
class _MatchCandidate:
    """Lightweight container for a match result during resolution."""

    entity: ResolvedEntity
    score: float
    method: MatchMethod


# ═══════════════════════════════════════════════════════════════════
# Entity Resolution Engine
# ═══════════════════════════════════════════════════════════════════


class EntityResolutionEngine:
    """Core entity resolution engine.

    Groups :class:`ExtractedFact` objects into :class:`ResolvedEntity`
    instances, identifies duplicates across multiple matching strategies,
    and applies a confidence-threshold policy for automated or flagged
    merging — always preserving the data required for reversal.

    Parameters:
        tenant_id:
            Tenant identifier used for all generated entities and merge
            records.
        job_id:
            Optional job identifier to associate with merge decisions.
        aliases:
            Dictionary mapping canonical entity names to lists of known
            aliases.  When performing alias-based matching an entity
            value found as a key or value in this dictionary will be
            matched to every entity under the same canonical umbrella.
        identifiers:
            Dictionary mapping identifier keys (e.g. ``"tax_id"``,
            ``"DUNS"``) to lists of entity names that share the same
            identifier value.  Used for identifier-based matching.
        fuzzy_threshold:
            Minimum similarity score (Levenshtein or Jaro-Winkler)
            below which a fuzzy match is discarded (default 0.85).
        contextual_weight:
            Weight assigned to contextual similarity in the combined
            scoring for contextual matching (default 0.3).
    """

    # ── Confidence thresholds ─────────────────────────────────────
    AUTO_MERGE_THRESHOLD: float = 0.9
    FLAG_THRESHOLD: float = 0.7

    def __init__(
        self,
        tenant_id: str = "",
        job_id: str = "",
        aliases: dict[str, list[str]] | None = None,
        identifiers: dict[str, dict[str, list[str]]] | None = None,
        fuzzy_threshold: float = 0.85,
        contextual_weight: float = 0.3,
    ) -> None:
        self.tenant_id = tenant_id
        self.job_id = job_id
        self.aliases: dict[str, list[str]] = aliases or {}
        self.identifiers: dict[str, dict[str, list[str]]] = identifiers or {}
        self.fuzzy_threshold = fuzzy_threshold
        self.contextual_weight = contextual_weight

        # Internal registries for unmerge support
        self._entity_registry: dict[str, ResolvedEntity] = {}
        self._merge_registry: dict[str, EntityMergeRecord] = {}

        # Build a reverse alias index: alias → canonical
        self._alias_to_canonical: dict[str, str] = {}
        for canonical, alias_list in self.aliases.items():
            norm_canonical = normalize_string(canonical)
            self._alias_to_canonical[norm_canonical] = canonical
            for alias in alias_list:
                self._alias_to_canonical[normalize_string(alias)] = canonical

        # Build an identifier → entities index
        self._id_index: dict[tuple[str, str], set[str]] = defaultdict(set)
        # key = (identifier_type, identifier_value), value = set of canonical entity_names
        for id_type, mapping in self.identifiers.items():
            for id_value, entity_names in mapping.items():
                for name in entity_names:
                    self._id_index[(id_type, id_value)].add(name)

    # ───────────────────────────────────────────────────────────────
    # Public API
    # ───────────────────────────────────────────────────────────────

    def resolve(self, facts: list[ExtractedFact]) -> list[ResolvedEntity]:
        """Resolve a list of extracted facts into consolidated entities.

        Workflow:
        1. Seed one :class:`ResolvedEntity` per fact.
        2. For each entity, search for matches among existing entities.
        3. Apply auto-merge (>={}), flag-for-review, or keep-separate
           rules.
        4. Return the final list of resolved entities.

        Args:
            facts: Extracted facts to resolve.

        Returns:
            List of resolved (possibly merged) entities.
        """.format(
            self.AUTO_MERGE_THRESHOLD
        )

        if not facts:
            return []

        # Seed entities from facts
        initial_entities = self._seed_entities(facts)
        for ent in initial_entities:
            self._entity_registry[ent.entity_id] = ent

        # Progressive clustering via transitive merging
        resolved = self._cluster_entities(initial_entities)

        return resolved

    def find_matches(
        self, entity: ResolvedEntity, candidates: list[ResolvedEntity]
    ) -> list[tuple[float, MatchMethod]]:
        """Find all candidate entities that match *entity*.

        Compares *entity* against every entry in *candidates* using all
        available matching strategies.  Returns a list of ``(score,
        method)`` tuples sorted by descending score, including only
        those that meet the minimum fuzzy threshold (for fuzzy methods)
        or a positive match for exact/normalised/alias/identifier
        methods.

        Args:
            entity: The reference entity to match against.
            candidates: Pool of candidate entities.

        Returns:
            Sorted list of ``(score, MatchMethod)`` tuples.
        """
        results: list[tuple[float, MatchMethod]] = []

        for candidate in candidates:
            if candidate.entity_id == entity.entity_id:
                continue
            score, method = self._score_pair(entity, candidate)
            if method == MatchMethod.FUZZY and score < self.fuzzy_threshold:
                continue
            if method == MatchMethod.CONTEXTUAL and score < self.FLAG_THRESHOLD:
                continue
            if score > 0:
                results.append((score, method))

        # Sort by score descending, then by method priority
        _method_order = {
            MatchMethod.EXACT: 0,
            MatchMethod.IDENTIFIER: 1,
            MatchMethod.ALIAS: 2,
            MatchMethod.NORMALIZED: 3,
            MatchMethod.FUZZY: 4,
            MatchMethod.CONTEXTUAL: 5,
        }
        results.sort(key=lambda x: (-x[0], _method_order.get(x[1], 99)))
        return results

    def merge(
        self,
        entities: list[ResolvedEntity],
        method: MatchMethod,
        confidence: float,
    ) -> EntityMergeRecord:
        """Merge multiple resolved entities into one canonical entity.

        The first entity in *entities* becomes the canonical survivor;
        all subsequent entities are merged into it.  Pre-merge state is
        serialised into ``reversible_merge_data`` so that :meth:`unmerge`
        can fully restore the original entities.

        Args:
            entities: Two or more :class:`ResolvedEntity` instances to
                merge.
            method: The matching method that triggered the merge.
            confidence: Overall confidence of the merge decision.

        Returns:
            An :class:`EntityMergeRecord` describing the merge.

        Raises:
            ValueError: If fewer than 2 entities are supplied.
        """
        if len(entities) < 2:
            raise ValueError(
                "At least 2 entities are required for a merge; "
                f"received {len(entities)}."
            )

        canonical = entities[0]
        merged_from = [e.canonical_name for e in entities[1:]]
        merged_from_ids = [e.entity_id for e in entities[1:]]

        # Snapshot pre-merge state for complete reversibility
        reversible_data: dict = {
            "canonical_pre_merge": canonical.to_dict(),
            "merged_pre_merge": [e.to_dict() for e in entities[1:]],
        }

        # Determine decision from confidence
        decision = self._decide_merge(confidence)

        record = EntityMergeRecord(
            merge_id=str(uuid4()),
            canonical_entity=canonical.canonical_name,
            merged_from=merged_from,
            match_method=method,
            confidence=confidence,
            merge_decision=decision,
            reviewer="auto",
            tenant_id=self.tenant_id,
            job_id=self.job_id,
            merged_at=datetime.now(timezone.utc).isoformat(),
            reversible_merge_data=reversible_data,
        )
        record.compute_audit_hash()

        # Apply merge to the canonical entity in-memory
        for src in entities[1:]:
            canonical.aliases.extend(src.aliases)
            canonical.identifiers.update(src.identifiers)
            canonical.source_facts.extend(src.source_facts)
            canonical.merge_history.append(record)
            canonical.confidence = max(canonical.confidence, confidence)
            canonical.version += 1

            # Remove merged entity from registry
            self._entity_registry.pop(src.entity_id, None)

        canonical.aliases = list(dict.fromkeys(canonical.aliases))  # dedup, order-preserving
        canonical.source_facts = list(dict.fromkeys(canonical.source_facts))

        # Store the record
        self._merge_registry[record.merge_id] = record
        self._entity_registry[canonical.entity_id] = canonical

        return record

    def unmerge(self, merge_record: EntityMergeRecord) -> list[ResolvedEntity]:
        """Reverse a previous merge, restoring the original entities.

        Reads ``reversible_merge_data`` from *merge_record* and
        reconstructs the pre-merge :class:`ResolvedEntity` instances.
        The canonical entity is also restored to its pre-merge state.

        Args:
            merge_record: The merge record to reverse.

        Returns:
            The full list of restored :class:`ResolvedEntity` instances
            (canonical first, followed by the previously merged entities).

        Raises:
            ValueError: If ``reversible_merge_data`` is missing or
                incomplete.
        """
        rev = merge_record.reversible_merge_data
        if not rev:
            raise ValueError("Merge record has no reversible_merge_data; cannot unmerge.")

        canonical_data = rev.get("canonical_pre_merge")
        merged_data_list = rev.get("merged_pre_merge", [])

        if not canonical_data:
            raise ValueError("reversible_merge_data missing canonical_pre_merge.")

        # Restore the canonical entity to its pre-merge state
        canonical = self._entity_from_dict(canonical_data)

        # Restore each previously merged entity
        restored: list[ResolvedEntity] = [canonical]
        for data in merged_data_list:
            ent = self._entity_from_dict(data)
            restored.append(ent)
            self._entity_registry[ent.entity_id] = ent

        self._entity_registry[canonical.entity_id] = canonical

        # Remove the merge record
        self._merge_registry.pop(merge_record.merge_id, None)

        return restored

    def compute_similarity(self, a: ResolvedEntity, b: ResolvedEntity) -> float:
        """Compute a combined similarity score between two entities.

        Uses the best available matching method:
        1. Exact match → 1.0
        2. Normalised match → 1.0
        3. Identifier match → 1.0
        4. Alias match → 1.0
        5. Fuzzy match → Levenshtein similarity
        6. Contextual → weighted average of name + context similarity

        Args:
            a: First entity.
            b: Second entity.

        Returns:
            Float similarity score in [0.0, 1.0].
        """
        score, _ = self._score_pair(a, b)
        return score

    # ───────────────────────────────────────────────────────────────
    # Internal: Entity seeding
    # ───────────────────────────────────────────────────────────────

    def _seed_entities(self, facts: list[ExtractedFact]) -> list[ResolvedEntity]:
        """Create initial ResolvedEntity objects from facts.

        Facts with identical (normalised) entity values and entity types
        are grouped into the same seed entity.
        """
        # Group by (normalised entity_value, entity_type)
        groups: dict[tuple[str, EntityType], list[ExtractedFact]] = defaultdict(list)
        for fact in facts:
            key = (normalize_string(fact.entity_value), fact.entity_type)
            groups[key].append(fact)

        entities: list[ResolvedEntity] = []
        for (norm_value, etype), group_facts in groups.items():
            # Use the highest-confidence fact's value as canonical name
            best_fact = max(group_facts, key=lambda f: f.confidence_score)
            entity = ResolvedEntity(
                entity_id=str(uuid4()),
                canonical_name=best_fact.entity_value,
                entity_type=etype,
                aliases=[],
                identifiers={},
                source_facts=[f.fact_id for f in group_facts],
                merge_history=[],
                confidence=best_fact.confidence_score,
                tenant_id=self.tenant_id,
                resolved_at=datetime.now(timezone.utc).isoformat(),
                version=1,
            )
            # Collect identifiers from facts' metadata
            for fact in group_facts:
                for key, val in fact.metadata.items():
                    if key in ("tax_id", "DUNS", "ssn", "registration_number", "external_id"):
                        entity.identifiers[key] = str(val)

            entities.append(entity)

        return entities

    # ───────────────────────────────────────────────────────────────
    # Internal: Clustering
    # ───────────────────────────────────────────────────────────────

    def _cluster_entities(
        self, entities: list[ResolvedEntity]
    ) -> list[ResolvedEntity]:
        """Progressive clustering: iteratively find best matches and merge.

        Uses a greedy approach: at each iteration, finds the highest-
        scoring pair of entities, merges if above flag threshold, and
        repeats until no merges remain.
        """
        working = list(entities)  # shallow copy; we mutate via merge()

        changed = True
        while changed:
            changed = False
            best_score = 0.0
            best_pair: tuple[int, int] | None = None
            best_method = MatchMethod.EXACT

            for i in range(len(working)):
                for j in range(i + 1, len(working)):
                    score, method = self._score_pair(working[i], working[j])
                    if method == MatchMethod.FUZZY and score < self.fuzzy_threshold:
                        continue
                    if method == MatchMethod.CONTEXTUAL and score < self.FLAG_THRESHOLD:
                        continue
                    if score > best_score:
                        best_score = score
                        best_pair = (i, j)
                        best_method = method

            if best_pair and best_score >= self.FLAG_THRESHOLD:
                i, j = best_pair
                # Ensure canonical is the higher-confidence entity
                if working[i].confidence < working[j].confidence:
                    a, b = working[j], working[i]
                else:
                    a, b = working[i], working[j]

                self.merge([a, b], best_method, best_score)
                # Remove the merged entity from working set
                if b in working:
                    working.remove(b)
                changed = True

        return working

    # ───────────────────────────────────────────────────────────────
    # Internal: Pair scoring
    # ───────────────────────────────────────────────────────────────

    def _score_pair(
        self, a: ResolvedEntity, b: ResolvedEntity
    ) -> tuple[float, MatchMethod]:
        """Score a pair of entities using the *best* matching strategy.

        Strategies are attempted in order of specificity (exact →
        identifier → alias → normalised → fuzzy → contextual).  The
        first strategy to produce a positive match wins; we return the
        score and the method that produced it.

        Returns:
            ``(score, method)`` tuple.  Score is 0.0 if no match.
        """
        # 1. Exact match (name AND type must match)
        if a.canonical_name == b.canonical_name and a.entity_type == b.entity_type:
            return (1.0, MatchMethod.EXACT)

        # 2. Identifier match
        id_score = self._match_identifiers(a, b)
        if id_score > 0:
            return (id_score, MatchMethod.IDENTIFIER)

        # 3. Alias match
        alias_score = self._match_aliases(a, b)
        if alias_score > 0:
            return (alias_score, MatchMethod.ALIAS)

        # 4. Normalised match (normalised name AND type must match)
        norm_a = normalize_string(a.canonical_name)
        norm_b = normalize_string(b.canonical_name)
        if norm_a == norm_b and a.entity_type == b.entity_type:
            return (0.95, MatchMethod.NORMALIZED)

        # 5. Fuzzy match (Levenshtein) — only within same entity type
        if a.entity_type == b.entity_type:
            fuzzy_score = levenshtein_similarity(norm_a, norm_b)
            if fuzzy_score >= self.fuzzy_threshold:
                return (fuzzy_score, MatchMethod.FUZZY)

            # Also try Jaro-Winkler for short strings where it excels
            jw_score = jaro_winkler_similarity(norm_a, norm_b)
            if jw_score > fuzzy_score and jw_score >= self.fuzzy_threshold:
                return (jw_score, MatchMethod.FUZZY)

        # 6. Contextual match (same type + similar facts)
        if a.entity_type == b.entity_type:
            ctx_score = self._contextual_score(a, b)
            if ctx_score >= self.FLAG_THRESHOLD:
                return (ctx_score, MatchMethod.CONTEXTUAL)

        return (0.0, MatchMethod.EXACT)

    # ── Identifier matching ───────────────────────────────────────

    def _match_identifiers(
        self, a: ResolvedEntity, b: ResolvedEntity
    ) -> float:
        """Check if two entities share a known external identifier.

        Returns 1.0 if they share at least one identifier, 0.0 otherwise.
        """
        a_ids = a.identifiers
        b_ids = b.identifiers
        if not a_ids or not b_ids:
            return 0.0

        for key, val_a in a_ids.items():
            val_b = b_ids.get(key)
            if val_b is not None and str(val_a).strip() == str(val_b).strip():
                return 1.0

        return 0.0

    # ── Alias matching ────────────────────────────────────────────

    def _match_aliases(self, a: ResolvedEntity, b: ResolvedEntity) -> float:
        """Check alias relationships between two entities.

        Returns 1.0 if both map to the same canonical alias, 0.0 otherwise.
        """
        a_canon = self._resolve_alias(a.canonical_name)
        b_canon = self._resolve_alias(b.canonical_name)

        if a_canon and b_canon and a_canon == b_canon:
            return 1.0

        # Also check if one entity's name is an alias of the other's canonical
        norm_a = normalize_string(a.canonical_name)
        norm_b = normalize_string(b.canonical_name)

        # Check if b's name appears in a's known aliases, or vice-versa
        for alias in a.aliases:
            if normalize_string(alias) == norm_b:
                return 0.98
        for alias in b.aliases:
            if normalize_string(alias) == norm_a:
                return 0.98

        return 0.0

    def _resolve_alias(self, name: str) -> str:
        """Resolve a name to its canonical form via the alias dictionary.

        Returns the canonical name if found, else empty string.
        """
        return self._alias_to_canonical.get(normalize_string(name), "")

    # ── Contextual matching ───────────────────────────────────────

    def _contextual_score(self, a: ResolvedEntity, b: ResolvedEntity) -> float:
        """Compute contextual similarity between two entities.

        Factors:
        - Same entity type (required — already enforced by caller).
        - Name similarity (normalised fuzzy).
        - Overlap in identifier keys.
        - Overlap in aliases.

        Returns:
            Combined contextual score in [0.0, 1.0].
        """
        name_score = levenshtein_similarity(
            normalize_string(a.canonical_name),
            normalize_string(b.canonical_name),
        )

        # Identifier key overlap
        id_keys_a = set(a.identifiers.keys())
        id_keys_b = set(b.identifiers.keys())
        id_overlap = 0.0
        if id_keys_a and id_keys_b:
            id_overlap = len(id_keys_a & id_keys_b) / max(len(id_keys_a | id_keys_b), 1)

        # Alias overlap
        alias_norm_a = {normalize_string(x) for x in a.aliases}
        alias_norm_b = {normalize_string(x) for x in b.aliases}
        alias_overlap = 0.0
        if alias_norm_a and alias_norm_b:
            alias_overlap = len(alias_norm_a & alias_norm_b) / max(
                len(alias_norm_a | alias_norm_b), 1
            )

        # Weighted combination
        combined = (
            0.5 * name_score
            + 0.25 * id_overlap
            + 0.25 * alias_overlap
        )
        return round(combined, 4)

    # ── Merge decision ────────────────────────────────────────────

    def _decide_merge(self, confidence: float) -> MergeDecision:
        """Apply the confidence-threshold policy.

        - confidence >= AUTO_MERGE_THRESHOLD → AUTO_MERGED
        - FLAG_THRESHOLD <= confidence < AUTO_MERGE_THRESHOLD → FLAGGED_FOR_REVIEW
        - confidence < FLAG_THRESHOLD → KEPT_SEPARATE
        """
        if confidence >= self.AUTO_MERGE_THRESHOLD:
            return MergeDecision.AUTO_MERGED
        elif confidence >= self.FLAG_THRESHOLD:
            return MergeDecision.FLAGGED_FOR_REVIEW
        else:
            return MergeDecision.KEPT_SEPARATE

    # ── Serialization helpers ─────────────────────────────────────

    @staticmethod
    def _entity_from_dict(data: dict) -> ResolvedEntity:
        """Reconstruct a ResolvedEntity from its dictionary representation."""
        return ResolvedEntity(
            entity_id=data.get("entity_id", str(uuid4())),
            canonical_name=data.get("canonical_name", ""),
            entity_type=EntityType(data.get("entity_type", "ORGANIZATION")),
            aliases=data.get("aliases", []),
            identifiers=data.get("identifiers", {}),
            source_facts=data.get("source_facts", []),
            merge_history=data.get(
                "merge_history", []
            ),  # List of EntityMergeRecord dicts
            confidence=data.get("confidence", 0.0),
            tenant_id=data.get("tenant_id", ""),
            resolved_at=data.get(
                "resolved_at", datetime.now(timezone.utc).isoformat()
            ),
            version=data.get("version", 1),
        )

    # ── Bulk operations ───────────────────────────────────────────

    def add_alias(self, canonical: str, alias: str) -> None:
        """Register a new alias relationship.

        Args:
            canonical: The canonical entity name.
            alias: An alias or variant name for the same entity.
        """
        norm_canonical = normalize_string(canonical)
        norm_alias = normalize_string(alias)
        if norm_canonical not in self.aliases:
            self.aliases[norm_canonical] = []
        if alias not in self.aliases[norm_canonical]:
            self.aliases[norm_canonical].append(alias)
        self._alias_to_canonical[norm_alias] = canonical
        self._alias_to_canonical[norm_canonical] = canonical

    def add_identifier(
        self, id_type: str, id_value: str, entity_names: list[str]
    ) -> None:
        """Register identifier-based relationships.

        Args:
            id_type: Identifier type (e.g. ``"tax_id"``, ``"DUNS"``).
            id_value: The identifier value.
            entity_names: Entity names that share this identifier.
        """
        if id_type not in self.identifiers:
            self.identifiers[id_type] = {}
        self.identifiers[id_type][id_value] = entity_names
        for name in entity_names:
            self._id_index[(id_type, id_value)].add(name)

    def get_entity(self, entity_id: str) -> ResolvedEntity | None:
        """Retrieve a resolved entity by its ID.

        Args:
            entity_id: The entity UUID.

        Returns:
            The :class:`ResolvedEntity` or ``None``.
        """
        return self._entity_registry.get(entity_id)

    def get_merge_record(self, merge_id: str) -> EntityMergeRecord | None:
        """Retrieve a merge record by its ID.

        Args:
            merge_id: The merge record UUID.

        Returns:
            The :class:`EntityMergeRecord` or ``None``.
        """
        return self._merge_registry.get(merge_id)

    def list_entities(self) -> list[ResolvedEntity]:
        """Return all currently active resolved entities."""
        return list(self._entity_registry.values())

    def get_statistics(self) -> dict:
        """Return summary statistics about the resolution state.

        Returns:
            Dictionary with counts of entities, merges, and decisions.
        """
        entities = self.list_entities()
        merges = list(self._merge_registry.values())
        auto_merges = sum(
            1 for m in merges if m.merge_decision == MergeDecision.AUTO_MERGED
        )
        flagged = sum(
            1 for m in merges if m.merge_decision == MergeDecision.FLAGGED_FOR_REVIEW
        )
        return {
            "total_entities": len(entities),
            "total_facts_resolved": sum(len(e.source_facts) for e in entities),
            "total_merges": len(merges),
            "auto_merged": auto_merges,
            "flagged_for_review": flagged,
            "by_type": {
                et.value: sum(1 for e in entities if e.entity_type == et)
                for et in EntityType
                if any(e.entity_type == et for e in entities)
            },
        }

    def flush(self) -> None:
        """Reset all internal state (entity and merge registries)."""
        self._entity_registry.clear()
        self._merge_registry.clear()
