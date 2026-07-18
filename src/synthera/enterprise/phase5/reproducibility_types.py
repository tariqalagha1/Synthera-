"""Phase 5F: Reproducibility Types — stability metrics, run records, classifications."""

from __future__ import annotations
import hashlib, json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4


@dataclass
class ReproducibilityRun:
    run_id: str = field(default_factory=lambda: str(uuid4()))
    sequence: int = 0
    baseline: bool = False
    start_time: str = ""
    end_time: str = ""
    input_fingerprint: str = ""
    output_fingerprint: str = ""
    config_fingerprint: str = ""
    policy_versions: dict = field(default_factory=dict)
    completion_status: str = "PENDING"
    results: dict = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)


@dataclass
class StabilityMetrics:
    claim_preservation: float = 100.0
    evidence_overlap: float = 100.0
    verification_stability: float = 100.0
    contradiction_preservation: float = 100.0
    calibration_stability: float = 100.0
    decision_stability: float = 100.0
    classification: str = "PENDING"
    violations: list[str] = field(default_factory=list)


@dataclass
class ReproducibilityRecord:
    qualification_id: str = field(default_factory=lambda: str(uuid4()))
    baseline_run_id: str = ""
    repeated_run_ids: list[str] = field(default_factory=list)
    threshold_set_id: str = ""
    stability_classification: str = ""
    metrics: StabilityMetrics = field(default_factory=StabilityMetrics)
    decision_stable: bool = True
    controlled_variations: list[dict] = field(default_factory=list)
    instabilities: list[dict] = field(default_factory=list)
    limitations: list[str] = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class RunComparison:
    run_a: str = ""
    run_b: str = ""
    claim_match: float = 0.0
    evidence_match: float = 0.0
    verdict_match: bool = False
    calibration_delta: float = 0.0
    decision_match: bool = False
    differences: list[str] = field(default_factory=list)
    attribution: str = ""


def fingerprint_dict(d: dict) -> str:
    return hashlib.sha256(json.dumps(d, sort_keys=True, default=str).encode()).hexdigest()[:32]
