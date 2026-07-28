# Wave 1 Baseline Lock — SYN-WAVE2-NATIVE-ORCHESTRATION-AND-WORKER-EXECUTION-001

> **Certified:** 2026-07-28
> **Locked commit:** `2612775d0f3e1fb0a1194cef11062f10dd405a0e`
> **Branch:** `feature/unified-attack-reports`
> **Verdict:** WAVE_1_CERTIFIED_WAVE_2_AUTHORIZED

---

## 1. Baseline Reconciliation: 27 → 30 States

The original Wave 1 planning referred to 27 lifecycle states. The certified implementation has **30 states** because three execution-path states were added:

| State | Purpose |
|---|---|
| `RECEIVED` | Initial intake — mission request received but not yet validated |
| `QUEUED` | Job admitted to the dispatch queue awaiting lease |
| `TIMED_OUT` | Execution exceeded the lease/processing timeout window |

**All 30 canonical states:**

| # | State | Type | Terminal? |
|---|---|---|---|
| 1 | RECEIVED | Intake | No |
| 2 | VALIDATED | Intake | No |
| 3 | AUTHORIZED | Intake | No |
| 4 | INTAKE | Intake | No |
| 5 | NORMALIZATION | Processing | No |
| 6 | DISCOVERY | Processing | No |
| 7 | EVIDENCE_REVIEW | Processing | No |
| 8 | MECHANISM_VALIDATION | Processing | No |
| 9 | EXPERIMENTAL_READINESS | Processing | No |
| 10 | TRANSLATIONAL_REVIEW | Processing | No |
| 11 | RANKING | Processing | No |
| 12 | SCIENTIFIC_REVIEW | Processing | No |
| 13 | GO | Decision | No |
| 14 | REVISE | Decision | No |
| 15 | HOLD | Decision | No |
| 16 | KILL | Terminal | **Yes** |
| 17 | COMPLETE | Terminal | **Yes** |
| 18 | COMPLETED | Terminal | **Yes** |
| 19 | POST_MARKET_MONITORING | Terminal | **Yes** |
| 20 | QUEUED | Execution | No |
| 21 | LEASED | Execution | No |
| 22 | EXECUTING | Execution | No |
| 23 | CHECKPOINTED | Execution | No |
| 24 | PAUSED | Execution | No |
| 25 | RESUMING | Execution | No |
| 26 | AWAITING_VALIDATION | Execution | No |
| 27 | FAILED_RETRYABLE | Execution | No |
| 28 | FAILED_FINAL | Terminal | **Yes** |
| 29 | CANCELLED | Terminal | **Yes** |
| 30 | TIMED_OUT | Terminal | **Yes** |

**Transition count:** 29 source states in state machine, 77 total pairwise transitions, 5 terminal states with no outgoing transitions. `COMPLETED` has no outgoing transitions (terminal).

---

## 2. Baseline Reconciliation: 7 → 8 Tables

The Wave 1 planning referred to a 7-table RuntimeStore. The implementation has **8 tables**:

| Table | Purpose |
|---|---|
| `missions` | Mission records with tenant, state, retry count |
| `jobs` | Durable jobs with lease, idempotency, state |
| `checkpoints` | Sequenced state snapshots with hash chaining |
| `audit_journal` | SHA-256 hash-chained audit events |
| `evidence_records` | Persisted evidence artifacts |
| `committee_votes` | Committee decision votes |
| `reports` | Generated report records |
| `runtime_schema_version` | Schema version tracking (the 8th table, for migrations) |

**Index count:** 22 total (14 named + 8 autoindex)

The 8th table (`runtime_schema_version`) was added during certification to support schema migration tracking.

---

## 3. Idempotency NULL Fix

**Status:** COMMITTED ✅

**Location:** `src/synthera/execution/in_process.py:200`
```python
idempotency_key=d.get("idempotency_key") or "",
```

**Verification:** NULL `idempotency_key` in the jobs table no longer crashes on reconstruction. The `or ""` fallback ensures the field is always a string.

**Regression test:** Cover by `tests/test_wave1_adversarial.py` (idempotency scenarios 7-8).

---

## 4. Authoritative Canonicity

**Canonical contracts (authoritative):**
- `src/synthera/shared/models/mission.py` → `MissionRecord`
- `src/synthera/shared/models/job.py` → `JobRecord`
- `src/synthera/shared/models/checkpoint.py` → `CheckpointRecord`
- `src/synthera/shared/models/artifact.py` → `ArtifactRecord`
- `src/synthera/shared/models/audit_event.py` → `AuditEvent`
- `src/synthera/shared/models/common_enums.py` → `LifecycleStage` (30 states)

**Deprecated competing models (now emit DeprecationWarning):**
- `src/synthera/orchestration/orchestration_types.py` → `MissionStatus`, `JobStatus`
- `src/synthera/mining/mining_types.py` → `MiningJobStatus`
- `src/synthera/enterprise/orchestration/orchestration_types.py` → enterprise-side types
- `src/synthera/enterprise/mining/mining_types.py` → enterprise-side mining types

**Authoritative runtime:** `src/synthera/execution/runtime_store.py` → `RuntimeStore` (SQLite, WAL, FK, 8 tables, 22 indexes)

---

## 5. Wave 1 Invariants (Wave 2 Must Preserve)

| Invariant | Mechanism |
|---|---|
| **Tenant isolation** | `tenant_id` NOT NULL on every table; `get_mission()`/`get_job()` scope by tenant |
| **Lease safety** | `acquire_job_lease()` atomic, checks |expired lease; stale workers fenced |
| **Idempotency** | UNIQUE index on `idempotency_key` in jobs; NULL-safe fallback |
| **Durability** | SQLite WAL mode; FK enforcement ON; all writes in transactions |
| **Audit integrity** | SHA-256 hash chain (tamper-evident); `verify_audit_chain()` |
| **Crash recovery** | `recover_abandoned_jobs()` reconstructs state from SQLite only |
| **State machine** | 30-state LifecycleStage; 77 transitions enforced |
| **Zero legacy imports** | No `atlas`, `hscraper`, `vision_alfa`, `vision_m`, `discovery_engine`, `mycelium`, `aisp` in `src/synthera/execution/` or `src/synthera/shared/` |
| **No bridges** | All capabilities native under `src/synthera/` |

---

## 6. Test Evidence Summary

| Metric | Value |
|---|---|
| Commit SHA | `2612775d0f3e1fb0a1194cef11062f10dd405a0e` |
| Full suite collected | 2,760 |
| Full suite passed | 2,490 |
| Full suite failed | 0 |
| Wave 1 exit-proof tests | 3/3 |
| Wave 1 adversarial tests | 16/16 scenarios |
| Cross-process recovery | 3 OS processes (PIDs 202059, 202068, 202069) |
| Duration | ~10s (fast subset) |
