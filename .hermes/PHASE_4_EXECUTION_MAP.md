# PHASE 4 EXECUTION MAP
## Controlled Scientific Validation

**Source:** Original project directive (Phase 4 specification)
**Mode:** Single agent (sequential sub-phases)
**Certified baseline:** 375 tests (Phase 1-3), 1,712 full Synthera suite

---

## Sub-Phases

### Phase 4A — Deterministic Synthera Discovery Lab

**Objective:** Seeded scientific scenarios guaranteeing all 9 directions fire using real engine adapters.

**Acceptance criteria:**
- 9/9 directions fire (E→E, E→M, E→A, M→E, M→M, M→A, A→E, A→M, A→A)
- Multi-hop chaining demonstrated (3+ hops)
- Same-engine recursion demonstrated
- Contradiction-driven redirection demonstrated
- Depth, budget, duplicate, and safety guards demonstrated
- All findings produced via real adapters + normalizers

**Files:**
- `tests/test_phase4a_discovery_lab.py` (NEW)

**Dependencies:** Phase 1-3 (all certified)

---

### Phase 4B — Real Disease Mission

**Objective:** Run on one real, high-value disease using authorized scientific data. Produce lead asset, backup asset, validation package, IP strategy, revenue route, buyer map.

**Disease selection criteria:**
- Meaningful unmet need
- Multiple biological mechanisms
- Available clinical evidence
- Active and failed therapeutic programs
- Biomarker possibilities
- Commercial whitespace

**Acceptance criteria:**
- Lead therapeutic asset produced
- Backup asset produced
- Minimum decisive validation package defined
- IP and differentiation strategy
- Fastest credible revenue route identified
- Buyer and partner map
- Terminated concepts with reasons
- Avoided-cost estimate
- Full validation report with all required metrics

**Files:**
- `tests/test_phase4b_disease_mission.py` (NEW)
- `.hermes/phase4b_validation_report.json` (NEW)

**Dependencies:** Phase 4A

---

## Dependency Graph

```
Phase 1-3 (certified)
    │
    ▼
Phase 4A (Discovery Lab)
    │
    ▼
Phase 4B (Real Disease Mission)
    │
    ▼
Phase 4 Certification
```

## Files Changed

| File | Action | Phase |
|---|---|---|
| `tests/test_phase4a_discovery_lab.py` | CREATE | 4A |
| `tests/test_phase4b_disease_mission.py` | CREATE | 4B |
| `.hermes/phase4b_validation_report.json` | CREATE | 4B |
| `.hermes/PHASE_4_EXECUTION_MAP.md` | CREATE | 4 |

## Files Untouched

All production files in `src/synthera/enterprise/findings/` remain read-only.
Phase 4 is validation only — no production code changes.

## Risks

1. Real disease mission data availability — adapters wrap Synthera enterprise capabilities, which may not have live data sources
2. Time constraints on 9-direction validation — all 9 must be demonstrable in one test file
