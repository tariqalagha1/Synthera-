# GRAPH CONCURRENCY MODEL

**System:** Persistent Graph Backend
**Date:** 2026-07-15

---

## Concurrency Guarantees

### Isolation Level: Serializable (via optimistic locking)

| Scenario | Behavior | Guarantee |
|---|---|---|
| Two writers update same node | One succeeds, one gets OptimisticLockError | No lost updates |
| Writer reads stale version | UPDATE WHERE version=? returns 0 rows → OptimisticLockError | Stale-read detection |
| Concurrent insert of same node_id | UNIQUE constraint → DuplicateNodeError | No duplicate nodes |
| Concurrent insert of same edge (src, tgt, type) | UNIQUE index → DuplicateEdgeError | No duplicate edges |
| Transaction writes then rollback | All changes within transaction reverted | Atomicity |
| Reader during transaction | WAL mode allows concurrent reads | Non-blocking reads |
| Cross-tenant access | tenant_id filter on all queries | Tenant isolation |
| Cross-job access | job_id filter on all queries | Job isolation |

### Optimistic Locking Protocol

```
Writer A                    Writer B
  │                           │
  ├─ read node (version=1)    ├─ read node (version=1)
  │                           │
  ├─ UPDATE WHERE version=1   │
  │  (success, version→2)     │
  │                           ├─ UPDATE WHERE version=1
  │                           │  (FAILS — 0 rows matched)
  │                           │  → OptimisticLockError
  │                           │
  │                           ├─ re-read (version=2)
  │                           ├─ merge changes
  │                           └─ retry UPDATE WHERE version=2
```

### Thread Safety

```python
class SQLiteGraphRepository:
    def __init__(self):
        self._lock = threading.Lock()  # All mutations acquire this

    def insert_node(self, node):
        with self._lock:  # Serialized writes
            conn.execute(...)
```

- **Reads:** Concurrent (WAL mode allows readers during writes)
- **Writes:** Serialized via `threading.Lock`
- **Transactions:** `BEGIN IMMEDIATE` acquires write lock immediately
- **Busy timeout:** 5000ms retry for `SQLITE_BUSY`

### Failure Modes

| Failure | Detection | Recovery |
|---|---|---|
| OptimisticLockError | UPDATE returns 0 rows | Caller re-reads and retries |
| DuplicateNodeError | UNIQUE constraint violation | Caller uses upsert or skips |
| DuplicateEdgeError | Compound UNIQUE index | Caller skips or uses different type |
| Database locked | SQLITE_BUSY after 5s timeout | Raise RepositoryError |
| Node not found (edge insert) | FK-like check before INSERT | Raise RepositoryError |
| Transaction rollback | Explicit rollback() call | In-memory state reloaded from storage |
| Process crash | WAL auto-recovery on next open | Reconstruct from last committed state |
