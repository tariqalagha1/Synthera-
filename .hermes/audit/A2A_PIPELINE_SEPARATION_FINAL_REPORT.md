# SYN-A2A-PIPELINE-SEPARATION-AUDIT-001 — Final Report

**Date:** 2026-08-02
**Branch:** feat/a2a-native-agent-protocol (9235402)
**Mission Class:** Forensic architectural audit

---

## FINAL VERDICT

**`PREEXISTING_AGENT_DISCONNECTION_CONFIRMED`**

A2A did not create the pipeline separation. It exposed it.

---

## PRIMARY FINDING

The 13 scientific agents were created and registered but never wired to the canonical execution path (workflow.py → run_mission_durable). They are hardcoded demonstration stubs that fabricate data. The fibrate campaign failed because Hermes used its own tools (delegate_task → terminal+curl) instead of invoking Synthera — a prompt-level failure, not an A2A failure.

---

## ROOT CAUSE CLASSIFICATIONS

### 1. SCIENTIFIC_AGENTS_NOT_RUNTIME_WIRED (CRITICAL)
- **Evidence:** workflow.py has zero imports of scientific agents. F1 and F6 confirm zero agent execution in production path.
- **Trigger:** Agents were created (5d135a4) but wiring was omitted.
- **Impact:** All 13 agents are REGISTERED_BUT_UNUSED. The Agent Card advertises capabilities that don't execute.

### 2. AGENT_CLAIMS_OVERSTATED (CRITICAL)
- **Evidence:** agent.analyze() fabricates data (F3: identical PMIDs for different drugs). Comments say "Production: calls data_plane.X" but code creates hardcoded Payload objects.
- **Impact:** Investor deck claims "13 specialized scientific agents" — they are stubs.

### 3. CANONICAL_ENTRY_POINT_NOT_INVOKED (CRITICAL)
- **Evidence:** The fibrate campaign never called run_mission_durable().
- **Trigger:** Hermes received the prompt naturally and used its own tool chain.
- **Impact:** All 12 fibrate deliverables have ORIGIN_UNVERIFIED provenance.

### 4. PROMPT_ALLOWED_EXTERNAL_EXECUTION (HIGH)
- **Evidence:** The fibrate mission prompt did not mandate Synthera invocation.
- **Impact:** Hermes defaulted to its own tools. No guard stopped it.

### 5. HERMES_TOOL_FALLBACK_BYPASSED_PRODUCT (HIGH)
- **Evidence:** delegate_task unavailable → terminal curl → 15 PubMed queries.
- **Impact:** Scientific work executed outside Synthera's governance, audit, and provenance.

### 6. EVIDENCE_ORIGIN_NOT_AUDITABLE (HIGH)
- **Evidence:** 12 fibrate deliverables written by Hermes directly.
- **Impact:** Cannot distinguish Hermes-written evidence from Synthera-produced evidence.

---

## FINAL QUESTIONS — ANSWERED

**1. Did run_mission_durable() execute during the fibrate retrieval?**
No. Never called. Hermes executed all retrieval via terminal+curl.

**2. Did any Synthera scientific agent perform a real PubMed/Europe PMC search?**
No. All 13 agents are hardcoded stubs. agent.analyze() constructs static Payload objects — no network calls.

**3. Were the searches performed entirely by Hermes?**
Yes. 15 PubMed queries via `curl eutils.ncbi.nlm.nih.gov`.

**4. Are the "13 scientific agents" actual independently executing agents?**
No. They are named Python classes with hardcoded `analyze()` methods. Classification:
- 13/13: REGISTERED_BUT_UNUSED (never called in production)
- 13/13: HARDCODED_STUBS (same data for all drug inputs)
- 0/13: REAL_RUNTIME_AGENT

**5. Who currently owns retrieval in production?**
workflow.py `_acquire_*` functions → data_plane pipelines (LiteraturePipeline, MechanismPipeline, etc.). Agents are not involved.

**6. Why did delegate_task failure trigger terminal curl rather than Synthera call?**
Hermes has no "call Synthera" tool. Its fallback chain: delegate_task → web_search → terminal+curl. Synthera was never in the chain.

**7. Can Hermes currently produce a complete report while bypassing Synthera?**
Yes. The fibrate campaign proves it — 12 deliverables, zero Synthera involvement.

**8. Can externally retrieved evidence be mistaken for Synthera-produced?**
Yes. All 12 fibrate files carry no RuntimeStore provenance. EXECUTION_ORIGIN_UNVERIFIED.

**9. Which previous certification claim must be corrected?**
"13 scientific domain agents — drug repurposing cascade under Ruth" (commit 5d135a4). These are named stubs, not runtime agents. Also: "83 agents total" — the 13 scientific agents should not count as agents until wired.

**10. What exact boundary must be enforced before rerunning the fibrate test?**
Two boundaries:
- **Prompt boundary:** Every campaign prompt MUST mandate `run_mission_durable()` invocation and prohibit Hermes direct retrieval.
- **Agent boundary:** 13 agents must be wired into workflow.py's node_discovery_* functions so they execute within the LangGraph state machine, with RuntimeStore persistence, StageRouter governance, and live retrieval adapters.

---

## REQUIRED CORRECTIONS (not implemented — identified only)

| # | Target | What | Severity |
|---|---|---|---|
| 1 | Agent Card | Remove 13 fine-grained skills or mark as "under development" | HIGH |
| 2 | dispatch_to_agent() | Delete or route through MES → run_mission_durable | HIGH |
| 3 | agent.analyze() | Replace hardcoded payloads with data_plane engine calls + live retrieval | CRITICAL |
| 4 | workflow.py | Wire 13 agents into node_discovery_* functions | CRITICAL |
| 5 | Campaign prompts | Add mandatory Synthera invocation guard | HIGH |
| 6 | Investor deck | Correct "13 scientific agents" claim to "13 scientific modules under development" | HIGH |
| 7 | Test suite | Add end-to-end tests: MES → workflow → agent → live retrieval → persistence | CRITICAL |

---

## WHAT A2A DID RIGHT

A2A is not the villain. The transport layer is correct:
- `A2ATaskBridge.submit()` → `MES.submit()` → `run_mission_durable()` ✓
- PolicyRouter with 6 typed rules ✓
- Tenant isolation ✓
- AuthBridge ✓
- InjectionGuard ✓
- Streaming, observability, durable persistence ✓

A2A's sins are of overstatement, not of corruption:
- Agent Card overstates 13 skills that don't execute
- dispatch_to_agent() is dangerous dead code

---

## DELIVERABLES PRODUCED

1. A2A_CHANGE_TRAJECTORY.md ✓
2. A2A_BEFORE_AFTER_ARCHITECTURE.md ✓
3. A2A_ENTRY_POINT_AUTHORITY_MATRIX.csv ✓
4. A2A_REQUEST_RUNTIME_TRACE.md ✓
5. A2A_SKILL_RUNTIME_REALITY_MATRIX.csv ✓
6. AGENT_REGISTRY_AUTHORITY_MAP.md ✓
7. ORCHESTRATION_AUTHORITY_SPLIT_REPORT.md ✓
8. A2A_DELEGATION_FALLBACK_FORENSICS.md ✓
9. A2A_TRANSPORT_EXECUTION_CONTRACT_ASSESSMENT.md ✓
10. A2A_FUNCTIONAL_REGRESSION_CAUSAL_MATRIX.md ✓
11. A2A_TEST_COVERAGE_GAP_REPORT.md ✓
12. A2A_CAUSAL_FALSIFICATION_LEDGER.md ✓
13. A2A_PIPELINE_SEPARATION_FINAL_REPORT.md (this file) ✓

All located in: `.hermes/audit/`

---

## NEXT MISSION AUTHORIZATION

Recovery design authorized: **YES** — agent wiring + agent card correction + prompt hardening.
Full campaign rerun authorized: **NO** — agents must be wired and live retrieval proven first.
