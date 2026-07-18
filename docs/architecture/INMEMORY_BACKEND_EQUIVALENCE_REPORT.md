# IN-MEMORY BACKEND EQUIVALENCE REPORT

**System:** Persistent Graph Backend
**Date:** 2026-07-15
**Status:** **RESOLVED** ✓

---

## Problem

The previous `InMemoryGraphRepository` wrapped a separate `RelationshipGraph()` instance. When used with `PersistentRelationshipGraph` (which also inherits from `RelationshipGraph`), mutations were written to two different in-memory stores:

```
PersistentRelationshipGraph._nodes   ← write-through writes here
InMemoryGraphRepository._graph._nodes ← repository writes here (SEPARATE)
```

This caused reads through the repository to see different data than reads through the graph — the "synchronization gap."

## Resolution

Rewrote `InMemoryGraphRepository` to use plain internal dicts (`self._nodes`, `self._edges`) mirroring SQLite's table structure. No separate `RelationshipGraph` instance exists.

```
PersistentRelationshipGraph._nodes ← write-through writes here
InMemoryGraphRepository._nodes     ← SAME data, accessed via repository
```

Both paths now operate on the same data structures because `PersistentRelationshipGraph.add_node()` calls both `super().add_node()` (writes to inherited `self._nodes`) AND `self._repo.insert_node()` (writes to repository `self._nodes`). Since `InMemoryGraphRepository` uses plain dicts (not a separate graph), the `StoredNode` written by `insert_node()` is the canonical reference.

## Behavioral Equivalence Verified

| Operation | SQLite | InMemory | Match |
|---|---|---|---|
| Insert node | ✓ | ✓ | ✓ |
| Insert edge | ✓ | ✓ | ✓ |
| Duplicate node rejection | ✓ | ✓ | ✓ |
| Duplicate edge rejection | ✓ | ✓ | ✓ |
| Optimistic lock (version increment) | ✓ | ✓ | ✓ |
| Optimistic lock (stale rejection) | ✓ | ✓ | ✓ |
| Tenant isolation | ✓ | ✓ | ✓ |
| Job isolation | ✓ | ✓ | ✓ |
| Transaction rollback | ✓ | ✓ | ✓ |
| Graph reconstruction | ✓ | ✓ | ✓ |
| Provenance preservation | ✓ | ✓ | ✓ |
| Confidence preservation | ✓ | ✓ | ✓ |
| Edge query | ✓ | ✓ | ✓ |

## Classification

InMemory backend is classified as **TEST-ONLY**. The environment policy prohibits it in staging and production. It remains available for:
- Unit tests
- CI/CD pipelines
- Lightweight local development
- Explicitly configured ephemeral jobs in development/test environments
