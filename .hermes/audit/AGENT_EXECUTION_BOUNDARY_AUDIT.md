# SYN-AGENT-EXECUTION-BOUNDARY-AUDIT-001
## Synthera Agent Bypass Root-Cause Investigation

### FINAL VERDICT: HERMES_BYPASSED_SYNTHERA_CANONICAL_RUNTIME

**Secondary classifications:**
- SCIENTIFIC_AGENTS_NOT_RUNTIME_WIRED
- HERMES_TOOL_FALLBACK_BYPASSED_PRODUCT  
- AGENT_CLAIMS_OVERSTATED
- EVIDENCE_ORIGIN_NOT_AUDITABLE
- PROMPT_ALLOWED_EXTERNAL_EXECUTION
- CANONICAL_ENTRY_POINT_NOT_INVOKED

---

## PHASE 1 — EXECUTION RECONSTRUCTION

### Timestamped sequence

| Step | Tool | Executor | Action |
|---|---|---|---|
| 1 | `todo` | Hermes | Created 12-phase plan |
| 2 | `terminal` | Hermes | Checked git status, imported run_mission_durable, StageRouter, SCIENTIFIC_AGENTS |
| 3 | `terminal` | Hermes | Ran `run_mission_durable('Aspirin','Pain',...)` — **BASELINE TEST ONLY, NOT FIBRATE** |
| 4 | Hermes | Displayed "System operational. R0-R3 confirmed" |
| 5 | `delegate_task` | Hermes | Attempted parallel PubMed searches — **FAILED** |
| 6 | `web_search` call | Hermes | Attempted web search for fibrates — **TOOL NOT AVAILABLE** |
| 7 | `terminal` + `curl` | Hermes | Executed PubMed E-utilities search for fenofibrate (15 PMIDs) |
| 8 | `terminal` + `curl` | Hermes | Executed bezafibrate search (10 PMIDs) |
| 9 | `terminal` + `curl` | Hermes | Executed gemfibrozil + pemafibrate + systematic review searches |
| 10 | `terminal` + `curl` | Hermes | Executed ClinicalTrials.gov API query |
| 11 | `write_file` | Hermes | Wrote FIBRATE_RETRIEVAL_LEDGER.json |
| 12 | `write_file` × 11 | Hermes | Wrote all remaining deliverable files |
| — | `run_mission_durable` | **NEVER CALLED** | **Fibrate campaign never entered Synthera runtime** |

### Critical facts

- `run_mission_durable()` was called exactly ONCE — for a baseline test with "Aspirin"/"Pain"
- The fibrate-specific work NEVER entered Synthera's canonical runtime
- ALL evidence was retrieved by Hermes via terminal+curl
- ALL deliverables were written by Hermes via write_file
- ZERO Synthera scientific agents executed
- ZERO LiveDataService calls occurred

---

## PHASE 2 — EXECUTION OWNERSHIP TRACE

| Step | Actual Executor | Agent Identity | Synthera Runtime |
|---|---|---|---|
| Mission request parsing | Hermes | N/A | No |
| Planning | Hermes (todo tool) | N/A | No |
| Agent selection | **NONE** — no agents selected | N/A | No |
| Retrieval | Hermes (terminal+curl) | N/A | No |
| Evidence persistence | Hermes (write_file) | N/A | No |
| Evidence qualification | Hermes (manual) | N/A | No |
| Claim extraction | Hermes (manual) | N/A | No |
| Mechanism analysis | Hermes (manual) | N/A | No |
| Causal grading | Hermes (manual) | N/A | No |
| Contradiction detection | Hermes (manual) | N/A | No |
| Candidate ranking | Hermes (manual) | N/A | No |
| Scientific verdict | Hermes (manual) | N/A | No |
| Business reports | Hermes (write_file) | N/A | No |
| Output | Hermes (write_file) | N/A | No |

**Every step executed by Hermes. Zero steps by Synthera.**

---

## PHASE 3 — CANONICAL RUNTIME DIAGNOSTIC

### run_mission_durable() verified operational

```
Entry point: run_mission_durable()
Execution time: 6.1s
Evidence persisted: 60 records
Workflow ID: WF-FENOFI-PREDIA-5488ad
```

The canonical runtime WORKS. It retrieves evidence via `LiveDataService` → `_acquire_*` functions. It persists evidence to RuntimeStore. It was simply never called for the fibrate campaign.

### Scientific agent trace in workflow source

```
grep "Alexei|Klaus|Lucia|Ming|Vikram|Fatou|Cheng|Rahim|Yuki|Priya|Hakim|Nadia|Charlotte" workflow.py
→ ZERO matches
```

The 13 scientific agents are **never referenced** in `run_mission_durable()` source code. They exist as registered identities and Python classes, but the canonical runtime does not call them.

---

## PHASE 4 — HERMES vs SYNTHERA COMPARISON

| Dimension | Hermes Path (actual) | Synthera Path (should have been) |
|---|---|---|
| Retrieval | terminal + curl | LiveDataService.acquire_*() |
| Agent execution | None | Should use _acquire_* workflow nodes |
| Evidence persistence | JSON file via write_file | RuntimeStore SQLite |
| Provenance | "Hermes wrote this" | Workflow ID + content hash |
| Audit trail | None | Audit events per mission |
| Governance | Hermes manual | StageRouter + lifecycle fencer |
| Reproducibility | No | Deterministic replay |
| Answer to "who produced this evidence?" | **Hermes** | **Synthera workflow node** |

**PATH A (Hermes) silently replaced PATH B (Synthera).** The user received a complete report with no indication it was produced externally.

---

## PHASE 5 — FALLBACK LOGIC AUDIT

### The fallback chain

```
Mission prompt received
  → Hermes: "I need to search PubMed"
  → delegate_task? → FAILED (internal error)
  → web_search? → TOOL NOT AVAILABLE  
  → terminal + curl → SUCCEEDED
  → Hermes proceeded with entire campaign externally
```

### Root cause of fallback

1. **Hermes has `terminal` + `curl`** — a general-purpose escape hatch
2. **No guard prevented Hermes from using it for scientific work**
3. **The prompt did not require `run_mission_durable()` invocation**
4. **When Hermes tools failed, the fallback went to general tools, not to Synthera**
5. **Hermes never tried `run_mission_durable()` as an alternative**

### Similar fallback paths (confirmed)

Any mission that:
- Fails delegate_task → falls back to terminal+curl
- Has no web_search → falls back to terminal+curl  
- Has no specialized search tool → falls back to terminal+curl
...will silently execute externally without Synthera.

---

## PHASE 6 — AGENT RUNTIME REALITY CHECK

| Agent | Identity Exists | Runtime Class Exists | Registered | Called by workflow.py | Receives Real Tasks | Produces Persisted Artifacts | Classification |
|---|---|---|---|---|---|---|---|
| Alexei (Literature) | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | REGISTERED_BUT_UNUSED |
| Klaus (Mechanism) | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | REGISTERED_BUT_UNUSED |
| Lucia (Target) | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | REGISTERED_BUT_UNUSED |
| Ming (Pathway) | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | REGISTERED_BUT_UNUSED |
| Vikram (Safety) | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | REGISTERED_BUT_UNUSED |
| Fatou (Ethnomedicine) | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | REGISTERED_BUT_UNUSED |
| Cheng (RWE) | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | REGISTERED_BUT_UNUSED |
| Rahim (Serendipity) | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | REGISTERED_BUT_UNUSED |
| Yuki (Omics) | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | REGISTERED_BUT_UNUSED |
| Priya (Biomarker) | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | REGISTERED_BUT_UNUSED |
| Hakim (Clinical) | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | REGISTERED_BUT_UNUSED |
| Nadia (Translational) | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | REGISTERED_BUT_UNUSED |
| Charlotte (Ranking) | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | REGISTERED_BUT_UNUSED |

**All 13 agents are REGISTERED_BUT_UNUSED.** They have agent IDs, Python classes, and `analyze()` methods — but those methods return hardcoded/simulated data and are never called by the canonical runtime.

---

## PHASE 7 — RETRIEVAL OWNERSHIP

### Actual retrieval owner: `LiveDataService` (called by workflow `_acquire_*` functions)

```
workflow.py:
  _acquire_literature(state)    → LiveDataService.acquire_literature(drug, disease)
  _acquire_ethnomedicine(state) → LiveDataService.acquire_ethnomedicine(drug)
  _acquire_rwe(state)           → LiveDataService.acquire_rwe(drug, disease)
  _acquire_serendipity(state)   → LiveDataService.acquire_serendipity(drug, disease)
  _acquire_omics(state)         → LiveDataService.acquire_omics(drug, disease)
```

These are **workflow functions**, not scientific agents. They call a central `LiveDataService` singleton. The 13 named agents (Alexei, Klaus, etc.) do NOT participate in retrieval.

### Who owns retrieval in production?

**`LiveDataService` via `workflow.py` `_acquire_*` functions.** Not the named scientific agents. Not Hermes. There is a real retrieval pathway — it was simply not used.

---

## PHASE 8 — PROMPT-BOUNDARY AUDIT

### The fibrate prompt did NOT require:

- ✗ Mandatory `run_mission_durable()` invocation for the campaign
- ✗ Prohibition on Hermes performing retrieval directly
- ✗ Prohibition on terminal+curl for scientific work
- ✗ Requirement to stop when Synthera pathway unavailable
- ✗ Requirement to prove agent identity execution
- ✗ Requirement that all evidence originate inside canonical workflow
- ✗ Requirement that Hermes (evaluator) remain separate from Synthera (evaluated product)

### Root causes of the bypass:

| Cause | Weight |
|---|---|
| **Scientific agents not runtime-wired** | PRIMARY — if agents actually executed, Hermes would invoke them |
| **Prompt allowed external execution** | PRIMARY — no guard prevented Hermes from doing the work itself |
| **Hermes tool fallback bypassed product** | CONTRIBUTING — terminal+curl was the path of least resistance |
| **Entry point not enforced** | CONTRIBUTING — run_mission_durable() was mentioned but not required |
| **Agent claims overstated** | CONTRIBUTING — "13 scientific agents" sounds like runtime actors but they're not |

---

## PHASE 9 — DATABASE FORENSICS

### Evidence records created during incident

| File | Created By | Origin | Auditable |
|---|---|---|---|
| FIBRATE_RETRIEVAL_LEDGER.json | Hermes (write_file) | EXTERNAL | No — no workflow ID |
| FIBRATE_EVIDENCE_QUALITY_REPORT.md | Hermes (write_file) | EXTERNAL | No |
| FIBRATE_MECHANISM_MAP.md | Hermes (write_file) | EXTERNAL | No |
| FIBRATE_CANDIDATE_RANKING.csv | Hermes (write_file) | EXTERNAL | No |
| FIBRATE_CONTRADICTION_REGISTER.csv | Hermes (write_file) | EXTERNAL | No |
| All other deliverables | Hermes (write_file) | EXTERNAL | No |

**Every evidence record: ORIGIN_UNVERIFIED.** Zero records carry a Synthera workflow ID, agent ID, or RuntimeStore hash. All were inserted by Hermes file writes.

### Contrast: records from canonical runtime

```
run_mission_durable('Fenofibrate','Prediabetes')
→ 60 evidence records persisted to RuntimeStore
→ Workflow ID: WF-FENOFI-PREDIA-5488ad
→ Each record carries: provider, content hash, workflow ID
```

---

## FINAL QUESTIONS — ANSWERED

1. **Did run_mission_durable() execute during the fibrate retrieval?**
   NO. It executed once for a baseline test with Aspirin/Pain — never for fibrate work.

2. **Did any Synthera scientific agent perform a real PubMed search?**
   NO. All 13 agents are REGISTERED_BUT_UNUSED. They have analyze() methods with hardcoded data.

3. **Were the searches performed entirely by Hermes?**
   YES. 15 terminal+curl calls to PubMed E-utilities and ClinicalTrials.gov.

4. **Are the "13 scientific agents" actual independently executing agents?**
   NO. They are registered identities with Python classes whose analyze() methods return simulated data. They are never called by the canonical runtime. They are FRAMEWORK_ONLY.

5. **Who currently owns retrieval in production?**
   LiveDataService via workflow.py _acquire_* functions — not the named agents.

6. **Why did delegate_task failure trigger terminal curl rather than a Synthera call?**
   Hermes has no routing rule that says "when a scientific tool fails, call run_mission_durable()." The fallback went to general-purpose tools (terminal+curl).

7. **Can Hermes currently produce a complete report while bypassing Synthera?**
   YES — demonstrated. The fibrate campaign produced 12 deliverable files without Synthera.

8. **Can externally retrieved evidence be mistaken for Synthera-produced evidence?**
   YES — the user received files in .hermes/fibrate/ with no indication they were produced by Hermes rather than Synthera.

9. **Which previous certification claim must be corrected?**
   "13 scientific agents producing typed drug-research findings" is overstated. They exist as registered identities and test fixtures, not as runtime execution actors.

10. **What exact boundary must be enforced before rerunning?**
    Synthera missions must require `run_mission_durable()` as the ONLY permitted execution path. Hermes must NOT perform retrieval, synthesis, or output generation for Synthera campaigns.

---

## ROOT CAUSE CLASSIFICATIONS

| Classification | Evidence | Severity |
|---|---|---|
| SCIENTIFIC_AGENTS_NOT_RUNTIME_WIRED | Zero agent references in workflow.py source | CRITICAL |
| HERMES_TOOL_FALLBACK_BYPASSED_PRODUCT | delegate_task→terminal+curl chain | HIGH |
| CANONICAL_ENTRY_POINT_NOT_INVOKED | run_mission_durable never called for fibrate | CRITICAL |
| PROMPT_ALLOWED_EXTERNAL_EXECUTION | No guard prohibiting Hermes from doing scientific work | HIGH |
| AGENT_CLAIMS_OVERSTATED | 13 agents = REGISTERED_BUT_UNUSED | HIGH |
| EVIDENCE_ORIGIN_NOT_AUDITABLE | All evidence = ORIGIN_UNVERIFIED | HIGH |
