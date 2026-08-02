# Canonical Workflow Node Reality Audit — AUDIT-002 Phase 6

## Summary

workflow.py performs ALL scientific work currently attributed to agents. Agents are a completely separate, disconnected layer.

## Node classification

| Node | Real work? | Retrieval? | Persistence? | Classification |
|---|---|---|---|---|
| node_intake | YES — validates inputs | NO | NO | REAL_PRODUCTION_EXECUTION |
| node_gate_and_promote | YES — StageRouter + GateEvaluator | NO | YES (RuntimeStore) | REAL_PRODUCTION_EXECUTION |
| node_normalization | YES — normalizes input | NO | NO | SIMPLE_TRANSFORM |
| node_discovery_tdc | YES — calls TDCAdapter | NO | NO | REAL_PRODUCTION_EXECUTION |
| node_discovery_txgnn | YES — calls TxGNNAdapter | NO | NO | REAL_PRODUCTION_EXECUTION |
| node_discovery_deepchem | YES — calls DeepChemAdapter | NO | NO | REAL_PRODUCTION_EXECUTION |
| node_discovery_literature | YES — _acquire_literature → LiteraturePipeline | YES (pipeline) | YES (_persist_evidence) | REAL_RETRIEVAL_ONLY |
| node_discovery_ethnomedicine | YES — _acquire_ethnomedicine → EthnomedicinePipeline | YES (pipeline) | YES | REAL_RETRIEVAL_ONLY |
| node_discovery_rwe | YES — _acquire_rwe → RWEPipeline | YES | YES | REAL_RETRIEVAL_ONLY |
| node_discovery_serendipity | YES — _acquire_serendipity → SerendipityPipeline | YES | YES | REAL_RETRIEVAL_ONLY |
| node_discovery_omics | YES — _acquire_omics → OmicsPipeline | YES | YES | REAL_RETRIEVAL_ONLY |
| node_discovery_mechanism | YES — MechanismPipeline | NO (processes not retrieves) | YES | REAL_PERSISTENCE_ONLY |
| node_discovery_translational | YES — TranslationalPipeline | NO | YES | REAL_PERSISTENCE_ONLY |
| node_aggregation | YES | NO | NO | SIMPLE_TRANSFORM |
| node_synthesis | YES — SynthesisEngine | NO | NO | REAL_PRODUCTION_EXECUTION |
| node_ranking | YES — ranking logic | NO | NO | REAL_PRODUCTION_EXECUTION |
| node_portfolio | YES — PortfolioPipeline | NO | NO | REAL_PRODUCTION_EXECUTION |
| node_human_review | YES | NO | NO | REAL_PRODUCTION_EXECUTION |
| node_publication | YES — stakeholder packages | NO | NO | REAL_PRODUCTION_EXECUTION |
| node_post_market | YES — PostMarketPipeline | NO | NO | REAL_PRODUCTION_EXECUTION |

## Platform execution model

Synthera currently executes as:
- **Workflow functions acting as scientific processing units** — each node is a function in the LangGraph state machine
- **Centralized service execution** — data_plane pipelines are called by workflow nodes, not agents
- **Named nodes without independent agency** — nodes are deterministic functions, not autonomous agents

There are ZERO "real agents" in the current production runtime. The platform's scientific execution model is:
```
run_mission_durable() → LangGraph nodes → data_plane pipelines
```

## Agents vs Workflow comparison

| Property | Agent layer | Workflow layer |
|---|---|---|
| Invoked in production | NO | YES |
| Produces scientific output | YES (hardcoded) | YES (computed) |
| Network calls | NO | YES (literature, live_adapters) |
| Persists evidence | NO | YES (_persist_evidence) |
| Governance | NO | YES (StageRouter, GateEvaluator) |
| Audit trail | NO | YES (AuditService) |
| Tested as integrated | NO | YES |
| Input-dependent | NO (static) | YES |
