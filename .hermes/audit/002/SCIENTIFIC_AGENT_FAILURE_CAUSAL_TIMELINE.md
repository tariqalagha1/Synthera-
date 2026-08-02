# Scientific Agent Failure Causal Timeline — AUDIT-002 Phase 16

## Timeline

| Date | Commit | Event | Impact |
|---|---|---|---|
| 2026-07-28 | 2612775 | Wave 1: durable execution foundation (RuntimeStore, DurableCheckpointer) | Canonical workflow established |
| 2026-07-28 | 4b3757f | Wave 2 Phase 3: DurableCheckpointer wired to workflow.py | run_mission_durable becomes production |
| 2026-07-29 | d59dff2 | Production certification — pre-A2A baseline | Zero scientific agents exist |
| 2026-08-01 18:49 | de4c26a | HERMES-A2A-NATIVE-001 — first A2A commit | A2A server + Agent Card created (6 coarse skills) |
| 2026-08-01 19:09 | 597c330 | Interoperability plane — MissionExecutionService | Transport layer built |
| 2026-08-01 19:37 | b92ca49 | Complete interoperability plane | MCP, A2A client, durable, streaming, auth |
| 2026-08-02 08:10 | **5d135a4** | **13 Scientific Domain Agents created** | **Agent stubs with Metformin data** |
| 2026-08-02 08:18 | 2f70c85 | A2A Agent Card expanded to 17 skills | 13 skills now point to stubs |
| 2026-08-02 08:28 | 389f0ec | Business Accelerator Report | Claims "13 scientific agents" |
| 2026-08-02 08:38 | 82ae0cb | 27-slide investor deck | Claims "13 specialized scientific agents" |
| 2026-08-02 08:48 | **14c7a3a** | **Fibrate campaign — executed by Hermes** | Synthera never invoked |
| 2026-08-02 08:53 | 9235402 | SYN-AGENT-EXECUTION-BOUNDARY-AUDIT-001 | First discovery: agents not wired |
| 2026-08-02 | 9db2607 | SYN-A2A-PIPELINE-SEPARATION-AUDIT-001 | Second audit: A2A not causal |

## Root cause analysis

The problem originated from **architecture sequencing failure**:

1. Agents were created as demonstration stubs (5d135a4) with the documented intent to wire them later (`# Production: calls data_plane.X`)
2. Agent Card was immediately expanded to reflect the stubs as production capabilities (2f70c85)
3. Business materials were generated that cited "13 scientific agents" as a production achievement (389f0ec, 82ae0cb)
4. The wiring phase was deferred (never committed)
5. The fibrate campaign was launched with the assumption the full system was operational

**Primary cause:** Premature interface exposure — Agent Card + business materials promoted stubs to production before wiring was complete.

**Contributing causes:**
- Missing integration phase in development plan
- Tests proved structure, not capability
- No gate preventing A2A skill exposure for unwired agents
- Hermes tool chain bypassed Synthera entirely (separate issue)
