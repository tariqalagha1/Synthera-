#!/usr/bin/env python3
"""Cross-process recovery test — Process A creates state, Process B recovers.

Usage:
  python3 tests/test_wave1_cross_process.py create <db_path>
  python3 tests/test_wave1_cross_process.py recover <db_path>

Process A: Creates a mission, submits jobs, creates checkpoints, then exits.
Process B: Opens the same database, detects abandoned state, reconstructs, resumes, completes.
"""
import hashlib
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from synthera.execution.in_process import InProcessBackend
from synthera.shared.models.mission import MissionRequest
from synthera.shared.models.job import JobContract
from synthera.shared.models.checkpoint import CheckpointRecord
from synthera.state.schema import LifecycleStage


def do_create(db_path):
    """Process A: Create mission, jobs, checkpoints."""
    print(f"PROCESS A (PID {os.getpid()}): Creating state in {db_path}")

    backend = InProcessBackend(db_path)

    # Create mission
    request = MissionRequest(
        tenant_id="test-tenant",
        title="Cross-Process Recovery Test",
        mission_class="DRUG_REPURPOSING",
        target_molecule="Metformin",
        target_indication="CRC",
    )
    mission = backend.submit_mission(request)
    print(f"  Mission: {mission.mission_id}")

    # Authorize
    mission = backend.transition_state(mission.mission_id, LifecycleStage.VALIDATED)
    mission = backend.transition_state(mission.mission_id, LifecycleStage.AUTHORIZED)

    # Create and lease job
    job = backend.submit_job(JobContract(
        mission_id=mission.mission_id,
        tenant_id="test-tenant",
        job_type="ACQUISITION",
        max_attempts=3,
        idempotency_key="cross-proc:test:001",
    ))
    print(f"  Job: {job.job_id}")

    # Route to execution
    mission = backend.transition_state(mission.mission_id, LifecycleStage.QUEUED)
    mission = backend.transition_state(mission.mission_id, LifecycleStage.LEASED)
    mission = backend.transition_state(mission.mission_id, LifecycleStage.EXECUTING)

    # Acquire lease
    assert backend.acquire_lease(job.job_id, f"worker-{os.getpid()}")

    # Create multiple checkpoints
    for seq in range(1, 4):
        state_blob = json.dumps({
            "mission_id": mission.mission_id,
            "job_id": job.job_id,
            "sequence": seq,
            "evidence_count": seq * 5,
            "stage": "mid-acquisition",
            "process_id": os.getpid(),
        })
        ckpt = backend.create_checkpoint(CheckpointRecord(
            mission_id=mission.mission_id,
            job_id=job.job_id,
            sequence=seq,
            state_blob=state_blob,
            state_hash=hashlib.sha256(state_blob.encode()).hexdigest(),
            parent_checkpoint_id="" if seq == 1 else f"ckpt-{seq-1}",
        ))
        print(f"  Checkpoint {seq}: {ckpt.checkpoint_id}")
        # Transition after each checkpoint
        if seq < 3:
            mission = backend.transition_state(mission.mission_id, LifecycleStage.CHECKPOINTED)
            mission = backend.transition_state(mission.mission_id, LifecycleStage.EXECUTING)

    # Insert some evidence
    for i in range(3):
        backend.insert_evidence(
            tenant_id="test-tenant",
            mission_id=mission.mission_id,
            evidence_id=f"ev-cross-{mission.mission_id}-{i}",
            source_uri=f"https://example.com/study-{i}",
            content_hash=hashlib.sha256(f"content-{i}".encode()).hexdigest(),
            normalized_content=f"Normalized evidence {i}",
        )

    # Insert votes
    for role, vote, conf in [
        ("LITERATURE_REP", "APPROVE_WITH_RESERVATIONS", "MODERATE"),
        ("MECHANISM_REP", "APPROVE", "HIGH"),
        ("GOVERNANCE_REP", "APPROVE_WITH_RESERVATIONS", "MODERATE"),
    ]:
        backend.insert_vote(mission.mission_id, role, vote, f"{role} rationale", conf)

    # Final checkpoint before "crash"
    mission = backend.transition_state(mission.mission_id, LifecycleStage.CHECKPOINTED)
    state_blob = json.dumps({
        "mission_id": mission.mission_id,
        "job_id": job.job_id,
        "sequence": 4,
        "evidence_count": 15,
        "stage": "acquisition-complete",
        "process_id": os.getpid(),
    })
    backend.create_checkpoint(CheckpointRecord(
        mission_id=mission.mission_id,
        job_id=job.job_id,
        sequence=4,
        state_blob=state_blob,
        state_hash=hashlib.sha256(state_blob.encode()).hexdigest(),
        parent_checkpoint_id=f"ckpt-3",
    ))

    # Output state for Process B
    state = {
        "mission_id": mission.mission_id,
        "job_id": job.job_id,
        "mission_state": mission.state,
        "job_state": job.state,
        "timestamp": time.time(),
        "process_id": os.getpid(),
        "db_path": db_path,
    }
    print(f"\nSTATE_FILE: {json.dumps(state)}")

    backend.close()
    print("\nProcess A exiting — simulating crash (no graceful cleanup)")
    return state


def do_recover(db_path):
    """Process B: Open database, detect abandoned job, recover, resume, complete."""
    print(f"\nPROCESS B (PID {os.getpid()}): Recovering from {db_path}")

    backend = InProcessBackend(db_path)

    # Recover abandoned jobs
    abandoned = backend.recover_abandoned_jobs()
    print(f"  Abandoned jobs recovered: {len(abandoned)}")
    for j in abandoned:
        print(f"    {j.job_id}: state={j.state}")

    # List all missions
    missions = backend._store.list_missions_by_tenant("test-tenant")
    print(f"  Missions found: {len(missions)}")
    mission_id = missions[0]["mission_id"]
    print(f"  Mission: {mission_id} state={missions[0]['state']}")

    # Get the mission
    mission = backend.get_mission(mission_id)
    print(f"  Reconstructed: state={mission.state}, version={mission.state_version}")

    # Get latest checkpoint
    latest = backend.get_latest_checkpoint(mission_id)
    print(f"  Latest checkpoint: seq={latest.sequence}, parent={latest.parent_checkpoint_id}")
    recovered_state = json.loads(latest.state_blob)
    print(f"  Checkpoint evidence_count: {recovered_state.get('evidence_count')}")
    print(f"  Checkpoint from process: {recovered_state.get('process_id')}")

    # Verify audit chain
    chain_ok = backend.verify_audit_chain()
    print(f"  Audit chain intact: {chain_ok}")

    # Get votes
    votes = backend._store.get_votes(mission_id)
    print(f"  Votes recovered: {len(votes)}")

    # Resume execution
    mission = backend.transition_state(mission_id, LifecycleStage.EXECUTING)
    print(f"  Resumed → {mission.state}")

    # Create new checkpoint from Process B
    state_blob = json.dumps({
        "mission_id": mission_id,
        "recovered_from": latest.checkpoint_id,
        "new_evidence_count": 25,
        "stage": "recovery-complete",
        "process_id": os.getpid(),
    })
    ckpt = backend.create_checkpoint(CheckpointRecord(
        mission_id=mission_id,
        job_id=abandoned[0].job_id if abandoned else "",
        sequence=latest.sequence + 1,
        state_blob=state_blob,
        state_hash=hashlib.sha256(state_blob.encode()).hexdigest(),
        parent_checkpoint_id=latest.checkpoint_id,
    ))
    print(f"  New checkpoint: seq={ckpt.sequence}")

    # Complete
    mission = backend.transition_state(mission_id, LifecycleStage.AWAITING_VALIDATION)
    mission = backend.transition_state(mission_id, LifecycleStage.COMPLETED)
    print(f"  Completed: {mission.state}")

    # Insert report
    report = backend.insert_report(
        mission_id=mission_id,
        tenant_id="test-tenant",
        report_type="SCIENTIFIC",
        content={"conclusion": "Recovery successful", "evidence_count": 25},
    )
    print(f"  Report: {report['report_id']}")

    # Verify again
    chain_ok2 = backend.verify_audit_chain()
    print(f"  Final audit chain: {chain_ok2}")

    backend.close()
    print(f"\nPROCESS B: Recovery complete. Mission {mission_id} COMPLETED.")
    return {"mission_id": mission_id, "process_b_pid": os.getpid(), "chain_intact": chain_ok2}


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: test_wave1_cross_process.py create|recover|all <db_path>")
        sys.exit(1)

    action = sys.argv[1]
    db_path = sys.argv[2]

    if action == "create":
        state = do_create(db_path)
        json.dump(state, sys.stdout)
    elif action == "recover":
        result = do_recover(db_path)
        json.dump(result, sys.stdout)
    elif action == "all":
        state = do_create(db_path)
        result = do_recover(db_path)
        print("\n=== CROSS-PROCESS RECOVERY COMPLETE ===")
        print(json.dumps({"create_pid": state["process_id"], "recover_pid": result["process_b_pid"], "mission": state["mission_id"]}))
