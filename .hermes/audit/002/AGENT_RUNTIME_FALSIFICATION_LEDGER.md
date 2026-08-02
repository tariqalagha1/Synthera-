# Agent Runtime Falsification Ledger — AUDIT-002 Phase 17

## F1: At least one agent is production invoked
- **Hypothesis:** An agent's analyze() is called during run_mission_durable()
- **Test:** `run_mission_durable('Aspirin', 'Alzheimer')`, search output for agent identities
- **Result:** REJECTED — zero agent identities in output
- **Evidence:** F1 from prior audit, re-verified

## F2: At least one agent output is non-stub and evidence-derived
- **Hypothesis:** An agent produces different scientific content for different drugs
- **Test:** Cross-input with Fenofibrate/Aspirin/Ibuprofen
- **Result:** REJECTED — 10/13 have identical payload hashes; 3 vary only in drug/disease name
- **Evidence:** Phase 4 cross-input tests (this audit)

## F3: workflow.py dynamically resolves an agent indirectly
- **Hypothesis:** workflow.py imports agents through a dynamic import or module pattern
- **Test:** grep for 'importlib', '__import__', 'getattr' in workflow.py near agent patterns
- **Result:** REJECTED — zero dynamic imports, zero agent references of any kind
- **Evidence:** Phase 5-6 grep analysis (this audit)

## F4: dispatch_to_agent() is production reachable
- **Hypothesis:** Some A2A HTTP handler or API endpoint calls dispatch_to_agent()
- **Test:** Search for any function that calls dispatch_to_agent
- **Result:** REJECTED — no caller exists. dispatch_to_agent is only defined, never called.
- **Evidence:** Phase 9 grep analysis (this audit)

## F5: A2A fine-grained skills reach real implementations
- **Hypothesis:** An A2A skill handler invokes a real data_plane engine
- **Test:** Trace A2A_SKILL_TO_AGENT → handler → implementation
- **Result:** REJECTED — 13/13 fine-grained skills map to hardcoded stubs
- **Evidence:** Phase 10 (this audit)

## F6: Different drug inputs produce genuinely different agent findings
- **Hypothesis:** At least one agent's analyze() produces drug-specific evidence
- **Test:** Compare payload hashes for 3 inputs across all agents
- **Result:** REJECTED — all agents produce identical scientific data (Metformin-specific)
- **Evidence:** Phase 4 (this audit)

## F7: Agent outputs are persisted and consumed downstream
- **Hypothesis:** Agent findings enter RuntimeStore or are used by synthesis nodes
- **Test:** Check if _persist_evidence() is called from agent code
- **Result:** REJECTED — agents have zero persistence code
- **Evidence:** Phase 3 (this audit)

## F8: Previous "13 agents implemented" claims were accurate under another definition
- **Hypothesis:** "Implemented" meant "registered and testable", not "production executing"
- **Test:** Compare commit messages, code comments, business docs
- **Result:** PARTIALLY CONFIRMED — the code comments show awareness of stub status ("Here: produce structured...") but Agent Card and investor deck claims don't disclose this
- **Evidence:** Phase 2 (this audit)

## F9: Hermes had a valid Synthera invocation pathway but ignored it
- **Hypothesis:** Synthera has a CLI/API that Hermes could have used
- **Test:** Search for __main__.py, CLI entry points, HTTP servers
- **Result:** REJECTED — no invocation surface exists. Synthera is library-only.
- **Evidence:** Phase 14 (this audit)

## F10: The agent architecture was intentionally metadata-only
- **Hypothesis:** Agents were always meant to be labels, not runtime actors
- **Test:** Check design docs, architecture plans, code comments
- **Result:** REJECTED — comments explicitly state intent to call data_plane engines
- **Evidence:** "# Production: calls data_plane.X" comments in implementations.py

## Summary

| F# | Attempt to disprove | Result |
|---|---|---|
| F1 | Agent is production invoked | REJECTED |
| F2 | Agent output is evidence-derived | REJECTED |
| F3 | Workflow dynamically resolves agent | REJECTED |
| F4 | dispatch_to_agent is production reachable | REJECTED |
| F5 | A2A skills reach real implementations | REJECTED |
| F6 | Different inputs → different findings | REJECTED |
| F7 | Agent outputs are persisted downstream | REJECTED |
| F8 | "Implemented" meant something else | PARTIALLY |
| F9 | Hermes had a valid pathway | REJECTED |
| F10 | Agents were intentionally metadata-only | REJECTED |

8/10 falsification attempts REJECTED. 1 PARTIALLY CONFIRMED (F8). 1 REJECTED. The core conclusions are robust against falsification.
