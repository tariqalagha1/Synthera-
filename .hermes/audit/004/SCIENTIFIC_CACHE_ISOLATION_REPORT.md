# Scientific Cache Isolation Report — AUDIT-004 Phase 6

## Cache inventory

**No cache infrastructure found:**
- No Redis
- No memcached
- No in-memory LRU cache
- No disk cache
- No request-scoped cache
- No mission-scoped cache
- No agent-level cache
- No retrieval cache (each _acquire_* call fetches fresh)

## What exists

1. **Module-level _runtime_store global** — NOT a cache. Reset per mission call. Points to current RuntimeStore.

2. **Module-level data globals in workflow.py (PRE-A2A, NOW REMOVED):**
   ```python
   # REMOVED in de4c26a:
   # _literature_data: list[dict] | None = None  # lazy-loaded, cached after first access
   ```
   The old lazy-loading patterns for literature/ethnomedicine/rwe data were removed in the A2A commit (de4c26a). The current workflow calls _acquire_* functions that fetch fresh data each time.

3. **Python import cache** — standard Python module caching. SCIENTIFIC_AGENTS dict is created once at import time, holds 13 agent instances. This is a singleton — all code paths share the same agent objects. But agents have no mutable state, so this is safe.

4. **pytest fixture caching** — test fixtures may cache agents/databases. Test-only. Not production.

## Cache isolation test

Two unrelated requests (Ibuprofen+Migraine, Aspirin+Alzheimer) produce completely independent results. No cached data is reused. Each `run_mission_durable()` call creates fresh RuntimeStore and fresh checkpoints.

## Verdict

**NO CACHE CONTAMINATION RISK.** The system has effectively no caching layer. Every scientific computation is fresh per mission. The only "cache-like" behavior is the SCIENTIFIC_AGENTS singleton — but since agents are stateless, this is safe.
