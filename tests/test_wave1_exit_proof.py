"""Wave 1 Exit Proof — Durable Runtime Foundation.

Demonstrates:
1. Request → mission creation (durable)
2. Mission → authorized transition
3. Job submission (durable)
4. Worker lease acquisition
5. Checkpoint creation
6. Simulation of process termination
7. Restart → state reconstruction
8. Continued execution from checkpoint
9. Audit chain integrity
10. Idempotency enforcement
11. Invalid transition rejection
"""
import hashlib
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from synthera.execution.runtime_store import RuntimeStore
from synthera.execution.backend import ExecutionBackend
from synthera.execution.in_process import InProcessBackend
from synthera.shared.models.mission import MissionRequest, MissionRecord
from synthera.shared.models.job import JobContract
from synthera.shared.models.checkpoint import CheckpointRecord
from synthera.shared.models.common_enums import MissionState, JobState
from synthera.state.schema import LifecycleStage
from synthera.state.state_machine import validate_transition, is_terminal


def test_full_lifecycle_durable():
    """Full mission lifecycle: submit → durable → kill → restart → continue."""
    db_path = os.path.join(tempfile.mkdtemp(), "synthera_test.db")

    # ── PHASE 1: Submit mission ──
    backend = InProcessBackend(db_path)

    request = MissionRequest(
        tenant_id="test-tenant",
        title="Wave 1 Exit Proof",
        mission_class="DRUG_REPURPOSING",
        target_molecule="Metformin",
        target_indication="CRC",
    )

    mission = backend.submit_mission(request)
    assert mission.mission_id == request.mission_id
    assert mission.state == "RECEIVED"
    print(f"PASS: Mission created — {mission.mission_id} state={mission.state}")

    # ── PHASE 2: Authorized transition ──
    mission = backend.transition_state(mission.mission_id, LifecycleStage.VALIDATED)
    assert mission.state == "VALIDATED"
    print(f"PASS: Transitioned → VALIDATED (v{mission.state_version})")

    mission = backend.transition_state(mission.mission_id, LifecycleStage.AUTHORIZED)
    assert mission.state == "AUTHORIZED"
    print(f"PASS: Transitioned → AUTHORIZED (v{mission.state_version})")

    # ── PHASE 3: Submit job ──
    job_contract = JobContract(
        mission_id=mission.mission_id,
        tenant_id="test-tenant",
        job_type="ACQUISITION",
        max_attempts=3,
        idempotency_key="test:wave1:acq:001",
    )
    job = backend.submit_job(job_contract)
    assert job.state == "PENDING"
    print(f"PASS: Job created — {job.job_id} type={job.job_type}")

    # Route mission through execution path: AUTHORIZED → QUEUED → LEASED → EXECUTING
    mission = backend.transition_state(mission.mission_id, LifecycleStage.QUEUED)
    assert mission.state == "QUEUED"
    print(f"PASS: Mission → QUEUED")

    mission = backend.transition_state(mission.mission_id, LifecycleStage.LEASED)
    assert mission.state == "LEASED"
    print(f"PASS: Mission → LEASED")

    mission = backend.transition_state(mission.mission_id, LifecycleStage.EXECUTING)
    assert mission.state == "EXECUTING"
    print(f"PASS: Mission → EXECUTING")

    # ── PHASE 4: Acquire worker lease ──
    acquired = backend.acquire_lease(job.job_id, "worker-001")
    assert acquired
    job = backend.get_job(job.job_id)
    assert job.state == "LEASED"
    assert job.lease_owner == "worker-001"
    print(f"PASS: Lease acquired by worker-001")

    # Transition mission to CHECKPOINTED
    state_blob = json.dumps({
        "mission_id": mission.mission_id,
        "job_id": job.job_id,
        "evidence_count": 3,
        "stage": "mid-acquisition",
    })
    ckpt = backend.create_checkpoint(CheckpointRecord(
        mission_id=mission.mission_id,
        job_id=job.job_id,
        sequence=1,
        state_blob=state_blob,
        state_hash=hashlib.sha256(state_blob.encode()).hexdigest(),
    ))
    assert ckpt.sequence == 1
    print(f"PASS: Checkpoint created — seq={ckpt.sequence}")

    # Transition to CHECKPOINTED
    mission = backend.transition_state(mission.mission_id, LifecycleStage.CHECKPOINTED)
    assert mission.state == "CHECKPOINTED"
    print(f"PASS: Mission → CHECKPOINTED")

    # ── PHASE 6: Simulate process termination ──
    backend.close()
    print("\n--- SIMULATING PROCESS TERMINATION ---\n")

    # ── PHASE 7: Restart — reconstruct state from persistence ──
    backend2 = InProcessBackend(db_path)

    # Recover mission
    recovered = backend2.get_mission(mission.mission_id)
    assert recovered is not None
    assert recovered.state == "CHECKPOINTED"
    assert recovered.state_version == mission.state_version
    print(f"PASS: Mission survived restart — state={recovered.state}")

    # Recover latest checkpoint
    latest_ckpt = backend2.get_latest_checkpoint(mission.mission_id)
    assert latest_ckpt is not None
    assert latest_ckpt.sequence == 1
    recovered_state = json.loads(latest_ckpt.state_blob)
    assert recovered_state["evidence_count"] == 3
    print(f"PASS: Checkpoint survived restart — evidence_count={recovered_state['evidence_count']}")

    # ── PHASE 8: Continue execution from checkpoint ──
    # Move from CHECKPOINTED → EXECUTING → AWAITING_VALIDATION → COMPLETED
    mission = backend2.transition_state(mission.mission_id, LifecycleStage.EXECUTING)
    assert mission.state == "EXECUTING"
    print(f"PASS: Resumed → EXECUTING")

    # Create second checkpoint
    state_blob2 = json.dumps({
        "mission_id": mission.mission_id,
        "job_id": job.job_id,
        "evidence_count": 12,
        "stage": "acquisition-complete",
    })
    ckpt2 = backend2.create_checkpoint(CheckpointRecord(
        mission_id=mission.mission_id,
        job_id=job.job_id,
        sequence=2,
        state_blob=state_blob2,
        state_hash=hashlib.sha256(state_blob2.encode()).hexdigest(),
        parent_checkpoint_id=latest_ckpt.checkpoint_id,
    ))
    assert ckpt2.sequence == 2
    assert ckpt2.parent_checkpoint_id == latest_ckpt.checkpoint_id
    print(f"PASS: Second checkpoint — seq={ckpt2.sequence}, parent_linked=True")

    # Complete
    mission = backend2.transition_state(mission.mission_id, LifecycleStage.AWAITING_VALIDATION)
    assert mission.state == "AWAITING_VALIDATION"

    mission = backend2.transition_state(mission.mission_id, LifecycleStage.COMPLETED)
    assert mission.state == "COMPLETED"
    assert is_terminal(LifecycleStage.COMPLETED)
    print(f"PASS: Mission → COMPLETED (terminal)")

    # ── PHASE 9: Idempotency ──
    # Re-submit same job — should get existing
    existing_job = backend2.submit_job(job_contract)
    assert existing_job.job_id == job.job_id
    print(f"PASS: Job submission idempotent — same job_id={existing_job.job_id}")

    # ── PHASE 10: Invalid transition rejection ──
    try:
        backend2.transition_state(mission.mission_id, LifecycleStage.EXECUTING)
        assert False, "Should have raised InvalidTransitionError"
    except Exception as e:
        assert "Cannot transition" in str(e) or "COMPLETED" in str(e)
        print(f"PASS: Invalid transition COMPLETED→EXECUTING rejected")

    # ── PHASE 11: Audit chain integrity ──
    assert backend2.verify_audit_chain()
    print(f"PASS: Audit chain verified — hash chain intact")

    # ── PHASE 12: Tenant isolation ──
    missions = backend2._store.list_missions_by_tenant("other-tenant")
    assert len(missions) == 0
    missions = backend2._store.list_missions_by_tenant("test-tenant")
    assert len(missions) == 1
    assert missions[0]["mission_id"] == mission.mission_id
    print(f"PASS: Tenant isolation — other-tenant sees 0 missions, test-tenant sees 1")

    backend2.close()
    print(f"\n=== WAVE 1 EXIT PROOF: ALL TESTS PASSED ===")
    return True


def test_idempotent_mission():
    """Duplicate mission submission returns existing."""
    db_path = os.path.join(tempfile.mkdtemp(), "synthera_idem.db")
    backend = InProcessBackend(db_path)

    request = MissionRequest(
        tenant_id="test-tenant",
        title="Idempotency Test",
        mission_class="SAFETY_SIGNAL",
    )
    m1 = backend.submit_mission(request)

    try:
        m2 = backend.submit_mission(MissionRequest(
            mission_id=request.mission_id,  # same ID
            tenant_id="test-tenant",
            title="Idempotency Test",
            mission_class="SAFETY_SIGNAL",
        ))
        assert m2.mission_id == m1.mission_id
        print("PASS: Duplicate mission submission rejected (idempotent)")
    except Exception as e:
        assert "already exists" in str(e).lower()
        print(f"PASS: Duplicate mission blocked — {e}")

    backend.close()


def test_abandoned_job_recovery():
    """Expired lease → abandoned detection → recovery."""
    db_path = os.path.join(tempfile.mkdtemp(), "synthera_recovery.db")
    backend = InProcessBackend(db_path)

    request = MissionRequest(
        tenant_id="test-tenant",
        title="Recovery Test",
        mission_class="MECHANISM_DISCOVERY",
    )
    mission = backend.submit_mission(request)

    job = backend.submit_job(JobContract(
        mission_id=mission.mission_id,
        tenant_id="test-tenant",
        job_type="MINING",
        max_attempts=3,
        idempotency_key="recovery:test:001",
    ))

    # Acquire lease
    assert backend.acquire_lease(job.job_id, "dead-worker")
    j = backend.get_job(job.job_id)
    assert j.state == "LEASED"

    # Simulate lease expiry by directly manipulating the store
    backend._store._execute(
        "UPDATE jobs SET lease_expires_at = '2020-01-01T00:00:00' WHERE job_id = ?",
        (job.job_id,),
    )
    backend._store._commit()

    # Recover abandoned jobs
    recovered = backend.recover_abandoned_jobs()
    assert len(recovered) >= 1

    recovered_job = backend.get_job(job.job_id)
    assert recovered_job.state in ("QUEUED", "FAILED_RETRYABLE")
    print(f"PASS: Abandoned job recovered → {recovered_job.state}")

    # New worker can acquire the recovered job
    assert backend.acquire_lease(job.job_id, "new-worker")
    print("PASS: New worker acquired recovered job")

    backend.close()


if __name__ == "__main__":
    test_full_lifecycle_durable()
    test_idempotent_mission()
    test_abandoned_job_recovery()
    print("\n=== WAVE 1 VERIFIED ===")
