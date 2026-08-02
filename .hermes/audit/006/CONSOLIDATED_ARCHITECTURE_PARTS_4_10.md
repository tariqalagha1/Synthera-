# Governed A2A Architecture — Consolidated Deliverables AUDIT-006 Parts 4-10

## CANONICAL END-TO-END PIPELINE (Part 4)

```
User Request
  → Public A2A (mission-level skill)
  → A2ATaskBridge.submit()
  → MES.submit()                         [OWNER: MissionExecutionService]
    → Validate tenant + context
    → Create mission_id                   [OWNER: MES]
  → run_mission_durable()                 [OWNER: workflow.py]
    → RuntimeStore.insert_mission()       [OWNER: RuntimeStore]
    → DurableCheckpointer                 [OWNER: DurableCheckpointer]
  → LangGraph StateGraph                  [OWNER: workflow.py]
    → node_intake                         [OWNER: workflow]
    → node_gate_and_promote               [OWNER: StageRouter + GateEvaluator]
    → node_normalization
    → node_discovery_* → _acquire_*       [OWNER: data_plane pipelines]
    → _persist_evidence()                 [OWNER: RuntimeStore]
    → node_synthesis                      [OWNER: SynthesisEngine]
    → node_ranking
    → node_portfolio
    → node_human_review
    → node_publication                    [OWNER: workflow]
  → GovernanceDecision                    [OWNER: StageRouter]
  → Artifact extraction                   [OWNER: MES]
  → A2A response adapter                  [OWNER: A2ATaskBridge]
  → User
```

## MANAGER-SUPERVISOR-AGENT CASCADE (Part 5)

### Current real hierarchy

```
L1 Omar (Cascade)  [REAL — BoundedCascadeEngine]
  ├── L1 Patricia (Specialist)  [REAL — SpecialistSupervisor]
  │   └── L3 John-Tessa (9 Mining Agents)  [REAL — specialist pipeline]
  ├── L1 Raymond (Domain)  [REAL — DomainSupervisor]
  │   └── L3 Daniel/Miriam/Anton (Adapters)  [REAL — adapter engines]
  ├── L1 Grace (Mission)  [REAL — MissionSupervisor]
  └── L1 Victor (Governance)  [REAL — GovernanceSupervisor]

L1 Ruth (Scientific)  [METADATA ONLY — no runtime instance]
  └── L3 Alexei-Charlotte (13 agents)  [HARDCODED STUBS — never called by Ruth]
```

### Hierarchy issue: L1 directly supervising L3

Ruth (L1) has no L2 intermediary. The 13 scientific agents report directly to Ruth as L3 children. This is valid IF Ruth is a supervisor — but Ruth has no runtime instance. The hierarchy exists only in identity registration.

### Required: L2 Scientific Manager

A real L2 manager between Ruth and the 13 agents is needed to:
- Decompose scientific work into domain tasks
- Coordinate cross-domain dependencies
- Aggregate findings before synthesis
- Own retry and escalation for scientific domains

## INTER-AGENT COMMUNICATION MODEL (Part 6)

**Recommended: Governed A2A tasks controlled by canonical orchestrator (Model D)**

```
LangGraph workflow (mission owner)
  → Manager decomposes: "literature_analysis" + "mechanism_analysis"
  → Internal A2A task: {task_id, recipient: Alexei, capability: literature_analysis}
  → Agent executes: returns A2A_AGENT_ARTIFACT
  → Supervisor validates artifact
  → Manager aggregates → feeds to synthesis node
```

### Cross-domain dataflow

```
literature ──→ mechanism ──→ target ──→ pathway
    │              │
    ├──→ clinical_grading ──→ translational ──→ ranking
    │
    ├──→ rwe ──→ safety ──→ translational
    │
    ├──→ ethnomedicine
    │
    └──→ serendipity ──→ ranking

omics ──→ biomarker ──→ translational ──→ ranking
```

Direct peer-to-peer calls require explicit authorization via supervisor.

## CANONICAL A2A TASK CONTRACT (Part 7)

Every internal A2A task must contain:

```json
{
  "mission_id": "WF-...",
  "workflow_id": "wf_...",
  "tenant_id": "default",
  "task_id": "TASK-...",
  "parent_task_id": null,
  "sender_agent_id": "l1.scientific.sci.ruth.v1",
  "recipient_agent_id": "l3.scientific.literature.alexei.v1",
  "manager_id": "l2.scientific.manager.X.v1",
  "supervisor_id": "l1.scientific.sci.ruth.v1",
  "capability_id": "literature_analysis",
  "input_artifact_ids": [],
  "expected_output_schema": "DrugDiseaseLinkPayload",
  "security_context": {"mission_scoped": true, "tenant": "default"},
  "governance_rules": ["INV-005", "INV-008", "INV-009"],
  "timeout_seconds": 300,
  "retry_budget": 3,
  "created_at": "2026-08-02T..."
}
```

Task states: SUBMITTED → ACCEPTED → RUNNING → COMPLETED/FAILED/BLOCKED/CANCELLED/ESCALATED/REJECTED

Task status does NOT directly change mission lifecycle. StageRouter interprets task outcomes.

## ARTIFACT CONTRACT (Part 8)

Every agent output must carry:

```json
{
  "generated_by": "Alexei — Literature Analysis",
  "agent_id": "l3.scientific.literature.alexei.v1",
  "agent_execution_id": "EXEC-...",
  "mission_id": "WF-...",
  "workflow_id": "wf_...",
  "task_id": "TASK-...",
  "input_artifact_ids": [],
  "evidence_ids": ["EVID-..."],
  "output_artifact_id": "ARTF-...",
  "payload_type": "DrugDiseaseLinkPayload",
  "implementation_version": "2.0.0",
  "created_at": "...",
  "content_hash": "sha256:...",
  "audit_event_id": "...",
  "confidence": 0.72,
  "confidence_rationale": "Based on 47 observational studies"
}
```

Without complete origin: **ORIGIN_UNVERIFIED — must not contribute to scientific conclusions.**

## PRIOR DATA & FRESH-START (Part 9)

Three options when prior relevant data exists:
- **A: Start fresh** — new mission_id, isolated state
- **B: Reuse certified evidence** — only CANONICAL_SYNTHERA artifacts
- **C: Continue prior mission** — resume checkpoint

Never reuse: stub output, Hermes-generated data, ORIGIN_UNVERIFIED artifacts, hardcoded data, cross-tenant evidence.

## ORCHESTRATION AUTHORITY (Part 10)

| Responsibility | Sole Owner |
|---|---|
| Mission creation | run_mission_durable() |
| Workflow creation | LangGraph StateGraph |
| Task decomposition | Manager (L2 or L1 supervisor) |
| Agent selection | Supervisor + SpecialistSelector |
| Task dispatch | Internal A2A |
| Task lifecycle | Internal A2A task state machine |
| Mission lifecycle | StageRouter |
| Retry | Manager + RetryManager |
| Escalation | Supervisor |
| Persistence | RuntimeStore |
| Governance | StageRouter + GovernanceDecision |
| Final completion | StageRouter → GovernanceDecision |
