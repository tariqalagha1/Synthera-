# Metformin Source Contamination Report — AUDIT-004 Phase 2

## Summary

Metformin-specific scientific data is embedded in **19 locations** across the codebase, spanning 6 files. Contamination is not limited to the 13 scientific agents — it extends into production data_plane modules, commercial models, and utility functions.

## Classification breakdown

| Classification | Count | Files |
|---|---|---|
| PRODUCTION_HARDCODED_DATA | 14 | implementations.py (12), mechanism.py (2) |
| DEMO_DATA | 1 | demo_builder.py |
| TEST_FIXTURE | 2 | compound_normalizer.py, benchmarks |
| DOCUMENTATION_EXAMPLE | 1 | planning_service.py |
| DEFAULT_PARAMETER | 1 | commercial_types.py |

## Production-impacting contamination

### CRITICAL: commercial_types.py line 57
```python
target_molecule: str = "Metformin"
```
Any `CommercialOpportunity` instantiated without explicit `target_molecule` gets "Metformin". This affects ALL commercial analyses run without specifying a molecule.

### CRITICAL: mechanism.py line 189
```python
return "AMPK"  # default for metformin
```
The `_get_target_class()` function returns "AMPK" as default. This is in the production data_plane pipeline — called by `node_discovery_mechanism` in workflow.py.

### HIGH: mechanism.py lines 425-441
```python
if "metformin" in drug_name:
    # metformin-specific mechanism analysis
```
Hardcoded Metformin-specific mechanism branching in the production pipeline.

### HIGH: All 13 agents
Every agent's `analyze()` fabricates Metformin data. Though agents are not currently called in production, they ARE exposed through A2A Agent Card as production capabilities.

## Non-production contamination
- benchmarks/ — test fixtures (acceptable)
- planning_service.py — example (low risk)
- demo_builder.py — demo data (acceptable in demo context)
- compound_normalizer.py — normalization entry (correct — metformin IS a valid compound to normalize)

## Verdict

**SOURCE_CODE_CONTAMINATION_CONFIRMED.** The contamination is not cross-mission state leakage — it's literal hardcoded values in source code. A fresh mission with a new DB still returns Metformin data if it calls any agent or hits the mechanism default path. The contamination cannot be cleared by "starting fresh" because it's in the source files themselves.
