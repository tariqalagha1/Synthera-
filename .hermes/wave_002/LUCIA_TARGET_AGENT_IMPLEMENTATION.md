# LUCIA_TARGET_AGENT_IMPLEMENTATION.md

## Agent: Lucia — Target Identification

**Identity:** l3.scientific.target.target.lucia.v1  
**File:** src/synthera/a2a_internal/lucia_agent.py (229 lines)  
**Wave:** 002

---

## Replacement

| Property | Hardcoded Stub | Production Lucia |
|---|---|---|
| Default target | AMPK α2 (fixed) | ChEMBL-derived (drug-specific) |
| UniProt IDs | Fixed identifiers | Real UniProt REST API |
| Binding values | Fixed IC50/Kd | Real ChEMBL bioactivities |
| Druggability | Fixed score | Computed from binding data |
| Source | Single reference | ChEMBL + UniProt + Open Targets |

## Live Sources

| Source | Data | Method |
|---|---|---|
| ChEMBL | Bioactivities (IC50, Kd, pChEMBL) | ChEMBLClient.get_bioactivities() |
| ChEMBL | Mechanism targets | ChEMBLClient.get_mechanisms() |
| UniProt | Protein details (accession, gene, function) | UniProtClient.search() |
| Open Targets | Drug-disease target associations | OpenTargetsClient.search_drug/disease() |

## Confidence Model

| Evidence Depth | Confidence |
|---|---|
| 0 targets | 0.0 (INSUFFICIENT_EVIDENCE) |
| 1-4 targets | 0.25-0.4 |
| 5-10 targets | 0.45-0.55 |
| 10+ targets | 0.55-0.6 |
| With druggability | +0.15 (max 0.75) |

## Verification

```python
# Metformin: targets from ChEMBL (PRKAA1, PRKAB1, etc.) + UniProt
# Ibuprofen: targets from ChEMBL (PTGS1, PTGS2) + UniProt
# Different targets → INPUT_DEPENDENT ✓
```

**Verdict:** LUCIA_PRODUCTION_OPERATIONAL
