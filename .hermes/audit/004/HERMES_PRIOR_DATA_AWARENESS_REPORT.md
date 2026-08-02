# Hermes Prior Data Awareness Report — AUDIT-004 Phase 14

## What Hermes can access

| Capability | Yes/No | Why |
|---|---|---|
| Prior mission list | NO | No tool to query RuntimeStore |
| Mission status | NO | No API endpoint |
| Mission origin (Synthera vs Hermes) | NO | No metadata in Hermes files |
| Scientific artifact origin | NO | Files lack provenance fields |
| Agent execution history | NO | No access to RuntimeStore |
| Data certification status | NO | Cert badges are local files |
| Invalidated campaigns | NO | No invalidation system exists |
| Saved evidence | NO | No RuntimeStore query tool |
| Cache status | NO | No cache exists |
| User reuse preferences | NO | No preference system |

## Can Hermes ask Synthera "does prior data exist?"

**NO.** Synthera has no API, no CLI, no running server. The only invocation path is `from synthera.workflow import run_mission_durable` — which requires Python import. Hermes can `python3 -c "..."` but this would run a full mission, not query prior data.

## Can Hermes distinguish evidence types?

**NO.** Hermes cannot distinguish:
- Valid Synthera evidence (has mission_id, workflow_id, audit hash)
- Hermes-generated evidence (has none of these)
- Stub output (has agent_id but nothing else)
- Test fixture (in test directories)
- Invalidated campaign (no invalidation system)
- Certified production artifact (no certification query API)

## The fibrate campaign specifically

Hermes wrote 12 files to the project directory. Hermes cannot look at those files and know they were Hermes-generated vs Synthera-generated because:
1. The files lack structured provenance
2. No RuntimeStore records exist for them
3. Hermes has no tool to compare against canonical evidence

## Required tooling

A "prior data awareness" tool would need to:
1. Query RuntimeStore for missions matching drug+disease
2. Return mission_id, workflow_id, status, evidence count, certification status
3. Flag ORIGIN_UNVERIFIED artifacts
4. Present to user for reuse decision

**Currently: NOT POSSIBLE. Hermes is completely blind to Synthera's state.**
