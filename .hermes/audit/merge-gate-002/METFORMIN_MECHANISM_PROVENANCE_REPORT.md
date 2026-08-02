# Metformin Mechanism Provenance — MERGE-GATE-002

## Source trace

Metformin + Diabetes → AMPK pathways via:

1. Literature evidence (20 records) → abstract contains "ampk"
2. `_classify_drug()` line 183: `if "ampk" in abstract: return "AMPK"`
3. `PathwayAnalysisNode.analyze()` → calls `_classify_drug()` → gets "AMPK"
4. `_get_pathways("AMPK")` → returns KNOWN_PATHWAYS["AMPK"] (5 pathways)

## Provenance chain

| Field | Value |
|---|---|
| Drug | Metformin |
| Disease | Diabetes |
| Mechanism claim | AMPK signaling pathway |
| Supporting evidence | 20 literature records (real PubMed abstracts) |
| Generating component | PathwayAnalysisNode.analyze() → _classify_drug() |
| Classification method | Evidence-driven (literature abstract matching) |
| Evidence sources | 7 domains (RWE, Serendipity, TDC, Ethnomedicine, TxGNN, DeepChem, Literature) |
| Confidence | 0.67 (MODERATE-HIGH) |
| Is this a default? | NO — came from real literature evidence |
| Is this a stub? | NO — came from production data_plane pipeline |

## Classification

**METFORMIN_MECHANISM_PROVENANCE_VERIFIED**

The AMPK result does NOT come from a universal default. It comes from the `_classify_drug()` function finding "ampk" in real literature evidence abstracts, which is correct behavior for Metformin.
