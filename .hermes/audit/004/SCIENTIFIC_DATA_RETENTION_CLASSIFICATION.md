# Scientific Data Retention Classification — AUDIT-004 Phase 17

## Classification framework

| Record type | Classification | Rationale |
|---|---|---|
| audit_journal | MUST_PRESERVE_FOR_AUDIT | Hash-chained audit trail — deleting breaks chain |
| evidence_records (with mission_id, content_hash) | MUST_PRESERVE_FOR_REPRODUCIBILITY | Scientific reproducibility requires evidence |
| missions table | MUST_PRESERVE_FOR_AUDIT | Mission history = audit record |
| checkpoints | MAY_ARCHIVE | Large blobs; reproducible from workflow re-run |
| committee_votes | MUST_PRESERVE_FOR_AUDIT | Governance decisions |
| reports | MAY_ARCHIVE | Generated artifacts; reproducible |
| /tmp/syn_*.db (test DBs) | TEMPORARY_AND_SAFE_TO_CLEAR | Test data with no long-term value |
| .hermes/fibrate/ | MAY_DELETE_WITH_CONFIRMATION | ORIGIN_UNVERIFIED, but user may want to review |
| .hermes/audit/ | MUST_PRESERVE_FOR_AUDIT | Audit reports are part of certification trail |
| Agent source code (hardcoded data) | N/A (source code) | Not "data" — must be fixed, not deleted |
| SCIENTIFIC_AGENTS singleton | TEMPORARY_AND_SAFE_TO_CLEAR | In-memory, recreated on import |
| _runtime_store global | TEMPORARY_AND_SAFE_TO_CLEAR | Reset per mission call |

## Critical rule

Audit-chain records MUST NOT be deleted to "start fresh." A fresh mission creates new records alongside existing ones. The audit chain is append-only.

## Current enforcement

**NONE.** No retention policy is enforced because no delete API exists. All data is effectively permanent (or in /tmp, effectively temporary). But this is accidental — not by design.
