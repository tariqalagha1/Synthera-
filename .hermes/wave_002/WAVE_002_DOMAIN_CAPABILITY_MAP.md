# WAVE_002_DOMAIN_CAPABILITY_MAP.md

## SYN-GOVERNED-A2A-RECOVERY-WAVE-002
## Phase 1: Domain Capability Reality Check

**Branch:** feat/governed-a2a-literature-vertical-slice  
**Commit:** 437ba96  
**Date:** 2026-08-01

---

## Capability Matrix

| Domain | Workflow Node | Data-Plane Engine | Live Source | Persistence Path | Downstream Consumer | Existing? |
|---|---|---|---|---|---|---|
| Literature | node_discovery_literature (L609) | LiteraturePipeline | EuropePMC → LiveDataService.acquire_literature() | RuntimeStore.evidence_records | Ruth → synthesis | ✅ EXISTS |
| Mechanism | node_discovery_mechanism (L872) | MechanismPipeline | ChEMBL + UniProt → LiveDataService.acquire_mechanism() | RuntimeStore.evidence_records | Translational → synthesis | ✅ EXISTS |
| Target | — NONE — | — NONE — | ChEMBL bioactivities + UniProt + OpenTargets (underlying clients exist) | — NONE — | — NONE — | ❌ MISSING |
| Pathway | — NONE — | — NONE — | EuropePMC pathway literature + ChEMBL mechanisms (underlying clients exist) | — NONE — | — NONE — | ❌ MISSING |

---

## Domain Analysis

### Mechanism — PARTIAL CAPABILITY

- **Workflow node:** `node_discovery_mechanism` at workflow.py:872 — EXISTS
- **LiveDataService method:** `acquire_mechanism()` at live_adapters.py:784 — EXISTS (ChEMBL + UniProt)
- **Pipeline:** `MechanismPipeline` at workflow.py:157 — EXISTS (but uses older pattern, not live adapters)
- **Agent:** Klaus — REGISTERED_NOT_IMPLEMENTED (hardcoded stub)
- **Action:** Build Klaus agent wrapping LiveDataService.acquire_mechanism()

### Target — NEW CAPABILITY BUILT

- **Workflow node:** NONE — no dedicated target node in workflow graph
- **LiveDataService method:** NONE — `acquire_target()` did not exist
- **Underlying clients:** ChEMBLClient (resolve_molecule, get_mechanisms, get_bioactivities), UniProtClient (search), OpenTargetsClient (search_drug, search_disease) — all exist in live_adapters.py
- **Action:** Built `acquire_target()` aggregating ChEMBL + UniProt + Open Targets

### Pathway — NEW CAPABILITY BUILT

- **Workflow node:** NONE — no dedicated pathway node in workflow graph
- **LiveDataService method:** NONE — `acquire_pathway()` did not exist
- **Underlying clients:** EuropePMCClient (search), ChEMBLClient (resolve_molecule, get_mechanisms)
- **Action:** Built `acquire_pathway()` aggregating EuropePMC pathway literature + ChEMBL mechanism implications

---

## New Capabilities Created

| Method | File | Lines | Sources | Status |
|---|---|---|---|---|
| LiveDataService.acquire_target() | live_adapters.py | +75 lines | ChEMBL bioactivities + UniProt + Open Targets | ✅ IMPLEMENTED |
| LiveDataService.acquire_pathway() | live_adapters.py | +75 lines | EuropePMC pathway lit + ChEMBL mechanisms | ✅ IMPLEMENTED |
| MechanismAnalysisAgent (Klaus) | klaus_agent.py | +208 lines | acquire_mechanism() | ✅ IMPLEMENTED |
| TargetIdentificationAgent (Lucia) | lucia_agent.py | +229 lines | acquire_target() | ✅ IMPLEMENTED |
| PathwayMappingAgent (Ming) | ming_agent.py | +213 lines | acquire_pathway() | ✅ IMPLEMENTED |

---

## No Duplication

- Mechanism agent wraps existing `acquire_mechanism()` — does not duplicate
- Target agent wraps new `acquire_target()` — no prior implementation
- Pathway agent wraps new `acquire_pathway()` — no prior implementation
- Pipeline engines (MechanismPipeline, etc.) are NOT replaced — agents are an additional governed path

## Verdict

**3 of 4 domains had native capability.** Target and pathway needed LiveDataService aggregation methods but had all necessary API clients. Zero fabrication required.
