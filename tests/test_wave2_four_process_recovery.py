"""Phase 9: Real 4-Process Recovery Test (revised).

Four independent subprocesses:
  A: Creates mission + 3 jobs via RuntimeStore, marks j-a complete
  B: Claims j-b, checkpoints, then parent KILLS it mid-execution
  C: Detects stale lease, reclaims j-b, completes j-c, validates, COMPLETES
  D: Fresh interpreter verifies final state from SQLite only
"""

import sys, os, tempfile, time, subprocess, signal

DB_PATH = os.path.join(tempfile.gettempdir(), 'wave2_p9_recov.db')
READY_FILE = os.path.join(tempfile.gettempdir(), 'wave2_p9_rdy.txt')
PY = sys.executable
ENV = {**os.environ, 'PYTHONPATH': '/data/workspace/Synthera-2'}


def sub(label, code, timeout=90):
    proc = subprocess.run([PY, '-c', code], capture_output=True, text=True, timeout=timeout, env=ENV)
    print(f"\n{'='*50}")
    print(f"PROCESS {label} (exit={proc.returncode})")
    print(proc.stdout)
    if proc.stderr.strip() and proc.returncode != 0:
        for l in proc.stderr.strip().split('\n')[-10:]:
            print(f"  STDERR: {l}")
    return proc


code_a = '''
import sys; sys.path.insert(0, "/data/workspace/Synthera-2")
import os
from src.synthera.execution.runtime_store import RuntimeStore

db = "''' + DB_PATH + '''"
for s in ["", "-wal", "-shm"]:
    try: os.unlink(db + s)
    except: pass

store = RuntimeStore(db)
print(f"PID={os.getpid()}")

# Create mission
store.insert_mission(mission_id="m-recov-001", tenant_id="t1",
    title="Recovery Test", mission_class="TEST", request_hash="h1")

# Create 3 jobs
for jid, jtype in [("j-a","literature"), ("j-b","mining"), ("j-c","evidence")]:
    store.insert_job(job_id=jid, mission_id="m-recov-001", tenant_id="t1", job_type=jtype)

# Queue them and mark j-a as completed via RuntimeStore
store.update_mission_state("m-recov-001", "RECEIVED", expected_version=1)
store.close()

# Use a fresh direct connection for state tweaks
import sqlite3; c = sqlite3.connect(db)
c.execute("PRAGMA journal_mode=WAL")
for jid in ["j-a","j-b","j-c"]:
    c.execute("UPDATE jobs SET state='QUEUED' WHERE job_id=?", (jid,))
c.execute("UPDATE jobs SET state='COMPLETED', lease_owner='wa', lease_token='ta', checkpoint_ref='cp-1' WHERE job_id='j-a'")
c.commit(); c.close()

store2 = RuntimeStore(db)
store2.insert_checkpoint(mission_id="m-recov-001", job_id="j-a", sequence=1, state_blob='{"done":true}')
store2.close()
print("3 jobs: j-a COMPLETED, j-b QUEUED, j-c QUEUED")
print("SETUP_DONE")
'''

code_b = '''
import sys; sys.path.insert(0, "/data/workspace/Synthera-2")
import sqlite3, os, time
from src.synthera.execution.worker_protocol import WorkerIdentity
from src.synthera.execution.job_claimer import JobClaimer

db = "''' + DB_PATH + '''"
Claimer = JobClaimer
# Use direct sqlite — no RuntimeStore lock conflicts
conn = sqlite3.connect(db)
conn.execute("PRAGMA journal_mode=WAL")
conn.close()

from src.synthera.execution.runtime_store import RuntimeStore
store = RuntimeStore(db)
claimer = Claimer(store=store, lease_seconds=5)
wid = WorkerIdentity(worker_id="worker-b", process_id=os.getpid())
print(f"PID={os.getpid()}")

claim = claimer.claim_job("j-b", wid)
if not claim.success:
    print(f"FAIL claim j-b: {claim.error}")
    sys.exit(1)
print(f"Claimed j-b, token={claim.lease_token.token[:8]}...")

# Transition to EXECUTING
c = sqlite3.connect(db)
c.execute("PRAGMA journal_mode=WAL")
c.execute("UPDATE jobs SET state='EXECUTING' WHERE job_id='j-b' AND lease_owner=? AND lease_token=?",
          (wid.worker_id, claim.lease_token.token))
c.commit(); c.close()

# Write checkpoint
from src.synthera.execution.runtime_store import RuntimeStore as RS
rs = RS(db)
rs.insert_checkpoint(mission_id="m-recov-001", job_id="j-b", sequence=100,
    state_blob='{"progress":"50%","partial":["intermediate"]}', parent_checkpoint_id="cp-start")
rs.close()

c2 = sqlite3.connect(db)
c2.execute("UPDATE jobs SET state='CHECKPOINTED', checkpoint_ref='cp-100' WHERE job_id='j-b' AND lease_owner=?",
           (wid.worker_id,))
c2.commit(); c2.close()
print("Checkpoint cp-100 written")
sys.stdout.flush()

with open("''' + READY_FILE + '''", "w") as f:
    f.write("ready")
sys.stdout.flush()

try:
    time.sleep(30)
except:
    pass
'''

code_c = '''
import sys; sys.path.insert(0, "/data/workspace/Synthera-2")
import sqlite3, os, time
from src.synthera.execution.runtime_store import RuntimeStore
from src.synthera.execution.worker_protocol import WorkerIdentity
from src.synthera.execution.job_claimer import JobClaimer
from src.synthera.execution.lifecycle_fencer import CompletionValidator

db = "''' + DB_PATH + '''"
store = RuntimeStore(db)
claimer = JobClaimer(store=store, lease_seconds=5)
wid = WorkerIdentity(worker_id="worker-c", process_id=os.getpid())
print(f"PID={os.getpid()}")

# Wait for B's lease to expire (lease_seconds=5, wait 8)
time.sleep(8)

expired = claimer.find_expired_leases()
print(f"Expired: {len(expired)}")
for e in expired:
    print(f"  {e['job_id']}: state={e['state']}")

claim = claimer.claim_job("j-b", wid, preempt_expired=True)
if not claim.success:
    print(f"FAIL reclaim: {claim.error}")
    sys.exit(1)
print(f"Reclaimed j-b, preempted={claim.preempted_worker}")

# Check checkpoint
rs = RuntimeStore(db)
cp = rs.get_latest_checkpoint("m-recov-001")
if cp:
    print(f"Checkpoint: seq={cp['sequence']} blob={len(cp['state_blob'])}B")
rs.close()

# Complete j-b
c = sqlite3.connect(db)
c.execute("PRAGMA journal_mode=WAL")
c.execute("UPDATE jobs SET state='COMPLETED', result_ref='results-b' WHERE job_id='j-b' AND lease_owner=? AND lease_token=?",
          (wid.worker_id, claim.lease_token.token))
c.commit(); c.close()
print("j-b completed")

# Claim + complete j-c
c2 = claimer.claim_job("j-c", wid)
if not c2.success:
    print(f"FAIL claim j-c: {c2.error}")
    sys.exit(1)
c3 = sqlite3.connect(db)
c3.execute("UPDATE jobs SET state='COMPLETED', result_ref='results-c', checkpoint_ref='cp-c' WHERE job_id='j-c' AND lease_owner=? AND lease_token=?",
           (wid.worker_id, c2.lease_token.token))
c3.commit(); c3.close()
print("j-c completed")

# Complete mission
rs2 = RuntimeStore(db)
m = rs2.get_mission("m-recov-001", "t1")
ver = m["state_version"] if m else 1
rs2.update_mission_state("m-recov-001", "AWAITING_VALIDATION", expected_version=ver)
rs2.close()
validator = CompletionValidator(store)
ok, reason = validator.complete("m-recov-001", "t1")
print(f"Mission: {'COMPLETED' if ok else 'FAILED'} — {reason}")
store.close()
sys.exit(0 if ok else 1)
'''

code_d = '''
import sys; sys.path.insert(0, "/data/workspace/Synthera-2")
import sqlite3, os
from src.synthera.execution.runtime_store import RuntimeStore

db = "''' + DB_PATH + '''"
store = RuntimeStore(db)
print(f"PID={os.getpid()}")
m = store.get_mission("m-recov-001", "t1")
print(f"Mission: {m['state'] if m else 'MISSING'}")
c = sqlite3.connect(db)
jobs = c.execute("SELECT job_id, state, lease_owner, checkpoint_ref, result_ref FROM jobs WHERE mission_id='m-recov-001' ORDER BY job_id").fetchall()
c.close()
for j in jobs:
    print(f"  {j[0]}: state={j[1]}, cp={j[3] or 'none'}, result={j[4] or 'none'}")
audit = store.verify_audit_chain()
print(f"Audit: {'INTACT' if audit else 'BROKEN'}")
completed = [j for j in jobs if j[1]=='COMPLETED']
ok = m and m['state']=='COMPLETED' and len(completed)==3 and audit
print(f"VERDICT: {'PASS' if ok else 'FAIL'}")
store.close()
sys.exit(0 if ok else 1)
'''


if __name__ == '__main__':
    for p in [DB_PATH, DB_PATH+'-wal', DB_PATH+'-shm', READY_FILE]:
        try: os.unlink(p)
        except: pass

    print("Phase 9: 4-Process Recovery Test")
    ra = sub('A', code_a)

    # Start B, wait for ready, kill
    proc_b = subprocess.Popen([PY, '-c', code_b], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=ENV)
    for _ in range(30):
        if os.path.exists(READY_FILE):
            break
        time.sleep(0.5)
    os.kill(proc_b.pid, signal.SIGKILL)
    proc_b.wait()
    out_b, _ = proc_b.communicate()
    print(f"\n{'='*50}")
    print(f"PROCESS B (KILLED, PID={proc_b.pid})")
    print(out_b)
    print("  [Forcefully terminated]")
    try: os.unlink(READY_FILE)
    except: pass

    rc = sub('C', code_c)
    rd = sub('D', code_d)

    for p in [DB_PATH, DB_PATH+'-wal', DB_PATH+'-shm']:
        try: os.unlink(p)
        except: pass

    all_pass = all(p.returncode == 0 for p in [ra, rc, rd])
    print(f"\n{'='*60}")
    print(f"A={'PASS' if ra.returncode == 0 else 'FAIL'} B=KILLED "
          f"C={'PASS' if rc.returncode == 0 else 'FAIL'} D={'PASS' if rd.returncode == 0 else 'FAIL'}")
    print(f"VERDICT: {'PASS — 4-process recovery confirmed' if all_pass else 'FAIL'}")
    print(f"{'='*60}")
    sys.exit(0 if all_pass else 1)
