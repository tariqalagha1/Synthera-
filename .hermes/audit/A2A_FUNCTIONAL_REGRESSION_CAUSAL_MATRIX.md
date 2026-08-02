# A2A Functional Regression Causal Matrix — SYN-A2A-PIPELINE-SEPARATION-AUDIT-001

## Hypothesis testing

### H1: Scientific agents were never connected to workflow.py, including before A2A
**VERDICT: CONFIRMED**

Evidence:
- Pre-A2A (d59dff2): zero scientific agent references in workflow.py
- Post-A2A (9235402): zero scientific agent references in workflow.py
- Falsification F1: run_mission_durable() output contains zero agent identities
- grep for "scientific_agent\|Alexei\|LiteratureAnalysis" in workflow.py: ZERO hits

The 13 scientific agents were added in commit 5d135a4 (concurrent with A2A wave) but NEVER wired to workflow.py. Before A2A they didn't exist. After A2A they existed but remained disconnected.

### H2: Scientific agents were previously connected, and A2A disconnected them
**VERDICT: REJECTED**

No evidence of prior connection. Pre-A2A codebase had no scientific agent files at all. The only "agents" were mining specialists (correlation_agent, evidence_agent, etc.) which remain wired in the specialist cascade — unrelated to drug-repurposing scientific agents.

### H3: A2A created new agent definitions without implementing runtime execution
**VERDICT: CONFIRMED**

The 13 agents were created in commit 5d135a4 (part of the A2A feature branch). Their `analyze()` methods fabricate hardcoded data rather than calling data_plane engines. Comments say "Production: calls data_plane.X" but code constructs static payloads. Falsification F3 proves cross-drug fabrication: Fenofibrate and Metformin produce identical PMIDs, effect sizes, and evidence grades.

### H4: A2A changed request routing so external requests stopped reaching run_mission_durable()
**VERDICT: REJECTED**

No evidence. run_mission_durable() was never removed or bypassed by A2A. The A2ATaskBridge correctly routes through it. External requests from Hermes never reached run_mission_durable() because Hermes never submitted an A2A request — it used its own tools directly.

### H5: A2A did not change production, but Hermes selected the A2A/delegation path because the campaign prompt was ambiguous
**VERDICT: PARTIALLY CONFIRMED**

Hermes did not select an A2A path — it selected delegate_task and terminal+curl. But the prompt WAS ambiguous (didn't mandate Synthera invocation). A2A was irrelevant to the failure: Hermes would have behaved identically before A2A existed.

### H6: Both architecture and prompt caused the failure
**VERDICT: CONFIRMED (with qualification)**

Two independent failures:
1. **Architecture gap**: Agents exist but are unwired and hardcoded — even if Synthera had been invoked, the agents wouldn't have performed real science
2. **Prompt gap**: Hermes was not told to use Synthera — it used its own tools instead

These are independent: fixing either alone would not have prevented the incident.
- Fix architecture only → Hermes still wouldn't call Synthera
- Fix prompt only → Synthera would run, but agents would fabricate data

## Summary

| Hypothesis | Verdict |
|---|---|
| H1: Agents never wired | CONFIRMED |
| H2: A2A disconnected them | REJECTED |
| H3: Agent stubs without runtime | CONFIRMED |
| H4: A2A changed routing | REJECTED |
| H5: Prompt ambiguity + Hermes tools | PARTIALLY CONFIRMED |
| H6: Both architecture + prompt | CONFIRMED |
