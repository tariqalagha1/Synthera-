# Post-Fix Cross-Drug Test — MERGE-GATE-002

| Drug | Disease | AMPK pathways | Pathways count | Classification |
|---|---|---|---|---|
| Metformin | Diabetes | YES | 5 | CORRECT — from literature evidence |
| Ibuprofen | Migraine | NO | 0 | CORRECT — INSUFFICIENT_EVIDENCE |
| Aspirin | Alzheimer | NO | 0 | CORRECT — INSUFFICIENT_EVIDENCE |
| Placebo | Unknown | NO | 0 | CORRECT — INSUFFICIENT_EVIDENCE |

## Metformin Mechanism Provenance

Metformin correctly receives AMPK pathways because:
- **Source:** Literature evidence abstracts contain "ampk"
- **Path:** `_classify_drug()` → checks literature → finds "ampk" in abstracts → returns "AMPK"
- **Evidence sources:** RWE, Serendipity, TDC, Ethnomedicine, TxGNN, DeepChem, Literature (7 domains)
- **Confidence:** composite 0.67, MODERATE-HIGH tier
- **This is REAL provenance** — not a default, not a stub

## Unrelated drugs

Ibuprofen, Aspirin, and Placebo return 0 pathways. The system correctly reports INSUFFICIENT_EVIDENCE instead of fabricating AMPK data.

## Verdict

**Cross-drug test: ALL PASS (4/4)**
**Metformin provenance: VERIFIED (literature evidence)**
