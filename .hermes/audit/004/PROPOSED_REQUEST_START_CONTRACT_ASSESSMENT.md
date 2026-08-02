# Proposed Request-Start Contract Assessment — AUDIT-004 Phase 13

## Proposed contract review

The proposed 8-point contract is assessed below:

| # | Requirement | Assessment | Rationale |
|---|---|---|---|
| 1 | Detect prior relevant data | REQUIRED | Prevents duplicate work; enables evidence reuse |
| 2 | Start fresh if no prior data | REQUIRED (current behavior) | Already implemented |
| 3 | Present options if prior data exists | REQUIRED | User must control reuse vs fresh |
| 4 | Show prior mission details | REQUIRED | Informed consent requires visibility |
| 5 | Require explicit reuse confirmation | REQUIRED | Prevents silent contamination |
| 6 | Never reuse ORIGIN_UNVERIFIED/stub/Hermes data | REQUIRED | Critical safety boundary |
| 7 | Fresh start must not silently delete history | REQUIRED | Audit preservation |
| 8 | Deletion requires separate confirmation | REQUIRED | Standard safety practice |

## Architecture blockers

| Blocker | Status |
|---|---|
| No prior-mission discovery API | BLOCKING — must be built |
| No reuse consent framework | BLOCKING — no UX for this |
| Agents are source-code contaminated | BLOCKING — agents return Metformin data for any drug |
| Hermes cannot query Synthera | BLOCKING — no integration tool |
| Fibrate artifacts are ORIGIN_UNVERIFIED | Must be quarantined before reuse |
| Only single tenant | Simplify — multi-tenant not needed yet |

## Classification

**REQUIRED with 3 blocking prerequisites:**
1. Build prior-mission discovery API
2. Build reuse consent framework  
3. Replace hardcoded agent data with live retrieval (or remove agents from production path)

The contract is the RIGHT design but cannot be implemented until agents produce real data and a discovery API exists.
