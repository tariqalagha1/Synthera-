# GRAPH JOB LIFECYCLE

**System:** Persistent Graph Backend — Production Activation
**Date:** 2026-07-15

---

## Lifecycle States

```
CREATE → DISCOVERY → TRIAGE → DEEP_EXECUTION → CORRELATION → VERIFICATION → COMPLETE
  │         │          │           │               │               │            │
  │         │          │           │               ├─ graph created │            │
  │         │          │           │               │  (lazy init)   │            │
  │         │          │           │               │               │            │
  │         │          │           │               ▼               │            │
  │         │          │           │     _get_or_create_graph()     │            │
  │         │          │           │     → PersistentRelationshipGraph             │
  │         │          │           │     → Nodes + edges populated                │
  │         │          │           │                                              │
  │         │          │           └──────────────────────────────────────────────┘
  │         │          │
  │         │          └── PAUSED → _close_graph() → RESUME → _resume_graph()
  │         │                                                → reconstruct from storage
  │         │
  │         └── FAILED → _persist_graph_state() (verify)
  │                      → _close_graph()
  │
  └── RETRY → _resume_graph()
```

## Key Methods

| Method | Phase | Action |
|---|---|---|
| `create_job()` | CREATE | Creates MiningJob, no graph yet |
| `_get_or_create_graph()` | CORRELATION | Creates PersistentRelationshipGraph, caches in `_graphs[job_id]` |
| `_resume_graph()` | RESUME | Reconstructs graph from storage — full nodes, edges, provenance, audit |
| `_persist_graph_state()` | Any | Verifies write-through consistency |
| `_close_graph()` | COMPLETE/PAUSE/FAIL | Closes repository, releases resources |
| `resume_job()` | RESUME | Public API: loads job, reconstructs graph |

## Resume Guarantees

A resumed job reconstructs:
- ✓ All nodes (type, label, properties, confidence)
- ✓ All edges (source, target, type, confidence)
- ✓ Provenance references
- ✓ Version history
- ✓ Merge history (entity merges stay reversible)
- ✓ Audit history (SHA-256 chain preserved)

## Failure Handling

| Failure | Handling |
|---|---|
| Graph not found on resume | New empty graph created |
| Storage inconsistency | Warning appended to `job.warnings` |
| Repository init failure (production) | `GraphRepositoryFactoryError` — job fails |
| Repository init failure (memory) | No error (in-memory fallback allowed) |
