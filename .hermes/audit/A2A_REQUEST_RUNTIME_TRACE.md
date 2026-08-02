# A2A Request Runtime Trace — SYN-A2A-PIPELINE-SEPARATION-AUDIT-001

## Diagnostic Mission: SYN-A2A-DIAG-001

### Test: A2A request path through dispatch_to_agent()

```
1. Call: dispatch_to_agent('literature_analysis', 'Metformin', 'Diabetes')
     ↓
2. Check: skill_id in ("therapeutic_repurposing", "dossier_generation")? → NO
     ↓
3. Lookup: A2A_SKILL_TO_AGENT['literature_analysis'] → "l3.scientific.literature.literature.alexei.v1"
     ↓
4. Import: from synthera.enterprise.scientific_agents import SCIENTIFIC_AGENTS
     ↓
5. Get: SCIENTIFIC_AGENTS.get("l3.scientific.literature.literature.alexei.v1") → LiteratureAnalysisAgent instance
     ↓
6. Call: agent.analyze("Metformin", "Diabetes")
     ↓
7. Inside analyze():
   - Construct DrugDiseaseLinkPayload with HARDCODED values:
     association_type="direct"
     effect_size="HR 0.72 (95% CI 0.58–0.89)"  ← FABRICATED
     study_count=47                               ← FABRICATED
     publication_pmids=["38001234", "38001567", "38001890"]  ← FABRICATED
   - Returns ScientificFinding
     ↓
8. Return: finding.to_dict() → plain dict
```

### What DID NOT happen:
- ❌ No mission_id created
- ❌ No workflow_id created
- ❌ No run_mission_durable() called
- ❌ No RuntimeStore insert
- ❌ No audit event recorded
- ❌ No governance gate evaluated
- ❌ No lifecycle fencer transition
- ❌ No evidence persisted
- ❌ No network call to PubMed/Europe PMC
- ❌ No data_plane engine called (despite comment claiming it would)
- ❌ No retrieval adapter invoked
- ❌ No content hash computed
- ❌ No provenance recorded

### Test: A2A request through A2ATaskBridge.submit()

```
1. Call: bridge.submit(task_id, drug, disease)
     ↓
2. Create: ExecutionContext(origin=A2A_AGENT, tenant_id=...)
     ↓
3. Call: svc.submit(MissionRequest(drug, disease, ...), ctx)
     ↓
4. MES._validate_context(ctx) → tenant verified ✓
     ↓
5. Create: mission_id = "SYN-..." ✓
     ↓
6. Background thread: _execute_mission()
     ↓
7. Thread calls: from synthera.workflow import run_mission_durable  ✓
     ↓
8. Thread calls: run_mission_durable(drug, disease, db_path, ...)  ✓
     ↓
9. run_mission_durable:
   → RuntimeStore.insert_mission()  ✓
   → DurableCheckpointer  ✓
   → run_mission() → LangGraph workflow  ✓
   → node_intake → node_gate_and_promote → ... → node_publication  ✓
   → Persisted to SQLite  ✓
   → Returns result  ✓
     ↓
10. MES extracts artifacts from result  ✓
     ↓
11. Mission status: COMPLETED  ✓
```

### Divergence point

The two paths diverge at the very first step:
- **A2ATaskBridge** → MES → run_mission_durable → workflow → CANONICAL
- **dispatch_to_agent** → SCIENTIFIC_AGENTS → analyze() → HARDCODED BYPASS

dispatch_to_agent() is never called by any A2A HTTP handler. No HTTP server is implemented — the `A2AServer.start()` method doesn't exist in current code.

### Verdict

A2ATaskBridge is correct. dispatch_to_agent is orphan dead code that, if ever wired, would bypass governance.
