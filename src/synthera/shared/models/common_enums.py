"""Canonical shared enums — unified across all Synthera capabilities.

Subsumes:
- H-Scraper ConfidenceLevel (HIGH/MEDIUM/LOW/UNKNOWN)
- Synthera ConfidenceLevel (HIGH/MODERATE/LOW/VERY_LOW)
- H-Scraper RiskLevel
- vision-alfa RiskLevel

Native. Zero legacy imports.
"""
from enum import Enum


class ConfidenceLevel(str, Enum):
    """Unified confidence enum. Subsumes all workspace variants."""
    HIGH = "HIGH"
    MODERATE = "MODERATE"
    LOW = "LOW"
    VERY_LOW = "VERY_LOW"
    UNKNOWN = "UNKNOWN"


class RiskLevel(str, Enum):
    """Unified risk enum."""
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MODERATE = "MODERATE"
    LOW = "LOW"
    NEGLIGIBLE = "NEGLIGIBLE"


class MissionState(str, Enum):
    """Mission lifecycle states — canonical, extended from LifecycleStage."""
    # Pre-execution
    RECEIVED = "RECEIVED"
    VALIDATED = "VALIDATED"
    AUTHORIZED = "AUTHORIZED"
    PLANNED = "PLANNED"
    INTAKE = "INTAKE"
    NORMALIZATION = "NORMALIZATION"
    DISCOVERY = "DISCOVERY"
    EVIDENCE_REVIEW = "EVIDENCE_REVIEW"
    MECHANISM_VALIDATION = "MECHANISM_VALIDATION"
    EXPERIMENTAL_READINESS = "EXPERIMENTAL_READINESS"
    TRANSLATIONAL_REVIEW = "TRANSLATIONAL_REVIEW"
    RANKING = "RANKING"
    SCIENTIFIC_REVIEW = "SCIENTIFIC_REVIEW"
    GO = "GO"
    REVISE = "REVISE"
    HOLD = "HOLD"
    KILL = "KILL"
    # Execution
    QUEUED = "QUEUED"
    LEASED = "LEASED"
    EXECUTING = "EXECUTING"
    CHECKPOINTED = "CHECKPOINTED"
    PAUSED = "PAUSED"
    RESUMING = "RESUMING"
    AWAITING_VALIDATION = "AWAITING_VALIDATION"
    # Terminal
    COMPLETED = "COMPLETED"
    FAILED_RETRYABLE = "FAILED_RETRYABLE"
    FAILED_FINAL = "FAILED_FINAL"
    CANCELLED = "CANCELLED"
    TIMED_OUT = "TIMED_OUT"
    POST_MARKET_MONITORING = "POST_MARKET_MONITORING"


class JobState(str, Enum):
    """Canonical job lifecycle states — single authority."""
    PENDING = "PENDING"
    QUEUED = "QUEUED"
    LEASED = "LEASED"
    EXECUTING = "EXECUTING"
    CHECKPOINTING = "CHECKPOINTING"
    CHECKPOINTED = "CHECKPOINTED"
    COMPLETED = "COMPLETED"
    FAILED_RETRYABLE = "FAILED_RETRYABLE"
    FAILED_FINAL = "FAILED_FINAL"
    CANCELLED = "CANCELLED"
    PAUSED = "PAUSED"
    TIMED_OUT = "TIMED_OUT"
