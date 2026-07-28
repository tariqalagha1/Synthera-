"""State Machine — deterministic transitions including execution lifecycle.

Extended LifecycleStage adds pre-execution (RECEIVED, VALIDATED, AUTHORIZED)
and execution states (QUEUED, LEASED, EXECUTING, CHECKPOINTED, PAUSED,
RESUMING, AWAITING_VALIDATION, FAILED_RETRYABLE, FAILED_FINAL, CANCELLED,
TIMED_OUT).
"""
from synthera.state.schema import LifecycleStage, DecisionType

# ── Full allowed transitions (discovery + execution) ──

ALLOWED_TRANSITIONS: dict[LifecycleStage, list[LifecycleStage]] = {
    # Pre-execution
    LifecycleStage.RECEIVED: [
        LifecycleStage.VALIDATED,
        LifecycleStage.FAILED_FINAL,
        LifecycleStage.CANCELLED,
    ],
    LifecycleStage.VALIDATED: [
        LifecycleStage.AUTHORIZED,
        LifecycleStage.FAILED_FINAL,
        LifecycleStage.CANCELLED,
    ],
    LifecycleStage.AUTHORIZED: [
        LifecycleStage.QUEUED,          # execution path (bypass discovery)
        LifecycleStage.INTAKE,          # enter discovery pipeline
        LifecycleStage.FAILED_FINAL,
        LifecycleStage.CANCELLED,
    ],
    # Discovery pipeline (existing)
    LifecycleStage.INTAKE: [LifecycleStage.NORMALIZATION],
    LifecycleStage.NORMALIZATION: [LifecycleStage.DISCOVERY],
    LifecycleStage.DISCOVERY: [LifecycleStage.EVIDENCE_REVIEW],
    LifecycleStage.EVIDENCE_REVIEW: [
        LifecycleStage.MECHANISM_VALIDATION,
        LifecycleStage.REVISE,
        LifecycleStage.HOLD,
    ],
    LifecycleStage.MECHANISM_VALIDATION: [
        LifecycleStage.EXPERIMENTAL_READINESS,
        LifecycleStage.REVISE,
        LifecycleStage.HOLD,
        LifecycleStage.KILL,
    ],
    LifecycleStage.EXPERIMENTAL_READINESS: [
        LifecycleStage.TRANSLATIONAL_REVIEW,
        LifecycleStage.REVISE,
        LifecycleStage.KILL,
    ],
    LifecycleStage.TRANSLATIONAL_REVIEW: [
        LifecycleStage.RANKING,
        LifecycleStage.REVISE,
        LifecycleStage.HOLD,
        LifecycleStage.KILL,
    ],
    LifecycleStage.RANKING: [LifecycleStage.SCIENTIFIC_REVIEW],
    LifecycleStage.SCIENTIFIC_REVIEW: [
        LifecycleStage.GO,
        LifecycleStage.REVISE,
        LifecycleStage.HOLD,
        LifecycleStage.KILL,
    ],
    LifecycleStage.GO: [LifecycleStage.COMPLETE],
    LifecycleStage.REVISE: [
        LifecycleStage.NORMALIZATION,
        LifecycleStage.DISCOVERY,
        LifecycleStage.EVIDENCE_REVIEW,
        LifecycleStage.MECHANISM_VALIDATION,
        LifecycleStage.EXPERIMENTAL_READINESS,
        LifecycleStage.TRANSLATIONAL_REVIEW,
        LifecycleStage.RANKING,
        LifecycleStage.SCIENTIFIC_REVIEW,
    ],
    LifecycleStage.HOLD: [
        LifecycleStage.NORMALIZATION,
        LifecycleStage.DISCOVERY,
        LifecycleStage.EVIDENCE_REVIEW,
        LifecycleStage.MECHANISM_VALIDATION,
        LifecycleStage.EXPERIMENTAL_READINESS,
        LifecycleStage.TRANSLATIONAL_REVIEW,
        LifecycleStage.RANKING,
        LifecycleStage.SCIENTIFIC_REVIEW,
    ],
    LifecycleStage.KILL: [],  # terminal
    LifecycleStage.COMPLETE: [LifecycleStage.POST_MARKET_MONITORING],
    LifecycleStage.POST_MARKET_MONITORING: [LifecycleStage.INTAKE],
    # Execution
    LifecycleStage.QUEUED: [
        LifecycleStage.LEASED,
        LifecycleStage.CANCELLED,
        LifecycleStage.TIMED_OUT,
    ],
    LifecycleStage.LEASED: [
        LifecycleStage.EXECUTING,
        LifecycleStage.CANCELLED,
        LifecycleStage.TIMED_OUT,
    ],
    LifecycleStage.EXECUTING: [
        LifecycleStage.CHECKPOINTED,
        LifecycleStage.PAUSED,
        LifecycleStage.FAILED_RETRYABLE,
        LifecycleStage.FAILED_FINAL,
        LifecycleStage.CANCELLED,
        LifecycleStage.AWAITING_VALIDATION,
    ],
    LifecycleStage.CHECKPOINTED: [
        LifecycleStage.EXECUTING,
        LifecycleStage.AWAITING_VALIDATION,
        LifecycleStage.FAILED_RETRYABLE,
        LifecycleStage.CANCELLED,
    ],
    LifecycleStage.PAUSED: [
        LifecycleStage.RESUMING,
        LifecycleStage.CANCELLED,
    ],
    LifecycleStage.RESUMING: [
        LifecycleStage.EXECUTING,
        LifecycleStage.CANCELLED,
    ],
    LifecycleStage.AWAITING_VALIDATION: [
        LifecycleStage.COMPLETED,
        LifecycleStage.FAILED_RETRYABLE,
    ],
    LifecycleStage.FAILED_RETRYABLE: [
        LifecycleStage.QUEUED,
        LifecycleStage.FAILED_FINAL,
    ],
    LifecycleStage.FAILED_FINAL: [],  # terminal
    LifecycleStage.CANCELLED: [],     # terminal
    LifecycleStage.TIMED_OUT: [
        LifecycleStage.QUEUED,
        LifecycleStage.FAILED_FINAL,
    ],
}

# Normal forward flow
FORWARD_FLOW: list[LifecycleStage] = [
    LifecycleStage.INTAKE,
    LifecycleStage.NORMALIZATION,
    LifecycleStage.DISCOVERY,
    LifecycleStage.EVIDENCE_REVIEW,
    LifecycleStage.MECHANISM_VALIDATION,
    LifecycleStage.EXPERIMENTAL_READINESS,
    LifecycleStage.TRANSLATIONAL_REVIEW,
    LifecycleStage.RANKING,
    LifecycleStage.SCIENTIFIC_REVIEW,
    LifecycleStage.GO,
    LifecycleStage.COMPLETE,
]

# Terminal states
TERMINAL_STATES: set[LifecycleStage] = {
    LifecycleStage.KILL,
    LifecycleStage.COMPLETE,
    LifecycleStage.COMPLETED,
    LifecycleStage.FAILED_FINAL,
    LifecycleStage.CANCELLED,
}

# Stages that can REVISE
REVISABLE_STAGES: set[LifecycleStage] = {
    LifecycleStage.NORMALIZATION,
    LifecycleStage.DISCOVERY,
    LifecycleStage.EVIDENCE_REVIEW,
    LifecycleStage.MECHANISM_VALIDATION,
    LifecycleStage.EXPERIMENTAL_READINESS,
    LifecycleStage.TRANSLATIONAL_REVIEW,
    LifecycleStage.RANKING,
    LifecycleStage.SCIENTIFIC_REVIEW,
}

# Kill conditions
KILL_CONDITIONS = [
    "unacceptable_safety",
    "no_plausible_exposure",
    "irreproducible_signal",
    "strong_contradictory_evidence",
    "no_meaningful_unmet_need",
    "policy_violation",
    "cost_exceeds_value",
    "repeated_revision_without_information_gain",
]


def validate_transition(current: LifecycleStage, proposed: LifecycleStage) -> bool:
    """Check if a transition is allowed."""
    return proposed in ALLOWED_TRANSITIONS.get(current, [])


def next_forward_stage(current: LifecycleStage) -> LifecycleStage | None:
    """Get the next stage in the normal forward flow."""
    try:
        idx = FORWARD_FLOW.index(current)
        if idx + 1 < len(FORWARD_FLOW):
            return FORWARD_FLOW[idx + 1]
    except ValueError:
        pass
    return None


def is_terminal(stage: LifecycleStage) -> bool:
    return stage in TERMINAL_STATES


def is_execution_stage(stage: LifecycleStage) -> bool:
    """Whether this is an execution (not discovery pipeline) stage."""
    return stage in {
        LifecycleStage.QUEUED,
        LifecycleStage.LEASED,
        LifecycleStage.EXECUTING,
        LifecycleStage.CHECKPOINTED,
        LifecycleStage.PAUSED,
        LifecycleStage.RESUMING,
        LifecycleStage.AWAITING_VALIDATION,
        LifecycleStage.FAILED_RETRYABLE,
        LifecycleStage.FAILED_FINAL,
        LifecycleStage.CANCELLED,
        LifecycleStage.TIMED_OUT,
    }
