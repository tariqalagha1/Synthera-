# Cross-Mission Contamination Root Cause — AUDIT-004 Phase 18

## Primary cause: AGENT_SOURCE_CODE_CONTAMINATION

**Evidence:** 19 locations in 6 files contain Metformin-specific hardcoded data. All 13 agent `analyze()` methods construct literal payloads with Metformin values (PMIDs, mechanisms, patient counts). `mechanism.py` has `return "AMPK"  # default for metformin` and `if "metformin" in drug_name` branches. `commercial_types.py` has `target_molecule: str = "Metformin"` as default parameter.

**Trigger:** Any call to agent.analyze() or mechanism default path.

**Scope:** All 13 agents + mechanism.py default path + commercial analysis default.

**Severity: CRITICAL** — Scientific outputs are fabricated for non-Metformin drugs.

**Confidence: HIGH** — Verified by cross-input hash comparison (3 drugs, identical payloads).

## Secondary cause: HARDCODED_PRIOR_JOB_DATA

**Location:** `data_plane/mechanism.py` lines 189, 425-441
**Evidence:** Production workflow path defaults to AMPK/metformin data.
**Severity: HIGH** — Affects ALL drugs run through mechanism pipeline.

## Tertiary cause: ORIGIN_UNVERIFIED artifacts reusable

**Evidence:** Fibrate campaign files in .hermes/fibrate/ have no provenance markers. Hermes can read and reintroduce them.
**Severity: MODERATE** — Requires user/hermes action to trigger.

## NOT CONFIRMED

| Suspected cause | Verdict | Evidence |
|---|---|---|
| CROSS_MISSION_DATABASE_LEAKAGE | NOT CONFIRMED | WHERE mission_id=? enforced |
| CACHE_KEY_ISOLATION_FAILURE | NOT CONFIRMED | No cache exists |
| SHARED_AGENT_STATE | NOT CONFIRMED | All 13 agents are STATELESS |
| MISSION_FILTER_MISSING | NOT CONFIRMED | Schema has mission_id+tenant_id |
| TENANT_FILTER_MISSING | NOT CONFIRMED | Schema has tenant_id |
| PROCESS_MEMORY_CONTAMINATION | NOT CONFIRMED | _runtime_store reset per call |
| SILENT_PRIOR_DATA_REUSE | NOT CONFIRMED | No reuse mechanism exists |
| NO_USER_REUSE_CONSENT | NOT CONFIRMED (N/A) | No reuse occurs |
| NO_DESTRUCTIVE_CONFIRMATION | NOT CONFIRMED (N/A) | No destructive API exists |
| CROSS_TENANT CONTAMINATION | N/A | Single tenant |

## Verdict

**HARDCODED_AGENT_DATA_CONFIRMED_NO_STATE_LEAKAGE**

The contamination is purely source-code. No cross-mission state leakage was found. Database isolation, process isolation, and agent statelessness are all correct. The problem is that 13 agents + 2 production paths contain literal Metformin-specific data that cannot be escaped by "starting fresh."
