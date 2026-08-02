# A2A Transport vs Execution Contract — SYN-A2A-PIPELINE-SEPARATION-AUDIT-001

## Intended A2A Role (from commit messages and docs)

The A2A implementation was described as:
- "Transport layer into Synthera's canonical runtime"
- "Interoperability plane"
- "External agents discover and delegate tasks"
- "Both MCP and A2A route through the same governance infrastructure"

## Actual A2A Implementation

Two components exist:

### Component 1: A2ATaskBridge (TRANSPORT — CORRECT)
```
External A2A client → A2ATaskBridge.submit()
  → MissionExecutionService.submit()
  → run_mission_durable()
  → canonical workflow
  → canonical output
```
This is a **transport adapter** — it correctly routes A2A protocol messages into the canonical runtime.

### Component 2: dispatch_to_agent() (EXECUTION BYPASS — INCORRECT)
```
External skill request → dispatch_to_agent('literature_analysis', drug, disease)
  → SCIENTIFIC_AGENTS.get(agent_id)
  → agent.analyze(drug, disease)  ← hardcoded, no governance
  → return dict
```
This is an **execution system** — it performs scientific work independently of the canonical runtime.

## The 13 skills in the Agent Card

```
Coarse skills (2 of 4 correct):
  therapeutic_repurposing → A2ATaskBridge → MES → run_mission_durable()  ✓
  dossier_generation → returns None → requires full pipeline               ✓

Fine-grained skills (13 of 13 INCORRECT):
  literature_analysis → dispatch_to_agent() → hardcoded stub  ✗
  mechanism_analysis → dispatch_to_agent() → hardcoded stub   ✗
  ... (all 13 follow same pattern)                             ✗
```

## Target architecture (PREFERRED)

```
External client
  → A2A transport protocol
  → A2ATaskBridge (Synthera request adapter)
  → MissionExecutionService.submit()
  → run_mission_durable() ← CANONICAL BOUNDARY
  → LangGraph workflow
    → node_discovery_literature → _acquire_literature() → LiteraturePipeline → PubMed/Europe PMC
    → node_discovery_mechanism → MechanismPipeline → data_plane engines
    → ...
    → node_synthesis → SynthesisEngine
    → node_publication → stakeholder packages
  → RuntimeStore persistence
  → Governed artifacts
  → A2A response with provenance
```

A2A MUST NOT own:
- Scientific planning
- Retrieval execution
- Scientific reasoning
- Lifecycle management
- Governance enforcement
- Evidence persistence
- Final scientific conclusions

## Current violation

dispatch_to_agent() violates ALL of these. It:
- Plans: maps skill_id → agent by hardcoded dict
- Retrieves: fabricates data in analyze()
- Reasons: hardcoded payload construction
- Has no lifecycle, governance, persistence, or provenance

## Verdict

A2A is **partially correct**: A2ATaskBridge is a valid transport adapter. But dispatch_to_agent() and the 13 fine-grained skills in the Agent Card represent a **parallel execution system** that, if wired, would bypass the canonical runtime entirely. Currently it's dead code — but the Agent Card advertises capabilities that don't exist.

**Classification: TRANSPORT_WITH_EXECUTION_OVERREACH**
