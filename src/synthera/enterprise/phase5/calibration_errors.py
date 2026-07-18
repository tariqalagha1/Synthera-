"""Phase 5D: Calibration Errors — typed error hierarchy."""

from __future__ import annotations


class CalibrationError(Exception):
    """Base exception for calibration errors."""
    pass


class CalibrationDimensionError(CalibrationError):
    """Error in a calibration dimension."""
    pass


class CalibrationMissingDimensionError(CalibrationDimensionError):
    """A required dimension is missing."""
    pass


class CalibrationInvalidProvenanceError(CalibrationError):
    """Provenance is corrupted or missing."""
    pass


class CalibrationInvalidClaimError(CalibrationError):
    """Claim is invalid for calibration."""
    pass


class CalibrationProfileError(CalibrationError):
    """Invalid or missing calibration profile."""
    pass


class CalibrationHardRuleError(CalibrationError):
    """A hard calibration rule was violated."""
    pass


class CalibrationMockDecisionError(CalibrationHardRuleError):
    """Rule 1: Mock-only claim cannot be fully decision-ready."""
    pass


class CalibrationContradictionCapError(CalibrationHardRuleError):
    """Rule 2: Material contradiction caps confidence."""
    pass


class CalibrationIndependenceError(CalibrationHardRuleError):
    """Rule 4: Insufficient independence caps confidence."""
    pass


class CalibrationRegistryError(CalibrationError):
    """Registry operation error."""
    pass
