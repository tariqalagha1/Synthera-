# Public / Internal A2A Boundary — AUDIT-006 Part 3

## PUBLIC A2A (external-facing)

One Agent Card with **4 mission-level skills**:

| Skill | Handler | Routes to |
|---|---|---|
| therapeutic_repurposing | A2ATaskBridge → MES → run_mission_durable() | Canonical workflow |
| mission_status | A2ATaskBridge.status() | MES.status() |
| mission_cancel | A2ATaskBridge.cancel() | MES.cancel() |
| retrieve_artifacts | A2ATaskBridge.artifacts() | MES.retrieve_artifacts() |

External callers (Hermes, customers, partners):
- Submit missions
- Read status
- Cancel missions
- Retrieve governed artifacts
- Request human review

**External callers MUST NOT directly invoke internal specialists.**

## INTERNAL A2A (mission-scoped, private)

Used only within an authorized mission context:

**Private Agent Cards** for internal agents:
- Managers (Omar)
- Supervisors (Patricia, Raymond, Grace, Victor, Ruth)
- Specialists (9 mining agents + 13 scientific agents when wired)
- Adapter engines (Daniel, Miriam, Anton)
- Quality validators (when implemented)

Internal A2A messages carry:
- mission_id (required)
- workflow_id (required)
- task_id (required)
- sender_agent_id (required)
- authorization token (scoped to mission)

## Boundary enforcement

```
PUBLIC A2A (port 9100)
  └── Agent Card with 4 mission skills
       └── A2ATaskBridge
            └── MES.submit()
                 └── run_mission_durable()
                      └── LangGraph workflow
                           └── INTERNAL A2A (private, mission-scoped)
                                └── Manager → Supervisor → Specialist tasks
```

External callers CANNOT:
- See internal Agent Cards
- Address specialists directly
- Bypass the MES boundary
- Access mission_ids other than their own
