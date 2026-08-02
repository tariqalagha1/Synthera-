# Consolidated: Security, Failure, Hermes, Topology, Claims — AUDIT-006 Parts 13-17

## INTERNAL A2A SECURITY & GOVERNANCE (Part 13)

**Enforced at every layer:**

| Boundary | Enforcement |
|---|---|
| Tenant isolation | MES._validate_context() — tenant_id must match |
| Mission isolation | All tasks carry mission_id; RuntimeStore WHERE clause |
| Agent authorization | Internal Agent Card lists authorized capabilities |
| Capability authorization | Manager verifies capability against mission scope |
| Task-level permissions | Task context scoped to mission+agent |
| Input validation | InjectionGuard on external inputs |
| Budget control | PolicyEngine.enforce_budget() per mission |
| Audit logging | Every task state change → audit_journal |
| Human review gates | QG-11 enforces human approval for completion |

**Agents MUST NOT:**
- Invoke unauthorized agents (capability check)
- Skip supervisors (task requires supervisor_id)
- Access another mission (mission_id in context)
- Change mission state directly (StageRouter only)
- Produce ungoverned final reports (publication node only)

## FAILURE & RECOVERY (Part 14)

| Failure | Behavior |
|---|---|
| Manager unavailable | Mission → HOLD, StageRouter prevents advancement |
| Supervisor unavailable | Task → ESCALATED to next supervisor level |
| Specialist unavailable | Task → BLOCKED, retry with backoff |
| Lost A2A message | Idempotency guard (task_id dedup) |
| Agent timeout | Task → FAILED after timeout, retry budget decremented |
| Invalid payload | Task → REJECTED with validation error |
| Runtime restart | DurableCheckpointer recovers from last checkpoint |
| Retry exhaustion | Task → ESCALATED to manager for decision |
| Hermes fallback attempt | MUST BE BLOCKED — mission cannot be completed by external tools |

## HERMES INVOCATION MODEL (Part 15)

```
Hermes → Public A2A (therapeutic_repurposing skill)
       → A2ATaskBridge
       → MES → run_mission_durable()
       → Canonical workflow → Internal A2A cascade
       → Governed result
```

**Hermes MAY:** submit, read status, cancel, retrieve artifacts, request review
**Hermes MUST NOT:** retrieve evidence directly, use terminal curl, use delegate_task for science, invoke specialists, fill missing outputs, convert BLOCKED to COMPLETE

## A2A TOPOLOGY DECISION (Part 16)

### Model comparison

| Criterion | Model 1 (Orchestrator+A2A workers) | Model 2 (Supervisor hierarchy) | Model 3 (Agent mesh) | Model 4 (Governed hybrid) |
|---|---|---|---|---|
| Scientific reliability | HIGH | HIGH | LOW (hallucination risk) | HIGH |
| Governance | STRONG | STRONG | WEAK | STRONG |
| Durability | EXCELLENT | GOOD | POOR | EXCELLENT |
| Traceability | FULL (workflow chain) | FULL (task chain) | HARD (mesh) | FULL |
| Cost | LOW | MODERATE | VERY HIGH | MODERATE |
| Complexity | LOW | MODERATE | VERY HIGH | MODERATE |
| A2A compatibility | ADAPTER | NATIVE | NATIVE | NATIVE |
| Enterprise suitability | EXCELLENT | GOOD | POOR | EXCELLENT |

### RECOMMENDED: Model 4 — Governed Hybrid A2A Fabric

```
LangGraph owns mission lifecycle
Managers + Supervisors own task decomposition
A2A owns typed task communication
Agents own domain execution
StageRouter + GovernanceDecision retain final authority
```

## CLAIM CONTROL (Part 17)

### Immediately suspend:
- ~~13 production scientific agents~~
- ~~13 agents executing in parallel~~
- ~~17 operational A2A skills~~
- ~~Independent agent-generated scientific conclusions~~
- ~~Agent-produced grading and ranking~~

### Permitted wording:
"Synthera has a canonical governed workflow covering 8 of 13 planned scientific domains. 13 scientific-agent interfaces exist as prototypes but are not production-certified. A2A exposes 4 mission-level skills through a governed transport adapter."

### Evidence required to restore each claim:

| Claim | Evidence required |
|---|---|
| "X scientific agents in production" | Agent wired to workflow, live retrieval proven, cross-drug authenticity verified |
| "Agents executing in parallel" | Multi-agent coordination tested, shared state governed |
| "Y operational A2A skills" | Each skill routes to canonical runtime, handler produces real output |
| "Agent-generated conclusions" | Full provenance chain: agent → supervisor → synthesis → governance → output |
