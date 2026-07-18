# PERSISTENT GRAPH RUNTIME INTEGRATION

**Mission:** Persistent Graph Production Activation
**Date:** 2026-07-15

---

## Production Construction Path

```
Environment / Explicit Config
        ↓
MiningGraphConfig.from_env()  →  {backend: "sqlite", database_path: "..."}
        ↓
GraphRepositoryFactory(config)
        ↓
.create_graph(tenant_id, job_id)
        ↓
SQLiteGraphRepository(path)  →  WAL mode, initialized
        ↓
PersistentRelationshipGraph(repo, tenant_id, job_id)
        ↓
Injected into MiningJobManager._graphs[job_id]
        ↓
Used by: execute_phase_correlation, _populate_graph, CorrelationAgent
```

## Single Bounded Construction Point

**`GraphRepositoryFactory`** — the only place graph repositories are instantiated.

- No agent creates a repository directly
- No agent creates `SQLiteGraphRepository()` or `InMemoryGraphRepository()` directly
- All consumers call `factory.create_graph()` or receive the graph via dependency injection

## Dependency Injection Points

| Consumer | Injection Method |
|---|---|
| `MiningJobManager` | `graph_config` / `graph_factory` constructor params |
| `CorrelationAgent` | `context["graph"]` in `execute()` |
| Future swarm agents | `context["graph"]` in `execute()` |
| Verification agents | `context["graph"]` in `execute()` |

## Job Lifecycle Integration

| Event | Graph Action |
|---|---|
| `create_job()` | No graph yet (lazy creation) |
| `_get_or_create_graph()` | Creates PersistentRelationshipGraph, stores in `_graphs[job_id]` |
| Phase 4 (correlation) | Graph populated with nodes and edges |
| `_persist_graph_state()` | Verifies write-through consistency |
| `_close_graph(job_id)` | Closes repository connection, removes from `_graphs` |
| `resume_job(job_id)` | Reconstructs graph from persistent storage via `_resume_graph()` |

## Files Modified

| File | Change |
|---|---|
| `mining_config.py` | CREATED — configuration model + factory |
| `mining_job.py` | MODIFIED — `__init__` accepts graph config/factory; graph lifecycle methods added; `execute_phase_correlation` uses factory-built graph |
| `specialists/correlation_agent.py` | MODIFIED — accepts `graph` from context; falls back to in-memory for backward compat |

## Configuration

| Env Variable | Default | Values |
|---|---|---|
| `MINING_GRAPH_BACKEND` | `sqlite` | `sqlite`, `memory` |
| `MINING_GRAPH_DATABASE_PATH` | `./data/mining_graph.db` | Any filesystem path |

## Backward Compatibility

- `MiningGraphConfig.memory()` — explicit opt-in for in-memory mode
- `CorrelationAgent` — falls back to in-memory `RelationshipGraph()` if no graph in context
- `InMemoryGraphRepository` — preserved as lightweight adapter
- All existing tests pass without modification (105/105)
