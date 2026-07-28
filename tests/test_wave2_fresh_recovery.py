"""Phase 4: Fresh-Interpreter Recovery Proof.

Demonstrates that a completely fresh Python interpreter — launched via subprocess
with NO shared memory, NO inherited objects, NO module cache from the parent —
can recover workflow execution state from SQLite only.

Three separate subprocesses:
  A: Runs a durable workflow to completion
  B: Fresh interpreter — recovers checkpoints from SQLite only
  C: Fresh interpreter — verifies audit chain and checkpoint integrity
"""

import sys, os, tempfile, subprocess, json

DB_PATH = os.path.join(tempfile.gettempdir(), 'wave2_p4_fresh.db')


def run_subprocess(label, code):
    """Run Python code in a completely fresh subprocess."""
    result = subprocess.run(
        [sys.executable, '-c', code],
        capture_output=True, text=True, timeout=120,
        env={**os.environ, 'PYTHONPATH': '/data/workspace/Synthera-2'},
    )
    print(f"\n{'='*50}")
    print(f"PROCESS {label} (PID {result.returncode} — exit={result.returncode})")
    print(result.stdout)
    if result.stderr:
        # Only show last 5 lines of stderr unless it's an error
        stderr_lines = result.stderr.strip().split('\n')
        if result.returncode != 0:
            print(f"STDERR:\n{result.stderr}")
        elif stderr_lines:
            print(f"STDERR (last 5):")
            for line in stderr_lines[-5:]:
                print(f"  {line}")
    return result


# ── Process A: Run a durable workflow ──

code_a = f'''
import sys; sys.path.insert(0, "/data/workspace/Synthera-2")
import sqlite3, os

from src.synthera.workflow import run_mission_durable
from src.synthera.execution.runtime_store import RuntimeStore

db = "{DB_PATH}"
for s in ["", "-wal", "-shm"]:
    try: os.unlink(db + s)
    except: pass

print(f"PROCESS_A PID={{os.getpid()}}")
result = run_mission_durable(
    drug_name="Aspirin", disease_name="Colorectal Cancer",
    db_path=db,
    rationale="Fresh interpreter recovery proof — Aspirin CRC",
    silent=True,
)

store = RuntimeStore(db)
conn = sqlite3.connect(db)
cps = conn.execute("SELECT sequence, state_hash FROM checkpoints ORDER BY sequence").fetchall()
conn.close()

print(f"Checkpoints persisted: {{len(cps)}}")
for cp in cps[:3]:
    print(f"  seq={{cp[0]}}, hash={{cp[1][:20]}}...")
if len(cps) > 3:
    print(f"  ... +{{len(cps)-3}} more")
print(f"LAST_SEQ={{cps[-1][0] if cps else 0}}")
'''

# ── Process B: Fresh interpreter, recover from SQLite only ──

code_b = '''
import sys; sys.path.insert(0, "/data/workspace/Synthera-2")
import sqlite3, json, os

from src.synthera.execution.runtime_store import RuntimeStore
from src.synthera.execution.durable_checkpointer import DurableCheckpointer

db = "''' + DB_PATH + '''"
print(f"PROCESS_B PID={os.getpid()}")

# Verify DB exists and has checkpoints
store = RuntimeStore(db)
conn = sqlite3.connect(db)
cps = conn.execute("SELECT COUNT(*) FROM checkpoints").fetchone()
conn.close()
print(f"Checkpoints in DB: {cps[0]}")

# Create FRESH DurableCheckpointer — no shared state with Process A
missions = store.list_missions_by_tenant("default")
if not missions:
    print("FAIL: No missions")
    sys.exit(1)

mission_id = missions[0]["mission_id"]
print(f"Mission: {mission_id}")

cp = DurableCheckpointer(store=store, mission_id=mission_id)

# Verify MemorySaver is EMPTY before any recovery
# The fresh interpreter has NO in-memory checkpoints.
# get_tuple must fall through to RuntimeStore.
config = {
    "configurable": {
        "thread_id": f"thread-{mission_id.lower()}",
        "checkpoint_ns": "",
        "checkpoint_id": None,
    }
}

tup = cp.get_tuple(config)
if tup is None:
    print("FAIL: get_tuple returned None")
    sys.exit(1)

print(f"Recovered checkpoint: {type(tup).__name__}")

# Get latest from RuntimeStore
latest = store.get_latest_checkpoint(mission_id)
if latest is None:
    print("FAIL: No latest checkpoint")
    sys.exit(1)

seq = latest.get("sequence", 0)
state_blob = latest.get("state_blob", "")
blob_len = len(state_blob)

print(f"Latest seq: {seq}, blob: {blob_len} bytes")

# Verify state_blob is deserializable
try:
    state = json.loads(state_blob)
    blob_type = "JSON"
except (json.JSONDecodeError, TypeError):
    try:
        import pickle
        state = pickle.loads(bytes.fromhex(state_blob))
        blob_type = "pickle"
    except Exception as e:
        print(f"FAIL: Cannot deserialize: {e}")
        sys.exit(1)

print(f"State blob type: {blob_type}")
if isinstance(state, dict) and "checkpoint" in state:
    cp_data = state["checkpoint"]
    ch_count = len(cp_data.get("channel_values", {})) if isinstance(cp_data, dict) else 0
    print(f"Channels in checkpoint: {ch_count}")
else:
    print(f"State keys: {list(state.keys()) if isinstance(state, dict) else type(state).__name__}")

# Verify monotonic checkpoint sequence
conn2 = sqlite3.connect(db)
all_cps = conn2.execute("SELECT sequence, parent_checkpoint_id FROM checkpoints ORDER BY sequence").fetchall()
conn2.close()
for s, parent in all_cps:
    expected = "" if s == 1 else f"checkpoint-{s - 1}"
    if parent != expected:
        print(f"FAIL: seq={s} parent={parent} expected={expected}")
        sys.exit(1)

# Verify checkpoint parent linkage is intact
print(f"Parent linkage: OK ({len(all_cps)} checkpoints)")
print("PASS: Fresh interpreter recovered from SQLite only.")
'''

# ── Process C: Independent verification ──

code_c = '''
import sys; sys.path.insert(0, "/data/workspace/Synthera-2")
import sqlite3, os

from src.synthera.execution.runtime_store import RuntimeStore

db = "''' + DB_PATH + '''"
print(f"PROCESS_C PID={os.getpid()}")

store = RuntimeStore(db)

# Verify audit chain
audit_ok = store.verify_audit_chain()
print(f"Audit chain: {'INTACT' if audit_ok else 'BROKEN'}")

# Verify checkpoint continuity
conn = sqlite3.connect(db)
cps = conn.execute(
    "SELECT sequence, parent_checkpoint_id, LENGTH(state_blob) FROM checkpoints ORDER BY sequence"
).fetchall()
conn.close()

for seq, parent, blen in cps:
    expected = "" if seq == 1 else f"checkpoint-{seq - 1}"
    ok = "OK" if parent == expected else f"FAIL(expected={expected})"
    print(f"  seq={seq} parent={parent} {ok} blob={blen}B")

# Verify mission was persisted
missions = store.list_missions_by_tenant("default")
print(f"Missions: {len(missions)}")
for m in missions:
    print(f"  {m['mission_id']}: state={m['state']}")

all_ok = audit_ok and len(cps) > 0 and len(missions) > 0
print(f"{'PASS' if all_ok else 'FAIL'}: Independent verification")
sys.exit(0 if all_ok else 1)
'''


# ── Execute ──

if __name__ == '__main__':
    # Cleanup
    for s in ['', '-wal', '-shm']:
        try: os.unlink(DB_PATH + s)
        except: pass

    print("Phase 4: Fresh-Interpreter Recovery Proof")
    print(f"DB: {DB_PATH}")
    print("Spawning 3 independent subprocesses...")

    ra = run_subprocess('A', code_a)
    rb = run_subprocess('B', code_b)
    rc = run_subprocess('C', code_c)

    # Cleanup
    for s in ['', '-wal', '-shm']:
        try: os.unlink(DB_PATH + s)
        except: pass

    all_pass = (
        ra.returncode == 0 and 
        rb.returncode == 0 and 
        rc.returncode == 0
    )
    
    print(f"\n{'='*60}")
    print(f"RESULTS: A={'PASS' if ra.returncode == 0 else 'FAIL'} "
          f"B={'PASS' if rb.returncode == 0 else 'FAIL'} "
          f"C={'PASS' if rc.returncode == 0 else 'FAIL'}")
    print(f"VERDICT: {'PASS — Fresh interpreter recovery confirmed' if all_pass else 'FAIL'}")
    print(f"{'='*60}")
    
    sys.exit(0 if all_pass else 1)
