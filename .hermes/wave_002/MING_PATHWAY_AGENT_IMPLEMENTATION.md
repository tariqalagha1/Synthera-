# MING_PATHWAY_AGENT_IMPLEMENTATION.md

## Agent: Ming — Pathway Mapping

**Identity:** l3.scientific.pathway.pathway.ming.v1  
**File:** src/synthera/a2a_internal/ming_agent.py (213 lines)  
**Wave:** 002

---

## Replacement

| Property | Hardcoded Stub | Production Ming |
|---|---|---|
| Default pathway | AMPK–mTOR–SIRT1 (universal template) | Literature-derived (drug+disease specific) |
| Pathway source | Hardcoded list | EuropePMC pathway-specific papers |
| Mechanism link | Fixed | ChEMBL mechanism implications |
| PMID support | Fixed PMIDs | Real literature PMIDs |

## Live Sources

| Source | Data | Method |
|---|---|---|
| EuropePMC | Pathway-specific literature | EuropePMCClient.search() with pathway keywords |
| ChEMBL | Mechanism-derived pathway implications | ChEMBLClient.get_mechanisms() |

## Pathway Keywords Extracted

From abstracts: AMPK, mTOR, SIRT1, PI3K, AKT, MAPK, NF-kB, Wnt, JAK/STAT, TGF-β, Notch, Hedgehog, VEGF, EGFR, insulin signaling, apoptosis, autophagy, inflammatory, KEGG, Reactome

## Confidence Model

| Evidence Depth | Confidence |
|---|---|
| 0 pathways | 0.0 (INSUFFICIENT_EVIDENCE) |
| 1-2 pathways | 0.25-0.3 |
| 3-5 pathways | 0.35-0.45 |
| 5+ pathways | 0.45-0.6 |
| With good literature support | +0.1 (max 0.7) |

## Contamination Prevention

- No universal `AMPK-mTOR-SIRT1` template
- Pathway names extracted from actual abstracts
- Each pathway traceable to a PMID
- Different drugs = different pathway sets

## Verification

```python
# Metformin + T2D: pathways extracted from diabetes literature
# Ibuprofen + Alzheimer: pathways extracted from neuroinflammation literature
# Different sets → INPUT_DEPENDENT ✓
```

**Verdict:** MING_PRODUCTION_OPERATIONAL
