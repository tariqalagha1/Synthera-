# A2A Causal Falsification Ledger — SYN-A2A-PIPELINE-SEPARATION-AUDIT-001

## F1: Direct canonical mission without A2A
**Question:** Does run_mission_durable() execute the 13 agents?

**Result:** NO AGENTS EXECUTED.
- Run: `run_mission_durable('Aspirin', 'Alzheimer', ...)`
- Output contains: scientific_state, control_state, audit_state, portfolio_state, registry_state
- Output does NOT contain: "Alexei", "scientific_agent", "agent.analyze", "LiteratureAnalysis"
- **Verdict: Agents are not called by the canonical runtime**

## F2: A2A dispatch_to_agent path
**Question:** Does dispatch_to_agent() invoke run_mission_durable()?

**Result:** NO.
- Source inspection: Zero references to run_mission_durable, MissionExecutionService, or workflow
- Returns dict with finding_summary but NO mission_id, NO workflow_id
- **Verdict: dispatch_to_agent is a complete bypass of the canonical runtime**

## F3: Cross-drug data fabrication
**Question:** Does agent.analyze() produce drug-specific results or hardcoded data?

**Result:** HARDCODED. FABRICATION CONFIRMED.
- run1: Fenofibrate + Prediabetes
- run2: Metformin + Diabetes
- PMIDs identical: True
- Effect size identical: True
- Study count identical: True
- Evidence grade identical: True
- Only drug/disease name differs (templated)
- **Verdict: Agents fabricate data — no live retrieval, no data_plane engine calls**

## F4: A2A disabled — does fibrate-style request reach canonical runtime?
**Question:** If A2A doesn't exist, does Hermes call run_mission_durable()?

**Result:** N/A — Hermes never called A2A. Hermes used delegate_task → terminal+curl.
A2A was irrelevant to the failure path. The failure would have occurred identically
before A2A existed because Hermes never had a "call_synthera" tool.
- **Verdict: A2A not causal — Hermes tool selection is the cause**

## F5: Pre-A2A commit — were agents executed?
**Question:** Did agents execute before A2A was added?

**Result:** AGENTS DIDN'T EXIST.
- Pre-A2A (d59dff2): No scientific_agents/ directory at all
- workflow.py had zero agent references
- The "agents" that existed were mining specialists (correlation, evidence, etc.)
- **Verdict: Agent disconnection is preexisting — agents were created alongside A2A but never wired**

## F6: Current commit with A2A bypassed
**Question:** Are agents still unused when A2A is ignored?

**Result:** YES. Same as F1.
- workflow.py: zero imports of scientific_agents
- node_discovery_* functions: call _acquire_* pipelines, not agents
- **Verdict: Agents remain disconnected regardless of A2A state**

## F7: Agent Card handler invocation
**Question:** Does the A2A Agent Card handler reach workflow.py?

**Result:** NO HANDLER EXISTS.
- No A2A HTTP server is implemented in current code
- dispatch_to_agent() is a standalone function, never called by any handler
- A2ATaskBridge IS correct (routes to MES → run_mission_durable) but requires an A2A protocol client
- **Verdict: The 13 fine-grained skills have no runtime handler that reaches production**

---

## Causal classification

| Test | Question | Result |
|---|---|---|
| F1 | Canonical runtime calls agents? | NO — agents disconnected |
| F2 | dispatch_to_agent calls canonical? | NO — complete bypass |
| F3 | Agents produce drug-specific data? | NO — fabrication confirmed |
| F4 | A2A caused the Hermes bypass? | NO — Hermes tool selection, not A2A |
| F5 | Agents executed before A2A? | NO — agents didn't exist |
| F6 | Agents connected without A2A? | NO — still disconnected |
| F7 | A2A handler reaches workflow? | NO — no handler exists |

## Conclusion

A2A did NOT create the agent disconnection — the agents were created alongside A2A but never wired to anything. A2A's role is:
1. **TRANSPORT:** Correct (A2ATaskBridge routes to canonical runtime)
2. **AGENT CARD:** Overstated (13 skills advertised for hardcoded stubs)
3. **dispatch_to_agent():** Dangerous dead code (would bypass governance if wired)
4. **FIBRATE FAILURE:** Not caused by A2A (Hermes tool fallback, not A2A protocol)
