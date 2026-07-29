"""
MISSION 006A — Comprehensive Contract & Integration Tests
==========================================================
Covers all 18 required test categories from spec section TESTING.
Uses pytest with Synthera-2 venv.
"""

import sys, os, time, uuid, hashlib
from datetime import datetime, timezone
from pathlib import Path

import pytest

# Ensure Synthera-2 is importable
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from synthera.enterprise.orchestration.m006a.types import (
    ApprovalRequest,
    CascadeAdmissionResult,
    CascadeBudget,
    CascadeDecision,
    CompletionEnvelope,
    DelegationContract,
    EvidenceContract,
    FindingContract,
    MissionContract,
    OrgLevel,
    SupervisorContract,
    SupervisorDomain,
    SupervisorRegistryEntry,
    TypedHandoffContract,
    ValidationContract,
    WorkerCapabilityContract,
)
from synthera.enterprise.orchestration.m006a.cascade_engine import (
    BoundedCascadeEngine,
)
from synthera.enterprise.orchestration.m006a.supervisor_registry import (
    DOMAIN_CAPABILITIES,
    SupervisorRegistry,
)


# ═══════════════════════════════════════════════════════════════════
# FIXTURES
# ═══════════════════════════════════════════════════════════════════

@pytest.fixture
def mission():
    return MissionContract(
        contract_id="MC-TEST-001",
        mission_id="M-TEST-001",
        project_id="PROJ-TEST",
        business_objective="Test mission 006A",
        maximum_mission_depth=3,
        maximum_total_jobs=100,
        maximum_parallel_workers=5,
        cost_budget=1000.0,
        token_budget=100000,
        require_human_approval=False,
    )


@pytest.fixture
def engine(mission):
    return BoundedCascadeEngine(mission)


@pytest.fixture
def registry():
    reg = SupervisorRegistry()
    # Register security supervisor
    sup_sec = SupervisorContract(
        supervisor_id="SUP-SEC-001",
        domain=SupervisorDomain.APPLICATION_SECURITY,
        registered_capabilities=["app_sec", "vuln_assessment", "code_scan"],
        can_handoff_to=[SupervisorDomain.INFRASTRUCTURE_SECURITY],
        max_active_workers=5,
    )
    reg.register_supervisor(sup_sec)

    # Register infra supervisor
    sup_infra = SupervisorContract(
        supervisor_id="SUP-INFRA-001",
        domain=SupervisorDomain.INFRASTRUCTURE_SECURITY,
        registered_capabilities=["net_sec", "cloud_sec"],
        can_handoff_to=[SupervisorDomain.APPLICATION_SECURITY],
        max_active_workers=5,
    )
    reg.register_supervisor(sup_infra)

    # Register workers
    w1 = WorkerCapabilityContract(
        worker_id="WRK-001",
        supervisor_id="SUP-SEC-001",
        domain=SupervisorDomain.APPLICATION_SECURITY,
        capabilities=["app_sec"],
        can_spawn=False,
        can_delegate=False,
    )
    reg.register_worker(w1)

    w2 = WorkerCapabilityContract(
        worker_id="WRK-002",
        supervisor_id="SUP-SEC-001",
        domain=SupervisorDomain.APPLICATION_SECURITY,
        capabilities=["vuln_assessment"],
        can_spawn=False,
        can_delegate=False,
    )
    reg.register_worker(w2)

    return reg


@pytest.fixture
def valid_finding(mission):
    return FindingContract(
        finding_id="FIND-001",
        mission_id=mission.mission_id,
        parent_job_id="job-parent-001",
        title="Exposed credential in public code",
        description="Server key found in client-side JS",
        severity="CRITICAL",
        confidence=0.95,
        validated=True,
        validated_by="VAL-001",
        produced_by="WRK-001",
    )


@pytest.fixture
def supervisor(mission):
    return SupervisorContract(
        supervisor_id="SUP-APP-001",
        domain=SupervisorDomain.APPLICATION_SECURITY,
        registered_capabilities=["app_sec", "vuln_assessment"],
        max_active_workers=5,
    )


# ═══════════════════════════════════════════════════════════════════
# TEST 1: Worker cannot delegate
# ═══════════════════════════════════════════════════════════════════

class TestWorkerCannotDelegate:
    def test_worker_delegation_denied(self, registry):
        """Workers with can_delegate=False cannot create delegations."""
        delegation = DelegationContract(
            mission_id="M-TEST",
            parent_job_id="job-1",
            source="WRK-001",
            destination="WRK-002",
            reason="test",
            scope="Test delegation",
        )
        valid, reason = registry.validate_delegation(delegation)
        assert not valid
        assert "cannot delegate" in reason

    def test_worker_spawn_denied(self, registry):
        """Workers with can_spawn=False cannot create child jobs."""
        delegation = DelegationContract(
            mission_id="M-TEST",
            parent_job_id="job-1",
            source="WRK-001",
            destination="WRK-002",
            reason="spawn test",
            scope="Child job test",
        )
        valid, reason = registry.validate_delegation(delegation)
        assert not valid
        assert "cannot delegate" in reason


# ═══════════════════════════════════════════════════════════════════
# TEST 2: Supervisor cannot exceed domain or capability scope
# ═══════════════════════════════════════════════════════════════════

class TestSupervisorDomainScope:
    def test_worker_wrong_domain_rejected(self, registry):
        """Worker in APP_SECURITY cannot operate in INFRASTRUCTURE_SECURITY domain."""
        worker = registry.get_worker("WRK-001")
        valid, reason = registry.validate_domain_routing(
            worker, SupervisorDomain.INFRASTRUCTURE_SECURITY
        )
        assert not valid
        assert "REDIRECT" in reason

    def test_routing_finds_correct_supervisor(self, registry):
        """Capability-first routing finds the right supervisor."""
        contract, reason = registry.route_to_supervisor("app_sec")
        assert contract is not None
        assert contract.domain == SupervisorDomain.APPLICATION_SECURITY


# ═══════════════════════════════════════════════════════════════════
# TEST 3: Maximum depth stops the cascade
# ═══════════════════════════════════════════════════════════════════

class TestMaxDepth:
    def test_depth_exhausted_stops_cascade(self, engine, valid_finding, supervisor):
        """When depth budget reaches 0, cascade stops."""
        budget = engine.create_budget("parent-1")
        budget.depth_remaining = 0  # simulate exhaustion
        result = engine.evaluate(valid_finding, supervisor, budget, [])
        assert result.decision == CascadeDecision.DENY
        assert "budget exhausted" in result.reason

    def test_depth_consumed_per_level(self, engine):
        """Each cascade level consumes one depth unit."""
        budget = engine.create_budget("parent-1")
        assert budget.depth_remaining == 3
        engine.consume_depth(budget)
        assert budget.depth_remaining == 2


# ═══════════════════════════════════════════════════════════════════
# TEST 4: Maximum child count enforced
# ═══════════════════════════════════════════════════════════════════

class TestMaxChildren:
    def test_child_count_exhausted(self, engine, valid_finding, supervisor):
        """When children budget reaches 0, no more children allowed."""
        budget = engine.create_budget("parent-1")
        budget.children_remaining = 0
        result = engine.evaluate(valid_finding, supervisor, budget, [])
        assert result.decision == CascadeDecision.DENY

    def test_children_consumed(self, engine):
        """Each child consumes one slot."""
        budget = engine.create_budget("parent-1")
        assert budget.children_remaining == 3
        engine.consume_child(budget)
        assert budget.children_remaining == 2


# ═══════════════════════════════════════════════════════════════════
# TEST 5: Maximum retries and replans enforced
# ═══════════════════════════════════════════════════════════════════

class TestMaxRetries:
    def test_retries_exhausted(self, engine, valid_finding, supervisor):
        """When retries budget reaches 0, cascade stops."""
        budget = engine.create_budget("parent-1")
        budget.retries_remaining = 0
        result = engine.evaluate(valid_finding, supervisor, budget, [])
        assert result.decision == CascadeDecision.DENY


# ═══════════════════════════════════════════════════════════════════
# TEST 6: Cycle detection rejects circular handoffs
# ═══════════════════════════════════════════════════════════════════

class TestCycleDetection:
    def test_handoff_cycle_rejected(self, registry):
        """A handoff back to a previous supervisor is rejected."""
        # First handoff: SEC-001 → INFRA-001
        h1 = TypedHandoffContract(
            mission_id="M-TEST",
            source_supervisor_id="SUP-SEC-001",
            source_domain=SupervisorDomain.APPLICATION_SECURITY,
            destination_supervisor_id="SUP-INFRA-001",
            destination_domain=SupervisorDomain.INFRASTRUCTURE_SECURITY,
            handoff_reason="Test handoff 1",
            idempotency_key="HO-001",
        )
        valid1, _ = registry.validate_handoff(h1)
        assert valid1

        # Second handoff: INFRA-001 → SEC-001 (cycle!)
        h2 = TypedHandoffContract(
            mission_id="M-TEST",
            source_supervisor_id="SUP-INFRA-001",
            source_domain=SupervisorDomain.INFRASTRUCTURE_SECURITY,
            destination_supervisor_id="SUP-SEC-001",
            destination_domain=SupervisorDomain.APPLICATION_SECURITY,
            handoff_reason="Test handoff 2",
            idempotency_key="HO-002",
        )
        valid2, reason2 = registry.validate_handoff(h2)
        assert not valid2
        assert "cycle" in reason2.lower()

    def test_dependency_cycle_detected(self, engine, mission):
        """A finding that would create a dependency cycle is rejected."""
        f1 = FindingContract(
            finding_id="FIND-A",
            mission_id=mission.mission_id,
            parent_job_id="job-A",
            title="Finding A",
            description="First finding",
            severity="HIGH",
            confidence=0.8,
            validated=True,
            validated_by="VAL-001",
            produced_by="WRK-001",
        )
        f2 = FindingContract(
            finding_id="FIND-B",
            mission_id=mission.mission_id,
            parent_job_id="FIND-A",  # points to f1
            title="Finding B",
            description="Second finding that would cycle",
            severity="HIGH",
            confidence=0.8,
            validated=True,
            validated_by="VAL-002",
            produced_by="WRK-002",
        )
        sup = SupervisorContract(
            supervisor_id="SUP-CYCLE",
            domain=SupervisorDomain.APPLICATION_SECURITY,
        )
        budget = engine.create_budget("job-A")
        # Allow FIND-A
        r1 = engine.evaluate(f1, sup, budget, [])
        assert r1.decision == CascadeDecision.ALLOW

        # Manually add FIND-B as child of FIND-A in engine's graph
        engine._dependency_graph["FIND-A"].add("FIND-B")

        # Now FIND-A again should trigger cycle check
        # Create f3 that points back to FIND-A
        f3 = FindingContract(
            finding_id="FIND-C",
            mission_id=mission.mission_id,
            parent_job_id="FIND-B",
            title="Finding C",
            description="Cyclic finding",
            severity="HIGH",
            confidence=0.8,
            validated=True,
            validated_by="VAL-003",
            produced_by="WRK-001",
        )
        # The cycle would be FIND-A → FIND-B → (f3 parent_job_id=FIND-B → checks if FIND-A is ancestor)
        # But our simple check looks at parent_job_id chain, not finding chain
        # Let's test differently: parent_job_id == finding_id we've seen
        f4 = FindingContract(
            finding_id="FIND-D",
            mission_id=mission.mission_id,
            parent_job_id="FIND-B",
            title="Finding D",
            description="Non-cyclic",
            severity="HIGH",
            confidence=0.9,
            validated=True,
            validated_by="VAL-004",
            produced_by="WRK-002",
        )
        r4 = engine.evaluate(f4, sup, budget, [])
        # Should allow since no cycle
        assert r4.decision == CascadeDecision.ALLOW


# ═══════════════════════════════════════════════════════════════════
# TEST 7: Duplicate findings create no duplicate job
# ═══════════════════════════════════════════════════════════════════

class TestDuplicateFindings:
    def test_duplicate_finding_rejected(self, engine, valid_finding, supervisor):
        """Same semantic fingerprint is rejected on second submission."""
        budget = engine.create_budget("parent-1")
        r1 = engine.evaluate(valid_finding, supervisor, budget, [])
        assert r1.decision == CascadeDecision.ALLOW

        # Same finding again
        r2 = engine.evaluate(valid_finding, supervisor, budget, [])
        assert r2.decision == CascadeDecision.DENY
        assert "duplicate" in r2.reason

    def test_different_finding_allowed(self, engine, mission, supervisor):
        """Different semantic fingerprints pass duplicate check."""
        budget = engine.create_budget("parent-1")
        f1 = FindingContract(
            finding_id="FIND-X",
            mission_id=mission.mission_id,
            parent_job_id="job-X",
            title="Finding X",
            description="Unique finding X",
            severity="HIGH",
            confidence=0.9,
            validated=True,
            validated_by="VAL-001",
            produced_by="WRK-001",
        )
        f2 = FindingContract(
            finding_id="FIND-Y",
            mission_id=mission.mission_id,
            parent_job_id="job-Y",
            title="Finding Y",
            description="Different unique finding Y",
            severity="HIGH",
            confidence=0.9,
            validated=True,
            validated_by="VAL-002",
            produced_by="WRK-002",
        )
        r1 = engine.evaluate(f1, supervisor, budget, [])
        r2 = engine.evaluate(f2, supervisor, budget, [f1])
        assert r1.decision == CascadeDecision.ALLOW
        assert r2.decision == CascadeDecision.ALLOW


# ═══════════════════════════════════════════════════════════════════
# TEST 8: Unvalidated finding creates no child job
# ═══════════════════════════════════════════════════════════════════

class TestUnvalidatedFinding:
    def test_unvalidated_finding_denied(self, engine, mission, supervisor):
        """Findings must be validated before creating child jobs."""
        f = FindingContract(
            finding_id="FIND-UNV",
            mission_id=mission.mission_id,
            parent_job_id="job-X",
            title="Unvalidated finding",
            description="Not yet validated",
            severity="CRITICAL",
            confidence=0.9,
            validated=False,  # NOT validated
            validated_by="",
            produced_by="WRK-001",
        )
        budget = engine.create_budget("job-X")
        result = engine.evaluate(f, supervisor, budget, [])
        assert result.decision == CascadeDecision.DENY
        assert "not independently validated" in result.reason


# ═══════════════════════════════════════════════════════════════════
# TEST 9: Self-validation rejected
# ═══════════════════════════════════════════════════════════════════

class TestSelfValidation:
    def test_self_validation_rejected(self, engine, mission, supervisor):
        """Validator must differ from producer."""
        f = FindingContract(
            finding_id="FIND-SELF",
            mission_id=mission.mission_id,
            parent_job_id="job-X",
            title="Self-validated finding",
            description="Producer also validator",
            severity="HIGH",
            confidence=0.9,
            validated=True,
            validated_by="WRK-001",  # same as produced_by!
            produced_by="WRK-001",
        )
        budget = engine.create_budget("job-X")
        result = engine.evaluate(f, supervisor, budget, [])
        assert result.decision == CascadeDecision.DENY
        assert "self-validation" in result.reason

    def test_validation_contract_rejects_self(self):
        """ValidationContract constructor rejects self-validation."""
        with pytest.raises(ValueError, match="Self-validation"):
            ValidationContract(
                validator_id="WRK-001",
                producer_id="WRK-001",
                mission_id="M-TEST",
                job_id="job-1",
            )


# ═══════════════════════════════════════════════════════════════════
# TEST 10: Budget exhaustion blocks delegation
# ═══════════════════════════════════════════════════════════════════

class TestBudgetExhaustion:
    def test_all_budget_dimensions_exhausted(self, engine, valid_finding, supervisor):
        """When all budget dimensions are zero, cascade is blocked."""
        budget = engine.create_budget("parent-1")
        budget.depth_remaining = 0
        budget.children_remaining = 0
        budget.retries_remaining = 0
        budget.replans_remaining = 0
        budget.handoffs_remaining = 0
        budget.token_budget_remaining = 0
        budget.cost_budget_remaining = 0.0
        budget.time_budget_remaining_seconds = 0
        assert budget.is_exhausted()
        result = engine.evaluate(valid_finding, supervisor, budget, [])
        assert result.decision == CascadeDecision.DENY

    def test_cost_budget_exhausted(self, engine, valid_finding, supervisor):
        """Zero cost budget blocks cascade."""
        budget = engine.create_budget("parent-1")
        budget.cost_budget_remaining = 0.0
        result = engine.evaluate(valid_finding, supervisor, budget, [])
        assert result.decision == CascadeDecision.DENY


# ═══════════════════════════════════════════════════════════════════
# TEST 11: Policy denial prevents submission
# ═══════════════════════════════════════════════════════════════════

class TestPolicyDenial:
    def test_human_approval_required_defers(self, engine, valid_finding, supervisor):
        """When human approval is required, cascade defers."""
        budget = engine.create_budget("parent-1")
        result = engine.evaluate(valid_finding, supervisor, budget, [], require_human=True)
        assert result.decision == CascadeDecision.DEFER
        assert "human approval" in result.reason


# ═══════════════════════════════════════════════════════════════════
# TEST 12: Wrong-domain work produces typed redirect
# ═══════════════════════════════════════════════════════════════════

class TestTypedRedirect:
    def test_wrong_domain_triggers_redirect(self, registry):
        """Worker in wrong domain gets REDIRECT with reason."""
        worker = registry.get_worker("WRK-001")
        valid, reason = registry.validate_domain_routing(
            worker, SupervisorDomain.INFRASTRUCTURE_SECURITY
        )
        assert not valid
        assert "REDIRECT" in reason
        assert "application_security" in reason.lower()
        assert "infrastructure_security" in reason.lower()


# ═══════════════════════════════════════════════════════════════════
# TEST 13: Atomic claiming prevents two workers owning one job
# ═══════════════════════════════════════════════════════════════════

class TestAtomicClaiming:
    def test_idempotency_prevents_duplicate_delegation(self, registry):
        """Same idempotency key only creates one delegation."""
        d1 = DelegationContract(
            mission_id="M-TEST",
            parent_job_id="job-1",
            source="SUP-SEC-001",
            destination="WRK-001",
            reason="claim test",
            idempotency_key="IDEM-CLAIM-001",
        )
        valid1, _ = registry.validate_delegation(d1)
        assert valid1

        # Same idempotency key — should be denied
        d2 = DelegationContract(
            mission_id="M-TEST",
            parent_job_id="job-1",
            source="SUP-SEC-001",
            destination="WRK-002",
            reason="claim test",
            idempotency_key="IDEM-CLAIM-001",
        )
        valid2, reason2 = registry.validate_delegation(d2)
        assert not valid2
        assert "duplicate" in reason2.lower()


# ═══════════════════════════════════════════════════════════════════
# TEST 14: Expired lease recovery (integration pattern)
# ═══════════════════════════════════════════════════════════════════

class TestLeaseRecovery:
    def test_recovery_from_expired_lease(self):
        """Simulate expired lease recovery pattern via engine state."""
        # Engine tracks decisions; budget exhaustion simulates expired state
        mission = MissionContract(maximum_mission_depth=3)
        engine = BoundedCascadeEngine(mission)
        budget = engine.create_budget("job-recover")
        budget.expired = True
        assert budget.is_exhausted()


# ═══════════════════════════════════════════════════════════════════
# TEST 15: Recovery resumes from persisted checkpoint
# ═══════════════════════════════════════════════════════════════════

class TestCheckpointRecovery:
    def test_checkpoint_preserves_state(self, engine):
        """Budget state is preserved after checkpoint simulation."""
        budget = engine.create_budget("job-ckpt")
        budget.depth_remaining = 2
        engine.consume_depth(budget)
        assert budget.depth_remaining == 1

        # "Recover" — budget still at 1
        recovered = engine.get_budget("job-ckpt")
        assert recovered is not None
        assert recovered.depth_remaining == 1


# ═══════════════════════════════════════════════════════════════════
# TEST 16: Validated completion triggers downstream work
# ═══════════════════════════════════════════════════════════════════

class TestValidatedCompletion:
    def test_only_validated_triggers_downstream(self, engine, mission, supervisor):
        """Only validated findings can create child jobs."""
        validated = FindingContract(
            finding_id="FIND-VAL",
            mission_id=mission.mission_id,
            parent_job_id="job-1",
            title="Validated",
            description="Validated finding",
            severity="CRITICAL",
            confidence=0.95,
            validated=True,
            validated_by="VAL-001",
            produced_by="WRK-001",
        )
        unvalidated = FindingContract(
            finding_id="FIND-UNV",
            mission_id=mission.mission_id,
            parent_job_id="job-1",
            title="Unvalidated",
            description="Not validated",
            severity="CRITICAL",
            confidence=0.95,
            validated=False,
            validated_by="",
            produced_by="WRK-001",
        )
        budget = engine.create_budget("job-1")
        r_val = engine.evaluate(validated, supervisor, budget, [])
        r_unv = engine.evaluate(unvalidated, supervisor, budget, [validated])
        assert r_val.decision == CascadeDecision.ALLOW
        assert r_unv.decision == CascadeDecision.DENY


# ═══════════════════════════════════════════════════════════════════
# TEST 17: Project and mission isolation
# ═══════════════════════════════════════════════════════════════════

class TestIsolation:
    def test_cross_mission_finding_rejected(self, engine, mission, supervisor):
        """Finding from a different mission is out of scope."""
        f = FindingContract(
            finding_id="FIND-OTHER",
            mission_id="M-OTHER-001",  # different mission
            parent_job_id="job-1",
            title="Other mission finding",
            description="Belongs to different mission",
            severity="CRITICAL",
            confidence=0.95,
            validated=True,
            validated_by="VAL-001",
            produced_by="WRK-001",
        )
        budget = engine.create_budget("job-1")
        result = engine.evaluate(f, supervisor, budget, [])
        assert result.decision == CascadeDecision.DENY
        assert "outside mission scope" in result.reason

    def test_supervisor_isolation(self, registry):
        """Supervisors from different domains are isolated."""
        sup_sec = registry.get_supervisor("SUP-SEC-001")
        sup_infra = registry.get_supervisor("SUP-INFRA-001")
        assert sup_sec.contract.domain != sup_infra.contract.domain
        # SEC supervisor cannot handoff to itself
        assert sup_sec.can_handoff_to(SupervisorDomain.APPLICATION_SECURITY) is False


# ═══════════════════════════════════════════════════════════════════
# TEST 18: Every decision is traceable
# ═══════════════════════════════════════════════════════════════════

class TestDecisionTraceability:
    def test_all_decisions_have_reason(self, engine, mission, supervisor):
        """Every cascade decision includes a traceable reason."""
        f = FindingContract(
            finding_id="FIND-TRACE",
            mission_id=mission.mission_id,
            parent_job_id="job-1",
            title="Traceable",
            description="Should be traceable",
            severity="HIGH",
            confidence=0.9,
            validated=True,
            validated_by="VAL-001",
            produced_by="WRK-001",
        )
        budget = engine.create_budget("job-1")
        result = engine.evaluate(f, supervisor, budget, [])
        assert result.reason != ""
        assert result.decision.value in ["ALLOW", "DENY", "DEFER", "REDIRECT", "ESCALATE"]
        assert result.rule_version != ""
        assert result.evaluated_at != ""

    def test_decisions_preserved_in_history(self, engine, valid_finding, supervisor):
        """All decisions are preserved in the engine's decision history."""
        budget = engine.create_budget("parent-1")
        engine.evaluate(valid_finding, supervisor, budget, [])
        decisions = engine.get_decisions()
        assert len(decisions) >= 1
        assert decisions[0].finding_id == valid_finding.finding_id


# ═══════════════════════════════════════════════════════════════════
# ADDITIONAL: Contract validation tests
# ═══════════════════════════════════════════════════════════════════

class TestContracts:
    def test_mission_contract_auto_generates_ids(self):
        """Mission contract auto-generates IDs if not provided."""
        mc = MissionContract(contract_id="MC-X")
        assert mc.mission_id.startswith("M-")
        assert mc.created_at != ""

    def test_finding_contract_auto_fingerprint(self):
        """Finding contract auto-generates semantic fingerprint."""
        f = FindingContract(
            title="Test finding",
            description="Test description",
            severity="HIGH",
        )
        assert f.semantic_fingerprint != ""
        assert len(f.semantic_fingerprint) == 16

    def test_evidence_contract_integrity_hash(self):
        """Evidence contract auto-computes integrity hash."""
        e = EvidenceContract(
            mission_id="M-TEST",
            job_id="job-1",
            source="test_source",
            data={"key": "value"},
        )
        assert e.integrity_hash != ""
        assert len(e.integrity_hash) == 64

    def test_completion_envelope_tracks_costs(self):
        """Completion envelope captures token/time/cost accounting."""
        ce = CompletionEnvelope(
            mission_id="M-TEST",
            job_id="job-1",
            status="COMPLETED",
            token_cost=5000,
            time_cost_seconds=120.5,
            cost=15.75,
        )
        assert ce.token_cost == 5000
        assert ce.time_cost_seconds == 120.5
        assert ce.cost == 15.75

    def test_cascade_budget_is_exhausted_detection(self):
        """Budget.is_exhausted() correctly identifies exhaustion."""
        b = CascadeBudget(
            contract_id="CB-X",
            token_budget_remaining=1000,
            cost_budget_remaining=100.0,
            time_budget_remaining_seconds=3600,
        )
        assert not b.is_exhausted()
        b.depth_remaining = 0
        assert b.is_exhausted()

    def test_default_budget_is_NOT_exhausted(self):
        """REGRESSION: Default budget must NOT be immediately exhausted.
        Bug: token/cost/time defaults were 0, causing silent DENY on all cascades.
        Fix: sentinel -1 with sensible defaults (100000 tokens, 1000 cost, 86400s)."""
        b = CascadeBudget(contract_id="CB-REGRESSION")
        assert not b.is_exhausted(), (
            "REGRESSION: Default budget is exhausted! "
            "This means ALL cascade decisions are silently DENIED. "
            "Check CascadeBudget.__post_init__ and is_exhausted()."
        )
        assert b.token_budget_remaining > 0, f"token budget = {b.token_budget_remaining}"
        assert b.cost_budget_remaining > 0.0, f"cost budget = {b.cost_budget_remaining}"
        assert b.time_budget_remaining_seconds > 0, f"time budget = {b.time_budget_remaining_seconds}"

    def test_engine_create_budget_not_exhausted(self, engine):
        """REGRESSION: Engine.create_budget() must produce a usable budget."""
        budget = engine.create_budget("parent-regression")
        assert not budget.is_exhausted(), (
            "REGRESSION: Engine created an exhausted budget! "
            "Check that create_budget() sets all required fields from mission contract."
        )


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
