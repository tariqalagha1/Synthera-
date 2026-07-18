# PERSISTENT GRAPH BACKEND — Implementation Specification

**Mission:** Persistent Graph Backend for Concurrent Swarm Execution
**Date:** 2026-07-15
**Status:** IMPLEMENTED ✓

---

## Architecture

```
┌─────────────────────────────────────────────┐
│         Mining Agents (SpecialistPlugin)     │
│  CorrelationAgent, EvidenceAgent, etc.      │
└──────────────────┬──────────────────────────┘
                   │ uses (unchanged API)
┌──────────────────▼──────────────────────────┐
│       PersistentRelationshipGraph            │
│  extends RelationshipGraph                   │
│  write-through persistence                   │
│  optimistic concurrency control              │
│  load-on-start reconstruction               │
└──────────────────┬──────────────────────────┘
                   │ delegates to
┌──────────────────▼──────────────────────────┐
│         GraphRepository (ABC)                │
│  Stable interface for swappable backends    │
└──────┬───────────────────────┬──────────────┘
       │                       │
┌──────▼──────────┐   ┌───────▼──────────────┐
│ SQLiteGraphRepo │   │ InMemoryGraphRepo     │
│ WAL mode        │   │ (lightweight adapter) │
│ Optimistic lock │   │ Existing in-memory    │
│ File persistence│   │ Reference impl        │
└─────────────────┘   └──────────────────────┘
```

## Component Summary

### Files Created

| File | Lines | Purpose |
|---|---|---|
| `graph_repository.py` | ~360 | Abstract interface (ABC) + DTOs + exceptions |
| `sqlite_graph_repository.py` | ~970 | SQLite backend with WAL, optimistic locking, transactions |
| `inmemory_graph_repository.py` | ~370 | In-memory adapter wrapping existing RelationshipGraph |
| `persistent_graph.py` | ~280 | PersistentRelationshipGraph extending RelationshipGraph |

### Existing Files Unchanged

- `relationship_graph.py` — No modifications; extended via inheritance
- `mining_types.py` — No modifications; GraphNode/GraphEdge reused
- All specialist agents — No modifications; transparent API compatibility

## Schema

```sql
graph_nodes(node_id PK, node_type, label, properties_json, confidence,
            provenance_ref, tenant_id, job_id, version, created_at, updated_at)

graph_edges(edge_id PK, source_node_id, target_node_id, edge_type, confidence,
            provenance_ref, evidence_ids_json, tenant_id, job_id, version,
            created_at, updated_at)

graph_audit(event_id PK, event_type, target_id, tenant_id, job_id,
            detail_json, timestamp, previous_hash)

graph_schema_version(version PK, applied_at)
```

**Indexes:** 12 compound indexes for tenant/job isolation, type filtering, duplicate detection.

## Concurrency Model

- **WAL journal mode** — concurrent readers, single writer
- **Optimistic locking** — `version` integer column, incremented on every update
- **Stale-write detection** — `UPDATE ... WHERE version = ?`, rejects on mismatch
- **Thread safety** — `threading.Lock` on all write operations
- **Transaction isolation** — `BEGIN IMMEDIATE` for serialized writes
- **Busy timeout** — 5-second retry for locked databases

## Key Design Decisions

1. **Preserve existing API** — PersistentRelationshipGraph extends RelationshipGraph; all existing callers work unchanged
2. **Swappable backends** — GraphRepository ABC enables PostgreSQL, Neo4j, etc. without orchestration changes
3. **Write-through** — All mutations immediately persisted; no async queues or eventual consistency
4. **Load-on-start** — Graph reconstructed from storage on construction; supports crash recovery
5. **Idempotency** — Same content upsert returns existing record without version change
6. **No separate service** — Repository is embedded, not a separate process or API
