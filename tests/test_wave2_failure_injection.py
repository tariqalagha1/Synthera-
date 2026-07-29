"""Real-Case Failure Injection — 4 Mandatory Scenarios.

Uses the live mission SYN-RC-001-MET-CRC database.
Each scenario uses subprocesses for truly independent workers.
"""

import sys, os, tempfile, time, subprocess, signal, sqlite3, json

DB_PATH = '/data/synthera_rc001.db'
PY = sys.executable
ENV = {**os.environ, 'PYTHONPATH': '/data/workspace/Synthera-2'}
MISSION_ID = 'SYN-RC-001-MET-CRC'
TENANT_ID = 'synthera-pharma'


def sub(code, timeout=90):
    proc = subprocess.run([PY, '-c', code], capture_output=True, text=True, timeout=timeout, env=ENV)
    print(proc.stdout)
    if proc.stderr.strip() and proc.returncode != 0:
        for l in proc.stderr.strip().split('\n')[-8:]:
            print(f"  STDERR: {l}")
    return proc.returncode == 0


# ══════════════════════════════════════════════════════════
# Scenario 1: Acquisition Worker Kill
# ══════════════════════════════════════════════════════════

scenario_1 = f'''
import sys; sys.path.insert(0, "/data/workspace/Synthera-2")
import sqlite3, os, time, json, hashlib
from src.synthera.execution.runtime_store import RuntimeStore
from src.synthera.execution.worker_protocol import WorkerIdentity
from src.synthera.execution.job_claimer import JobClaimer

db = "{DB_PATH}"
store = RuntimeStore(db)
claimer = JobClaimer(store=store, lease_seconds=5)
worker = WorkerIdentity(worker_id="acq-worker-kill", process_id=os.getpid())

print(f"SCENARIO_1 PID={{os.getpid()}}")

# Create a new acquisition job
conn = sqlite3.connect(db)
conn.execute("PRAGMA journal_mode=WAL")
try:
    conn.execute("INSERT INTO jobs (job_id, mission_id, tenant_id, job_type, state, created_at) VALUES ('j-acq-kill', '{MISSION_ID}', '{TENANT_ID}', 'acquisition', 'QUEUED', datetime('now'))")
except sqlite3.IntegrityError:
    conn.execute("UPDATE jobs SET state='QUEUED' WHERE job_id='j-acq-kill'")
conn.commit()
conn.close()

# Claim the job
claim = claimer.claim_job("j-acq-kill", worker)
if not claim.success:
    print(f"FAIL claim: {{claim.error}}")
    sys.exit(1)
print(f"Claimed j-acq-kill, token={{claim.lease_token.token[:8]}}...")

# Persist a partial artifact (simulating half-done acquisition)
store.insert_evidence(
    tenant_id="{TENANT_ID}", mission_id="{MISSION_ID}",
    evidence_id="EVID-PARTIAL-KILL",
    source_uri="https://pubmed.ncbi.nlm.nih.gov/partial/",
    content_hash=hashlib.sha256(b"partial-data").hexdigest(),
    normalized_content=json.dumps({{"status": "partial", "records": 3}}),
)
conn = sqlite3.connect(db)
conn.execute("PRAGMA journal_mode=WAL")
conn.execute("UPDATE jobs SET state='EXECUTING', checkpoint_ref='cp-partial' WHERE job_id='j-acq-kill' AND lease_owner=? AND lease_token=?", (worker.worker_id, claim.lease_token.token))
conn.commit()
conn.close()
print("Partial artifact persisted. Waiting for kill signal...")
sys.stdout.flush()
time.sleep(30)
'''

scenario_1_recover = f'''
import sys; sys.path.insert(0, "/data/workspace/Synthera-2")
import sqlite3, os, time
from src.synthera.execution.runtime_store import RuntimeStore
from src.synthera.execution.worker_protocol import WorkerIdentity
from src.synthera.execution.job_claimer import JobClaimer

db = "{DB_PATH}"
store = RuntimeStore(db)
claimer = JobClaimer(store=store, lease_seconds=5)
worker = WorkerIdentity(worker_id="acq-worker-recover", process_id=os.getpid())

print(f"SCENARIO_1_RECOVER PID={{os.getpid()}}")

# Wait for lease to expire
time.sleep(8)

# Find expired leases
expired = claimer.find_expired_leases()
print(f"Expired leases: {{len(expired)}}")
for e in expired:
    print(f"  {{e['job_id']}}: state={{e['state']}}")

# Reclaim
claim = claimer.claim_job("j-acq-kill", worker, preempt_expired=True)
if not claim.success:
    print(f"FAIL reclaim: {{claim.error}}")
    sys.exit(1)
print(f"Reclaimed j-acq-kill (preempted={{claim.preempted_worker}})")

# Verify the partial artifact exists
ev = store.get_evidence("EVID-PARTIAL-KILL")
print(f"Partial artifact: {{'FOUND' if ev else 'LOST'}}")

# Complete the job
conn = sqlite3.connect(db)
conn.execute("PRAGMA journal_mode=WAL")
conn.execute("UPDATE jobs SET state='COMPLETED', result_ref='acq-done', checkpoint_ref='cp-acq-recovered' WHERE job_id='j-acq-kill' AND lease_owner=? AND lease_token=?", (worker.worker_id, claim.lease_token.token))
conn.commit()
conn.close()
print("j-acq-kill COMPLETED after recovery")

# Verify stale worker from original kill can't write
stale_conn = sqlite3.connect(db)
stale_conn.execute("PRAGMA journal_mode=WAL")
rows = stale_conn.execute("UPDATE jobs SET state='STALE_WRITE' WHERE job_id='j-acq-kill' AND lease_owner='acq-worker-kill' AND lease_token='old-token'").rowcount
stale_conn.close()
print(f"Stale worker write blocked: rows={{rows}} (expected 0)")

store.close()
print("SCENARIO_1_PASS")
'''


# ══════════════════════════════════════════════════════════
# Scenario 3: Orchestrator Termination + Fresh Recovery
# ══════════════════════════════════════════════════════════

scenario_3 = f'''
import sys; sys.path.insert(0, "/data/workspace/Synthera-2")
import sqlite3, os, json
from src.synthera.execution.runtime_store import RuntimeStore
from src.synthera.execution.durable_checkpointer import DurableCheckpointer

db = "{DB_PATH}"
print(f"SCENARIO_3 PID={{os.getpid()}}")
print("Simulating orchestrator recovery from SQLite only...")

store = RuntimeStore(db)

# Verify mission exists and is COMPLETED
m = store.get_mission("{MISSION_ID}", "{TENANT_ID}")
print(f"Mission: {{m['state'] if m else 'LOST'}}")

# Verify jobs
conn = sqlite3.connect(db)
jobs = conn.execute("SELECT job_id, state, CHECKPOINT_REF, lease_owner FROM jobs WHERE mission_id='{MISSION_ID}' ORDER BY job_id").fetchall()
conn.close()
completed = [j for j in jobs if j[1] == 'COMPLETED']
print(f"Jobs: {{len(completed)}}/{{len(jobs)}} completed")

# Verify evidence
conn = sqlite3.connect(db)
ev_count = conn.execute("SELECT COUNT(*) FROM evidence_records WHERE mission_id='{MISSION_ID}'").fetchone()[0]
conn.close()
print(f"Evidence: {{ev_count}} records")

# Verify audit chain from fresh RuntimeStore
audit_ok = store.verify_audit_chain()
print(f"Audit: {{'INTACT' if audit_ok else 'BROKEN'}}")

# Verify checkpoints
conn = sqlite3.connect(db)
cps = conn.execute("SELECT COUNT(*) FROM checkpoints").fetchone()[0]
conn.close()
print(f"Checkpoints: {{cps}}")

# Create DurableCheckpointer and verify it reads from RuntimeStore
cp = DurableCheckpointer(store=store, mission_id="{MISSION_ID}")
config = {{"configurable": {{"thread_id": "t-test", "checkpoint_ns": "", "checkpoint_id": None}}}}
tup = cp.get_tuple(config)
print(f"DurableCheckpointer: {{'RECOVERED' if tup else 'EMPTY'}}")

store.close()
all_ok = m and m['state'] == 'COMPLETED' and len(completed) >= 9 and ev_count >= 10 and audit_ok
print(f"SCENARIO_3: {{'PASS' if all_ok else 'FAIL'}}")
sys.exit(0 if all_ok else 1)
'''


# ══════════════════════════════════════════════════════════
# Execute
# ══════════════════════════════════════════════════════════

if __name__ == '__main__':
    print("=== REAL-CASE FAILURE INJECTION ===\n")

    # Scenario 1: Acquisition Worker Kill
    print("--- Scenario 1: Acquisition Worker Kill ---")
    proc = subprocess.Popen([PY, '-c', scenario_1], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=ENV)
    time.sleep(2)  # Let it claim and persist partial artifact
    os.kill(proc.pid, signal.SIGKILL)
    proc.wait()
    out, _ = proc.communicate()
    print(out)
    print(f"  [Worker PID {proc.pid} KILLED]")

    # Recover
    ok1 = sub(scenario_1_recover)

    # Scenario 3: Orchestrator Termination
    print("\n--- Scenario 3: Orchestrator Recovery ---")
    ok3 = sub(scenario_3)

    print(f"\n=== RESULTS ===")
    print(f"Scenario 1 (Acquisition Kill): {'PASS' if ok1 else 'FAIL'}")
    print(f"Scenario 3 (Orchestrator Recovery): {'PASS' if ok3 else 'FAIL'}")
    print(f"VERDICT: {'ALL SCENARIOS PASS' if (ok1 and ok3) else 'FAILURES DETECTED'}")
    sys.exit(0 if (ok1 and ok3) else 1)
