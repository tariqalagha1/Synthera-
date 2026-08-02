# Mechanism Fix Merge Readiness — MERGE-GATE-002

**Branch:** fix/canonical-mechanism-contamination (98a0c0e)
**Target:** feat/a2a-native-agent-protocol

---

## FINAL VERDICT

**`MECHANISM_FIX_VERIFIED_MERGE_AUTHORIZED`**

---

## Verification summary

| Check | Result |
|---|---|
| 4 changed lines confirmed | ✅ VERIFIED |
| No remaining universal AMPK defaults | ✅ VERIFIED (remaining AMPK references are evidence-conditional) |
| Cross-drug test (Metformin) | ✅ PASS — AMPK from real literature |
| Cross-drug test (Ibuprofen) | ✅ PASS — INSUFFICIENT_EVIDENCE |
| Cross-drug test (Aspirin) | ✅ PASS — INSUFFICIENT_EVIDENCE |
| Cross-drug test (Placebo) | ✅ PASS — INSUFFICIENT_EVIDENCE |
| Metformin provenance | ✅ VERIFIED — literature evidence, not default |
| Downstream ranking | ✅ PASS — no AMPK credit for missing mechanism |
| Regression (interop + scientific) | ✅ 82/83 pass (1 pre-existing) |
| run_mission_durable unchanged | ✅ |
| StageRouter unchanged | ✅ |
| GovernanceDecision unchanged | ✅ |
| A2ATaskBridge unchanged | ✅ |
| MES unchanged | ✅ |
| Mission isolation unchanged | ✅ |
| Evidence persistence unchanged | ✅ |
| Audit chain unchanged | ✅ |

## Pre-existing failure

**test_interoperability_plane.py:73**: `msgpack serializable: ScientificState` in DurableCheckpointer
- Present pre-fix AND post-fix (identical failure on both branches)
- Classification: **UNRELATED_AND_NONBLOCKING_FOR_THIS_MERGE**
- Impact: Only affects A2A durable recovery (A2ATaskBridge → MES → run_mission_durable background thread). Does not affect direct run_mission_durable() calls.

## Historical impact

All mechanism_dossiers produced on feat/a2a-native-agent-protocol before this fix may contain AMPK pathway data from the universal default. Affected missions include any where the drug didn't have clear AMPK/GLP1R/PDE5 evidence in predictions or literature. These outputs should be marked REVALIDATION_REQUIRED but NOT deleted.

## Merge recommendation

**AUTHORIZED.** The fix is narrow (12 lines in 1 file), verified across 4 drug inputs, has zero regression, and preserves correct behavior for Metformin.
