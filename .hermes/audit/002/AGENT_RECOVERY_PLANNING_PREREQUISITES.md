# Agent Recovery-Planning Prerequisites — AUDIT-002 Phase 19

## Resolved questions (ready for planning)

| # | Question | Status | Resolution |
|---|---|---|---|
| 1 | Are agents stubs? | RESOLVED | Yes — 13/13 are hardcoded |
| 2 | Does workflow already do the work? | RESOLVED | Yes — 8/13 domains covered by workflow nodes |
| 3 | Is dispatch_to_agent dead code? | RESOLVED | Yes — no caller exists |
| 4 | Should dispatch_to_agent be retired? | RESOLVED | Yes — it's a governance bypass |
| 5 | Does Hermes have a Synthera invocation path? | RESOLVED | No — library-only, needs tool creation |
| 6 | Were agents intended as stubs? | RESOLVED | Partially — stubs with intent to wire later |
| 7 | Is A2A transport correct? | RESOLVED | Yes — A2ATaskBridge routes correctly |

## Unresolved questions (blocking recovery)

| # | Question | Status | Why blocking |
|---|---|---|---|
| 1 | Should agents remain 13 separate actors? | UNRESOLVED — BLOCKING | Determines scope of wiring work |
| 2 | Should workflow nodes become the agents? | UNRESOLVED — BLOCKING | Model B vs Model D architecture decision |
| 3 | Should data_plane engines be invoked by agents or workflow services? | UNRESOLVED — BLOCKING | Determines wiring pattern |
| 4 | Should the Agent Card expose one mission skill or 13 scientific skills? | UNRESOLVED — BLOCKING | A2A conformance + investor communication |
| 5 | Which agent is suitable for the first vertical slice? | UNRESOLVED — BLOCKING | Determines recovery wave 1 scope |
| 6 | What are the acceptable LLM cost/latency budgets per mission? | UNRESOLVED — BLOCKING | Determines Model A vs D vs E |

## Non-blocking unresolved questions

| # | Question | Status |
|---|---|---|
| 7 | Should existing workflow nodes be renamed to agent identities? | UNRESOLVED — NONBLOCKING |
| 8 | Should the agent identity naming convention change? | UNRESOLVED — NONBLOCKING |
| 9 | Should TDTE governance apply to agents or remain workflow-level? | UNRESOLVED — NONBLOCKING |

## Immediate claim suspensions required

Before any repair begins, these claims must be suspended in all materials:
1. ~~"13 scientific agents implemented"~~ → "13 scientific agent interfaces available (implementation pending)"
2. ~~"17 A2A skills"~~ → "4 A2A mission skills (13 domain skills under development)"
3. ~~"83 agents total"~~ → "83 registered agent identities (execution status varies)"
4. ~~"Parallel agent execution"~~ → Remove until multi-agent runtime proven
5. ~~Investor deck agent-specific claims~~ → Tone down to "modular pipeline architecture"

## First vertical slice candidate

Literature domain is the strongest candidate:
- workflow.py already has node_discovery_literature
- data_plane.literature has network calls (can do live retrieval)
- data_plane.live_adapters has HTTP methods
- LiteratureAnalysisAgent is the most complete stub
- Literature is the most concrete, measurable domain
- Verifiable output: real PMIDs, real DOIs, real effect sizes

A successful literature agent wiring would prove the pattern for all other agents.
