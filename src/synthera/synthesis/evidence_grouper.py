"""
SC-01: Evidence Grouper

Groups persisted evidence records by shared themes (mechanisms, targets,
pathways, population) to enable structured claim extraction and causal grading.

Input:  Persisted evidence records (list of dicts from RuntimeStore)
Output: EvidenceGroups with supporting/opposing classification
"""

from __future__ import annotations
from typing import Any
from synthera.synthesis.models import EvidenceGroup


# ── Theme extraction keywords ──

MECHANISM_KEYWORDS = [
    "AMPK", "mTOR", "NF-kB", "TNF", "IL-6", "COX", "PPAR",
    "PI3K", "AKT", "MAPK", "JAK", "STAT", "WNT", "NOTCH",
    "SIRT1", "PGC-1α", "Nrf2", "TGF-β", "VEGF", "EGFR",
    "apoptosis", "autophagy", "inflammation", "oxidative stress",
    "insulin", "glucose", "metabolism", "mitochondrial",
    "senescence", "fibrosis", "angiogenesis", "neuroinflammation",
    "synaptic", "amyloid", "tau", "dopamine", "serotonin",
]

TARGET_KEYWORDS = [
    "receptor", "channel", "transporter", "enzyme", "kinase",
    "phosphatase", "GPCR", "ion channel", "pump",
]


class EvidenceGrouper:
    """Group evidence records by shared themes."""

    @staticmethod
    def group(evidence_records: list[dict], drug_name: str = "",
              disease_name: str = "") -> list[EvidenceGroup]:
        """Group evidence records by mechanism, target, or other themes.

        Args:
            evidence_records: List of evidence record dicts with keys:
                evidence_id, normalized_content, provenance_json
            drug_name: Drug under investigation (for context)
            disease_name: Target disease (for context)

        Returns:
            List of EvidenceGroup objects, sorted by supporting_count descending.
        """
        if not evidence_records:
            return []

        groups: dict[str, EvidenceGroup] = {}

        for rec in evidence_records:
            try:
                evidence_id = rec.get("evidence_id", "")
                content = rec.get("normalized_content", "")
                prov_json = rec.get("provenance_json", "{}")
                if isinstance(prov_json, str):
                    import json
                    prov = json.loads(prov_json)
                else:
                    prov = prov_json

                claim_type = prov.get("domain", "literature")
                title = prov.get("title", "")
                combined = f"{title} {content}" if content else title

                # Determine support direction (simple keyword heuristic)
                drug_lower = drug_name.lower()
                support_direction = EvidenceGrouper._classify_support(
                    combined, drug_lower)

                # Find themes
                themes = EvidenceGrouper._extract_themes(combined)

                for theme, value in themes:
                    key = f"{theme}:{value}"
                    if key not in groups:
                        groups[key] = EvidenceGroup(
                            theme=theme,
                            theme_value=value,
                        )
                    groups[key].claim_ids.append(evidence_id)
                    if support_direction == "supporting":
                        groups[key].supporting_count += 1
                    elif support_direction == "opposing":
                        groups[key].opposing_count += 1
                    else:
                        groups[key].neutral_count += 1

            except Exception:
                continue

        # Compute aggregate confidence per group
        for group in groups.values():
            total = (group.supporting_count + group.opposing_count
                     + group.neutral_count)
            if total > 0:
                group.aggregate_confidence = group.supporting_count / total
            # Highest causal level from claims in group (set later by grader)
            group.highest_causal_level = "L0"

        # Sort by supporting count
        return sorted(groups.values(),
                      key=lambda g: g.supporting_count, reverse=True)

    @staticmethod
    def _classify_support(text: str, drug_lower: str) -> str:
        """Classify whether text supports, opposes, or is neutral to drug."""
        text_lower = text.lower()
        if not drug_lower or drug_lower not in text_lower:
            return "neutral"

        # Positive indicators
        positive_words = [
            "effective", "beneficial", "improved", "reduced", "protective",
            "therapeutic", "significant", "positive", "success", "promising",
            "associated with reduced", "associated with lower",
            "associated with improved",
        ]
        # Negative indicators
        negative_words = [
            "ineffective", "harmful", "adverse", "toxic", "failed",
            "no effect", "no benefit", "increased risk", "worsened",
            "associated with increased", "not significant",
        ]

        pos_count = sum(1 for w in positive_words if w in text_lower)
        neg_count = sum(1 for w in negative_words if w in text_lower)

        if pos_count > neg_count:
            return "supporting"
        elif neg_count > pos_count:
            return "opposing"
        return "neutral"

    @staticmethod
    def _extract_themes(text: str) -> list[tuple[str, str]]:
        """Extract (theme_type, theme_value) pairs from text."""
        themes = []
        text_upper = text.upper()

        for kw in MECHANISM_KEYWORDS:
            if kw.upper() in text_upper:
                themes.append(("mechanism", kw))
                if len(themes) >= 5:  # Limit per record
                    break

        for kw in TARGET_KEYWORDS:
            if kw.upper() in text_upper:
                idx = text_upper.find(kw.upper())
                # Extract nearby words as the target name
                context = text[idx:idx + 80]
                themes.append(("target", context.split()[:3][-1] if len(
                    context.split()) > 2 else kw))
                break  # One target per record

        if not themes:
            themes.append(("mechanism", "general"))

        return themes
