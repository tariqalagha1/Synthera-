# L0_L6_STRUCTURE_RECONCILIATION.md
## SYN-ALL-AGENT-FUNCTIONAL-SCREENING-001

### Expected Baseline vs Actual

| Layer | Expected | Bootstrap | A2A Internal | Total Actual | Delta |
|---|---|---|---|---|---|
| L0 Governance | 4 | 4 | 0 | 4 | 0 |
| L1 Supervision | 20 | 20 | 1 (Ruth runtime) | 21 | +1 |
| L2 Planning | 7 | 7 | 1 (Soren manager) | 8 | +1 |
| L3 Execution | 12 | 25 | 13 (scientific) | 38 | +26 |
| L4 Validation | 10 | 10 | 0 | 10 | 0 |
| L5 Persistence | 9 | 9 | 0 | 9 | 0 |
| L6 Observation | 8 | 8 | 0 | 8 | 0 |
| **Total** | **70** | **83** | **15** | **98** | **+28** |

### Delta Explanation

- **83 bootstrap** includes the original 70 + mining specialists (9 with impl_refs) + scientific adapters + MCP tools registered as agents
- **15 A2A internal** = Soren (L2 manager), Ruth (L1 supervisor runtime), 13 scientific specialists
- **98 total** — the 84 figure from earlier audits counted 83 bootstrap + 1 (Ruth becoming runtime). Since Waves 001-004, Soren and 13 scientists were added.

### Soren Identity Conflict: RESOLVED

**Two distinct identities with same human name:**

| agent_id | Display Name | Layer | Source |
|---|---|---|---|
| l5.recovery.circuit.circuit.soren.v1 | Soren — Circuit Breaking | L5 | bootstrap |
| l2.scientific.management.coordination.soren.v1 | Soren — Scientific Coordination Manager | L2 | a2a_internal |

**Verdict: TWO UNIQUE IDENTITIES — naming collision, not conflict.** Different agent_ids, layers, domains, and runtime implementations. No duplicate canonical names.

### Missing L5/L6 Runtime Implementations

All 9 L5 and 8 L6 identities exist in bootstrap but are **METADATA_ONLY** — no runtime implementation_ref set. These are the legacy supervision module identities that were defined as placeholders.

### Additional L3 Identities

The original claimed "12 L3 execution agents" was understated. The bootstrap contains 25 L3 identities including 9 mining specialists (with runtime impls), engine adapters, MCP tools, and scientific stubs. The 13 A2A scientific agents bring it to 38.
