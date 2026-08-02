# FOUR_AGENT_A2A_DATAFLOW_REPORT.md

## Inter-Agent Artifact Chain

### Architecture

```
Alexei LiteratureArtifact
    ↓ (artifact_id in task.input_artifact_ids)
Klaus MechanismArtifact
    ↓
Lucia DrugTargetArtifact
    ↓
Ming PathwayArtifact
    ↓
Canonical Synthesis
```

### Enforced via `L2ScientificManager.DOMAIN_INPUTS`

```python
DOMAIN_INPUTS = {
    "literature_analysis": [],                                          # No upstream
    "mechanism_analysis": ["literature_analysis"],                      # Needs Alexei
    "target_identification": ["literature_analysis", "mechanism_analysis"],  # Needs Alexei + Klaus
    "pathway_mapping": ["mechanism_analysis", "target_identification"],      # Needs Klaus + Lucia
}
```

### Chain Execution (execute_scientific_chain)

1. For each domain, collect input_artifact_ids from upstream completed domains
2. If required upstream artifact is None → block execution, record BLOCK decision
3. Delegate to Ruth with input_artifact_ids in task
4. Ruth validates cross-mission scope and hardcoded contamination
5. Artifact returned through InternalA2AArtifact envelope

### Transfer Guarantees

| Property | Enforcement |
|---|---|
| mission_id | Every artifact.scope validated by Ruth |
| workflow_id | Set in task at creation |
| task_id | InternalA2ATask.task_id |
| parent_task_id | InternalA2ATask.parent_task_id |
| producing_agent_id | artifact.agent_id |
| consuming_agent_id | task.recipient_agent_id → next agent's agent_id |
| input_artifact_ids | task.input_artifact_ids = [upstream_artifact.artifact_id, ...] |
| content_hash | artifact.compute_hash() on creation |
| audit events | Ruth._audit_event() on every accept/reject |

### Block on Upstream Failure

```
Literature ✓ → Mechanism ✓ → Target ✓ → Pathway ✓ → Chain COMPLETE
Literature ✓ → Mechanism ✗ → Target BLOCKED → Pathway BLOCKED
Literature ✓ → Mechanism ✓ → Target ✗ → Pathway BLOCKED
```

### Direct Agent-to-Agent Calls Prohibited

All communication is through:
1. `L2ScientificManager.execute_scientific_chain()` → delegates to Ruth
2. `RuthScientificSupervisor.dispatch_to_specialist()` → creates InternalA2ATask
3. `Specialist.execute(task, drug, disease)` → returns InternalA2AArtifact

No Python import-and-call pattern. A2A contracts only.

**Verdict:** INTER_AGENT_ARTIFACT_FLOW_ENFORCED
