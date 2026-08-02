# Corrected Hardcoded Data Blast Radius Baseline — AUDIT-005A Phase 16

## Corrected statistics

| Metric | AUDIT-004 value | AUDIT-005A corrected value |
|---|---|---|
| Contaminated locations | 19 | **19** (confirmed, but 4 are ACTIVE) |
| Contaminated files | 6 | 6 |
| Affected agents | 13 | 13 (all dormant) |
| Production-reachable locations | 0 (claimed) | **4** (mechanism.py) |
| Dormant locations | 19 | 15 (agents + demo) |
| Contaminated defaults | 2 | 2 (mechanism AMPK + DemoConfig Metformin) |
| Canonical workflow exposed? | NO (claimed) | **YES** (mechanism analysis node) |
| Final outputs exposed? | NO (claimed) | **PARTIALLY** (mechanism_dossiers → synthesis → output) |
| Fresh mission protects? | YES (for state) | **PARTIALLY** (protects from DB leakage but not from source defaults) |
| User reuse consent relevance | N/A | **N/A** (defaults activate regardless of reuse) |

## Key correction

**AUDIT-004 verdict: "HARDCODED_AGENT_DATA_CONFIRMED_NO_STATE_LEAKAGE"**

This was true for state leakage but missed the production pipeline exposure. The correct diagnosis is:

**"SOURCE_CONTAMINATION_BLAST_RADIUS_VERIFIED — 4 active locations in canonical workflow"**

The contamination is not limited to dormant agent stubs. mechanism.py injects AMPK pathways into every mission through the canonical production workflow. This was missed because:
1. Prior audit checked top-level result strings, not nested mechanism_dossiers
2. The comment "# default for metformin" falsely suggested Metformin-specificity
3. The mechanism dossier structure (deeply nested Pydantic models) hid AMPK from top-level grep

## Fresh mission protection analysis

| Contamination source | Fresh mission protects? |
|---|---|
| Agent stubs (13 agents) | N/A — agents never called regardless |
| mechanism.py defaults | **NO** — called every mission |
| commercial_types.py default | YES — not in production path |
| Fibrate campaign files | YES — files are Hermes artifacts, not read by workflow |
