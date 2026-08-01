"""
SC-03: Causal Grader (L0-L6)

Rule-based assignment of causal evidence level from source metadata.
Absorbed from TDTE CausalLevel ladder into native Synthera-2 production.

Grading rules:
  L6 — Multiple independent RCTs or meta-analyses
  L5 — Single RCT showing causal effect in humans
  L4 — Controlled observational / cohort study
  L3 — Correlational evidence + mechanistic support
  L2 — Case report / exploratory human
  L1 — In vitro / animal / preclinical
  L0 — Unsourced / internal knowledge only → flag INV-006
"""

from __future__ import annotations
from typing import Any


class CausalGrader:
    """Assign causal evidence levels from publication type and study design."""

    # Publication type → base causal level
    _PUBLICATION_TYPE_LEVEL = {
        "meta-analysis": "L6",
        "systematic review": "L6",
        "randomized controlled trial": "L5",
        "rct": "L5",
        "clinical trial": "L5",
        "controlled trial": "L5",
        "cohort study": "L4",
        "case-control": "L4",
        "observational study": "L4",
        "longitudinal study": "L4",
        "cross-sectional": "L3",
        "case series": "L2",
        "case report": "L2",
        "review": "L2",
        "narrative review": "L2",
        "expert opinion": "L1",
        "animal study": "L1",
        "in vivo": "L1",
        "in vitro": "L1",
        "preclinical": "L1",
        "molecular": "L1",
        "computational": "L1",
    }

    # Species → minimum level
    _SPECIES_LEVEL = {
        "human": "L2",
        "humans": "L2",
        "homo sapiens": "L2",
        "mouse": "L1",
        "mice": "L1",
        "rat": "L1",
        "rats": "L1",
        "primate": "L1",
        "canine": "L1",
        "zebrafish": "L1",
        "drosophila": "L1",
        "c. elegans": "L1",
        "in silico": "L1",
    }

    # Study design keywords → level bump
    _DESIGN_BUMP = {
        "randomized": 1,
        "double-blind": 1,
        "placebo-controlled": 1,
        "multicenter": 0.5,
        "multicentre": 0.5,
        "large cohort": 1,
        "prospective": 0.5,
        "meta": 2,
    }

    @classmethod
    def grade(
        cls,
        publication_type: str = "",
        study_design: str = "",
        species: str = "",
        sample_size: str = "",
        has_comparator: bool = False,
    ) -> str:
        """Assign causal level L0-L6 from source metadata.

        Args:
            publication_type: e.g., "randomized controlled trial", "review"
            study_design: Additional design details
            species: Study species (human, mouse, etc.)
            sample_size: Sample size string
            has_comparator: Whether study has a comparator arm

        Returns:
            Causal level string: "L0" through "L6"
        """
        # Step 1: Get base level from publication type
        pt_lower = publication_type.lower().strip()
        base_level = "L1"  # Default: low evidence

        for key, level in cls._PUBLICATION_TYPE_LEVEL.items():
            if key in pt_lower:
                base_level = level
                break

        # Step 2: Species constraint (cap non-human at species max)
        species_lower = species.lower().strip()
        if species_lower and species_lower != "human" and species_lower != "humans":
            if species_lower in cls._SPECIES_LEVEL:
                species_max = cls._SPECIES_LEVEL[species_lower]
                base_num = cls._level_to_num(base_level)
                species_num = cls._level_to_num(species_max)
                base_num = min(base_num, species_num)
                base_level = cls._num_to_level(base_num)

        # Step 3: Study design bumps
        design_lower = study_design.lower().strip()
        bump = 0.0
        for key, value in cls._DESIGN_BUMP.items():
            if key in design_lower or key in pt_lower:
                bump += value

        if has_comparator:
            bump += 0.5

        # Step 4: Sample size boost
        if sample_size:
            try:
                n = cls._parse_sample_size(sample_size)
                if n >= 10000:
                    bump += 1
                elif n >= 1000:
                    bump += 0.5
                elif n >= 100:
                    bump += 0.25
            except (ValueError, TypeError):
                pass

        # Step 5: Compute final level
        base_num = cls._level_to_num(base_level)
        final_num = min(6, base_num + int(bump))  # Cap at L6
        final_num = max(0, final_num)               # Floor at L0

        return cls._num_to_level(final_num)

    @classmethod
    def grade_from_evidence(cls, evidence_record: dict) -> str:
        """Grade a single evidence record from its provenance metadata.

        Args:
            evidence_record: RuntimeStore evidence record dict with
                provenance_json containing publication metadata.

        Returns:
            Causal level string: "L0" through "L6"
        """
        prov = evidence_record.get("provenance_json", "{}")
        if isinstance(prov, str):
            import json
            try:
                prov = json.loads(prov)
            except (json.JSONDecodeError, TypeError):
                prov = {}

        pub_type = prov.get("publication_type",
                            prov.get("study_type", ""))
        design = prov.get("study_design", "")
        species = prov.get("species", "human")  # Default: assume human
        sample_size = prov.get("sample_size", "")

        return cls.grade(
            publication_type=pub_type,
            study_design=design,
            species=species,
            sample_size=str(sample_size) if sample_size else "",
        )

    @staticmethod
    def _level_to_num(level: str) -> int:
        """Convert 'L3' → 3."""
        return int(level[1]) if len(level) >= 2 and level[0] == 'L' else 0

    @staticmethod
    def _num_to_level(num: int) -> str:
        """Convert 3 → 'L3'."""
        return f"L{max(0, min(6, num))}"

    @staticmethod
    def _parse_sample_size(s: str) -> int:
        """Parse sample size from various formats."""
        s = s.strip().lower().replace(",", "")
        # Handle "n=1234" format
        if "n=" in s:
            s = s.split("n=")[1].split()[0]
        # Handle "1234 patients" format
        s = s.split()[0]
        return int(s)
