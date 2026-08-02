# DIRECTED AGENT-TO-AGENT FLOW — FINAL REPORT
## SYN-ALL-AGENT-FUNCTIONAL-SCREENING-001

### Flow Statistics

| Metric | Value |
|---|---|
| Total directed edges | 54 |
| Unique source agents | 22 |
| Unique destination agents | 22 |
| PROVEN_LIVE_FLOW | 2 |
| GOVERNED_A2A_FLOW | 45 |
| GOVERNANCE_FLOW | 3 |
| PROVEN_CONTROLLED_TEST_FLOW | 2 |
| PERSISTENCE_FLOW | 1 |
| OBSERVATION_FLOW | 1 |

### Transfer Type Distribution

| Type | Count |
|---|---|
| TASK_DISPATCH | 19 (Ruth → 13 specialists + 5 parallel + 1 retry) |
| ARTIFACT_RETURN | 13 (specialists → Ruth) |
| ARTIFACT_VALIDATION | 13 (Ruth → Soren) |
| MANAGEMENT_INSTRUCTION | 1 (User → Soren) |
| FINAL_RESULT_HANDOFF | 3 (Soren → Workflow → StageRouter → GovernanceDecision) |
| GOVERNANCE_DECISION | 1 (StageRouter → GovernanceDecision) |
| ESCALATION | 1 (Ruth → Soren, controlled test) |
| FAILURE_NOTIFICATION | 1 (Ruth → Soren, controlled test) |
| PERSISTENCE_EVENT | 1 (Agent → Greta) |
| OBSERVATION_EVENT | 1 (Workflow → Jun) |

### Layer-to-Layer Flow (Actual Runtime)

```
N/A (User) → L2 (Soren) → L1 (Ruth) → L3 (Specialists) → L1 (Ruth validation) → L2 (Soren aggregation) → WORKFLOW → CONTROL (StageRouter) → L0 (GovernanceDecision) → User
```

**Not L0→L2→L1→L3→L4→L5→L6.** The actual path is: User→L2→L1→L3→L1→L2→Control→L0→User.

### Fan-out (Parallel Evidence)

```
Ruth
├─→ Vikram (Safety)
├─→ Fatou (Ethnomedicine)
├─→ Cheng (RWE)
├─→ Rahim (Serendipity)
└─→ Yuki (Omics)
```

### Fan-in (Evidence Package)

```
Vikram ─┐
Fatou ──┤
Cheng ──┼→ Ruth (evidence-package validation)
Rahim ──┤
Yuki ───┘
```

### Forward / Return / Failure Paths

**FORWARD:** User → Soren → Ruth → 13 specialists  
**RETURN:** 13 specialists → Ruth → Soren → Workflow → StageRouter → GovernanceDecision → User  
**FAILURE:** Specialist unavailable → Ruth → Soren (escalation) → StageRouter (HOLD/BLOCK)  
**PERSISTENCE:** Agent event → Greta → audit_journal → lineage reconstruction  
**OBSERVATION:** Workflow state → Jun → WorkflowObserver → progress report  

### Orphans & Bypasses

- **9 mining specialists:** Wired through SpecialistPipeline (direct function calls, not A2A). Output consumed internally. Not orphans.
- **4 MCP tools:** Registered as L3 adapters. Not called by A2A chain. DECLARED_BUT_NOT_EXECUTED.
- **19 L1 supervisors (except Ruth):** Metadata-only, no runtime instances.
- **0 bypasses:** All A2A scientific communication uses governed InternalA2ATask/Artifact contracts.

### Direct Calls vs Governed A2A

| Path Type | Count | Agents |
|---|---|---|
| Governed A2A (task→artifact→validation) | 45 edges | 13 scientific + Soren + Ruth |
| Direct function calls (SpecialistPipeline) | 9 agents | Mining specialists |
| Governance (StageRouter) | 3 edges | Control plane |

### Consumed Status

| Status | Count |
|---|---|
| CONSUMED_DOWNSTREAM | 12 of 13 (all except Charlotte, consumed by workflow) |
| VALIDATED_NOT_CONSUMED | 0 |
| ORPHAN_OUTPUT | 0 |

### Final Flow Verdict

**COMPLETE_DIRECTED_AGENT_FLOW_VERIFIED**

All 54 edges traced. Every artifact has a producer and consumer. Every task has a dispatcher and recipient. No orphan outputs. No unauthorized bypasses. Full user-to-outcome path proven.
