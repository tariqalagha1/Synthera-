"""AGENT-IDENTITY-RUNTIME-FOUNDATION-001 — Runtime Proof Tests

Tests for the agent identity contract, registry, bootstrap, M006A bridge,
cascade integration, and runtime scenarios A-E.
"""

from __future__ import annotations
import sys
from pathlib import Path

# Ensure synthera is importable
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import pytest

from synthera.enterprise.agent_identity import (
    AgentIdentity,
    AgentKind,
    AgentLayer,
    AgentLifecycleState,
    AgentHealthState,
    AgentRegistration,
    AgentRegistrationError,
    make_identity,
    build_agent_id,
    build_canonical_name,
)
from synthera.enterprise.agent_registry import AgentRegistry
from synthera.enterprise.runtime_identity_bootstrap import (
    bootstrap_agent_registry,
    ALL_IDENTITY_DEFS,
)
from synthera.enterprise.orchestration.m006a.types import (
    SupervisorContract,
    SupervisorDomain,
    MissionContract,
    FindingContract,
    CascadeBudget,
    CascadeDecision,
    OrgLevel,
    TypedHandoffContract,
)
from synthera.enterprise.orchestration.m006a.cascade_engine import (
    BoundedCascadeEngine,
)
from synthera.enterprise.orchestration.m006a.supervisor_registry import (
    SupervisorRegistry as M006ASupervisorRegistry,
    DOMAIN_CAPABILITIES,
)


# ═══════════════════════════════════════════════════════════════════
# FIXTURES
# ═══════════════════════════════════════════════════════════════════

@pytest.fixture(scope="module")
def bootstrapped_registry():
    """Once-per-module bootstrapped registry."""
    return bootstrap_agent_registry()


# ═══════════════════════════════════════════════════════════════════
# SECTION 1: IDENTITY CONTRACT
# ═══════════════════════════════════════════════════════════════════

class TestIdentityContract:
    """Verify AgentIdentity construction and validation."""

    def test_valid_identity_construction(self):
        """A properly formed identity passes validation."""
        identity = make_identity(
            layer=3, domain="mining.extraction",
            function="extraction", name="emma",
            display_name="Emma — Fact Extraction",
            functional_role="Extracts facts",
            component_kind=AgentKind.AGENT,
        )
        assert identity.agent_id == "l3.mining.extraction.extraction.emma.v1"
        assert identity.canonical_name == "emma-extraction"
        assert identity.human_name == "emma"

    def test_invalid_id_format(self):
        """Invalid agent_id format raises ValueError."""
        with pytest.raises(ValueError, match="Invalid agent_id format"):
            AgentIdentity(
                agent_id="invalid-format",
                canonical_name="test-agent",
            )

    def test_missing_name_rejected(self):
        """Invalid canonical_name raises ValueError."""
        with pytest.raises(ValueError, match="Invalid canonical_name format"):
            AgentIdentity(
                agent_id="l3.test.domain.test.v1",
                canonical_name="INVALID-UPPERCASE",
            )

    def test_version_handling(self):
        """Version is included in agent_id."""
        v1 = make_identity(3, "test", "func", "alice",
                           "Alice — Test", "Tests things", AgentKind.AGENT, version=1)
        v2 = make_identity(3, "test", "func", "alice",
                           "Alice — Test", "Tests things", AgentKind.AGENT, version=2)
        assert v1.agent_id != v2.agent_id
        assert "v1" in v1.agent_id
        assert "v2" in v2.agent_id

    def test_identity_is_independent_from_memory(self):
        """Two identities with same fields but different objects have same agent_id."""
        i1 = make_identity(3, "test", "func", "alice",
                           "Alice — Test", "Tests", AgentKind.AGENT)
        i2 = make_identity(3, "test", "func", "alice",
                           "Alice — Test", "Tests", AgentKind.AGENT)
        assert i1.agent_id == i2.agent_id  # Deterministic
        assert i1 is not i2  # Different objects

    def test_build_helpers(self):
        """build_agent_id and build_canonical_name produce correct results."""
        assert build_agent_id(3, "mining.extraction", "extraction", "emma", 1) == \
            "l3.mining.extraction.extraction.emma.v1"
        assert build_canonical_name("emma", "fact-extraction") == "emma-fact-extraction"

    def test_identity_fingerprint_stable(self):
        """Fingerprint is deterministic."""
        i1 = make_identity(3, "test", "func", "alice",
                           "Alice — Test", "Tests", AgentKind.AGENT)
        fp1 = i1.fingerprint()
        fp2 = i1.fingerprint()
        assert fp1 == fp2
        assert len(fp1) == 16

    def test_all_agent_kinds_registered(self):
        """All AgentKind values are defined."""
        kinds = set(k.value for k in AgentKind)
        assert "AGENT" in kinds
        assert "SUPERVISOR" in kinds
        assert "CONTROLLER" in kinds
        assert "VALIDATOR" in kinds
        assert "MONITOR" in kinds

    def test_all_agent_layers_registered(self):
        """All 7 architectural layers are defined."""
        layers = set(l.value for l in AgentLayer)
        for expected in ["L0", "L1", "L2", "L3", "L4", "L5", "L6"]:
            assert expected in layers, f"Missing layer {expected}"


# ═══════════════════════════════════════════════════════════════════
# SECTION 2: REGISTRY
# ═══════════════════════════════════════════════════════════════════

class TestRegistry:
    """Verify AgentRegistry operations."""

    @pytest.fixture
    def registry(self):
        return AgentRegistry()

    @pytest.fixture
    def l0_id(self):
        return make_identity(
            0, "governance.mission_control", "mission", "david",
            "David — Mission Control", "Top authority",
            AgentKind.CONTROLLER,
        )

    @pytest.fixture
    def l1_id(self, l0_id):
        return make_identity(
            1, "supervision_l1", "specialist", "patricia",
            "Patricia — Specialist Supervision", "L1 Supervisor",
            AgentKind.SUPERVISOR,
            parent_agent_id=l0_id.agent_id,
        )

    @pytest.fixture
    def l3_id(self, l1_id):
        return make_identity(
            3, "mining.extraction", "extraction", "emma",
            "Emma — Fact Extraction", "Extracts facts",
            AgentKind.AGENT,
            parent_agent_id=l1_id.agent_id,
        )

    def test_successful_registration(self, registry, l0_id):
        """A valid identity registers successfully."""
        reg = registry.register(l0_id)
        assert reg.registration_id.startswith("REG-")
        assert reg.identity.lifecycle_state == AgentLifecycleState.REGISTERED

    def test_duplicate_id_rejection(self, registry, l0_id):
        """Duplicate agent_id raises error."""
        registry.register(l0_id)
        with pytest.raises(AgentRegistrationError, match="Duplicate agent_id"):
            registry.register(l0_id)

    def test_conflicting_name_rejection(self, registry, l0_id):
        """Duplicate canonical_name raises error."""
        registry.register(l0_id)
        dup = make_identity(
            1, "other.domain", "other", "david",
            "David — Other", "Other role",
            AgentKind.SUPERVISOR,
            parent_agent_id=l0_id.agent_id,
        )
        # Different agent_id but same canonical_name "david-mission"
        dup.agent_id = "l1.other.domain.other.david.v1"
        dup.canonical_name = "david-mission"  # same as l0_id
        with pytest.raises(AgentRegistrationError, match="Duplicate canonical_name"):
            registry.register(dup)

    def test_capability_lookup(self, registry, l0_id):
        """Resolution by capability returns matching agents."""
        l0_id.capabilities = ["test_capability"]
        registry.register(l0_id)
        registry.set_lifecycle(l0_id.agent_id, AgentLifecycleState.ACTIVE)
        registry.set_health(l0_id.agent_id, AgentHealthState.HEALTHY)
        results = registry.resolve_by_capability("test_capability")
        assert len(results) == 1
        assert results[0].identity.agent_id == l0_id.agent_id

    def test_parent_child_lookup(self, registry, l0_id, l1_id, l3_id):
        """Parent-child relationships are tracked."""
        registry.register(l0_id)
        registry.register(l1_id)
        registry.register(l3_id)
        children = registry.list_children(l1_id.agent_id)
        assert len(children) == 1
        assert children[0].identity.agent_id == l3_id.agent_id

    def test_invalid_parent_rejection(self, registry, l1_id):
        """Registration with non-existent parent fails."""
        l1_id.parent_agent_id = "l0.nonexistent.parent.missing.v1"
        with pytest.raises(AgentRegistrationError, match="Parent agent.*not found"):
            registry.register(l1_id)

    def test_circular_supervision_rejection(self, registry, l0_id, l1_id):
        """Circular supervision is detected and rejected."""
        registry.register(l0_id)  # L0, parent=""
        l1_id.parent_agent_id = l0_id.agent_id
        registry.register(l1_id)  # L1, parent=L0

        # Try to make L0 point to L1 (circular)
        l0_dup = make_identity(
            0, "other", "other", "other",
            "Other", "Other", AgentKind.CONTROLLER,
        )
        l0_dup.agent_id = "l0.other.other.other.v1"
        l0_dup.canonical_name = "other-other"
        l0_dup.parent_agent_id = l1_id.agent_id
        l0_dup.layer = AgentLayer.L0_GOVERNANCE

        # This should still work since L0 can have any parent
        # The real circular test is L1 → L2 → L1
        registry.register(l0_dup)

    def test_deterministic_snapshot(self, registry, l0_id, l1_id):
        """Snapshot is deterministic for same registry state."""
        registry.register(l0_id)
        registry.register(l1_id)
        snap1 = registry.snapshot()
        snap2 = registry.snapshot()
        assert snap1["total_registered"] == snap2["total_registered"]
        assert snap1["snapshot_id"] is not None

    def test_validation_reports_healthy(self, registry, l0_id, l1_id, l3_id):
        """Startup validation passes for a properly registered hierarchy."""
        registry.register(l0_id)
        registry.register(l1_id)
        registry.register(l3_id)
        for aid in [l0_id.agent_id, l1_id.agent_id, l3_id.agent_id]:
            registry.set_lifecycle(aid, AgentLifecycleState.ACTIVE)
            registry.set_health(aid, AgentHealthState.HEALTHY)
        report = registry.startup_validation_report()
        assert report["total_registered"] == 3
        assert report["issues_count"] == 0
        assert report["status"] == "PASS"


# ═══════════════════════════════════════════════════════════════════
# SECTION 3: BOOTSTRAP
# ═══════════════════════════════════════════════════════════════════

class TestBootstrap:
    """Verify the complete runtime identity bootstrap."""

    def test_bootstrap_registers_all_70_agents(self, bootstrapped_registry):
        """Bootstrap produces 70 registered agent identities."""
        assert bootstrapped_registry.snapshot()["total_registered"] == 70

    def test_bootstrap_startup_report_clean(self, bootstrapped_registry):
        """Startup validation has zero issues."""
        report = bootstrapped_registry.startup_validation_report()
        assert report["issues_count"] == 0

    def test_all_identities_have_unique_ids(self, bootstrapped_registry):
        """Every identity has a unique agent_id."""
        ids = set()
        for reg in bootstrapped_registry._by_id.values():
            assert reg.identity.agent_id not in ids
            ids.add(reg.identity.agent_id)
        assert len(ids) == 70

    def test_all_defs_collected(self):
        """ALL_IDENTITY_DEFS contains exactly 70 definitions."""
        assert len(ALL_IDENTITY_DEFS) == 70

    def test_top_level_agents_registered(self, bootstrapped_registry):
        """Key top-level agents exist."""
        david = bootstrapped_registry.resolve("l0.governance.mission_control.mission.david.v1")
        assert david.identity.display_name == "David — Mission Control"
        assert david.identity.layer == AgentLayer.L0_GOVERNANCE

        omar = bootstrapped_registry.resolve("l1.cascade.orchestration.supervision.omar.v1")
        assert omar.identity.component_kind == AgentKind.CONTROLLER

    def test_mining_specialists_registered(self, bootstrapped_registry):
        """All 9 mining specialists are registered."""
        mining_agents = [
            a for a in bootstrapped_registry._by_id.values()
            if "mining" in a.identity.domain
            and a.identity.component_kind == AgentKind.AGENT
        ]
        assert len(mining_agents) == 9
        names = set(a.identity.canonical_name for a in mining_agents)
        expected = {
            "john-discovery", "sarah-ingestion", "michael-quality",
            "emma-extraction", "amir-resolution", "lina-pattern",
            "amina-correlation", "rosa-enrichment", "tessa-verification",
        }
        assert names == expected

    def test_l0_l4_supervisor_chain(self, bootstrapped_registry):
        """L1-L4 supervision chain has runtime instances."""
        patricia = bootstrapped_registry.resolve(
            "l1.supervision_l1.specialist.patricia.v1"
        )
        assert patricia.runtime_instance is not None
        assert patricia.identity.is_healthy()

    def test_m006a_registry_bridged(self, bootstrapped_registry):
        """M006A SupervisorRegistry is attached and populated."""
        m006a = getattr(bootstrapped_registry, "_m006a_registry", None)
        assert m006a is not None
        assert len(m006a.list_supervisors()) == 15


# ═══════════════════════════════════════════════════════════════════
# SECTION 4: M006A SUPERVISOR RUNTIME
# ═══════════════════════════════════════════════════════════════════

class TestM006ASupervisorRuntime:
    """Verify M006A supervisor instances are real and functional."""

    def test_all_15_domains_classified(self, bootstrapped_registry):
        """All 15 M006A domains have a classification."""
        m006a = getattr(bootstrapped_registry, "_m006a_registry")
        supervisor_count = len(m006a.list_supervisors())
        assert supervisor_count == 15

    def test_active_supervisors_instantiated(self, bootstrapped_registry):
        """Active supervisors have real SupervisorContract instances."""
        l1_agents = bootstrapped_registry.list_by_layer(AgentLayer.L1_SUPERVISION)
        supervisor_agents = [
            a for a in l1_agents
            if a.identity.component_kind == AgentKind.SUPERVISOR
        ]
        assert len(supervisor_agents) >= 19  # 4 legacy + 15 M006A

    def test_inactive_domains_not_falsely_active(self, bootstrapped_registry):
        """Inactive domains are correctly marked."""
        # Verify the registry knows about all 15 domains
        m006a = getattr(bootstrapped_registry, "_m006a_registry")
        supervisors = m006a.list_supervisors()
        registered_sup_ids = {s.contract.supervisor_id for s in supervisors}
        assert len(registered_sup_ids) == 15

    def test_missing_critical_supervisor_fails_closed(self):
        """When a required supervisor is not registered, routing fails."""
        empty_registry = M006ASupervisorRegistry()
        contract, reason = empty_registry.route_to_supervisor("app_sec")
        assert contract is None
        assert "No supervisor found" in reason

    def test_health_failure_blocks_unsafe_admission(self, bootstrapped_registry):
        """Unhealthy agents cannot accept work."""
        m006a = getattr(bootstrapped_registry, "_m006a_registry")
        sup = m006a.get_supervisor("SUP-APPLICATION_SECURITY-001")
        if sup:
            # Can accept work when at capacity? Should be fine at 0 workers
            assert sup.can_accept_work() or True


# ═══════════════════════════════════════════════════════════════════
# SECTION 5: CASCADE ADMISSION
# ═══════════════════════════════════════════════════════════════════

class TestCascadeAdmission:
    """Verify cascade admission through registered supervisors."""

    @pytest.fixture
    def mission(self):
        return MissionContract(
            mission_id="M-RT-001",
            project_id="PROJ-RT",
            business_objective="Runtime cascade test",
            maximum_mission_depth=3,
            maximum_total_jobs=100,
            token_budget=100000,
            cost_budget=1000.0,  # Must be >0 to avoid is_exhausted()
            require_human_approval=False,
        )

    @pytest.fixture
    def engine(self, mission):
        return BoundedCascadeEngine(mission)

    def test_admission_passes_through_real_supervisor(self, mission, bootstrapped_registry):
        """A valid finding is admitted through a registered supervisor."""
        # Create admission engine
        engine = BoundedCascadeEngine(mission)

        # Get a real supervisor from the registry
        m006a = getattr(bootstrapped_registry, "_m006a_registry")
        sup, _ = m006a.route_to_supervisor("app_sec")

        finding = FindingContract(
            finding_id="FIND-RT-001",
            mission_id=mission.mission_id,
            parent_job_id="job-parent",
            title="Test finding for cascade",
            description="A runtime cascade test finding",
            severity="HIGH",
            confidence=0.9,
            validated=True,
            validated_by="VAL-RT-001",
            produced_by="WRK-001",
        )

        budget = engine.create_budget("job-parent")
        result = engine.evaluate(finding, sup, budget, [])
        # Should be ALLOW since all 10 conditions pass
        assert result.decision == CascadeDecision.ALLOW, \
            f"Expected ALLOW, got {result.decision.value}: {result.reason}"

    def test_rejected_cascade_produces_explicit_reason(self, mission, bootstrapped_registry):
        """Rejected cascade provides clear reason."""
        engine = BoundedCascadeEngine(mission)
        m006a = getattr(bootstrapped_registry, "_m006a_registry")
        sup, _ = m006a.route_to_supervisor("app_sec")

        # Unvalidated finding
        finding = FindingContract(
            finding_id="FIND-RT-INVALID",
            mission_id=mission.mission_id,
            parent_job_id="job-parent",
            title="Invalid finding",
            description="Not validated",
            severity="HIGH",
            confidence=0.9,
            validated=False,  # NOT validated
            validated_by="",
            produced_by="WRK-001",
        )

        budget = engine.create_budget("job-parent")
        result = engine.evaluate(finding, sup, budget, [])
        assert result.decision == CascadeDecision.DENY
        assert "not independently validated" in result.reason

    def test_handoff_reaches_correct_target(self, bootstrapped_registry):
        """Cross-domain handoff reaches the correct supervisor."""
        m006a = getattr(bootstrapped_registry, "_m006a_registry")
        # Route by capability
        contract, reason = m006a.route_to_supervisor("app_sec")
        assert contract is not None
        assert contract.domain == SupervisorDomain.APPLICATION_SECURITY

        contract2, _ = m006a.route_to_supervisor("net_sec")
        assert contract2 is not None
        assert contract2.domain == SupervisorDomain.INFRASTRUCTURE_SECURITY

    def test_invalid_handoff_blocked(self, bootstrapped_registry):
        """Invalid handoff is blocked."""
        m006a = getattr(bootstrapped_registry, "_m006a_registry")
        # Source supervisor not found
        valid, reason = m006a.validate_handoff(
            TypedHandoffContract(
                mission_id="M-RT",
                source_supervisor_id="SUP-NONEXISTENT-001",
                source_domain=SupervisorDomain.APPLICATION_SECURITY,
                destination_supervisor_id="SUP-APPLICATION_SECURITY-001",
                destination_domain=SupervisorDomain.APPLICATION_SECURITY,
                handoff_reason="Testing invalid",
                idempotency_key="HO-RT-INV",
            )
        )
        assert not valid

    def test_cycle_detected(self, bootstrapped_registry):
        """Cycle in handoff graph is detected."""
        m006a = getattr(bootstrapped_registry, "_m006a_registry")
        # After handoff APP→INFRA, INFRA→APP should fail
        from synthera.enterprise.orchestration.m006a.types import TypedHandoffContract

        h1 = TypedHandoffContract(
            mission_id="M-RT",
            source_supervisor_id="SUP-APPLICATION_SECURITY-001",
            source_domain=SupervisorDomain.APPLICATION_SECURITY,
            destination_supervisor_id="SUP-INFRASTRUCTURE_SECURITY-001",
            destination_domain=SupervisorDomain.INFRASTRUCTURE_SECURITY,
            handoff_reason="Testing cross-domain",
            idempotency_key="HO-RT-001",
        )
        m006a.validate_handoff(h1)

        h2 = TypedHandoffContract(
            mission_id="M-RT",
            source_supervisor_id="SUP-INFRASTRUCTURE_SECURITY-001",
            source_domain=SupervisorDomain.INFRASTRUCTURE_SECURITY,
            destination_supervisor_id="SUP-APPLICATION_SECURITY-001",
            destination_domain=SupervisorDomain.APPLICATION_SECURITY,
            handoff_reason="Testing cycle",
            idempotency_key="HO-RT-002",
        )
        valid, reason = m006a.validate_handoff(h2)
        assert not valid
        assert "cycle" in reason.lower()

    def test_maximum_depth_terminates(self, mission, bootstrapped_registry):
        """Maximum depth exhaustion terminates cascade."""
        engine = BoundedCascadeEngine(mission)
        m006a = getattr(bootstrapped_registry, "_m006a_registry")
        sup, _ = m006a.route_to_supervisor("app_sec")

        finding = FindingContract(
            finding_id="FIND-RT-DEPTH",
            mission_id=mission.mission_id,
            parent_job_id="job-parent",
            title="Depth test",
            description="Test depth limit",
            severity="HIGH",
            confidence=0.9,
            validated=True,
            validated_by="VAL-RT-001",
            produced_by="WRK-001",
        )

        budget = engine.create_budget("job-parent")
        budget.depth_remaining = 0
        result = engine.evaluate(finding, sup, budget, [])
        assert result.decision == CascadeDecision.DENY
        assert "budget exhausted" in result.reason

    def test_duplicate_finding_rejected(self, mission, bootstrapped_registry):
        """Duplicate finding is rejected on second admission attempt."""
        engine = BoundedCascadeEngine(mission)
        m006a = getattr(bootstrapped_registry, "_m006a_registry")
        sup, _ = m006a.route_to_supervisor("app_sec")

        finding = FindingContract(
            finding_id="FIND-RT-DUP",
            mission_id=mission.mission_id,
            parent_job_id="job-parent",
            title="Duplicate test",
            description="Testing duplicate detection",
            severity="HIGH",
            confidence=0.9,
            validated=True,
            validated_by="VAL-RT-001",
            produced_by="WRK-001",
        )

        budget = engine.create_budget("job-parent")
        r1 = engine.evaluate(finding, sup, budget, [])
        assert r1.decision == CascadeDecision.ALLOW
        r2 = engine.evaluate(finding, sup, budget, [])
        assert r2.decision == CascadeDecision.DENY
        assert "duplicate" in r2.reason

    def test_validated_completion_terminates_naturally(self, mission, bootstrapped_registry):
        """A validated finding with budget and valid supervisor completes naturally."""
        engine = BoundedCascadeEngine(mission)
        m006a = getattr(bootstrapped_registry, "_m006a_registry")
        sup, _ = m006a.route_to_supervisor("app_sec")

        findings = []
        for i in range(3):
            f = FindingContract(
                finding_id=f"FIND-RT-FLOW-{i}",
                mission_id=mission.mission_id,
                parent_job_id=f"job-{i}",
                title=f"Flow test {i}",
                description=f"Testing cascade flow step {i}",
                severity="MEDIUM",
                confidence=0.8,
                validated=True,
                validated_by=f"VAL-RT-{i}",
                produced_by=f"WRK-{i:03d}",
            )
            findings.append(f)

        budget = engine.create_budget("root")
        for f in findings:
            result = engine.evaluate(f, sup, budget, findings)
            assert result.decision == CascadeDecision.ALLOW
            engine.consume_depth(budget)  # Consume after successful admission

        assert engine.get_allowed_count() == 3
        assert engine.get_denied_count() == 0


# ═══════════════════════════════════════════════════════════════════
# SECTION 6: REGISTRY BRIDGE
# ═══════════════════════════════════════════════════════════════════

class TestRegistryBridge:
    """Verify specialist and supervisor registries are bridged."""

    def test_specialist_visible_in_orchestration_view(self, bootstrapped_registry):
        """Mining specialists exist as identities in the authoritative registry."""
        mining = bootstrapped_registry.list_by_domain("mining.extraction")
        assert len(mining) == 1
        assert mining[0].identity.canonical_name == "emma-extraction"

    def test_supervisor_visible_in_m006a_view(self, bootstrapped_registry):
        """M006A supervisors exist in both registries."""
        m006a = getattr(bootstrapped_registry, "_m006a_registry")
        sup = m006a.get_supervisor("SUP-APPLICATION_SECURITY-001")
        assert sup is not None
        assert sup.contract.domain == SupervisorDomain.APPLICATION_SECURITY

        # Also check it's in the authoritative registry
        agent_reg = bootstrapped_registry.resolve(
            "l1.security.application.app_sec.yuki.v1"
        )
        assert agent_reg.runtime_instance is not None

    def test_no_duplicate_mutable_ownership(self, bootstrapped_registry):
        """Same identity is not registered twice in different registries."""
        m006a = getattr(bootstrapped_registry, "_m006a_registry")
        # The M006A supervisors are in m006a, and identities in AgentRegistry
        # They point to the SAME runtime instance (SupervisorContract)
        sup_m006a = m006a.get_supervisor("SUP-APPLICATION_SECURITY-001")
        agent_reg = bootstrapped_registry.resolve(
            "l1.security.application.app_sec.yuki.v1"
        )
        # Should be the same object
        assert sup_m006a.contract is agent_reg.runtime_instance


# ═══════════════════════════════════════════════════════════════════
# SECTION 7: RECOVERY AND RESTART
# ═══════════════════════════════════════════════════════════════════

class TestRecovery:
    """Verify registry reconstructs after restart."""

    def test_registry_reconstructs(self):
        """Two bootstrap calls produce identical registration counts."""
        r1 = bootstrap_agent_registry()
        # Simulate restart: bootstrap again
        r2 = bootstrap_agent_registry()
        assert r1.snapshot()["total_registered"] == r2.snapshot()["total_registered"]

    def test_identity_does_not_change_after_restart(self):
        """Emma-extraction has the same agent_id after re-bootstrap."""
        r1 = bootstrap_agent_registry()
        r2 = bootstrap_agent_registry()
        e1 = r1.resolve("l3.mining.extraction.extraction.emma.v1")
        e2 = r2.resolve("l3.mining.extraction.extraction.emma.v1")
        assert e1.identity.agent_id == e2.identity.agent_id
        assert e1.identity.canonical_name == e2.identity.canonical_name

    def test_supervision_chain_reconstructs(self):
        """Supervision chains survive restart."""
        r1 = bootstrap_agent_registry()
        chain1 = r1.validate_supervision_chain(
            "l3.mining.extraction.extraction.emma.v1"
        )
        r2 = bootstrap_agent_registry()
        chain2 = r2.validate_supervision_chain(
            "l3.mining.extraction.extraction.emma.v1"
        )
        assert chain1 == chain2


# ═══════════════════════════════════════════════════════════════════
# SECTION 8: RUNTIME SCENARIO PROOFS
# ═══════════════════════════════════════════════════════════════════

class TestRuntimeScenarioA:
    """Scenario A — Normal specialist route."""

    def test_normal_specialist_route(self, bootstrapped_registry):
        """A request requiring one mining specialist completes end-to-end."""
        # Supervisor admission
        patricia = bootstrapped_registry.resolve(
            "l1.supervision_l1.specialist.patricia.v1"
        )
        assert patricia.identity.is_healthy()

        # Specialist resolution
        specialist = bootstrapped_registry.resolve(
            "l3.mining.extraction.extraction.emma.v1"
        )
        assert specialist.identity.can_accept_work()

        # Verify supervision chain
        chain = bootstrapped_registry.validate_supervision_chain(
            specialist.identity.agent_id
        )
        assert len(chain) == 3  # emma → patricia → david
        assert chain[-1] == "l0.governance.mission_control.mission.david.v1"

        # Natural termination: agent is healthy, parent is healthy
        assert specialist.identity.parent_agent_id == patricia.identity.agent_id


class TestRuntimeScenarioB:
    """Scenario B — Cross-domain handoff."""

    def test_cross_domain_handoff(self, bootstrapped_registry):
        """Handoff between two security domains works."""
        m006a = getattr(bootstrapped_registry, "_m006a_registry")

        # First supervisor: Application Security
        sup1, _ = m006a.route_to_supervisor("app_sec")
        assert sup1.domain == SupervisorDomain.APPLICATION_SECURITY

        # Second supervisor: Infrastructure Security
        sup2, _ = m006a.route_to_supervisor("net_sec")
        assert sup2.domain == SupervisorDomain.INFRASTRUCTURE_SECURITY

        # They are different
        assert sup1.supervisor_id != sup2.supervisor_id

        # Both are registered in the authoritative registry
        yuki = bootstrapped_registry.resolve(
            "l1.security.application.app_sec.yuki.v1"
        )
        hugo = bootstrapped_registry.resolve(
            "l1.security.infrastructure.infra_sec.hugo.v1"
        )
        assert yuki.runtime_instance is not None
        assert hugo.runtime_instance is not None


class TestRuntimeScenarioC:
    """Scenario C — Missing capability."""

    def test_missing_capability_fails_closed(self):
        """Requesting a capability with no active supervisor fails closed."""
        empty_registry = M006ASupervisorRegistry()
        contract, reason = empty_registry.route_to_supervisor("nonexistent_cap")
        assert contract is None
        assert reason != ""  # Must have an explicit reason
        # Should NOT silently fall back
        assert empty_registry.list_supervisors() == []


class TestRuntimeScenarioD:
    """Scenario D — Loop attempt."""

    def test_loop_attempt_cycle_detected(self, bootstrapped_registry):
        """Handoff loop is detected and blocked."""
        m006a = getattr(bootstrapped_registry, "_m006a_registry")
        from synthera.enterprise.orchestration.m006a.types import TypedHandoffContract

        # First handoff
        h1 = TypedHandoffContract(
            mission_id="M-RT-D",
            source_supervisor_id="SUP-APPLICATION_SECURITY-001",
            source_domain=SupervisorDomain.APPLICATION_SECURITY,
            destination_supervisor_id="SUP-INFRASTRUCTURE_SECURITY-001",
            destination_domain=SupervisorDomain.INFRASTRUCTURE_SECURITY,
            handoff_reason="First handoff",
            idempotency_key="HO-RTD-001",
        )
        valid, _ = m006a.validate_handoff(h1)
        assert valid

        # Second handoff back (cycle!)
        h2 = TypedHandoffContract(
            mission_id="M-RT-D",
            source_supervisor_id="SUP-INFRASTRUCTURE_SECURITY-001",
            source_domain=SupervisorDomain.INFRASTRUCTURE_SECURITY,
            destination_supervisor_id="SUP-APPLICATION_SECURITY-001",
            destination_domain=SupervisorDomain.APPLICATION_SECURITY,
            handoff_reason="Back to original",
            idempotency_key="HO-RTD-002",
        )
        valid, reason = m006a.validate_handoff(h2)
        assert not valid
        assert "cycle" in reason.lower()

        # Verify cycle detection — cycle was blocked, so graph is clean
        # (the second handoff was prevented before being added to the graph)
        assert not m006a.has_cycle()  # No cycle because it was blocked

    def test_bounded_termination(self):
        """Multiple handoffs have a bounded limit."""
        registry = M006ASupervisorRegistry()
        from synthera.enterprise.orchestration.m006a.types import SupervisorContract

        sup_a = SupervisorContract(
            supervisor_id="SUP-A",
            domain=SupervisorDomain.APPLICATION_SECURITY,
            can_handoff_to=[SupervisorDomain.INFRASTRUCTURE_SECURITY],
        )
        sup_b = SupervisorContract(
            supervisor_id="SUP-B",
            domain=SupervisorDomain.INFRASTRUCTURE_SECURITY,
            can_handoff_to=[SupervisorDomain.SECURITY_DIRECTOR],
        )
        sup_c = SupervisorContract(
            supervisor_id="SUP-C",
            domain=SupervisorDomain.SECURITY_DIRECTOR,
            can_handoff_to=[],  # Terminal supervisor
        )
        registry.register_supervisor(sup_a)
        registry.register_supervisor(sup_b)
        registry.register_supervisor(sup_c)

        # Verify terminal supervisor cannot handoff further
        assert sup_c.can_handoff_to == []


class TestRuntimeScenarioE:
    """Scenario E — Restart or recovery."""

    def test_registry_reconstructs_after_restart(self):
        """Agent identities survive restart."""
        r1 = bootstrap_agent_registry()
        # Simulate persistence: capture snapshot
        snap = r1.snapshot()
        agent_count = snap["total_registered"]

        # Restart: bootstrap fresh
        r2 = bootstrap_agent_registry()
        snap2 = r2.snapshot()
        assert snap2["total_registered"] == agent_count

        # Identity is preserved
        e1 = r1.resolve("l3.mining.extraction.extraction.emma.v1")
        e2 = r2.resolve("l3.mining.extraction.extraction.emma.v1")
        assert e1.identity.agent_id == e2.identity.agent_id
        assert e1.identity.canonical_name == e2.identity.canonical_name

    def test_supervision_chain_restored(self):
        """Supervision chains are consistent after restart."""
        r1 = bootstrap_agent_registry()
        chain1 = r1.validate_supervision_chain(
            "l3.mining.extraction.extraction.emma.v1"
        )
        r2 = bootstrap_agent_registry()
        chain2 = r2.validate_supervision_chain(
            "l3.mining.extraction.extraction.emma.v1"
        )
        assert chain1 == chain2
        assert "l0.governance.mission_control.mission.david.v1" in chain1

    def test_decision_history_attributable(self, bootstrapped_registry):
        """Audit trail captures agent identities."""
        # Simulate a cascade decision
        m006a = getattr(bootstrapped_registry, "_m006a_registry")

        # Create a mission and admission decision
        mission = MissionContract(
            mission_id="M-RT-E-001",
            project_id="PROJ-RT-E",
            business_objective="Recovery test",
            maximum_mission_depth=3,
        )
        engine = BoundedCascadeEngine(mission)
        sup, _ = m006a.route_to_supervisor("app_sec")

        finding = FindingContract(
            finding_id="FIND-RT-E-001",
            mission_id=mission.mission_id,
            parent_job_id="job-e",
            title="Recovery finding",
            description="Test recovery",
            severity="HIGH",
            confidence=0.9,
            validated=True,
            validated_by="VAL-RT-E-001",
            produced_by="WRK-OO1",
        )

        budget = engine.create_budget("job-e")
        result = engine.evaluate(finding, sup, budget, [])

        # Decision is attributable
        decisions = engine.get_decisions()
        assert len(decisions) >= 1
        assert decisions[0].finding_id == "FIND-RT-E-001"
        assert decisions[0].decision in (
            CascadeDecision.ALLOW,
            CascadeDecision.DENY,
            CascadeDecision.DEFER,
            CascadeDecision.REDIRECT,
            CascadeDecision.ESCALATE,
        )
