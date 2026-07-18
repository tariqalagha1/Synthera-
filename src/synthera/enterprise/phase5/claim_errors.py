"""Phase 5B: Claim Errors — typed error hierarchy for claim operations."""

from __future__ import annotations


class ClaimError(Exception):
    """Base exception for all claim-related errors."""
    pass


class ClaimRegistryError(ClaimError):
    """Error in claim registry operations."""
    pass


class ClaimDuplicateError(ClaimRegistryError):
    """Attempted to register a duplicate claim ID."""
    pass


class ClaimNotFoundError(ClaimRegistryError):
    """Referenced claim not found in registry."""
    pass


class ClaimClassError(ClaimError):
    """Invalid or missing claim class."""
    pass


class ClaimStatusError(ClaimError):
    """Error in claim status or lifecycle."""
    pass


class ClaimLifecycleError(ClaimStatusError):
    """Invalid lifecycle transition attempted."""
    pass


class ClaimTransitionBlockedError(ClaimLifecycleError):
    """A lifecycle transition was blocked by a hard rule."""
    pass


class ClaimEvidenceError(ClaimError):
    """Error in claim-evidence relationship."""
    pass


class ClaimEvidenceNotFoundError(ClaimEvidenceError):
    """Referenced evidence not found."""
    pass


class ClaimEvidenceDuplicateError(ClaimEvidenceError):
    """Duplicate evidence relationship attempted."""
    pass


class ClaimEvidenceConflictError(ClaimEvidenceError):
    """Conflicting evidence relationship (e.g., SUPPORTS + OPPOSES same evidence)."""
    pass


class ClaimProvenanceError(ClaimError):
    """Error in provenance operations."""
    pass


class ClaimProvenanceImmutableError(ClaimProvenanceError):
    """Attempted to modify immutable provenance."""
    pass


class ClaimContradictionError(ClaimError):
    """Error in contradiction handling."""
    pass


class ClaimHardRuleError(ClaimError):
    """A hard rule was violated."""
    pass


class ClaimUnsupportedPromotionError(ClaimHardRuleError):
    """Rule 1: Attempted to promote claim without evidence (hard rule violation)."""
    pass


class ClaimMockValidationError(ClaimHardRuleError):
    """Rule 2: Mock-only claim cannot be marked as externally validated (hard rule violation)."""
    pass


class ClaimContradictionDiscardError(ClaimHardRuleError):
    """Rule 3: Attempted to discard or collapse contradictions (hard rule violation)."""
    pass


class ClaimProvenanceDeletionError(ClaimHardRuleError):
    """Rule 4: Attempted to silently delete provenance (hard rule violation)."""
    pass


class ClaimMissingClassError(ClaimHardRuleError):
    """Rule 5: Claim missing primary class (hard rule violation)."""
    pass


class ClaimScopeRemovalError(ClaimHardRuleError):
    """Rule 6: Attempted to remove material qualifiers (hard rule violation)."""
    pass


class ClaimConfidenceFabricationError(ClaimHardRuleError):
    """Rule 7: Attempted to fabricate confidence score in Phase 5B (hard rule violation)."""
    pass


class ClaimVerificationFabricationError(ClaimHardRuleError):
    """Rule 8: Attempted to fabricate independent verification in Phase 5B (hard rule violation)."""
    pass


class ClaimEvidenceModeError(ClaimHardRuleError):
    """Rule 9: Evidence mode not propagated (hard rule violation)."""
    pass


class ClaimMergeError(ClaimError):
    """Error in claim merge/split operations."""
    pass


class ClaimMergeClassError(ClaimMergeError):
    """Incompatible primary claim classes during merge."""
    pass
