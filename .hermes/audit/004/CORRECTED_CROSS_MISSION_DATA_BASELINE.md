# Corrected Cross-Mission Data Baseline — AUDIT-004 Final

## Factual baseline

| Question | Answer |
|---|---|
| How many agents contain Metformin-specific code? | **13/13** — plus mechanism.py + commercial_types.py |
| How many agents retain mutable state? | **0/13** — all STATELESS |
| How many stores contain previous mission data? | **17** test DBs in /tmp + 1 audit DB (60 real evidence records) |
| Are new missions isolated? | **YES** — unique mission_id, separate DB path |
| Are caches mission-safe? | **YES** — no cache exists |
| Is previous data silently reused? | **NO** — no reuse mechanism |
| Does Hermes detect prior missions? | **NO** — no Synthera query tool |
| Is user consent obtained? | **NO** — no consent framework |
| Does fresh start delete anything? | **NO** — creates new, leaves old |
| Does deletion require confirmation? | **NO** — no delete API |
| Are invalid artifacts reusable? | **YES** — Hermes can read/reuse ORIGIN_UNVERIFIED files |
| Is cross-tenant contamination possible? | **NO** — single tenant, but schema supports tenant isolation |

## Honest capability statement

Synthera's persistence layer is **correctly isolated**. Every mission gets its own mission_id, separate DB, and WHERE clause enforcement. Cross-mission state leakage is not the problem.

The problem is that **the scientific content is source-code contaminated**. New missions with fresh databases still receive Metformin-specific data if they call any of the 13 agents or the mechanism default path. This is not fixable by "starting fresh" or "clearing state" — it requires source code changes.

## Corrected contamination posture

```
NOT: "data from previous missions leaks into new missions"
BUT:  "the code itself contains Metformin data that is returned for any input"

NOT: "clear the database to start fresh"
BUT:  "the database is already clean — the source code is contaminated"

NOT: "cross-mission state contamination"
BUT:  "hardcoded data in agent and pipeline source code"
```
