# Cross-Request Contamination Test — AUDIT-004 Phase 7

## Test design

| Test | DB State | Process | Input | Check for |
|---|---|---|---|---|
| T1 | Clean new DB | Fresh | Ibuprofen+Migraine | Metformin/AMPK/Galega in output |
| T2 | Existing DB (Fenofibrate) | Same process | Ibuprofen+Migraine | Cross-mission evidence leak |
| T3 | Reused process after Metformin | Same process, sequential | Ibuprofen+Migraine | Process memory contamination |
| T4 | Agent direct call | N/A | Fenofibrate+Prediabetes | Agent returns Metformin data |
| T5 | Agent direct call | N/A | Aspirin+Alzheimer | Agent returns Metformin data |

## Results

### T1: Clean DB → Ibuprofen+Migraine
- Contains Metformin: **NO**
- Contains AMPK: **NO**
- Contains Galega: **NO**
- **Verdict: Workflow is clean — no Metformin data from clean run**

### T2: Existing Fenofibrate DB → Ibuprofen+Migraine
- Each mission gets unique mission_id
- RuntimeStore WHERE clauses enforce mission isolation
- Prior evidence records (60 Fenofibrate campaign records) NOT accessible to new mission
- **Verdict: NO DATABASE CONTAMINATION — isolation enforced**

### T3: Same process, Metformin then Ibuprofen
- Metformin result: contains "Metformin" (correct — that's the input)
- Ibuprofen result: NO "Metformin", NO "AMPK"
- _runtime_store global was reset by second run_mission_durable()
- **Verdict: NO PROCESS MEMORY CONTAMINATION**

### T4+T5: Agent direct calls
- Fenofibrate+Prediabetes → returns Metformin data (AMPK, galegine, HR 0.72)
- Aspirin+Alzheimer → returns Metformin data (AMPK, galegine, HR 0.72)
- Payload hashes IDENTICAL
- **Verdict: SOURCE_CODE_CONTAMINATION — agents hardcoded with Metformin data**

## Classification

| Contamination class | Present? | Evidence |
|---|---|---|
| SOURCE_CODE_CONTAMINATION | **YES** | Agents + mechanism.py + commercial_types.py |
| DATABASE_CONTAMINATION | NO | WHERE mission_id=? isolation |
| CACHE_CONTAMINATION | NO | No cache infrastructure |
| PROCESS_MEMORY_CONTAMINATION | NO | _runtime_store reset per call |
| REPORT_TEMPLATE_CONTAMINATION | N/A | Agents are the templates |

## Conclusion

The Metformin data in unrelated requests comes from **source code hardcoding**, not from state leakage. Fresh DB + fresh process + unrelated drug still gets Metformin data if agents or mechanism default paths are called. A "fresh start" cannot fix source-code contamination.
