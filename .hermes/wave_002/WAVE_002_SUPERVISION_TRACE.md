# WAVE_002_SUPERVISION_TRACE.md

## Supervision Trace — Wave 002

### Ruth (L1 Supervisor) Duties

| Duty | Implementation |
|---|---|
| Dispatch each task | dispatch_to_specialist() with capability_id routing |
| Validate every artifact | accept_artifact() — checks ORIGIN_UNVERIFIED, hardcoded, EVIDENCE_UNLINKED |
| Reject cross-mission | validate_mission_scope() on every artifact |
| Reject missing evidence | EVIDENCE_UNLINKED → rejected unless insufficient_evidence type |
| Preserve insufficient evidence | accept_artifact() accepts PARTIAL status for insufficient_evidence |
| Stop dependent execution | L2 Manager's execute_scientific_chain() blocks when upstream artifact is None |
| Escalate blocked work | Manager records BLOCK decision in ManagementDecision log |

### Soren (L2 Manager) Duties

| Duty | Implementation |
|---|---|
| Track complete chain | execute_scientific_chain() returns domains_completed + domains_failed |
| Receive Ruth's result | delegate_to_supervisor() returns artifact |
| Return validated chain | _build_chain_summary() aggregates 4 artifacts |
| Never fabricate | Manager has no scientific analysis code |

### Supervision Trace (Mission A: Metformin + T2D)

```
[Audit] Ruth: specialist_unavailable → (none, all registered)
[Audit] Ruth: task_routing_invalid → (none, all valid)
[Decisions] Soren: 4 × "complete" decisions
[Audit] Ruth: 4 × artifact_validated
[Result] Chain complete: True, 4 domains completed
```

### Supervision Trace (Mission C: UnknownCompoundXYZ)

```
Literature: INSUFFICIENT_EVIDENCE → artifact_type="insufficient_evidence"
Mechanism: INSUFFICIENT_EVIDENCE → artifact_type="insufficient_evidence"
Target: INSUFFICIENT_EVIDENCE → artifact_type="insufficient_evidence"
Pathway: INSUFFICIENT_EVIDENCE → artifact_type="insufficient_evidence"
Chain: complete (all domains returned honest insufficient_evidence)
```

### Contamination Detection

Enhanced detection markers (Wave 002):
- `38001234`, `38001567`, `38001890` (hardcoded PMIDs)
- `Galega officinalis`, `galegine`
- `AMPK-mTOR-SIRT1` (Ming's old template)
- `AMPK α2` (Lucia's old fixed target)

**Verdict:** SUPERVISION_CHAIN_OPERATIONAL
