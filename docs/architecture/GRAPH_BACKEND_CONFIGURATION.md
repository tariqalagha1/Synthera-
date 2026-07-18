# GRAPH BACKEND CONFIGURATION

**System:** Persistent Graph Backend
**Date:** 2026-07-15

---

## Configuration Model

```python
from synthera.enterprise.mining.mining_config import MiningGraphConfig

# Production (default)
config = MiningGraphConfig.production("/data/graphs/mining.db")

# From environment
config = MiningGraphConfig.from_env()

# Explicit memory (tests/lightweight)
config = MiningGraphConfig.memory()

# Custom
config = MiningGraphConfig(
    backend=GraphBackend.SQLITE,
    database_path="/custom/path/graph.db",
)
```

## Backend Selection

| `MINING_GRAPH_BACKEND` | Backend | Persistence | Use Case |
|---|---|---|---|
| `sqlite` (default) | `SQLiteGraphRepository` | File-based, WAL mode | Production, swarm execution |
| `memory` | `InMemoryGraphRepository` | None (process lifetime) | Unit tests, lightweight jobs |

## Database Path

| `MINING_GRAPH_DATABASE_PATH` | Default |
|---|---|
| Unset | `./data/mining_graph.db` |
| Set | As specified |
| `:memory:` | In-memory SQLite |

## Failure Behavior

| Scenario | Behavior |
|---|---|
| Production + unwritable path | `GraphRepositoryFactoryError` raised — NO silent fallback |
| Production + SQLite init failure | `GraphRepositoryFactoryError` — NO silent fallback |
| Memory mode + bad path | Ignored (no filesystem access) |
| Invalid backend string | Defaults to `sqlite` |

## Programmatic Usage

```python
from synthera.enterprise.mining.mining_config import (
    MiningGraphConfig, GraphRepositoryFactory,
)

# Create factory
factory = GraphRepositoryFactory(MiningGraphConfig.from_env())

# Create graph for a job
graph = factory.create_graph(tenant_id="t1", job_id="j1")

# Pass to MiningJobManager
from synthera.enterprise.mining.mining_job import MiningJobManager
mgr = MiningJobManager(graph_config=MiningGraphConfig.from_env())
```
