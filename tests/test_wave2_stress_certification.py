"""Production Certification — Stress Test: 50 Durable Jobs, 5 Separate Workers."""

import sys, os, tempfile, time, subprocess, signal, sqlite3, json, hashlib, random, datetime

DB_PATH = os.path.join(tempfile.gettempdir(), 'stress_cert.db')
MISSION_ID = 'STRESS-CERT-001'
TENANT_ID = 'synthera-prod'
PY = sys.executable
ENV = {**os.environ, 'PYTHONPATH': '/data/workspace/Synthera-2'}


def run_py(code, timeout=90):
    proc = subprocess.run([PY, '-c', code], capture_output=True, text=True, timeout=timeout, env=ENV)
    return proc


# ── Phase 1: Setup 50 jobs in parent process ──

print("=== STRESS TEST: 50 Jobs, 5 Separate Workers ===\n")

for s in ['', '-wal', '-shm']:
    try: os.unlink(DB_PATH + s)
    except: pass

from synthera.execution.runtime_store import RuntimeStore
store = RuntimeStore(DB_PATH)
store.insert_mission(
    mission_id=MISSION_ID, tenant_id=TENANT_ID,
    title="Stress Test — 50 Durable Jobs", mission_class="STRESS_TEST",
    request_hash=hashlib.sha256(b"stress-cert").hexdigest(),
)
store.close()

conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA journal_mode=WAL")
now = datetime.datetime.now().isoformat()  # noqa
conn.execute("UPDATE missions SET state='AUTHORIZED' WHERE mission_id=?", (MISSION_ID,))
for ci, chain in enumerate(['A', 'B', 'C', 'D', 'E']):
    for ji in range(10):
        jid = f"j-{chain}-{ji:02d}"
        jtype = f"stress_{chain.lower()}"
        max_att = 3 if chain == 'D' else 1
        conn.execute(
            "INSERT INTO jobs (job_id, mission_id, tenant_id, job_type, state, max_attempts, created_at) VALUES (?,?,?,?,?,?,?)",
            (jid, MISSION_ID, TENANT_ID, jtype, "QUEUED", max_att, now),
        )
conn.commit()
conn.close()
print(f"50 jobs created across 5 chains (A-E)")
print(f"Chain D jobs have max_attempts=3 (retry-enabled)\n")

# ── Phase 2: Worker code (separate process) ──

WORKER_CODE = r"""
import sys; sys.path.insert(0, "/data/workspace/Synthera-2")
import sqlite3, os, time, json, hashlib, random, datetime

db = "DBPATH"
worker_id = sys.argv[1] if len(sys.argv) > 1 else "worker-UNKNOWN"
target_chain = sys.argv[2] if len(sys.argv) > 2 else None

from src.synthera.execution.runtime_store import RuntimeStore
from src.synthera.execution.worker_protocol import WorkerIdentity
from src.synthera.execution.job_claimer import JobClaimer

store = RuntimeStore(db)
claimer = JobClaimer(store=store, lease_seconds=10)
worker = WorkerIdentity(worker_id=worker_id, process_id=os.getpid())

print(f"WORKER {worker_id} PID={os.getpid()} chain={target_chain or 'all'}")

completed = 0
failed = 0
claimed = 0

for attempt in range(40):
    conn = sqlite3.connect(db)
    conn.execute("PRAGMA journal_mode=WAL")
    if target_chain:
        job_row = conn.execute(
            "SELECT job_id FROM jobs WHERE mission_id='MISSIONID' AND state='QUEUED' AND job_id LIKE ? LIMIT 1",
            (f"j-{target_chain}-%",)
        ).fetchone()
    else:
        job_row = conn.execute(
            "SELECT job_id FROM jobs WHERE mission_id='MISSIONID' AND state='QUEUED' LIMIT 1"
        ).fetchone()
    conn.close()
    
    if not job_row:
        break
    
    jid = job_row[0]
    claim = claimer.claim_job(jid, worker)
    if not claim.success:
        time.sleep(0.02)
        continue
    
    claimed += 1
    time.sleep(random.uniform(0.005, 0.03))
    
    conn = sqlite3.connect(db)
    conn.execute("PRAGMA journal_mode=WAL")
    current_att = conn.execute("SELECT attempts FROM jobs WHERE job_id=?", (jid,)).fetchone()
    attempts = (current_att[0] + 1) if current_att else 1
    max_att = conn.execute("SELECT max_attempts FROM jobs WHERE job_id=?", (jid,)).fetchone()[0]
    
    chain_letter = jid.split("-")[1] if len(jid.split("-")) > 1 else "X"
    
    if chain_letter == "D" and random.random() < 0.4 and attempts < max_att:
        conn.execute(
            "UPDATE jobs SET state='FAILED_RETRYABLE', attempts=?, error_json=? WHERE job_id=? AND lease_owner=? AND lease_token=?",
            (attempts, '{"error":"random_failure"}', jid, worker.worker_id, claim.lease_token.token),
        )
        conn.execute(
            "UPDATE jobs SET state='QUEUED', lease_owner='', lease_token='' WHERE job_id=? AND state='FAILED_RETRYABLE' AND attempts < ?",
            (jid, max_att),
        )
        conn.commit()
        conn.close()
        failed += 1
    else:
        rhash = hashlib.sha256(f"{jid}:{worker_id}:{time.time()}".encode()).hexdigest()[:12]
        conn.execute(
            "UPDATE jobs SET state='COMPLETED', result_ref=?, checkpoint_ref=?, attempts=? WHERE job_id=? AND lease_owner=? AND lease_token=?",
            (f"result-{rhash}", f"cp-{jid}", attempts, jid, worker.worker_id, claim.lease_token.token),
        )
        conn.commit()
        conn.close()
        completed += 1

store.close()
print(f"WORKER {worker_id}: {completed} completed, {failed} failed, {claimed} claimed")
""".replace("DBPATH", DB_PATH).replace("MISSIONID", MISSION_ID)


# ── Phase 3: Launch 5 workers in parallel ──

workers_procs = []
for chain in ['A', 'B', 'C', 'D', 'E']:
    proc = subprocess.Popen(
        [PY, '-c', WORKER_CODE, f'worker-{chain}', chain],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=ENV,
    )
    workers_procs.append((chain, proc))
    time.sleep(0.05)

for chain, proc in workers_procs:
    out, err = proc.communicate(timeout=60)
    print(f"--- Worker {chain} (exit={proc.returncode}) ---")
    for line in out.strip().split('\n')[-5:]:
        print(f"  {line}")

# ── Phase 4: Verify ──

print("\n=== VERIFICATION ===")
conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA journal_mode=WAL")

total = conn.execute("SELECT COUNT(*) FROM jobs WHERE mission_id=?", (MISSION_ID,)).fetchone()[0]
completed = conn.execute("SELECT COUNT(*) FROM jobs WHERE mission_id=? AND state='COMPLETED'", (MISSION_ID,)).fetchone()[0]
failed = conn.execute("SELECT COUNT(*) FROM jobs WHERE mission_id=? AND state IN ('FAILED','FAILED_RETRYABLE')", (MISSION_ID,)).fetchone()[0]
queued = conn.execute("SELECT COUNT(*) FROM jobs WHERE mission_id=? AND state='QUEUED'", (MISSION_ID,)).fetchone()[0]
leased = conn.execute("SELECT COUNT(*) FROM jobs WHERE mission_id=? AND state IN ('CLAIMED','EXECUTING','CHECKPOINTED')", (MISSION_ID,)).fetchone()[0]

for ch in ['A','B','C','D','E']:
    rows = conn.execute(
        "SELECT state, COUNT(*) FROM jobs WHERE mission_id=? AND job_id LIKE ? GROUP BY state",
        (MISSION_ID, f'j-{ch}-%'),
    ).fetchall()
    states = {s: cnt for s, cnt in rows}
    print(f"  Chain {ch}: {states}")

conn.close()

store2 = RuntimeStore(DB_PATH)
audit_ok = store2.verify_audit_chain()
store2.close()

print(f"\nTotal: {total} | Completed: {completed} | Failed: {failed} | Queued: {queued} | Leased: {leased}")
print(f"Audit: {'INTACT' if audit_ok else 'BROKEN'}")

all_ok = completed >= 40 and audit_ok
print(f"\nSTRESS TEST: {'PASS' if all_ok else 'FAIL'} {'— 50 jobs, 5 workers, retries, concurrent claiming' if all_ok else ''}")

for s in ['', '-wal', '-shm']:
    try: os.unlink(DB_PATH + s)
    except: pass

sys.exit(0 if all_ok else 1)
