"""
Synthera-2 Scientific Synthesis Layer (R3)

Absorbed from TDTE native runtime into the canonical production workflow.
Provides: evidence grouping (SC-01), claim extraction (SC-02),
causal grading L0-L6 (SC-03), contradiction analysis (SC-04 placeholder).

No TDTE imports. No sibling-workspace imports. Native Synthera-2 only.
"""

from synthera.synthesis.models import (
    CausalLevel,
    VerificationStatus,
    ScientificClaim,
    Contradiction,
    EvidenceGroup,
    SynthesisResult,
)
from synthera.synthesis.evidence_grouper import EvidenceGrouper
from synthera.synthesis.causal_grader import CausalGrader
from synthera.synthesis.claim_extractor import ClaimExtractor
from synthera.synthesis.node import node_synthesize, SynthesisController

__all__ = [
    "CausalLevel",
    "VerificationStatus",
    "ScientificClaim",
    "Contradiction",
    "EvidenceGroup",
    "SynthesisResult",
    "EvidenceGrouper",
    "CausalGrader",
    "ClaimExtractor",
    "node_synthesize",
    "SynthesisController",
]
