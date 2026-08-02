# Corrected Scientific Agent Runtime Baseline — AUDIT-002 Phase 18

## Agent inventory

| Metric | Value |
|---|---|
| Registered scientific agents | 13 |
| Agents with real implementations (live retrieval) | 0 |
| Agents with hardcoded stubs | 13 |
| Agents invoked in production (workflow.py) | 0 |
| Agents producing persisted artifacts (RuntimeStore) | 0 |
| Agents consumed downstream (synthesis/ranking) | 0 |
| Agents exposed through A2A Agent Card | 13 |
| Agents accurately represented by Agent Card | 0 (of the 13 fine-grained) |
| Agents with working analyze() method | 12 (Charlotte has rank(), not analyze()) |
| Agents producing input-dependent output | 0 (3 vary drug name only) |
| Agents that fabricate Metformin-specific data | 13 |

## Actual scientific execution model

```
NOT: Agent → analyze() → ScientificFinding
BUT:  run_mission_durable() → LangGraph workflow
       → node_discovery_* → _acquire_* → data_plane pipeline
       → node_synthesis → SynthesisEngine
       → node_ranking → ranking logic
       → node_publication → stakeholder packages
```

## Actual ownership

| Function | Owner |
|---|---|
| Retrieval | workflow.py _acquire_* functions → data_plane pipelines |
| Scientific reasoning | workflow.py node_synthesis → SynthesisEngine |
| Candidate ranking | workflow.py node_ranking |
| Governance | StageRouter + GateEvaluator + LifecycleFencer |
| Persistence | _persist_evidence() → RuntimeStore |
| Output generation | node_publication |
| Audit | AuditService.record() |

## Current agent posture

- **13 agent classes** exist and can be instantiated
- **0 agents** participate in the production scientific pipeline
- **Agent output** is structurally valid but scientifically fabricated (Metformin data for any drug)
- **Agent Card** overstates 13/17 skills
- **Hermes cannot invoke Synthera** — no CLI, API, or A2A endpoint exists

## Investment-to-value ratio

The agent layer (1,694 lines + 498 test lines + identity registration + Agent Card) represents:
- **Investment:** ~15% of the feat/a2a-native-agent-protocol branch additions
- **Production value delivered:** 0% (zero production execution)
- **Misleading claims generated:** 13 agent skills, investor deck claims, business report claims
