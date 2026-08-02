# SYN-HARDCODED-DATA-BLAST-RADIUS-AUDIT-005A — Final Report

**Date:** 2026-08-02
**Branch:** feat/a2a-native-agent-protocol (914ff0a)
**Mission Class:** Forensic blast-radius investigation

---

## FINAL VERDICT

**`SOURCE_CONTAMINATION_BLAST_RADIUS_VERIFIED`**

The previous diagnosis was too narrow. Hardcoded contamination is not limited to dormant agent stubs — it is ACTIVE in the canonical production workflow through mechanism.py defaults.

---

## CRITICAL CORRECTION TO AUDIT-004

AUDIT-004 concluded: *"The contamination is purely source-code. Database isolation, process isolation, and agent statelessness are all correct."*

**This was partially wrong.** While state isolation IS correct, the claim that contamination is "purely source-code" in dormant stubs misses the fact that mechanism.py injects AMPK pathways into EVERY mission through the canonical production workflow. The contamination is alive and reaching persisted evidence.

---

## WHAT'S ACTIVE

### mechanism.py — 4 production-reachable default paths

| Line | Default | Effect | Drugs affected |
|---|---|---|---|
| 189 | `return "AMPK"` | ALL drugs without AMPK/GLP1R/PDE5 evidence get AMPK class | Ibuprofen, Aspirin, Placebo — verified |
| 192 | `KNOWN_PATHWAYS["AMPK"]` fallback | Unknown classes get AMPK pathways | Any unclassified drug |
| 228 | `drug_class = "AMPK"` initial | Always starts with AMPK | Every drug |
| 237 | `PROCESS_MAP["AMPK"]` fallback | Unknown processes get AMPK processes | Any unclassified drug |

### What AMPK pathways get injected

For Ibuprofen (a COX inhibitor, NOT an AMPK activator):
- Pathways: AMPK signaling, mTOR, Autophagy, Mitochondrial biogenesis, Glucose uptake
- Processes: Cellular energy homeostasis, Mitochondrial biogenesis, Autophagy, Lipid metabolism, Insulin signaling

These are Metformin-appropriate pathways being injected into an anti-inflammatory drug's mechanism analysis. This is **scientifically incorrect**.

---

## WHAT'S DORMANT

- 13 agent stubs (implementations.py) — never called, 13/13 dormant
- DemoConfig.target_molecule default ("Metformin") — demo only, not production
- Fibrate campaign files — Hermes artifacts, not read by workflow

---

## FINAL QUESTIONS — ANSWERED

1. **Are all 19 contaminated locations confirmed?** YES, but 4 are ACTIVE (mechanism.py), 13 are dormant (agents), 1 is conditional (metformin check), 1 is demo.

2. **Which locations are production reachable?** mechanism.py lines 189, 192, 228, 237.

3. **Can the canonical workflow invoke any contaminated location?** **YES — and does so every mission.**

4. **Can mechanism.py inject AMPK into unrelated requests?** **YES — verified for Ibuprofen, Aspirin, Placebo.**

5. **Can commercial_types.py inject Metformin?** NO — DemoConfig is demo-only, not in mission path.

6. **Can partial payload construction introduce defaults?** mechanism.py defaults activate on ANY drug without clear evidence. Partial/missing data triggers them.

7. **How many tests depend on hardcoded results?** ~34 agent tests assert structural correctness of stub output.

8. **Did tests create false certification?** YES — tests proved structure, not scientific correctness.

9. **Can contaminated values reach persisted evidence?** **YES — mechanism_dossiers are persisted via _persist_evidence().**

10. **Can contaminated values reach GovernanceDecision?** INDIRECTLY — mechanism_dossiers feed synthesis which feeds ranking which feeds GovernanceDecision.

11. **Can contaminated values reach final scientific report?** YES — through the synthesis → output pipeline.

12. **Can they reach business/investor outputs?** If business reports consume mechanism data, yes.

13. **Can Hermes rediscover invalid fibrate artifacts?** YES — Hermes file search finds them. No validity check exists.

14. **Does fresh mission protect?** From state leakage: YES. From source defaults: **NO — defaults activate every mission.**

15. **Should Hermes ask about reuse on every request?** Only when relevant certified prior data exists. Rule B is correct.

16. **Which prior artifacts are eligible for reuse?** Only CANONICAL_SYNTHERA artifacts with complete provenance.

17. **Is replacing constants with retrieval architecturally safe?** NOT until architecture ensures no duplication with workflow, canonical persistence, governance, and provenance.

18. **Must architecture selection precede implementation?** YES — the AUDIT-006 topology decision (Governed Hybrid A2A Fabric) should guide implementation.

19. **Which claims must remain suspended?** All 5 claims from AUDIT-006 Part 17.

20. **Is the blast radius sufficiently understood?** **YES.** 4 active locations in mechanism.py + 13 dormant agents + 1 demo default + 1 conditional.

---

## CORRECTED DIAGNOSIS

```
NOT: "Source-code only, dormant agent stubs"
BUT:  "4 active production defaults + 13 dormant stubs + 1 demo default"

NOT: "Fresh start protects"
BUT:  "Fresh start protects from state leakage but NOT from source defaults"

NOT: "Canonical workflow is clean"
BUT:  "Canonical workflow injects AMPK pathways through mechanism defaults"
```

## RECOVERY PREREQUISITES

1. **BLOCKING:** Fix mechanism.py defaults (lines 189, 192, 228, 237) — must not inject AMPK for non-AMPK drugs
2. **BLOCKING:** Architecture decision on agent wiring vs workflow nodes (from AUDIT-006)
3. **BLOCKING:** De-contaminate or retire 13 agent stubs
4. **NONBLOCKING:** Fix DemoConfig default
5. **NONBLOCKING:** Mark fibrate artifacts as INVALID_AND_BLOCKED

## DELIVERABLES

1. AUDIT_004_COMPLETENESS_RECONCILIATION.md ✓
2. HARDCODED_DATA_MASTER_LEDGER.csv ✓
3. CANONICAL_PIPELINE_CONTAMINATION_TRACE.md ✓
4. SCIENTIFIC_DEFAULT_VALUE_CONTAMINATION_REPORT.md ✓
5. CORRECTED_HARDCODED_DATA_BLAST_RADIUS_BASELINE.md ✓
6. SYN_HARDCODED_DATA_BLAST_RADIUS_FINAL_REPORT.md (this file) ✓
+ Consolidated supporting reports in `.hermes/audit/005A/`
