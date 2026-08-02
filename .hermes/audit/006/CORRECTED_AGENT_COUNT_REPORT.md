# Corrected Agent Count Report — SYN-A2A-GOVERNED-ALL-AGENT-ARCHITECTURE-006

## Identity inventory (84 total registered)

| Layer | Count | Kind | Production active |
|---|---|---|---|
| L0 (Governance/Mission Control) | 4 | CONTROLLER(3), VALIDATOR(1) | 0/4 |
| L1 (Supervisors) | 20 | SUPERVISOR(16), CONTROLLER(1), others(3) | 5/20 |
| L2 (Controllers/Engines) | 7 | CONTROLLER(4), ENGINE(3) | 0/7 |
| L3 (Mining Agents) | 9 | AGENT(9) | 9/9 |
| L3 (Adapter Engines) | 3 | ADAPTER(3) | 3/3 |
| L3 (Scientific Agents) | 13 | AGENT(13) | 0/13 |
| L4 (Quality Validators) | 6 | VALIDATOR(6) | 0/6 |
| L5 (Recovery) | ~9 | VALIDATOR(8), SERVICE(1) | 0/9 |
| L6 (Monitoring) | ~8 | MONITOR(8) | 0/8 |
| Remaining identities | ~5 | mixed | 0/5 |

## Runtime reality

| Category | Count | Description |
|---|---|---|
| **REAL RUNTIME AGENTS** | **14** | 9 mining specialists (John-Tessa) + 4 supervisors (Omar, Patricia, Raymond, Grace/Victor) + 1 specialist selector (Nina) |
| **INTERNAL SERVICES** | **3** | Daniel, Miriam, Anton (adapter engines) |
| **HARDCODED STUBS** | **13** | Alexei-Charlotte (scientific agents) |
| **METADATA ONLY** | **54** | All L0, most L1, L2, L4, L5, L6 — identity registration only |

## Honest agent count

**14 real runtime agents** (mining pipeline + cascade supervisors)
**13 hardcoded stubs with agent identity** (scientific agents)
**54 identity-only registrations** (metadata, not runtime actors)
**3 adapter services** (not agents — internal engines)

The claim "83 agents" should be corrected to:
- "84 registered identities"
- "14 runtime agents in production"
- "13 scientific agent interfaces under development"
- "54 governance/quality/recovery identities (metadata)"
- "3 internal adapter services"

## Production execution reality

A new drug repurposing mission flows through:
```
run_mission_durable() → LangGraph workflow → data_plane pipelines
```
It does NOT call any of the 84 registered identities. The only agent execution occurs in the specialist mining pipeline (not used during drug repurposing missions). The scientific agents (13) exist only as stubs.
