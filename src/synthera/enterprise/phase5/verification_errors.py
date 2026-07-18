"""Phase 5C: Verification Errors — typed error hierarchy."""

from __future__ import annotations


class VerificationError(Exception):
    """Base exception for all verification-related errors."""
    pass


class VerificationInfrastructureError(VerificationError):
    """Verification infrastructure failure."""
    pass


class VerificationContextError(VerificationError):
    """Verification context separation failure."""
    pass


class IndependenceViolationError(VerificationContextError):
    """Independent verifier received primary verdict or rationale."""
    pass


class VerificationEvidenceError(VerificationError):
    """Evidence-related verification error."""
    pass


class EvidenceSilentlyDiscardedError(VerificationEvidenceError):
    """Evidence was silently excluded without reason."""
    pass


class VerificationPolicyError(VerificationError):
    """Verification policy violation."""
    pass


class WeakEvidenceConfirmationError(VerificationPolicyError):
    """Agreement on weak evidence cannot confirm (adjudication rule 1)."""
    pass


class SourceMajorityError(VerificationPolicyError):
    """Source count cannot override quality (adjudication rule 2)."""
    pass


class MaterialContradictionBlockError(VerificationPolicyError):
    """Material unresolved contradiction blocks confirmation (adjudication rule 6)."""
    pass


class MockValidationError(VerificationPolicyError):
    """Mock evidence cannot establish live external validation."""
    pass


class VerificationIntegrityError(VerificationError):
    """Integrity or fingerprint mismatch."""
    pass


class VerificationRegistryError(VerificationError):
    """Registry operation error."""
    pass


class VerificationDuplicateError(VerificationRegistryError):
    """Duplicate verification registration."""
    pass


class VerificationNotFoundError(VerificationRegistryError):
    """Verification record not found."""
    pass
