# GRAPH BACKEND ENVIRONMENT POLICY

**System:** Persistent Graph Backend
**Date:** 2026-07-15

---

## Environment Classification

| Environment | `MINING_GRAPH_ENVIRONMENT` | Purpose |
|---|---|---|
| Development | `development` (default) | Local development, experimentation |
| Test | `test` | Automated testing, CI/CD |
| Staging | `staging` | Pre-production validation |
| Production | `production` | Live customer-facing workloads |

## Backend Permissions

| Environment | `sqlite` | `memory` |
|---|---|---|
| Development | ✓ Allowed | ✓ Allowed (default) |
| Test | ✓ Allowed | ✓ Allowed (default) |
| Staging | ✓ Allowed (default) | ✗ Prohibited |
| Production | ✓ Allowed (default) | ✗ Prohibited |

## Enforcement Point

Validation occurs in `GraphRepositoryFactory.__init__()` — before any repository is constructed, any job is created, or any agent is dispatched.

```python
factory = GraphRepositoryFactory(config)  # ← validate() called here
# If invalid → GraphConfigurationError — no repository, no job, no agents
```

## Runtime Check Sequence

```
1. MINING_GRAPH_ENVIRONMENT parsed → RuntimeEnvironment
2. MINING_GRAPH_BACKEND parsed → GraphBackend (strict: reject unknowns)
3. Environment policy checked → backend allowed in this environment?
4. SQLite path validated → path present if SQLite selected
5. Factory constructed → repository ready
```

## Production Hardening

- `memory` backend: **prohibited** in production and staging
- Unknown backend values: **rejected** (no silent SQLite default)
- SQLite without database path: **rejected**
- All errors: typed `GraphConfigurationError` with actionable detail
