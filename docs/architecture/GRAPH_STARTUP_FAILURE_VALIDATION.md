# GRAPH STARTUP FAILURE VALIDATION

**System:** Persistent Graph Backend — Hardened Configuration
**Date:** 2026-07-15
**Status:** **VALIDATED** ✓

---

## Failure Scenarios Tested

### Configuration Validation (before repository creation)

| Scenario | Input | Result |
|---|---|---|
| Unknown backend | `MINING_GRAPH_BACKEND=postgress` | `GraphConfigurationError` — "Invalid graph backend (received: 'postgress')" |
| Misspelled backend | `MINING_GRAPH_BACKEND=sqllite` | `GraphConfigurationError` — rejected |
| Empty backend (dev) | `MINING_GRAPH_BACKEND=` + `development` | Defaults to `memory` |
| Empty backend (prod) | `MINING_GRAPH_BACKEND=` + `production` | Defaults to `sqlite` |
| Production + memory | `production` + `memory` | `GraphConfigurationError` — "prohibited" |
| Staging + memory | `staging` + `memory` | `GraphConfigurationError` — "prohibited" |
| Production + SQLite | `production` + `sqlite` | ✓ Allowed |
| Test + memory | `test` + `memory` | ✓ Allowed |
| Development + SQLite | `development` + `sqlite` | ✓ Allowed |
| Unknown environment | `MINING_GRAPH_ENVIRONMENT=unknown` | `GraphConfigurationError` |

### Startup Prevention

Invalid configuration prevents:
- ✓ `GraphRepositoryFactory` construction (`__init__` validates)
- ✓ Repository creation (`create_repository` never reached)
- ✓ Mining job creation (factory is prerequisite)
- ✓ Graph mutation (no graph exists)
- ✓ Agent dispatch (no graph to inject)

### SQLite Runtime Failures (no silent fallback)

| Scenario | Result |
|---|---|
| Unwritable directory | `GraphRepositoryFactoryError` — "Cannot create database directory" |
| SQLite init failure | `GraphRepositoryFactoryError` — "initialization failed" |

## Evidence

- `test_invalid_backend_raises_error` — unknown backend → error ✓
- `test_misspelled_backend_raises_error` — typos → error ✓
- `test_production_rejects_memory` — prod + memory → error ✓
- `test_staging_rejects_memory` — staging + memory → error ✓
- `test_production_failure_no_silent_fallback` — bad path → error ✓
- 110 total tests, zero regressions
