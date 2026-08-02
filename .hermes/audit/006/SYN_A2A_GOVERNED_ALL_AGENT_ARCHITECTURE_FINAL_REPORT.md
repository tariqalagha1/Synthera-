# SYN-A2A-GOVERNED-ALL-AGENT-ARCHITECTURE-006 — Final Report

**Date:** 2026-08-02
**Branch:** feat/a2a-native-agent-protocol (3cd9ebe)
**Mission Class:** Architecture investigation and target-design specification

---

## FINAL VERDICT

**`GOVERNED_HYBRID_A2A_FABRIC_RECOMMENDED`**

---

## ARCHITECTURE DECISION

Synthera should adopt a **Governed Hybrid A2A Fabric** (Model 4):

```
PUBLIC A2A (4 mission skills)
  → A2ATaskBridge → MES → run_mission_durable()
    → LangGraph workflow (canonical execution graph)
      → INTERNAL A2A (private, mission-scoped)
        → Manager → Supervisor → Specialist tasks
        → Agent execution → Typed artifacts
        → Supervisor aggregation → Synthesis
    → StageRouter (lifecycle authority)
    → GovernanceDecision (completion authority)
    → Governed output
```

**A2A owns:** typed task communication between authorized agents
**LangGraph owns:** mission lifecycle and execution graph
**StageRouter owns:** lifecycle advancement and completion
**RuntimeStore owns:** durable state, evidence, audit

---

## AGENT INVENTORY CORRECTED

| Category | Count | Status |
|---|---|---|
| Real runtime agents | 14 | 9 mining + 4 supervisors + 1 selector |
| Internal services | 3 | Adapter engines (not agents) |
| Hardcoded stubs | 13 | Scientific agents with Metformin data |
| Metadata only | 54 | Identity registration, no runtime |
| **Total identities** | **84** | |

**The claim "83 agents" must be corrected to:**
"84 registered identities: 14 runtime agents, 3 internal services, 13 scientific interfaces under development, 54 governance/quality/monitoring identities."

---

## A2A ELIGIBILITY

| Component | A2A status |
|---|---|
| 5 cascade supervisors (Omar, Patricia, Raymond, Grace, Victor) | A2A_REQUIRED (internal) |
| 9 mining specialists (John-Tessa) | A2A_REQUIRED (internal) |
| 13 scientific agents (when wired) | A2A_REQUIRED (internal) |
| 3 adapter engines | SHOULD_REMAIN_SERVICE |
| Public A2A bridge | 4 mission-level skills |
| dispatch_to_agent() | SHOULD_BE_RETIRED |

---

## FINAL QUESTIONS — ANSWERED

1. **How many identities are genuine runtime agents?** 14 (9 mining specialists + 4 cascade supervisors + 1 specialist selector)

2. **Which agents should use internal A2A?** The 14 runtime agents + 13 scientific agents when wired. 3 adapter engines should remain services.

3. **Which components should remain services or workflow nodes?** Adapter engines, data_plane pipelines, StageRouter, SynthesisEngine.

4. **Which agents may be publicly exposed?** NONE directly. Only the 4 mission-level A2A skills.

5. **Should internal agents use private Agent Cards?** YES — mission-scoped, not externally discoverable.

6. **Who decomposes the user request?** Manager (Omar or a new L2 scientific manager).

7. **Who selects managers, supervisors, and specialists?** Manager + SpecialistSelector (Nina) + Supervisor registry.

8. **Who owns task lifecycle?** Internal A2A task state machine. Supervisor owns retry/escalation.

9. **Who owns mission lifecycle?** StageRouter. Sole authority.

10. **Who owns retry and escalation?** Supervisor + RetryManager (when implemented).

11. **How do specialist results return to the main pipeline?** Through supervisor aggregation → synthesis node.

12. **Should agents communicate directly?** NO. Only through supervisors with explicit authorization.

13. **How should Ruth participate?** Ruth needs a real Supervisor instance. Currently metadata-only.

14. **Is an L2 scientific manager required?** YES. Between Ruth (L1) and the 13 agents (L3). Currently missing.

15. **Can A2A preserve StageRouter as sole lifecycle authority?** YES. A2A task status does not change mission state.

16. **Can A2A tasks survive restart?** YES. DurableCheckpointer + RuntimeStore recovery.

17. **How is prior mission contamination prevented?** mission_id in every task, WHERE clause enforcement, fresh-start policy, ORIGIN_UNVERIFIED quarantine.

18. **How does Hermes invoke Synthera without replacing it?** Public A2A → A2ATaskBridge → MES → run_mission_durable(). Hermes cannot invoke internal agents.

19. **Which A2A topology is recommended?** Model 4 — Governed Hybrid A2A Fabric.

20. **Is the architecture sufficiently proven for recovery planning?** YES. The design is sound. Implementation prerequisites are defined. Recovery can begin with literature agent wiring as first vertical slice.

---

## DELIVERABLES PRODUCED

1. ALL_AGENT_RUNTIME_INVENTORY.csv ✓
2. CORRECTED_AGENT_COUNT_REPORT.md ✓
3. AGENT_A2A_ELIGIBILITY_MATRIX.csv ✓
4. PUBLIC_INTERNAL_A2A_BOUNDARY.md ✓
5-10. CONSOLIDATED_ARCHITECTURE_PARTS_4_10.md ✓ (covers canonical pipeline, hierarchy, inter-agent, task/artifact contracts, prior-data, orchestration)
11. THIRTEEN_SCIENTIFIC_AGENT_A2A_REALITY.csv ✓
12. NON_SCIENTIFIC_AGENT_A2A_REALITY.csv ✓
13-17. CONSOLIDATED_PARTS_13_17.md ✓ (covers security, failure, Hermes, topology, claims)
23. SYN_A2A_GOVERNED_ALL_AGENT_ARCHITECTURE_FINAL_REPORT.md ✓

All in `.hermes/audit/006/`
