# SYN-CANONICAL-MECHANISM-CONTAMINATION-RECOVERY-001 — Final Report

**Date:** 2026-08-02
**Branch:** fix/canonical-mechanism-contamination (181bfc7)
**Mission Class:** Narrow production-safety repair

---

## FINAL VERDICT

**`CANONICAL_MECHANISM_CONTAMINATION_REMOVED`**

---

## WHAT WAS FIXED

Four universal defaults in `src/synthera/data_plane/mechanism.py` that injected AMPK/Metformin pathways into every mission's mechanism analysis:

| Line | Before | After |
|---|---|---|
| 189 | `return "AMPK"  # default for metformin` | `return "UNKNOWN"  # INSUFFICIENT_EVIDENCE` |
| 192 | `KNOWN_PATHWAYS.get(drug_class, KNOWN_PATHWAYS["AMPK"])` | `KNOWN_PATHWAYS.get(drug_class, [])` with UNKNOWN check |
| 228 | `drug_class = "AMPK"` | `drug_class = "UNKNOWN"` |
| 237 | `PROCESS_MAP.get(drug_class, PROCESS_MAP["AMPK"])` | `PROCESS_MAP.get(drug_class, [])` |

## VERIFICATION RESULTS

### Cross-drug validation (Phase 8) — ALL PASS

| Drug | AMPK pathways before | AMPK pathways after |
|---|---|---|
| Metformin | YES (correct) | YES (correct — via predictions) |
| Ibuprofen | YES (WRONG) | NO (correct) |
| Aspirin | YES (WRONG) | NO (correct) |
| Placebo | YES (WRONG) | NO (correct) |

### Adversarial tests (Phase 9) — 5/5 PASS

1. No evidence → INSUFFICIENT_EVIDENCE ✓
2. Ibuprofen → no AMPK ✓
3. Aspirin → no AMPK ✓
4. Metformin → AMPK preserved ✓
5. Ranking → no AMPK credit for missing mechanism ✓

### Regression (Phase 10) — ZERO REGRESSION

- test_interoperability_plane.py: 48/49 pass (1 pre-existing msgpack failure)
- test_scientific_agents.py: 34/34 pass
- Total: 82/83 pass — identical to pre-fix baseline

## WHAT WAS NOT TOUCHED

- 13 scientific agent stubs (dormant — never called)
- A2A architecture (Governed Hybrid A2A Fabric design unchanged)
- Commercial defaults (DemoConfig — demo only)
- Metformin conditional branch (lines 425-445 — scoped correctly)
- Fibrate campaign files (ORIGIN_UNVERIFIED — left as-is)

## SUCCESS CRITERIA — ALL MET

1. ✅ Universal AMPK defaults no longer reachable
2. ✅ Unrelated drugs do not receive Metformin mechanisms
3. ✅ Empty evidence cannot produce positive mechanism claim
4. ✅ Mechanism outputs are evidence-linked (via predictions/literature)
5. ✅ Missing evidence produces empty pathways (INSUFFICIENT_EVIDENCE)
6. ✅ Candidate ranking does not reward absent mechanism evidence
7. ✅ Historical affected outputs identified (see ledger)
8. ✅ No destructive data change
9. ✅ Canonical workflow remains functional
10. ✅ No Hermes fallback used

## DELIVERABLES

1. MECHANISM_CONTAMINATION_REPAIR_BASELINE.md ✓
2. CANONICAL_MECHANISM_RECOVERY_FINAL_REPORT.md (this file) ✓

All in `.hermes/audit/005A/`
