"""
MISSION 006A — Supervised Orchestration & Bounded Cascade Architecture
======================================================================
Versioned contracts, supervisor registry, cascade budget models.

Extends vision-alfa/guard/durable_executor.py (DurableActionExecutor, DurableJob, JobStatus)
and vision-alfa/guard/policy_gate.py (PolicyGate).
"""

from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, Set


# ═══════════════════════════════════════════════════════════════════
# ORGANIZATIONAL LEVELS
# ═══════════════════════════════════════════════════════════════════

class OrgLevel(str, Enum):
    """Five-level organizational hierarchy."""
    EXECUTIVE_AUTHORITY = "EXECUTIVE_AUTHORITY"       # Level 1
    MISSION_DIRECTOR = "MISSION_DIRECTOR"              # Level 2
    DOMAIN_SUPERVISOR = "DOMAIN_SUPERVISOR"             # Level 3
    SPECIALIST_WORKER = "SPECIALIST_WORKER"             # Level 4
    INDEPENDENT_VALIDATION = "INDEPENDENT_VALIDATION"   # Level 5


# ═══════════════════════════════════════════════════════════════════
# SUPERVISOR DOMAINS
# ═══════════════════════════════════════════════════════════════════

class SupervisorDomain(str, Enum):
    """Registered supervisor domains with capability declarations."""
    ARCHITECTURE = "architecture"
    ENGINEERING = "engineering"
    DURABLE_EXECUTION = "durable_execution"
    QUALITY_EVIDENCE = "quality_evidence"
    INFRASTRUCTURE = "infrastructure"
    PRODUCT_COMMERCIAL = "product_commercial"
    SCIENTIFIC = "scientific"
    SECURITY_DIRECTOR = "security_director"
    APPLICATION_SECURITY = "application_security"
    INFRASTRUCTURE_SECURITY = "infrastructure_security"
    IDENTITY_ACCESS = "identity_access"
    DATA_PRIVACY = "data_privacy"
    SUPPLY_CHAIN_SECURITY = "supply_chain_security"
    AI_AGENT_SECURITY = "ai_agent_security"
    OFFENSIVE_VALIDATION = "offensive_validation"


# ═══════════════════════════════════════════════════════════════════
# CASCADE DECISION OUTCOMES
# ═══════════════════════════════════════════════════════════════════

class CascadeDecision(str, Enum):
    """Deterministic outcome of a cascade admission evaluation."""
    ALLOW = "ALLOW"
    DENY = "DENY"
    DEFER = "DEFER"
    REDIRECT = "REDIRECT"
    ESCALATE = "ESCALATE"


# ═══════════════════════════════════════════════════════════════════
# CONTRACT: MissionContract (1)
# ═══════════════════════════════════════════════════════════════════

@dataclass
class MissionContract:
    """Top-level mission definition with scope, budget, and policy version."""
    contract_id: str = ""
    version: str = "1.0.0"
    mission_id: str = ""
    project_id: str = ""
    business_objective: str = ""
    authorized_scope: List[str] = field(default_factory=list)
    prohibited_domains: List[str] = field(default_factory=list)
    maximum_mission_depth: int = 3
    maximum_total_jobs: int = 100
    maximum_parallel_workers: int = 5
    maximum_retries_per_job: int = 2
    maximum_replan_cycles: int = 2
    maximum_supervisor_handoffs: int = 3
    cost_budget: float = 0.0
    token_budget: int = 0
    deadline_iso: str = ""
    policy_version: str = "1.0.0"
    require_human_approval: bool = True
    created_at: str = ""
    created_by: str = ""

    def __post_init__(self):
        if not self.contract_id:
            self.contract_id = f"MC-{uuid.uuid4().hex[:8]}"
        if not self.mission_id:
            self.mission_id = f"M-{uuid.uuid4().hex[:8]}"
        if not self.created_at:
            self.created_at = datetime.now(timezone.utc).isoformat()


# ═══════════════════════════════════════════════════════════════════
# CONTRACT: SupervisorContract (2)
# ═══════════════════════════════════════════════════════════════════

@dataclass
class SupervisorContract:
    """Defines a registered supervisor's domain, capabilities, and constraints."""
    contract_id: str = ""
    version: str = "1.0.0"
    supervisor_id: str = ""
    domain: SupervisorDomain = SupervisorDomain.ARCHITECTURE
    org_level: OrgLevel = OrgLevel.DOMAIN_SUPERVISOR
    registered_capabilities: List[str] = field(default_factory=list)
    registered_workers: List[str] = field(default_factory=list)
    max_active_workers: int = 5
    allowed_tools: List[str] = field(default_factory=list)
    allowed_paths: List[str] = field(default_factory=list)
    can_handoff_to: List[SupervisorDomain] = field(default_factory=list)
    can_delegate: bool = True
    can_approve_own_output: bool = False
    created_at: str = ""

    def __post_init__(self):
        if not self.contract_id:
            self.contract_id = f"SC-{uuid.uuid4().hex[:8]}"
        if not self.supervisor_id:
            self.supervisor_id = f"SUP-{uuid.uuid4().hex[:8]}"
        if not self.created_at:
            self.created_at = datetime.now(timezone.utc).isoformat()


# ═══════════════════════════════════════════════════════════════════
# CONTRACT: WorkerCapabilityContract (3)
# ═══════════════════════════════════════════════════════════════════

@dataclass
class WorkerCapabilityContract:
    """Declares a worker's capabilities, domain, and constraints."""
    contract_id: str = ""
    version: str = "1.0.0"
    worker_id: str = ""
    supervisor_id: str = ""
    domain: SupervisorDomain = SupervisorDomain.ARCHITECTURE
    org_level: OrgLevel = OrgLevel.SPECIALIST_WORKER
    capabilities: List[str] = field(default_factory=list)
    can_spawn: bool = False
    can_delegate: bool = False
    can_validate: bool = False
    allowed_tools: List[str] = field(default_factory=list)
    allowed_paths: List[str] = field(default_factory=list)
    created_at: str = ""

    def __post_init__(self):
        if not self.contract_id:
            self.contract_id = f"WC-{uuid.uuid4().hex[:8]}"
        if not self.worker_id:
            self.worker_id = f"WRK-{uuid.uuid4().hex[:8]}"
        if not self.created_at:
            self.created_at = datetime.now(timezone.utc).isoformat()


# ═══════════════════════════════════════════════════════════════════
# CONTRACT: DelegationContract (4)
# ═══════════════════════════════════════════════════════════════════

@dataclass
class DelegationContract:
    """Binds a specific task delegation with scope, budget, and acceptance criteria."""
    contract_id: str = ""
    version: str = "1.0.0"
    mission_id: str = ""
    parent_job_id: str = ""
    source: str = ""           # delegating supervisor/worker ID
    destination: str = ""       # receiving worker ID
    reason: str = ""
    scope: str = ""
    evidence_references: List[str] = field(default_factory=list)
    expected_output: str = ""
    acceptance_criteria: List[str] = field(default_factory=list)
    allowed_tools: List[str] = field(default_factory=list)
    allowed_paths: List[str] = field(default_factory=list)
    token_budget: int = 0
    time_budget_seconds: int = 300
    cost_budget: float = 0.0
    deadline_iso: str = ""
    return_destination: str = ""  # where to send results
    idempotency_key: str = ""
    created_at: str = ""

    def __post_init__(self):
        if not self.contract_id:
            self.contract_id = f"DC-{uuid.uuid4().hex[:8]}"
        if not self.idempotency_key:
            self.idempotency_key = f"{self.mission_id}-{self.parent_job_id}-{self.source}-{self.destination}-{uuid.uuid4().hex[:8]}"
        if not self.created_at:
            self.created_at = datetime.now(timezone.utc).isoformat()


# ═══════════════════════════════════════════════════════════════════
# CONTRACT: TypedHandoffContract (5)
# ═══════════════════════════════════════════════════════════════════

@dataclass
class TypedHandoffContract:
    """Cross-supervisor handoff with typed routing reason."""
    contract_id: str = ""
    version: str = "1.0.0"
    mission_id: str = ""
    source_supervisor_id: str = ""
    source_domain: SupervisorDomain = SupervisorDomain.ARCHITECTURE
    destination_supervisor_id: str = ""
    destination_domain: SupervisorDomain = SupervisorDomain.ARCHITECTURE
    handoff_reason: str = ""
    evidence_references: List[str] = field(default_factory=list)
    expected_capability: str = ""
    idempotency_key: str = ""
    created_at: str = ""

    def __post_init__(self):
        if not self.contract_id:
            self.contract_id = f"TH-{uuid.uuid4().hex[:8]}"
        if not self.created_at:
            self.created_at = datetime.now(timezone.utc).isoformat()


# ═══════════════════════════════════════════════════════════════════
# CONTRACT: FindingContract (6)
# ═══════════════════════════════════════════════════════════════════

@dataclass
class FindingContract:
    """A validated finding that may trigger downstream jobs."""
    contract_id: str = ""
    version: str = "1.0.0"
    finding_id: str = ""
    mission_id: str = ""
    parent_job_id: str = ""
    title: str = ""
    description: str = ""
    severity: str = ""         # CRITICAL, HIGH, MEDIUM, LOW
    confidence: float = 0.0   # 0.0 to 1.0
    validated: bool = False
    validated_by: str = ""     # must differ from producer
    produced_by: str = ""      # worker/supervisor who found it
    evidence_hash: str = ""
    semantic_fingerprint: str = ""  # for duplicate detection
    disposition: str = ""      # ACCEPTED, REJECTED, DEFERRED
    created_at: str = ""

    def __post_init__(self):
        if not self.contract_id:
            self.contract_id = f"FC-{uuid.uuid4().hex[:8]}"
        if not self.finding_id:
            self.finding_id = f"FIND-{uuid.uuid4().hex[:8]}"
        if not self.created_at:
            self.created_at = datetime.now(timezone.utc).isoformat()
        if not self.semantic_fingerprint:
            content = f"{self.title}|{self.description}|{self.severity}"
            self.semantic_fingerprint = hashlib.sha256(content.encode()).hexdigest()[:16]


# ═══════════════════════════════════════════════════════════════════
# CONTRACT: EvidenceContract (7)
# ═══════════════════════════════════════════════════════════════════

@dataclass
class EvidenceContract:
    """An evidence record with integrity hash and provenance."""
    contract_id: str = ""
    version: str = "1.0.0"
    evidence_id: str = ""
    mission_id: str = ""
    job_id: str = ""
    source: str = ""
    data: Dict[str, Any] = field(default_factory=dict)
    integrity_hash: str = ""
    provenance_chain: List[str] = field(default_factory=list)
    validated: bool = False
    validated_by: str = ""
    created_at: str = ""

    def __post_init__(self):
        if not self.contract_id:
            self.contract_id = f"EC-{uuid.uuid4().hex[:8]}"
        if not self.evidence_id:
            self.evidence_id = f"EV-{uuid.uuid4().hex[:8]}"
        if not self.created_at:
            self.created_at = datetime.now(timezone.utc).isoformat()
        if not self.integrity_hash:
            content = f"{self.source}|{self.job_id}|{str(self.data)}"
            self.integrity_hash = hashlib.sha256(content.encode()).hexdigest()


# ═══════════════════════════════════════════════════════════════════
# CONTRACT: ValidationContract (8)
# ═══════════════════════════════════════════════════════════════════

@dataclass
class ValidationContract:
    """Independent validation of a job's output."""
    contract_id: str = ""
    version: str = "1.0.0"
    validation_id: str = ""
    mission_id: str = ""
    job_id: str = ""
    validator_id: str = ""     # must differ from producer
    producer_id: str = ""
    result: str = ""           # ACCEPTED, REJECTED, INCONCLUSIVE
    evidence_hashes: List[str] = field(default_factory=list)
    finding_ids: List[str] = field(default_factory=list)
    reason: str = ""
    created_at: str = ""

    def __post_init__(self):
        if not self.contract_id:
            self.contract_id = f"VC-{uuid.uuid4().hex[:8]}"
        if not self.validation_id:
            self.validation_id = f"VAL-{uuid.uuid4().hex[:8]}"
        if not self.created_at:
            self.created_at = datetime.now(timezone.utc).isoformat()
        if self.validator_id and self.validator_id == self.producer_id:
            raise ValueError("Self-validation rejected: validator must differ from producer")


# ═══════════════════════════════════════════════════════════════════
# CONTRACT: CascadeBudget (9)
# ═══════════════════════════════════════════════════════════════════

@dataclass
class CascadeBudget:
    """Tracks remaining cascade budget for a mission subtree."""
    contract_id: str = ""
    version: str = "1.0.0"
    mission_id: str = ""
    parent_job_id: str = ""
    depth_remaining: int = 3
    children_remaining: int = 3
    retries_remaining: int = 2
    replans_remaining: int = 2
    handoffs_remaining: int = 3
    token_budget_remaining: int = -1       # -1 = unlimited/unset
    cost_budget_remaining: float = -1.0    # -1.0 = unlimited/unset
    time_budget_remaining_seconds: int = -1 # -1 = unlimited/unset
    expired: bool = False
    created_at: str = ""

    def __post_init__(self):
        if not self.contract_id:
            self.contract_id = f"CB-{uuid.uuid4().hex[:8]}"
        if not self.created_at:
            self.created_at = datetime.now(timezone.utc).isoformat()
        # Sentinels: -1 means "not tracked" → set reasonable defaults
        if self.token_budget_remaining == -1:
            self.token_budget_remaining = 100000
        if self.cost_budget_remaining == -1.0:
            self.cost_budget_remaining = 1000.0
        if self.time_budget_remaining_seconds == -1:
            self.time_budget_remaining_seconds = 86400  # 24 hours

    def is_exhausted(self) -> bool:
        """Return True if any non-negative budget dimension is exhausted.
        Negative values (-1) mean unlimited/not tracked."""
        return (
            (self.depth_remaining >= 0 and self.depth_remaining <= 0)
            or (self.children_remaining >= 0 and self.children_remaining <= 0)
            or (self.retries_remaining >= 0 and self.retries_remaining <= 0)
            or (self.replans_remaining >= 0 and self.replans_remaining <= 0)
            or (self.handoffs_remaining >= 0 and self.handoffs_remaining <= 0)
            or (self.token_budget_remaining >= 0 and self.token_budget_remaining <= 0)
            or (self.cost_budget_remaining >= 0.0 and self.cost_budget_remaining <= 0.0)
            or (self.time_budget_remaining_seconds >= 0 and self.time_budget_remaining_seconds <= 0)
            or self.expired
        )


# ═══════════════════════════════════════════════════════════════════
# CONTRACT: ApprovalRequest (10)
# ═══════════════════════════════════════════════════════════════════

@dataclass
class ApprovalRequest:
    """Human approval request for consequential actions."""
    contract_id: str = ""
    version: str = "1.0.0"
    request_id: str = ""
    mission_id: str = ""
    job_id: str = ""
    action: str = ""
    reason: str = ""
    risk_level: str = ""       # LOW, MEDIUM, HIGH, CRITICAL
    requested_by: str = ""
    deadline_iso: str = ""
    status: str = "PENDING"    # PENDING, APPROVED, REJECTED, EXPIRED
    approved_by: str = ""
    created_at: str = ""

    def __post_init__(self):
        if not self.contract_id:
            self.contract_id = f"AR-{uuid.uuid4().hex[:8]}"
        if not self.request_id:
            self.request_id = f"APR-{uuid.uuid4().hex[:8]}"
        if not self.created_at:
            self.created_at = datetime.now(timezone.utc).isoformat()


# ═══════════════════════════════════════════════════════════════════
# CONTRACT: CompletionEnvelope (11)
# ═══════════════════════════════════════════════════════════════════

@dataclass
class CompletionEnvelope:
    """Final completion package for a job/phase/mission."""
    contract_id: str = ""
    version: str = "1.0.0"
    envelope_id: str = ""
    mission_id: str = ""
    job_id: str = ""
    phase_id: str = ""
    status: str = ""           # COMPLETED, FAILED, CANCELLED
    findings: List[str] = field(default_factory=list)       # finding_ids
    evidence_hashes: List[str] = field(default_factory=list)
    validation_id: str = ""
    token_cost: int = 0
    time_cost_seconds: float = 0.0
    cost: float = 0.0
    retries_used: int = 0
    handoffs_used: int = 0
    produced_by: str = ""
    validated_by: str = ""
    created_at: str = ""

    def __post_init__(self):
        if not self.contract_id:
            self.contract_id = f"CE-{uuid.uuid4().hex[:8]}"
        if not self.envelope_id:
            self.envelope_id = f"ENV-{uuid.uuid4().hex[:8]}"
        if not self.created_at:
            self.created_at = datetime.now(timezone.utc).isoformat()


# ═══════════════════════════════════════════════════════════════════
# SUPERVISOR REGISTRY ENTRY
# ═══════════════════════════════════════════════════════════════════

@dataclass
class SupervisorRegistryEntry:
    """A registered supervisor in the organization."""
    contract: SupervisorContract
    active_workers: int = 0
    total_jobs_processed: int = 0
    active_handoffs: int = 0
    registered_at: str = ""

    def __post_init__(self):
        if not self.registered_at:
            self.registered_at = datetime.now(timezone.utc).isoformat()

    def can_accept_work(self) -> bool:
        """Check if supervisor has capacity for more workers."""
        return self.active_workers < self.contract.max_active_workers

    def can_handoff_to(self, domain: SupervisorDomain) -> bool:
        """Check if this supervisor can hand off to the given domain."""
        return domain in self.contract.can_handoff_to


# ═══════════════════════════════════════════════════════════════════
# CASCADE ADMISSION RESULT
# ═══════════════════════════════════════════════════════════════════

@dataclass
class CascadeAdmissionResult:
    """Result of evaluating cascade admission rules."""
    decision: CascadeDecision
    reason: str
    finding_id: str = ""
    destination_supervisor_id: str = ""
    destination_domain: Optional[SupervisorDomain] = None
    rule_version: str = "1.0.0"
    evaluated_at: str = ""
    contract_id: str = ""

    def __post_init__(self):
        if not self.evaluated_at:
            self.evaluated_at = datetime.now(timezone.utc).isoformat()
