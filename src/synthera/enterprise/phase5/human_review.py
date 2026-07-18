"""Phase 5H: Human Review Types — triggers, reviewers, actions, records."""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4


class ReviewTrigger(str, Enum):
    MATERIAL_UNRESOLVED_CONTRADICTION = "MATERIAL_UNRESOLVED_CONTRADICTION"
    VERIFIER_DISAGREEMENT = "VERIFIER_DISAGREEMENT"
    REGULATORY_SAFETY_CONFLICT = "REGULATORY_SAFETY_CONFLICT"
    HIGH_IMPACT_CLINICAL = "HIGH_IMPACT_CLINICAL"
    HIGH_VALUE_COMMERCIAL = "HIGH_VALUE_COMMERCIAL"
    PATENT_OWNERSHIP_CONFLICT = "PATENT_OWNERSHIP_CONFLICT"
    INSUFFICIENT_INDEPENDENCE = "INSUFFICIENT_INDEPENDENCE"
    PROVENANCE_IRREGULARITY = "PROVENANCE_IRREGULARITY"
    POLICY_EXCEPTION = "POLICY_EXCEPTION"
    OUTSIDE_AUTOMATED_SCOPE = "OUTSIDE_AUTOMATED_SCOPE"

class ReviewerAction(str, Enum):
    APPROVE = "APPROVE"
    APPROVE_WITH_CONDITIONS = "APPROVE_WITH_CONDITIONS"
    REJECT = "REJECT"
    REQUEST_CLARIFICATION = "REQUEST_CLARIFICATION"
    RETURN_FOR_REVISION = "RETURN_FOR_REVISION"
    ESCALATE = "ESCALATE"
    ABSTAIN = "ABSTAIN"
    OVERRIDE_WITH_JUSTIFICATION = "OVERRIDE_WITH_JUSTIFICATION"

class ReviewPriority(str, Enum):
    LOW = "LOW"; MEDIUM = "MEDIUM"; HIGH = "HIGH"; CRITICAL = "CRITICAL"

class ReviewStatus(str, Enum):
    PENDING = "PENDING"; IN_REVIEW = "IN_REVIEW"; APPROVED = "APPROVED"
    APPROVED_CONDITIONALLY = "APPROVED_CONDITIONALLY"; REJECTED = "REJECTED"
    CLARIFICATION_REQUESTED = "CLARIFICATION_REQUESTED"
    RETURNED = "RETURNED"; ESCALATED = "ESCALATED"; OVERDUE = "OVERDUE"

@dataclass
class Reviewer:
    reviewer_id: str = ""
    name: str = ""
    role: str = ""  # SCIENTIFIC_DIRECTOR, SAFETY_OFFICER, IP_COUNSEL, etc.
    conflict_of_interest: str = "NONE_DECLARED"
    is_simulated: bool = True

@dataclass
class ReviewRecord:
    review_id: str = field(default_factory=lambda: str(uuid4()))
    claim_id: str = ""; trigger: str = ""; priority: str = ReviewPriority.MEDIUM.value
    reviewer: Reviewer = field(default_factory=Reviewer)
    status: str = ReviewStatus.PENDING.value
    evidence_packet: dict = field(default_factory=dict)
    action: str = ""; rationale: str = ""; conditions: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    decided_at: str = ""; deadline: str = ""
    immutable: bool = False
    def to_dict(self):
        return {k: (str(v) if not isinstance(v, (list, dict)) else v) for k, v in self.__dict__.items()}
