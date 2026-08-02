# Agent Registry Authority Map — SYN-A2A-PIPELINE-SEPARATION-AUDIT-001

## Registry inventory

| Registry | Location | Registered by | Queried by | Agents receive real tasks? | Classification |
|---|---|---|---|---|---|
| Scientific Agent Registry | scientific_agents/__init__.py | SCIENTIFIC_AGENTS dict (instantiated at import time) | dispatch_to_agent() only | NO | REGISTERED_BUT_UNUSED |
| Runtime Identity Bootstrap | runtime_identity_bootstrap.py | Identity registration (13 agents under Ruth) | Agent identity introspection | NO | METADATA_ONLY |
| External Agent Registry | interoperability/registry/agent_registry.py | A2A client approve flow | A2A client delegation | YES (external agents only) | PRODUCTION (external) |
| Mining Specialists Registry | enterprise/mining/specialists/*.py | Agent registration | Cascade engine | YES (data processing) | PRODUCTION (internal) |
| Agent Identity Registry | enterprise/agent_identity.py | Identity bootstrap | Agent name resolution | NO (lookup only) | METADATA_ONLY |
| Agent Interaction Registry | enterprise/agent_interaction.py | Coordination matrix | SpecialistSelector | YES (specialist selection) | PRODUCTION (internal) |

## DUPLICATE IDENTITIES

Agents are registered in MULTIPLE registries with the same identity:

```
Alexei (LiteratureAnalysisAgent):
  - runtime_identity_bootstrap.py: l3.scientific.literature.literature.alexei.v1
  - scientific_agents/__init__.py: SCIENTIFIC_AGENTS dict → same agent_id
  - enterprise/agent_identity.py: identity lookup table
```

## AUTHORITY SPLIT

The scientific agents have TWO registrations but ZERO execution paths:
1. **Identity registration** (runtime_identity_bootstrap.py) — records that Alexei "exists" as an agent
2. **Runtime registration** (SCIENTIFIC_AGENTS dict) — instantiates Alexei so dispatch_to_agent() can call it

Neither connects to:
- workflow.py (which does retrieval through _acquire_literature, not through Alexei)
- StageRouter (which routes stages, not agents)
- MissionExecutionService (which calls run_mission_durable, not agents)

## Verdict

TWO REGISTRIES, ZERO EXECUTION PATHS. Agents are registered in identity and runtime registries but neither workflow.py nor any production dispatcher ever queries them. The registries agree with each other — both say Alexei exists — but no execution path sends tasks to Alexei.
