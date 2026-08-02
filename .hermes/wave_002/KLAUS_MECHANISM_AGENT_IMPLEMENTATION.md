# KLAUS_MECHANISM_AGENT_IMPLEMENTATION.md

## Agent: Klaus — Mechanism Analysis

**Identity:** l3.scientific.mechanism.mechanism.klaus.v1  
**File:** src/synthera/a2a_internal/klaus_agent.py (208 lines)  
**Wave:** 002

---

## Replacement

| Property | Hardcoded Stub | Production Klaus |
|---|---|---|
| Default mechanism | AMPK (universal) | ChEMBL-derived (drug-specific) |
| Data source | Hardcoded string | LiveDataService.acquire_mechanism() |
| Target linking | None | ChEMBL target_chembl_id |
| Bioactivities | Fixed values | Real ChEMBL bioactivities |
| Evidence persistence | None | RuntimeStore.evidence_records |

## Architecture

```
Klaus.execute(task, drug_name, disease_name)
  → task.validate_scope()
  → LiveDataService.acquire_mechanism(drug, disease)
    → ChEMBLClient.resolve_molecule(drug)
    → ChEMBLClient.get_mechanisms(chembl_id)
    → ChEMBLClient.get_bioactivities(chembl_id)
  → Extract unique mechanisms (no AMPK default)
  → Persist evidence → RuntimeStore
  → Produce MechanismAnalysisResult artifact
```

## Confidence Model

| Evidence Depth | Confidence |
|---|---|
| 0 mechanisms | 0.0 (INSUFFICIENT_EVIDENCE) |
| 1 mechanism | 0.4 |
| 3 mechanisms | 0.6 |
| 5+ mechanisms | 0.7+ |
| With bioactivities | +0.1 (max 0.8) |

## Hardcoded Contamination Prevention

- No `AMPK` default pathway
- No `Galega officinalis` fallback
- No `38001234` PMID references
- All mechanism names come from ChEMBL API response

## Verification

```python
# Mission A: Metformin + T2D
klaus.execute(task, "Metformin", "Type 2 Diabetes")
→ mechanisms from ChEMBL (e.g., AMPK activator, complex I inhibitor)

# Mission B: Ibuprofen + Alzheimer
klaus.execute(task, "Ibuprofen", "Alzheimer")
→ different mechanisms (e.g., COX inhibitor)
```

**Verdict:** KLAUS_PRODUCTION_OPERATIONAL
