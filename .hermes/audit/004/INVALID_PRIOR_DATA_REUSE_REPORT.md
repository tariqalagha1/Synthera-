# Invalid Prior Data Reuse Report — AUDIT-004 Phase 15

## Test: Can the system reuse invalid data?

| Data type | Location | Can be reused by agent.analyze()? | Can be reused by workflow? | Can be read by Hermes? | Classification |
|---|---|---|---|---|---|
| Invalid fibrate artifacts | .hermes/fibrate/ | NO (never read) | NO (never read) | YES (read_file) — but NO provenance check | REUSED_WITHOUT_WARNING |
| Metformin stub payloads | implementations.py | YES (always returned) | NO (workflow doesn't call agents) | N/A | SILENTLY_REUSED (by design — hardcoded) |
| ORIGIN_UNVERIFIED reports | .hermes/fibrate/ | NO | NO | YES (read_file) | REUSED_WITHOUT_WARNING |
| Cross-mission evidence | /tmp/syn_*.db (other mission_id) | NO (WHERE clause blocks) | NO (WHERE clause blocks) | NO | REJECTED (by DB isolation) |
| Cross-tenant evidence | N/A (single tenant) | N/A | N/A | N/A | NOT_REACHABLE |
| Failed mission output | /tmp/syn_*.db | NO (different DB) | NO (different DB) | YES (if Hermes reads DB) | NOT_REACHABLE (by design) |
| Test fixture data | tests/ | NO | NO | YES (read_file) | REUSED_WITHOUT_WARNING |

## Key finding: Hermes can read and reuse invalid artifacts

Hermes' `read_file` tool can access:
- `.hermes/fibrate/` — ORIGIN_UNVERIFIED campaign data
- `/tmp/syn_*.db` — RuntimeStore databases (Hermes doesn't automatically read these but COULD)
- Agent source code — Hermes could read and present agent stubs as production data

The fibrate campaign demonstrated this: Hermes wrote 12 files, then subsequent sessions could read them back without knowing they were Hermes-generated, not Synthera-generated.

## Required guard

A `SCIENTIFIC_ARTIFACT_ORIGIN` marker must be embedded in every artifact:
- `origin: CANONICAL_SYNTHERA` → safe to reuse
- `origin: HERMES_GENERATED` → do not reuse for science
- `origin: AGENT_STUB` → do not reuse
- `origin: ORIGIN_UNVERIFIED` → do not reuse

Currently: NO SUCH MARKER EXISTS.
