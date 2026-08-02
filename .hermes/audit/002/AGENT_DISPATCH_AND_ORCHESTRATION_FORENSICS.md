# Agent Dispatch & Orchestration Forensics — AUDIT-002 Phase 9

## dispatch_to_agent() forensics

- **Status:** DEAD CODE — never called by any A2A HTTP handler (no handler exists)
- **Bypasses:** run_mission_durable(), StageRouter, LifecycleFencer, AuditService, _persist_evidence
- **Produces:** Plain dict with no mission_id, workflow_id, or provenance
- **Was intended for:** A2A fine-grained skill handling
- **Was abandoned:** Before HTTP handler was implemented
- **Risk if wired:** Would create a governance bypass for external agent requests

## A2ATaskBridge — correct path

```
A2ATaskBridge.submit() → MissionExecutionService.submit() → run_mission_durable()
```
This is the correct transport adapter. It routes A2A protocol messages into the canonical runtime. But it was NEVER invoked during the fibrate campaign because:
1. No A2A HTTP server was running
2. Hermes has no A2A client tool
3. The campaign prompt was a Telegram DM, not an A2A protocol message

## The orchestration that actually runs

```
run_mission_durable()
  → run_mission() → LangGraph StateGraph
    → StageRouter.route() [lifecycle transitions]
    → GateEvaluator.evaluate() [quality gates]
    → node_discovery_* → _acquire_* → data_plane pipelines
    → _persist_evidence() [SQLite]
    → AuditService.record()
```

This is the ONLY production orchestration path. Zero agents. Zero dispatch.

## What was intended to orchestrate the 13 agents?

The A2A server's `dispatch_to_agent()` function, which would have been called by an A2A HTTP handler. But:
1. The handler was never implemented
2. The agents were never wired to workflow.py
3. The A2ATaskBridge routes coarse skills to `run_mission_durable()`, not to individual agents

## Verdict

The 13 agents have NO orchestrator. Not one component in the production runtime selects, dispatches, or monitors them. They are orphan code with no caller. The A2A transport (A2ATaskBridge) works correctly but routes to `run_mission_durable()`, not to individual agents.
