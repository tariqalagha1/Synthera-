"""Data Preparation & Normalization Engine.

Extends the existing normalization infrastructure with data preparation
capabilities for data mining:

1. Data Cleaning – strip whitespace, remove control chars, handle nulls, fix encoding
2. Deduplication – detect and mark duplicate records (hash-based fingerprinting)
3. Format Normalization – normalize case, dates to ISO, numbers, units
4. Schema Inference – infer field types from data
5. Missing Value Detection – identify null/empty fields, report completeness
6. Language Identification – detect language via character-set and common-word heuristics
7. Record Linkage – identify records that may refer to the same real-world entity
8. Entity Normalization – normalize entity names (strip suffixes, lowercase, etc.)
9. Noise Filtering – detect and flag noisy/irrelevant records
10. Source Quality Assessment – score records on source reliability, completeness, freshness

Key invariants:
- The *original* record is always preserved alongside the *normalized* version.
- Every transformation is recorded in ``actions_applied``.
- Quality scores are justified, never arbitrary.
- Missing fields lower quality scores.
"""

from __future__ import annotations

import hashlib
import math
import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Sequence, Union
from uuid import uuid4

from synthera.enterprise.mining.mining_types import (
    IngestionRecord,
    NormalizedRecord,
    PreparationAction,
)


# ---------------------------------------------------------------------------
# Helper types
# ---------------------------------------------------------------------------

@dataclass
class QualityBreakdown:
    """Transparent quality-score decomposition so every score can be justified."""

    completeness_pct: float = 0.0       # % of fields that are non-null/non-empty
    field_coverage: str = ""            # human-readable, e.g. "3/5 fields present"
    source_freshness_score: float = 0.0 # 1.0 = today, decaying toward 0 over time
    noise_penalty: float = 0.0          # penalty for noisy / low-signal content
    entity_quality_bonus: float = 0.0   # small bonus for records with real entity names
    final_score: float = 0.0

    def explanation(self) -> str:
        parts = [
            f"completeness={self.completeness_pct:.0%} ({self.field_coverage})",
            f"source_freshness={self.source_freshness_score:.2f}",
        ]
        if self.noise_penalty:
            parts.append(f"noise_penalty=-{self.noise_penalty:.2f}")
        if self.entity_quality_bonus:
            parts.append(f"entity_bonus=+{self.entity_quality_bonus:.2f}")
        return " | ".join(parts)


# ---------------------------------------------------------------------------
# Language detection helpers
# ---------------------------------------------------------------------------

# Character-set blocks used for quick language fingerprinting
_CHARSET_UNICODE_BLOCKS = [
    ("CJK", 0x4E00, 0x9FFF),
    ("CJK", 0x3400, 0x4DBF),
    ("CJK", 0x20000, 0x2A6DF),
    ("HIRAGANA", 0x3040, 0x309F),
    ("KATAKANA", 0x30A0, 0x30FF),
    ("CYRILLIC", 0x0400, 0x04FF),
    ("CYRILLIC", 0x0500, 0x052F),
    ("ARABIC", 0x0600, 0x06FF),
    ("ARABIC", 0x0750, 0x077F),
    ("DEVANAGARI", 0x0900, 0x097F),
    ("THAI", 0x0E00, 0x0E7F),
    ("LATIN", 0x0041, 0x005A),  # A-Z
    ("LATIN", 0x0061, 0x007A),  # a-z
    ("LATIN", 0x00C0, 0x024F),  # extended Latin
]

# Tiny word-frequency fingerpints for common languages.
# Present-tense / stem-based lists to keep size small.
_COMMON_WORDS: dict[str, list[str]] = {
    "en": ["the", "be", "to", "of", "and", "a", "in", "that", "have", "it", "for",
           "not", "on", "with", "he", "as", "you", "do", "at", "this", "but", "by",
           "from", "they", "we", "say", "her", "she", "or", "an", "will",
           "my", "one", "all", "would", "there", "their", "what", "so", "up",
           "out", "if", "about", "who", "get", "which", "go", "me", "when",
           "make", "can", "like", "time", "no", "just", "him", "know", "take",
           "people", "into", "year", "your", "good", "some", "could", "them",
           "see", "other", "than", "then", "now", "look", "only", "come",
           "its", "over", "think", "also", "back", "after", "use", "two",
           "how", "our", "work", "first", "well", "way", "even", "new",
           "want", "because", "any", "these", "give", "day", "most", "us",
           "is", "are", "was", "were", "been", "has", "had", "more",
           "very", "much", "too", "may", "should", "each", "few", "more"],
    "es": ["de", "que", "no", "a", "la", "el", "es", "y", "en", "lo",
           "un", "por", "se", "del", "los", "con", "para", "una", "su",
           "al", "como", "mas", "pero", "sus", "le", "ya", "o", "este",
           "ha", "todo", "muy", "hay", "vez", "puede", "sobre", "ser",
           "tiene", "tambien", "me", "hasta", "anos", "dos", "uno", "gran",
           "cada", "entre", "donde", "habia", "era", "parte", "hecho"],
    "fr": ["de", "la", "le", "et", "les", "des", "en", "un", "du", "une",
           "que", "est", "pour", "pas", "qui", "au", "dans", "sur", "plus",
           "par", "son", "avec", "aux", "fait", "cette", "ces", "tout",
           "bien", "deux", "leur", "apres", "entre", "autre", "temps",
           "peut", "meme", "encore", "comme", "avait", "mon", "ta", "ses",
           "vous", "nous", "notre", "sont"],
    "de": ["der", "die", "und", "in", "den", "von", "zu", "das", "mit",
           "sich", "des", "auf", "fur", "ist", "im", "dem", "nicht", "ein",
           "eine", "als", "auch", "es", "an", "werden", "aus", "er", "hat",
           "dass", "sie", "nach", "bei", "um", "zur", "aber", "wie", "uber",
           "noch", "einer", "nur", "sehr", "vor", "sein", "dann", "mir"],
    "it": ["di", "che", "la", "il", "e", "una", "per", "in", "del", "sono",
           "un", "con", "come", "non", "della", "dei", "da", "al", "alla",
           "gli", "anche", "piu", "sono", "nel", "ha", "cosa", "tra",
           "era", "stato", "ho", "quando", "nella", "sul", "fatto"],
    "pt": ["de", "a", "o", "que", "e", "do", "da", "em", "um", "para",
           "com", "no", "uma", "os", "se", "na", "por", "mais", "das",
           "como", "dos", "ao", "ele", "das", "seu", "sua", "ou", "quando",
           "muito", "nos", "ja", "eu", "tambem", "so", "pelo", "pela"],
    "nl": ["de", "van", "een", "het", "in", "en", "met", "dat", "op",
           "te", "voor", "zijn", "aan", "niet", "door", "om", "zich",
           "die", "bij", "uit", "ook", "dan", "maar", "kan", "naar",
           "geen", "wat", "over", "twee", "andere"],
    "ru": ["и", "в", "не", "на", "что", "с", "это", "по", "к", "как",
           "а", "то", "все", "она", "так", "но", "его", "же", "из",
           "он", "от", "за", "для", "быть", "может", "было", "были",
           "еще", "при", "без", "даже"],
}

# --- Normalisation helpers for dedup / linkage fingerprints ---

_ENTITY_SUFFIXES = [
    "inc", "inc.", "incorporated", "corp", "corp.", "corporation",
    "ltd", "ltd.", "limited", "llc", "l.l.c.", "llp", "l.l.p.",
    "plc", "plc.", "p.l.c.", "gmbh", "s.a.", "sa", "sarl", "b.v.",
    "bv", "nv", "s.p.a.", "spa", "pte", "pte ltd", "co.", "co",
    "company", "group", "holdings", "holding", "international",
    "intl", "global", "solutions", "technologies", "tech", "services",
    "enterprises", "ent", "systems", "consulting",
]


def _strip_entity_suffixes(name: str) -> str:
    """Remove common legal entity suffixes from a name."""
    lower = name.strip().lower()
    tokens = lower.split()
    # Try multi-word suffixes first
    for sfx in sorted(_ENTITY_SUFFIXES, key=lambda x: -len(x)):
        sfx_tokens = sfx.split()
        if len(tokens) >= len(sfx_tokens):
            tail = " ".join(tokens[-len(sfx_tokens) :])
            if tail == sfx:
                tokens = tokens[: -len(sfx_tokens)]
    return " ".join(tokens).strip(" ,.")


def _make_dedup_key(normalized: dict) -> str:
    """Stable hash key for deduplication."""
    # Sort keys for deterministic ordering
    canon = str(sorted((k, normalized[k]) for k in sorted(normalized.keys())))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def _make_linkage_key(normalized: dict, name_fields: Sequence[str] = ()) -> str:
    """Coarser key for record-linkage (entity-level)."""
    parts: list[str] = []
    for f in name_fields:
        val = str(normalized.get(f, "")).strip().lower()
        if val:
            parts.append(_strip_entity_suffixes(val))
    if not parts:
        # fallback: use all string fields sorted
        for k in sorted(normalized.keys()):
            parts.append(str(normalized[k]).strip().lower()[:80])
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# DataPreparationEngine
# ---------------------------------------------------------------------------

class DataPreparationEngine:
    """Cleans, deduplicates, normalizes, links, scores, and filters raw records.

    Public methods (each returns ``list[NormalizedRecord]``):
    - ``clean(records)``
    - ``deduplicate(records)``
    - ``normalize(records)``
    - ``detect_missing(records)``
    - ``identify_language(text) -> str``
    - ``assess_quality(record) -> QualityBreakdown``
    - ``prepare(records, ingestion_id)`` — full pipeline

    All individual methods accept either ``NormalizedRecord`` lists or plain
    ``dict`` lists and always return ``NormalizedRecord`` lists so they can
    be chained or called independently.
    """

    # -- fields whose values look like entity names --------------------------
    _NAME_LIKE_FIELDS = (
        "name", "company", "organization", "org", "entity",
        "supplier", "vendor", "customer", "client", "partner",
        "institution", "manufacturer", "brand", "title",
    )

    def __init__(self, source_reliability: float = 0.5) -> None:
        """*source_reliability*  (0-1) is used in ``assess_quality``."""
        self.source_reliability = max(0.0, min(1.0, source_reliability))
        self._lang_cache: dict[str, str] = {}

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def prepare(
        self,
        records: list[dict],
        ingestion_id: str,
        tenant_id: str = "",
        job_id: str = "",
    ) -> list[NormalizedRecord]:
        """Run the full preparation pipeline on raw dict records.

        Steps:
        1. Create NormalizedRecord wrappers
        2. Clean
        3. Deduplicate
        4. Normalize
        5. Detect missing fields
        6. Schema inference (lightweight)
        7. Language identification & quality assessment
        8. Record linkage
        9. Noise filtering
        """
        # -- Step 1: wrap raw records ----------------------------------------
        nrs: list[NormalizedRecord] = []
        for rec in records:
            nr = NormalizedRecord(
                ingestion_id=ingestion_id,
                tenant_id=tenant_id,
                job_id=job_id,
                original_record=rec,
                normalized_record=dict(rec),
            )
            nrs.append(nr)

        # -- Step 2-9: pipeline ----------------------------------------------
        nrs = self.clean(nrs)
        nrs = self.deduplicate(nrs)
        nrs = self.normalize(nrs)
        nrs = self.detect_missing(nrs)
        nrs = self._infer_schema(nrs)
        nrs = self._link_records(nrs)

        # Language + quality (per-record)
        for nr in nrs:
            # Detect language from a concatenation of text-like fields
            text_sample = self._collect_text_fields(nr.normalized_record)
            nr.detected_language = self.identify_language(text_sample)
            if nr.detected_language:
                nr.actions_applied.append(PreparationAction.LANGUAGE_IDENTIFIED)

            # Quality
            qb = self.assess_quality(nr)
            nr.quality_score = qb.final_score
            nr.actions_applied.append(PreparationAction.QUALITY_ASSESSED)

            # Noise filter
            self._apply_noise_filter(nr)

        return nrs

    # ------------------------------------------------------------------
    # 1. Cleaning
    # ------------------------------------------------------------------

    def clean(
        self, records: Union[list[dict], list[NormalizedRecord]]
    ) -> list[NormalizedRecord]:
        """Strip whitespace, remove control chars, handle nulls, fix encoding."""
        nrs = self._to_normalized(records)

        for nr in nrs:
            cleaned: dict[str, Any] = {}
            for key, val in nr.normalized_record.items():
                cleaned[key] = self._clean_value(key, val)

            nr.normalized_record = cleaned
            nr.actions_applied.append(PreparationAction.CLEANED)

        return nrs

    def _clean_value(self, key: str, value: Any) -> Any:
        """Clean a single field value."""
        if value is None:
            return None

        if isinstance(value, (int, float, bool)):
            return value

        if isinstance(value, str):
            # Remove control characters (except common whitespace)
            cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]", "", value)
            # Collapse multiple whitespace
            cleaned = re.sub(r"\s+", " ", cleaned)
            # Strip outer whitespace
            cleaned = cleaned.strip()
            # Normalize unicode (NFC)
            import unicodedata
            cleaned = unicodedata.normalize("NFC", cleaned)
            # Fix common encoding artifacts
            cleaned = cleaned.replace("\u00a0", " ")  # non-breaking space
            cleaned = cleaned.replace("\u2013", "-")   # en dash
            cleaned = cleaned.replace("\u2014", "--")  # em dash
            cleaned = cleaned.replace("\u2018", "'")   # left single quote
            cleaned = cleaned.replace("\u2019", "'")   # right single quote
            cleaned = cleaned.replace("\u201c", '"')   # left double quote
            cleaned = cleaned.replace("\u201d", '"')   # right double quote
            cleaned = cleaned.replace("\ufffd", "")    # replacement character
            return cleaned

        # Recursively clean lists/dicts
        if isinstance(value, list):
            return [self._clean_value(key, v) for v in value]
        if isinstance(value, dict):
            return {k: self._clean_value(k, v) for k, v in value.items()}

        return value

    # ------------------------------------------------------------------
    # 2. Deduplication
    # ------------------------------------------------------------------

    def deduplicate(
        self, records: Union[list[dict], list[NormalizedRecord]]
    ) -> list[NormalizedRecord]:
        """Detect and mark duplicate records via hash-based fingerprinting.

        The *first* occurrence of a hash is kept as canonical; subsequent
        records are marked with ``duplicate_of`` pointing to the canonical.
        """
        nrs = self._to_normalized(records)

        seen: dict[str, NormalizedRecord] = {}  # hash -> canonical record

        for nr in nrs:
            nr.actions_applied.append(PreparationAction.DEDUPLICATED)
            key = _make_dedup_key(nr.normalized_record)
            if key in seen:
                nr.duplicate_of = seen[key].record_id
            else:
                seen[key] = nr

        return nrs

    # ------------------------------------------------------------------
    # 3. Format normalization
    # ------------------------------------------------------------------

    def normalize(
        self, records: Union[list[dict], list[NormalizedRecord]]
    ) -> list[NormalizedRecord]:
        """Normalize case, dates to ISO-8601, numbers, and units.

        Heuristic approach:
        - Lowercase text fields (except known acronym fields).
        - Attempt date parsing for string values that look like dates.
        - Attempt number parsing for string values that are purely numeric.
        - Detect and normalize common unit suffixes.
        """
        nrs = self._to_normalized(records)

        for nr in nrs:
            normed: dict[str, Any] = {}
            for key, val in nr.normalized_record.items():
                normed[key] = self._normalize_value(key, val, nr)
            nr.normalized_record = normed
            nr.actions_applied.append(PreparationAction.NORMALIZED)

        return nrs

    def _normalize_value(
        self, key: str, value: Any, record: NormalizedRecord
    ) -> Any:
        """Best-effort normalisation of a single field value."""
        if value is None:
            return value
        if isinstance(value, (int, float, bool)):
            return value
        if isinstance(value, str):
            # -- Date detection --
            date_result = self._try_parse_date(value)
            if date_result is not None:
                record.actions_applied.append(PreparationAction.DATE_NORMALIZED)
                return date_result

            # -- Unit detection --
            unit_result = self._try_normalize_unit(value)
            if unit_result is not None:
                record.actions_applied.append(PreparationAction.UNIT_NORMALIZED)
                return unit_result

            # -- Number detection --
            num_result = self._try_parse_number(value)
            if num_result is not None:
                return num_result

            # -- Entity name normalization --
            if self._is_name_field(key):
                ent_result = self._normalize_entity_name(value)
                if ent_result != value:
                    record.actions_applied.append(PreparationAction.ENTITY_NORMALIZED)
                return ent_result

            # -- Case normalization (lowercase unless looks like acronym) --
            if value.isupper() and len(value) <= 5:
                return value  # keep acronyms uppercase
            return value.lower()

        if isinstance(value, list):
            return [self._normalize_value(key, v, record) for v in value]
        if isinstance(value, dict):
            return {k: self._normalize_value(k, v, record) for k, v in value.items()}

        return value

    # ------------------------------------------------------------------
    # 4. Missing value detection
    # ------------------------------------------------------------------

    def detect_missing(
        self, records: Union[list[dict], list[NormalizedRecord]]
    ) -> list[NormalizedRecord]:
        """Identify null / empty / missing fields and populate ``missing_fields``."""
        nrs = self._to_normalized(records)

        for nr in nrs:
            missing: list[str] = []
            for key, val in nr.normalized_record.items():
                if self._is_missing(val):
                    missing.append(key)

            nr.missing_fields = missing
            nr.actions_applied.append(PreparationAction.MISSING_VALUES_FLAGGED)

        return nrs

    # ------------------------------------------------------------------
    # 5. Language identification
    # ------------------------------------------------------------------

    def identify_language(self, text: str) -> str:
        """Detect the most likely language of *text*.

        Strategy:
        1. Character-set analysis (CJK → 'zh'/'ja', Cyrillic → 'ru', etc.)
        2. Common-word frequency comparison for Latin-script languages.
        Returns ``"unknown"`` when text is empty or too short.
        """
        text = (text or "").strip()
        if len(text) < 3:
            return "unknown"

        # Check cache
        cache_key = text[:200]
        if cache_key in self._lang_cache:
            return self._lang_cache[cache_key]

        lang = self._detect_language(text)
        if len(text) <= 200:
            self._lang_cache[cache_key] = lang
        return lang

    def _detect_language(self, text: str) -> str:
        """Full detection logic (uncached)."""
        # --- 1. Character-set fingerprint ---
        char_counts: dict[str, int] = Counter()
        total_chars = 0
        for ch in text:
            if ch.isspace() or ch in ",.;:!?()[]{}\"'<>/\\@#$%^&*+=_~`|":
                continue
            total_chars += 1
            cp = ord(ch)

            if 0x4E00 <= cp <= 0x9FFF or 0x3400 <= cp <= 0x4DBF:
                char_counts["CJK"] += 1
            elif 0x3040 <= cp <= 0x30FF:
                char_counts["JAPANESE"] += 1
            elif 0xAC00 <= cp <= 0xD7AF or 0x1100 <= cp <= 0x11FF:
                char_counts["KOREAN"] += 1
            elif 0x0400 <= cp <= 0x052F:
                char_counts["CYRILLIC"] += 1
            elif 0x0600 <= cp <= 0x06FF or 0x0750 <= cp <= 0x077F:
                char_counts["ARABIC"] += 1
            elif 0x0900 <= cp <= 0x097F:
                char_counts["DEVANAGARI"] += 1
            elif 0x0E00 <= cp <= 0x0E7F:
                char_counts["THAI"] += 1
            elif cp <= 0x024F:
                char_counts["LATIN"] += 1
            else:
                char_counts["OTHER"] += 1

        if total_chars == 0:
            return "unknown"

        top_script = char_counts.most_common(1)[0][0]
        top_ratio = char_counts[top_script] / max(total_chars, 1)

        if top_ratio >= 0.6:
            if top_script == "CJK":
                return "zh"  # default Chinese — could be split further
            if top_script == "JAPANESE":
                return "ja"
            if top_script == "KOREAN":
                return "ko"
            if top_script == "CYRILLIC":
                return "ru"
            if top_script == "ARABIC":
                return "ar"
            if top_script == "DEVANAGARI":
                return "hi"
            if top_script == "THAI":
                return "th"

        # --- 2. Latin-script: common-word match ---
        if top_script == "LATIN" or char_counts["LATIN"] >= total_chars * 0.4:
            words = re.findall(r"\b[a-z\xe0-\xff]+\b", text.lower())
            if not words:
                return "unknown"
            return self._best_word_match(words)
        if top_script == "OTHER" and not char_counts:
            return "unknown"

        return top_script.lower()

    def _best_word_match(self, words: list[str]) -> str:
        """Score ``words`` against known-language common-word lists."""
        word_set = set(words)
        best_lang, best_score = "unknown", 0.0

        for lang, common_words in _COMMON_WORDS.items():
            hits = sum(1 for w in common_words if w in word_set)
            # Jaccard-like score normalized by common-word-list size
            score = hits / max(len(common_words), 1)
            if score > best_score:
                best_score = score
                best_lang = lang

        # Require meaningful overlap
        if best_score >= 0.04:
            return best_lang
        return "unknown"

    # ------------------------------------------------------------------
    # 6. Quality assessment
    # ------------------------------------------------------------------

    def assess_quality(self, record: NormalizedRecord) -> QualityBreakdown:
        """Score a normalised record on completeness, freshness, noise, and entity quality.

        Returns a ``QualityBreakdown`` that explains the score.
        """
        norm = record.normalized_record
        total_fields = len(norm)
        if total_fields == 0:
            return QualityBreakdown(final_score=0.0)

        # --- Completeness ---
        present = sum(1 for v in norm.values() if not self._is_missing(v))
        completeness = present / total_fields

        # --- Source freshness ---
        freshness = self._compute_freshness(record)

        # --- Noise penalty ---
        noise_penalty = self._compute_noise_penalty(record)

        # --- Entity quality bonus ---
        entity_bonus = self._compute_entity_bonus(record)

        # --- Combined score ---
        # source_reliability is a modifier on freshness
        effective_freshness = freshness * self.source_reliability + freshness * 0.5
        effective_freshness = min(1.0, effective_freshness)

        raw = (
            0.4 * completeness
            + 0.3 * effective_freshness
            + 0.3 * completeness  # second weight on completeness (data richness)
            - noise_penalty
            + entity_bonus
        )
        final = round(max(0.0, min(1.0, raw)), 4)

        return QualityBreakdown(
            completeness_pct=round(completeness, 4),
            field_coverage=f"{present}/{total_fields}",
            source_freshness_score=round(freshness, 4),
            noise_penalty=round(noise_penalty, 4),
            entity_quality_bonus=round(entity_bonus, 4),
            final_score=final,
        )

    def _compute_freshness(self, record: NormalizedRecord) -> float:
        """Score based on how recently the record was normalised.

        1.0 = today, decaying by 0.1 per week, floor at 0.1.
        """
        try:
            ts = datetime.fromisoformat(record.normalized_at)
            now = datetime.now(timezone.utc)
            age_days = (now - ts).total_seconds() / 86400
            # Exponential-ish decay
            score = math.exp(-age_days / 30.0)  # half-life ~21 days
            return round(score, 4)
        except (ValueError, TypeError):
            return 0.5

    def _compute_noise_penalty(self, record: NormalizedRecord) -> float:
        """Penalize records that look like noise / gibberish.

        Heuristics:
        - Very high ratio of numeric / special chars
        - Very short content across all fields
        - All fields look like UUIDs / hashes
        """
        penalty = 0.0
        text_values: list[str] = []
        for v in record.normalized_record.values():
            if isinstance(v, str) and v.strip():
                text_values.append(v.strip())

        if not text_values:
            return 0.3  # no text at all is suspicious

        combined = " ".join(text_values)
        if len(combined) < 10:
            penalty += 0.2

        # Ratio of non-alphanumeric
        non_alnum = sum(1 for ch in combined if not ch.isalnum() and not ch.isspace())
        if len(combined) > 0:
            ratio = non_alnum / len(combined)
            if ratio > 0.5:
                penalty += 0.15

        # Check if all text fields are UUID-like
        uuid_pattern = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
        if all(uuid_pattern.match(t) for t in text_values if t):
            penalty += 0.2

        return min(0.5, round(penalty, 4))

    def _compute_entity_bonus(self, record: NormalizedRecord) -> float:
        """Small bonus when the record contains recognizable entity-name fields."""
        bonus = 0.0
        for key, val in record.normalized_record.items():
            if self._is_name_field(key) and isinstance(val, str) and len(val) > 2:
                bonus += 0.05
            if bonus >= 0.15:
                break
        return round(bonus, 4)

    # ------------------------------------------------------------------
    # 7. Record linkage (internal — called by prepare)
    # ------------------------------------------------------------------

    def _link_records(self, nrs: list[NormalizedRecord]) -> list[NormalizedRecord]:
        """Identify records that may refer to the same real-world entity.

        Uses coarser fuzzy keys based on entity-name-like fields.
        This is a lightweight heuristic — full entity resolution is in the
        dedicated entity-resolution module.
        """

        # Find name-like fields present in the batch
        all_keys: set[str] = set()
        for nr in nrs:
            all_keys.update(nr.normalized_record.keys())
        name_fields = [k for k in self._NAME_LIKE_FIELDS if k in all_keys]
        if not name_fields:
            # Ad-hoc: pick the first 2 string fields as fallback
            fallback: list[str] = []
            for k in sorted(all_keys):
                if len(fallback) >= 2:
                    break
                # Check first record for string-ness
                vals = [v for nr in nrs for k2, v in nr.normalized_record.items() if k2 == k]
                if vals and all(isinstance(v, str) for v in vals):
                    fallback.append(k)
            name_fields = fallback

        if not name_fields:
            return nrs

        # Group by linkage key
        groups: dict[str, list[NormalizedRecord]] = {}
        for nr in nrs:
            lkey = _make_linkage_key(nr.normalized_record, name_fields)
            groups.setdefault(lkey, []).append(nr)

        # Mark groups with >1 member as linked
        for group in groups.values():
            if len(group) > 1:
                canonical = group[0]
                for nr in group:
                    if nr.record_id != canonical.record_id:
                        nr.actions_applied.append(PreparationAction.RECORD_LINKED)

        return nrs

    # ------------------------------------------------------------------
    # 8. Noise filtering (internal)
    # ------------------------------------------------------------------

    def _apply_noise_filter(self, nr: NormalizedRecord) -> None:
        """Flag noisy / irrelevant records.

        A record is considered noisy if:
        - quality_score < 0.2
        - All text content combined < 5 characters
        - Only UUID-like fields present
        """
        text_vals = [
            v for v in nr.normalized_record.values()
            if isinstance(v, str) and v.strip()
        ]
        combined = " ".join(text_vals)

        is_noisy = False
        if nr.quality_score < 0.2:
            is_noisy = True
        elif len(combined) < 5:
            is_noisy = True
        elif all(
            re.match(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", t)
            for t in text_vals
            if t
        ) and text_vals:
            is_noisy = True

        if is_noisy:
            nr.actions_applied.append(PreparationAction.NOISE_FILTERED)

    # ------------------------------------------------------------------
    # 9. Schema inference (internal)
    # ------------------------------------------------------------------

    def _infer_schema(self, nrs: list[NormalizedRecord]) -> list[NormalizedRecord]:
        """Lightweight schema inference: annotate field types.

        Detected types: ``string``, ``number``, ``date``, ``boolean``.
        Appended to each record's normalized dict as ``_schema``.
        """
        if not nrs:
            return nrs

        all_keys: set[str] = set()
        for nr in nrs:
            all_keys.update(nr.normalized_record.keys())

        # Collect samples per key
        type_map: dict[str, str] = {}
        for key in all_keys:
            samples = [
                nr.normalized_record.get(key)
                for nr in nrs
                if key in nr.normalized_record
            ]
            type_map[key] = self._infer_field_type(samples)

        # Annotate each record
        for nr in nrs:
            nr.normalized_record["_schema"] = type_map
            nr.actions_applied.append(PreparationAction.SCHEMA_INFERRED)

        return nrs

    def _infer_field_type(self, samples: list[Any]) -> str:
        """Infer the dominant type of a field from sample values."""
        non_none = [s for s in samples if s is not None]
        if not non_none:
            return "null"

        str_count = num_count = date_count = bool_count = 0
        for v in non_none:
            if isinstance(v, bool):
                bool_count += 1
            elif isinstance(v, (int, float)):
                num_count += 1
            elif isinstance(v, str):
                str_count += 1
                if self._try_parse_date(v) is not None:
                    date_count += 1
            elif isinstance(v, dict):
                str_count += 1
            else:
                str_count += 1

        total = len(non_none)
        if num_count / total >= 0.5:
            return "number"
        if bool_count / total >= 0.5:
            return "boolean"
        if date_count / total >= 0.5:
            return "date"
        return "string"

    # ------------------------------------------------------------------
    # Entity name normalization (helper)
    # ------------------------------------------------------------------

    def _normalize_entity_name(self, value: str) -> str:
        """Normalize an entity name: strip suffixes, lowercase, collapse whitespace."""
        result = _strip_entity_suffixes(value)
        result = result.lower()
        result = re.sub(r"\s+", " ", result).strip()
        return result

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _is_name_field(key: str) -> bool:
        """Check whether a field key looks like an entity-name field."""
        kl = key.lower().replace("_", " ").replace("-", " ")
        for nf in DataPreparationEngine._NAME_LIKE_FIELDS:
            if nf in kl:
                return True
        # Heuristic: field name ends with "name"
        if kl.endswith("name"):
            return True
        return False

    @staticmethod
    def _is_missing(value: Any) -> bool:
        """Return True if the value is effectively empty/missing."""
        if value is None:
            return True
        if isinstance(value, str):
            return value.strip() == ""
        if isinstance(value, (list, dict)):
            return len(value) == 0
        return False

    @staticmethod
    def _collect_text_fields(normalized: dict) -> str:
        """Concatenate string values for language detection."""
        parts: list[str] = []
        for val in normalized.values():
            if isinstance(val, str) and val.strip():
                parts.append(val.strip())
        return " ".join(parts)

    @staticmethod
    def _try_parse_date(value: str) -> str | None:
        """Attempt to parse a string as a date, return ISO-8601 or None."""
        v = value.strip()
        if not v:
            return None

        # Already ISO-like: YYYY-MM-DD...
        m = re.match(r"^(\d{4})-(\d{2})-(\d{2})([T ].*)?$", v)
        if m:
            return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"

        # YYYY/MM/DD
        m = re.match(r"^(\d{4})/(\d{2})/(\d{2})$", v)
        if m:
            return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"

        # MM/DD/YYYY or DD/MM/YYYY — ambiguous, try both heuristically
        m = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{4})$", v)
        if m:
            a, b, y = int(m.group(1)), int(m.group(2)), m.group(3)
            # If a > 12, treat as DD/MM/YYYY
            if a > 12:
                return f"{y}-{b:02d}-{a:02d}"
            # Otherwise assume MM/DD/YYYY (US convention)
            return f"{y}-{a:02d}-{b:02d}"

        # DD-Mon-YYYY e.g. "15-Jul-2026"
        m = re.match(
            r"^(\d{1,2})[- ](Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[- ](\d{4})$",
            v, re.IGNORECASE,
        )
        if m:
            months = {
                "jan": "01", "feb": "02", "mar": "03", "apr": "04",
                "may": "05", "jun": "06", "jul": "07", "aug": "08",
                "sep": "09", "oct": "10", "nov": "11", "dec": "12",
            }
            mon = months.get(m.group(2).lower()[:3], "01")
            return f"{m.group(3)}-{mon}-{int(m.group(1)):02d}"

        # YYYYMMDD
        m = re.match(r"^(\d{4})(\d{2})(\d{2})$", v)
        if m and 1900 <= int(m.group(1)) <= 2100:
            if 1 <= int(m.group(2)) <= 12 and 1 <= int(m.group(3)) <= 31:
                return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"

        return None

    @staticmethod
    def _try_parse_number(value: str) -> int | float | None:
        """Attempt to parse a pure numeric string."""
        v = value.strip().replace(",", "").replace(" ", "")
        if not v:
            return None

        # Signed integer
        if re.match(r"^[+-]?\d+$", v):
            return int(v)
        # Float
        if re.match(r"^[+-]?\d+\.\d+$", v):
            return float(v)
        # Scientific notation
        if re.match(r"^[+-]?\d+(\.\d+)?[eE][+-]?\d+$", v):
            return float(v)

        return None

    @staticmethod
    def _try_normalize_unit(value: str) -> dict | None:
        """Detect and normalize a numeric value with a unit suffix.

        Returns ``{"value": ..., "unit": "..."}`` or ``None``.
        """
        m = re.match(
            r"^([+-]?\d+(?:\.\d+)?)\s*(kg|g|mg|mcg|lb|oz|km|m|cm|mm|mi|yd|ft|in|"
            r"L|mL|uL|gal|qt|pt|°C|°F|K|USD|EUR|GBP|JPY|%|h|hr|hours|hours?|"
            r"min|mins|minutes|s|sec|secs|seconds|day|days|week|weeks|month|months|year|years)$",
            value.strip(), re.IGNORECASE,
        )
        if m:
            return {"value": float(m.group(1)), "unit": m.group(2).lower()}
        return None

    @staticmethod
    def _to_normalized(
        records: Union[list[dict], list[NormalizedRecord]],
    ) -> list[NormalizedRecord]:
        """Ensure input is a list of NormalizedRecords."""
        out: list[NormalizedRecord] = []
        for r in records:
            if isinstance(r, NormalizedRecord):
                out.append(r)
            elif isinstance(r, dict):
                out.append(NormalizedRecord(
                    original_record=r,
                    normalized_record=dict(r),
                ))
            else:
                raise TypeError(
                    f"Expected dict or NormalizedRecord, got {type(r).__name__}"
                )
        return out


# ---------------------------------------------------------------------------
# Module convenience
# ---------------------------------------------------------------------------

def create_preparation_engine(
    source_reliability: float = 0.5,
) -> DataPreparationEngine:
    """Factory for the preparation engine."""
    return DataPreparationEngine(source_reliability=source_reliability)
