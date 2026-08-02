# Canonical Pipeline Contamination Trace — AUDIT-005A Phase 4

## Production reachability confirmed

### mechanism.py → ACTIVE_EXPOSURE

```
run_mission_durable(drug, disease)
 → run_mission()
   → LangGraph StateGraph
     → node_discovery_mechanism(state)
       → MechanismPipeline.analyze(state)
         → _classify_drug(drug_name, sci)           ← LINE 189
           → Returns "AMPK" as DEFAULT for ANY drug
             without AMPK/GLP1R/PDE5 evidence
         → _get_pathways("AMPK")                     ← LINE 192
           → Returns KNOWN_PATHWAYS["AMPK"]:
             ['AMPK signaling', 'mTOR pathway', 'Autophagy',
              'Mitochondrial biogenesis', 'Glucose uptake']
         → BiologicalProcessNode.identify(state)     ← LINES 228, 237
           → Starts with drug_class = "AMPK"
           → Returns PROCESS_MAP["AMPK"]:
             ['Cellular energy homeostasis', 'Mitochondrial biogenesis',
              'Autophagy', 'Lipid metabolism', 'Insulin signaling pathway']
       → Result persisted in mechanism_dossiers
       → Feeds into synthesis → ranking → output
```

### Runtime evidence

| Drug | Disease | AMPK in mechanism? | Metformin? |
|---|---|---|---|
| Ibuprofen | Migraine | **YES** | No |
| Aspirin | Alzheimer | **YES** | No |
| Placebo | Unknown | **YES** | No |

All three receive AMPK pathways despite being COX inhibitors (Ibuprofen, Aspirin) or unknown (Placebo). The mechanism is objectively wrong for these drugs.

### Why this was missed in AUDIT-004

AUDIT-004 checked the overall `result_str` for "AMPK" and found it CLEAN because:
- The string "AMPK" exists only in deeply nested mechanism_dossiers dicts
- `json.dumps(..., default=str)` did not fully serialize the Pydantic ScientificState
- The overall result check passed but missed nested contamination

When checked at the mechanism_dossier level, AMPK contamination is confirmed in 3/3 test cases.

## Exposure classification

| Contaminated location | Canonical exposure |
|---|---|
| mechanism.py line 189 (_classify_drug default) | **ACTIVE_EXPOSURE** — called every mission |
| mechanism.py line 192 (_get_pathways fallback) | **ACTIVE_EXPOSURE** |
| mechanism.py line 228 (BiologicalProcessNode default) | **ACTIVE_EXPOSURE** |
| mechanism.py line 237 (PROCESS_MAP fallback) | **ACTIVE_EXPOSURE** |
| mechanism.py line 425 (if 'metformin' branch) | CONDITIONAL (only when drug name contains "metformin") |
| 13 agent implementations | NO_CURRENT_EXPOSURE (agents never called) |
| commercial_types.py default | NO_CURRENT_EXPOSURE (demo only, not in production path) |

## Impact

The canonical workflow's mechanism analysis node injects AMPK pathways into every mission's output, regardless of the drug under investigation. These pathways are then:
1. Persisted in mechanism_dossiers (enters persisted evidence)
2. Available for synthesis and ranking
3. Could influence final scientific conclusions
