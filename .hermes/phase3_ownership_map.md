# Phase 3 File Ownership Map

## Track A — Routing Matrix Hardening

| File | Permission | Notes |
|---|---|---|
| `src/synthera/enterprise/findings/scientific_router.py` | **WRITE** | Routing rules, matching, diagnostics |
| `src/synthera/enterprise/findings/duplicate_detector.py` | **WRITE** | Collision prevention, semantic equivalence |
| `tests/test_phase3a_routing.py` | **WRITE** | New — Track A tests |
| All other files | READ ONLY | — |

## Track B — Integration & Certification Tests

| File | Permission | Notes |
|---|---|---|
| `tests/test_phase3b_integration.py` | **WRITE** | New — all integration tests |
| All other files | READ ONLY | Production code not modified |

## Track C — Lineage, Audit & Observability

| File | Permission | Notes |
|---|---|---|
| `src/synthera/enterprise/findings/observability.py` | **WRITE** | New — lineage views, dashboards, audit |
| `src/synthera/enterprise/findings/event_store.py` | **WRITE** | Minor: add projection/count methods |
| `tests/test_phase3c_observability.py` | **WRITE** | New — Track C tests |
| All other files | READ ONLY | No router/controller/adapter internals |

## Shared Contracts (READ-ONLY)

| File | Used by |
|---|---|
| `engine_adapters.py` | A, C |
| `result_normalizer.py` | A, C |
| `chain_controller.py` | C (ChainState ref) |
| `finding_types.py` | A (may need enum extension) |
| `termination_evaluator.py` | C (TerminationState ref) |
| `event_store.py` | C owns, A reads |

## Merge Order

1. Track A — routing hardening
2. Track B — tests (no production changes, no conflicts)
3. Track C — observability (reads Track A hardened routes)
4. Update `__init__.py` exports
5. Full suite regression

## Overlap Assessment

**No file overlap.** Each track writes to disjoint file sets. Safe for parallel execution.
