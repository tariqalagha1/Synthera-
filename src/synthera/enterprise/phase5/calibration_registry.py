"""Phase 5D: Calibration Registry — append-only calibration store."""

from __future__ import annotations

from collections import OrderedDict

from .confidence_types import CalibrationRecord


class CalibrationRegistry:
    """Append-only registry for calibration records.

    New calibrations never delete previous results.
    """

    def __init__(self):
        self._records: OrderedDict[str, CalibrationRecord] = OrderedDict()
        self._claim_history: dict[str, list[str]] = {}

    def register(self, record: CalibrationRecord) -> CalibrationRecord:
        if record.calibration_id in self._records:
            raise ValueError(f"Calibration '{record.calibration_id}' already registered")
        self._records[record.calibration_id] = record
        cid = record.claim_id
        if cid not in self._claim_history:
            self._claim_history[cid] = []
        self._claim_history[cid].append(record.calibration_id)
        return record

    def get(self, calibration_id: str) -> CalibrationRecord:
        if calibration_id not in self._records:
            raise KeyError(f"Calibration '{calibration_id}' not found")
        return self._records[calibration_id]

    def get_latest(self, claim_id: str) -> CalibrationRecord | None:
        history = self._claim_history.get(claim_id, [])
        if not history:
            return None
        return self._records[history[-1]]

    def get_history(self, claim_id: str) -> list[CalibrationRecord]:
        history = self._claim_history.get(claim_id, [])
        return [self._records[bid] for bid in history if bid in self._records]

    def list_by_classification(self, classification: str) -> list[CalibrationRecord]:
        return [r for r in self._records.values() if r.confidence_classification == classification]

    def list_by_readiness(self, readiness: str) -> list[CalibrationRecord]:
        return [r for r in self._records.values() if r.decision_readiness == readiness]

    def list_by_evidence_validity(self, validity: str) -> list[CalibrationRecord]:
        return [r for r in self._records.values() if r.evidence_validity == validity]

    def list_by_profile(self, profile_id: str) -> list[CalibrationRecord]:
        return [r for r in self._records.values() if r.profile_id == profile_id]

    def list_fragile(self) -> list[CalibrationRecord]:
        return [r for r in self._records.values() if r.is_fragile]

    def list_all(self) -> list[CalibrationRecord]:
        return list(self._records.values())

    def count(self) -> int:
        return len(self._records)

    def clear(self) -> None:
        self._records.clear()
        self._claim_history.clear()

    def __len__(self) -> int:
        return len(self._records)
