"""Phase 5D: Sensitivity Analyzer — deterministic perturbation testing.

Tests calibration stability under single-factor changes.
Fragility detected when a small change causes classification shift.
"""

from __future__ import annotations

from .confidence_types import (
    CalibrationRecord,
    FRAGILITY_THRESHOLD,
    SensitivityResult,
)
from .confidence_calibrator import ConfidenceCalibrator


class SensitivityAnalyzer:
    """Runs deterministic sensitivity perturbations on calibrations."""

    def __init__(self, calibrator: ConfidenceCalibrator):
        self.calibrator = calibrator

    def analyze(self, claim, bundle) -> list[SensitivityResult]:
        return self.calibrator.sensitivity_analysis(claim, bundle)

    def check_fragility(self, results: list[SensitivityResult]) -> bool:
        """True if any perturbation causes fragility."""
        return any(r.is_fragile for r in results)

    def most_influential(self, results: list[SensitivityResult]) -> str:
        """Return the most influential factor."""
        if not results:
            return "none"
        return max(results, key=lambda r: abs(r.aggregate_delta)).most_influential
