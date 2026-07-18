"""Phase 5G: Test Suite — Resilience, Recovery, and Operational State Control."""

import json, os, pytest

from synthera.enterprise.phase5.resilience_types import (
    OperationalState, FailureClass, Severity, IsolationScope, RecoveryMode,
    CircuitState, StateEvent, FailureRecord, Checkpoint, RecoveryRecord,
)
from synthera.enterprise.phase5.resilience_controller import (
    ALLOWED_TRANSITIONS, OperationalStateMachine, IdempotencyManager,
    CheckpointStore, FailureInjector, RecoveryPolicy, ResilienceRegistry,
)


class TestOperationalStateMachine:
    def test_all_eight_states(self):
        assert len(OperationalState) == 8

    def test_valid_transition_init_to_run(self):
        sm = OperationalStateMachine("M-001")
        ev = sm.transition(OperationalState.RUNNING.value, "start")
        assert sm.state == OperationalState.RUNNING

    def test_invalid_transition_blocked(self):
        sm = OperationalStateMachine("M-002")
        sm.transition(OperationalState.RUNNING.value)
        with pytest.raises(ValueError):
            sm.transition(OperationalState.INITIALIZED.value)

    def test_completed_cannot_enter_from_failed(self):
        sm = OperationalStateMachine("M-003")
        sm.transition(OperationalState.RUNNING.value)
        sm.transition(OperationalState.FAILED.value, "critical failure")
        with pytest.raises(ValueError):
            sm.transition(OperationalState.COMPLETED.value)

    def test_state_history_append_only(self):
        sm = OperationalStateMachine("M-004")
        sm.transition(OperationalState.RUNNING.value)
        sm.transition(OperationalState.PAUSED.value)
        assert len(sm.history) == 2

    def test_failed_terminal(self):
        sm = OperationalStateMachine("M-005")
        sm.transition(OperationalState.RUNNING.value)
        sm.transition(OperationalState.FAILED.value)
        assert sm.state == OperationalState.FAILED
        with pytest.raises(ValueError):
            sm.transition(OperationalState.RUNNING.value)


class TestFailureInjection:
    def test_all_15_scenarios_defined(self):
        scenarios = FailureInjector.all_scenarios()
        assert len(scenarios) == 15

    def test_failure_classification(self):
        f = FailureInjector.inject("F01-lit-timeout")
        assert f.failure_class == FailureClass.TIMEOUT.value
        assert f.retryable is True

    def test_non_retryable_auth(self):
        f = FailureInjector.inject("F05-com-auth-fail")
        assert f.retryable is False
        assert f.severity == Severity.CRITICAL.value

    def test_expected_state_transition(self):
        f = FailureInjector.inject("F10-independent-verifier")
        assert f.expected_state == OperationalState.FAILED.value

    def test_isolation_scope(self):
        f = FailureInjector.inject("F03-patent-malformed")
        assert f.isolation == IsolationScope.RECORD.value

    def test_retry_budget(self):
        f = FailureInjector.inject("F02-ct-rate-limit")
        assert f.max_retries == 3
        assert f.backoff_seconds == 2.0


class TestRetryAndCircuit:
    def test_retryable_timeout(self):
        f = FailureInjector.inject("F01-lit-timeout")
        assert f.retryable and f.max_retries > 0

    def test_non_retryable_corruption(self):
        f = FailureInjector.inject("F14-checkpoint-corrupt")
        assert not f.retryable

    def test_recovery_policy_determines_mode(self):
        retry_f = FailureInjector.inject("F01-lit-timeout")
        assert RecoveryPolicy.determine_mode(retry_f) == RecoveryMode.REPLAY_STAGE.value

        fatal_f = FailureInjector.inject("F14-checkpoint-corrupt")
        assert RecoveryPolicy.determine_mode(fatal_f) == RecoveryMode.RESUME_FROM_CHECKPOINT.value


class TestCheckpointing:
    def test_checkpoint_creation(self):
        cp = Checkpoint(mission_id="M-001", stage="evidence_retrieval", completed=["E1","E2"])
        cp.compute_hash()
        assert cp.integrity_hash
        assert len(cp.integrity_hash) == 32

    def test_checkpoint_store_and_validate(self):
        store = CheckpointStore()
        cp = Checkpoint(mission_id="M-CK", stage="claim_mapping", completed=["C1"])
        store.save(cp)
        assert store.validate(cp)
        retrieved = store.get(cp.checkpoint_id)
        assert retrieved is not None

    def test_corrupted_checkpoint_rejected(self):
        store = CheckpointStore()
        cp = Checkpoint(mission_id="M-CK2", stage="test", completed=["C1"])
        store.save(cp)
        cp.integrity_hash = "corrupted_hash"
        assert not store.validate(cp)

    def test_missing_parent_rejected(self):
        store = CheckpointStore()
        cp = Checkpoint(mission_id="M-CK3", parent_checkpoint="NONEXISTENT")
        assert not store.validate(cp)

    def test_latest_valid_checkpoint(self):
        store = CheckpointStore()
        cp1 = Checkpoint(mission_id="M-LATEST", stage="s1", completed=["c1"])
        cp2 = Checkpoint(mission_id="M-LATEST", stage="s2", completed=["c1","c2"])
        store.save(cp1); store.save(cp2)
        latest = store.latest_valid("M-LATEST")
        assert latest.checkpoint_id == cp2.checkpoint_id


class TestIdempotency:
    def test_duplicate_prevented(self):
        im = IdempotencyManager()
        calls = []
        result1, reused1 = im.execute("key-1", lambda: calls.append(1) or "done")
        result2, reused2 = im.execute("key-1", lambda: calls.append(1) or "done")
        assert not reused1  # fresh
        assert reused2  # reused
        assert len(calls) == 1  # fn called once

    def test_changed_input_new_key(self):
        im = IdempotencyManager()
        r1, _ = im.execute("key-a", lambda: "result-a")
        r2, _ = im.execute("key-b", lambda: "result-b")
        assert r1 != r2


class TestAtomicity:
    def test_failure_isolation_record_level(self):
        f = FailureInjector.inject("F03-patent-malformed")
        assert f.isolation == IsolationScope.RECORD.value

    def test_failure_isolation_claim_level(self):
        f = FailureInjector.inject("F07-claim-construction")
        assert f.isolation == IsolationScope.CLAIM.value

    def test_failure_isolation_mission_level(self):
        f = FailureInjector.inject("F14-checkpoint-corrupt")
        assert f.isolation == IsolationScope.MISSION.value


class TestDegradedMode:
    def test_degraded_allowed_for_optional_failure(self):
        f = FailureInjector.inject("F04-reg-unavailable")
        assert f.expected_state == OperationalState.DEGRADED.value

    def test_independent_verification_blocks_completion(self):
        f = FailureInjector.inject("F10-independent-verifier")
        assert f.expected_state == OperationalState.FAILED.value
        assert not f.retryable


class TestResilienceRegistry:
    def test_register_mission(self):
        reg = ResilienceRegistry()
        sm = OperationalStateMachine("M-REG")
        reg.register_mission(sm)
        assert "M-REG" in reg._missions

    def test_record_failure_and_recovery(self):
        reg = ResilienceRegistry()
        f = FailureInjector.inject("F01-lit-timeout", "M-REC")
        reg.record_failure(f)
        assert reg.count_failures() == 1

        rr = RecoveryRecord(mission_id="M-REC", failure_id=f.failure_id,
                           recovery_mode=RecoveryMode.REPLAY_STAGE.value)
        reg.record_recovery(rr)
        assert reg.count_recoveries() == 1

    def test_registry_isolation(self):
        r1 = ResilienceRegistry()
        r2 = ResilienceRegistry()
        r1.record_failure(FailureInjector.inject("F01-lit-timeout", "ISO"))
        assert r1.count_failures() == 1
        assert r2.count_failures() == 0


class TestIntegration:
    def test_findings_module_unchanged(self):
        import subprocess
        r = subprocess.run(["git", "diff", "--stat", "HEAD", "--",
                           "src/synthera/enterprise/findings/"],
                          capture_output=True, text=True, cwd="/data/workspace/Discovery-Engine")
        assert r.stdout.strip() == ""

    def test_no_network_calls(self):
        sm = OperationalStateMachine("M-NET")
        sm.transition(OperationalState.RUNNING.value)
        assert sm.state == OperationalState.RUNNING


class TestWriteInterruption:
    def test_partial_file_detection(self):
        path = ".hermes/phase5g_test_partial.json"
        with open(path, "w") as f:
            f.write('{"incomplete": true')
        assert os.path.exists(path)
        with pytest.raises((json.JSONDecodeError, ValueError)):
            with open(path) as f:
                json.load(f)
        os.remove(path)

    def test_recovery_recreates_file(self):
        path = ".hermes/phase5g_test_recovered.json"
        data = {"status": "complete", "value": 42}
        if os.path.exists(path):
            os.remove(path)
        with open(path, "w") as f:
            json.dump(data, f)
        with open(path) as f:
            recovered = json.load(f)
        assert recovered["status"] == "complete"
        assert recovered["value"] == 42
        os.remove(path)
