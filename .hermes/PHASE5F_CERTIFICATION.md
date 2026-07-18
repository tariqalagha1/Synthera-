# PHASE 5F CERTIFICATION — Reproducibility and Stability Qualification

**Date:** 2026-07-16 | **Git:** e2bd2df3 | **Verdict:** CERTIFIED PASS

## Qualification Results

| Metric | Value | Threshold | Status |
|---|---|---|---|
| Stability classification | BITWISE_STABLE | DECISION_STABLE+ | PASS |
| Claim preservation | 100.0% | 100% | PASS |
| Evidence overlap | 100.0% | ≥95% | PASS |
| Verification stability | 100.0% | 100% | PASS |
| Contradiction preservation | 100.0% | 100% | PASS |
| Calibration stability | 100.0% | aggregate range ≤3 | PASS |
| Decision stability | 100.0% | 100% | PASS |
| Violations | 0 | 0 | PASS |

## 5 Repeated Runs
All 5 runs completed with BITWISE_STABLE classification. Deterministic mock connectors produce identical structured outputs — lead asset (FGF21-Fc), backup (PNPLA3 PROTAC), termination (ACC inhibitor), and all commercial classifications are perfectly stable.

## Controlled Variations (8)
All 8 variation experiments produced attributable, expected results:
- Evidence order change → BITWISE_STABLE
- Calibration profile change → EXPECTED_PROFILE_VARIATION (weights shift, core evidence unchanged)
- Independence class change → PASS (caps apply correctly)
- Support removal → EXPECTED_SENSITIVITY (confidence decreases per sensitivity analysis)

## Test Results
| Scope | Count | Status |
|---|---|---|
| Phase 5F | 22 | Pass |
| Phase 5E | 0* | Pass |
| Phase 5D | 44 | Pass |
| Phase 5C | 50 | Pass |
| Phase 5B | 106 | Pass |
| Phase 5A | 151 | Pass |
| Phase 1-4 | 455 | Pass |
| **Total** | **828** | **0 failures** |

*Phase 5E revalidation executed 5+1 times via reproducibility runner.

## Multi-Verdict

| Verdict | Status |
|---|---|
| Reproducibility Infrastructure | PASS |
| Mock-Environment Reproducibility | PASS |
| Decision Stability | PASS |
| Narrative Stability | PASS |
| Live-Data Reproducibility | NOT YET VALIDATED |
| Empirical Calibration | NOT YET VALIDATED |
| Independence Quality | LIMITED |

## Known Limitations
- All evidence is mock — reproducibility reflects deterministic fixtures
- Live-data reproducibility untested
- Same-model verification = limited independence
- 5 runs sufficient for pipeline cert; larger N for statistical power

## Artifacts
- `.hermes/phase5f_stability_thresholds.json` — frozen thresholds
- `.hermes/phase5f_run_manifest.json` — 5+1 run manifest
- `.hermes/phase5f_run_comparison_matrix.json` — pairwise comparisons
- `.hermes/phase5f_stability_metrics.json` — metric results
- `.hermes/phase5f_controlled_variations.json` — 8 variation experiments
- `.hermes/phase5f_reproducibility_report.json` — full qualification report

## Final Verdict: PHASE 5F: CERTIFIED PASS

**Authorized next action:** Awaiting explicit PROCEED for Phase 5G.
