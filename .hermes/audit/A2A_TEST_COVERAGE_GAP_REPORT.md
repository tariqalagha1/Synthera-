# A2A Test Coverage Gap Report — SYN-A2A-PIPELINE-SEPARATION-AUDIT-001

## What A2A tests prove

### test_interoperability_plane.py (49 tests, 49 pass)

Tests verify:
- ✓ Agent Card schema (valid JSON, required fields)
- ✓ A2ATaskBridge.submit() creates mission
- ✓ A2ATaskBridge.status() returns status
- ✓ A2ATaskBridge.cancel() cancels
- ✓ MissionExecutionService.submit() calls run_mission_durable()
- ✓ Tenant isolation (cross-tenant access denied)
- ✓ PolicyRouter produces correct RouteTarget
- ✓ AuthBridge rejects untrusted claims
- ✓ InjectionGuard detects prompt injection
- ✓ DurableStore persists and recovers
- ✓ Streaming publishes events
- ✓ ExternalAgentRegistry lifecycle (approve/suspend/revoke)
- ✓ Delegation loop prevention
- ✓ MCP tool routing through governance

### test_scientific_agents.py (34 tests, 34 pass)

Tests verify:
- ✓ Each agent instantiates with correct agent_id and agent_name
- ✓ Each agent.analyze() returns a ScientificFinding
- ✓ Each finding has expected FindingType
- ✓ Each finding has drug_name and disease_name set
- ✓ Each finding has evidence_grade, confidence, payload
- ✓ Each finding has source_engines list

## What tests DO NOT prove

### Gap 1: No end-to-end integration test

No test verifies that A2ATaskBridge → MES → run_mission_durable → scientific agents actually happens in production configuration. Tests use MES in isolation.

### Gap 2: No agent-wiring test

No test verifies that workflow.py imports, instantiates, or calls any scientific agent. The test file test_scientific_agents.py tests agents in complete isolation — just `agent.analyze()` → check result type.

### Gap 3: No live retrieval test

No test verifies that agent.analyze() makes network calls to PubMed, Europe PMC, or any external API. The hardcoded data passes tests because tests only check structure, not content provenance.

### Gap 4: No cross-drug differentiation test

No test verifies that Fenofibrate and Metformin produce different results. Falsification F3 proved they produce identical PMIDs and effect sizes — but no test catches this.

### Gap 5: No governance integration test for agents

No test verifies that agent output passes through StageRouter, GateEvaluator, or LifecycleFencer. Agents bypass governance entirely.

### Gap 6: No failure propagation test

No test verifies that agent failure blocks downstream synthesis. If an agent returns garbage, does the pipeline detect it?

### Gap 7: No Hermes-fallback protection test

No test verifies that Hermes cannot substitute its own tool calls for Synthera execution. This is a system-level concern, not a unit-test concern.

## How A2A passes all tests while agents are disconnected

```
Test layer:
  test_interoperability_plane.py → tests MES, PolicyRouter, A2ATaskBridge ✓
  test_scientific_agents.py → tests agent.analyze() in isolation ✓

Production layer:
  workflow.py → calls _acquire_literature(), NOT agent.analyze()
  agent.analyze() → hardcoded stubs, never called by any production path

GAP: Tests verify components in isolation. No test verifies that
     the COMPONENTS THAT THE TESTS TEST are the COMPONENTS THAT
     PRODUCTION CALLS. Two separate execution graphs exist — one
     tested, one deployed — and they don't intersect.
```

## Test coverage summary

| Layer | Tested | In Production | Gap |
|---|---|---|---|
| MES.submit() → run_mission_durable() | YES | YES | None |
| A2ATaskBridge → MES | YES | YES | None |
| PolicyRouter | YES | YES (for capability routing) | None |
| dispatch_to_agent() | NO | NO (dead code) | Dead code gap |
| agent.analyze() | YES (isolation) | NO (never called) | Wiring gap |
| agent.analyze() live retrieval | NO | NO | Hardcoded data gap |
| workflow.py → scientific agents | NO | NO | Wiring gap |
| Hermes fallback protection | NO | N/A | System gap |
