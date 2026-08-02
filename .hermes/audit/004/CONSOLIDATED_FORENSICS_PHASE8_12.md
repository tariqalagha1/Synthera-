# Consolidated Forensic Reports — AUDIT-004 Phases 8-12

## Phase 8: Prior Mission Discovery Behavior

**Does Synthera search for prior missions before starting new?**
**NO.** `run_mission_durable()` always creates a new mission_id. It never queries existing RuntimeStore for similar prior missions. There is no "did we already study this?" check. There is no prior-evidence reuse logic.

**Does Hermes search for prior missions?**
**NO.** Hermes has no tool to query Synthera's RuntimeStore. Hermes cannot know what missions ran before. The fibrate campaign prompt did not ask Hermes to check for prior work.

**Answer to all sub-questions:** NO. The system never discovers, notifies, reuses, or asks about prior missions. Every request is treated as completely new.

## Phase 9: User-Consent Forensics

**Current behavior: DEFAULT_FRESH**

No consent contract exists for:
- Reusing previous evidence → **never happens**
- Reusing previous queries → **never happens**
- Clearing workspace → **no clear operation exists**
- Deleting previous data → **no delete API exists**
- Archiving missions → **no archive API exists**
- Overwriting reports → **each mission gets unique DB path**

Every `run_mission_durable()` creates a new isolated mission. This is the CORRECT default behavior — but it's also the ONLY behavior. No reuse pathway exists.

## Phase 10: Fresh-Start Semantics

"Start fresh" currently means:
1. Create new mission_id
2. Create new temporary DB (or specified DB)
3. Run LangGraph workflow from INTAKE
4. No prior state query
5. No prior evidence reuse
6. No cleanup of prior data (accidental — nothing is cleaned)

**Important:** Fresh start does NOT delete anything. Prior test DBs in /tmp persist indefinitely. The fibrate campaign files in .hermes/fibrate/ remain. There is no cleanup mechanism at all — not because data is preserved intentionally, but because no cleanup code exists.

**Non-destructive:** Creating a new mission does not affect prior missions.

## Phase 11: Data-Clear Impact Analysis

| Action | Objects affected | Record count | Reversibility | Risk |
|---|---|---|---|---|
| Clear /tmp/syn_*.db | Test mission databases | ~17 DBs, ~100 records | Irreversible (temp data) | LOW — test data only |
| Clear .hermes/fibrate/ | Hermes-generated campaign files | 5 files | Irreversible | LOW — ORIGIN_UNVERIFIED |
| Clear .hermes/audit/ | Audit reports | 34+ files | Irreversible | HIGH — audit trail |
| Clear agent source | implementations.py hardcoded values | 12 functions | Reversible (git revert) | HIGH — breaks tests |
| Clear RuntimeStore | Mission history + evidence | All | Irreversible | CRITICAL — audit chain |

## Phase 12: Destructive Confirmation Audit

**No destructive action currently requires confirmation** because:
1. No delete API exists
2. No clear-workspace command exists
3. No archive function exists
4. DB cleanup happens via temp file deletion (automatic, silent)

The only "destructive" operation possible is `rm /tmp/syn_*.db` — which requires shell access and is not part of the Synthera API.

**Future requirement:** Any destructive action (delete evidence, clear reports, archive missions) must require explicit user confirmation at two levels:
- Level 1: "I want to clear my workspace"
- Level 2: "I confirm deletion of [N] records across [M] missions, including [audit trail / evidence / reports]. This cannot be undone."

Currently: NO CONFIRMATION EXISTS — because no destructive API exists.
