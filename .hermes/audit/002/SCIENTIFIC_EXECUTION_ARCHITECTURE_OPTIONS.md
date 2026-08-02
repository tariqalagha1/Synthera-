# Scientific Execution Architecture Options — AUDIT-002 Phase 13

## MODELS COMPARED

### Model A: Thirteen genuine autonomous agents
Independent agents with own context, tools, retrieval, reasoning.
- Scientific rigor: HIGH (independent verification) 
- Provenance: CLEAR (per-agent)
- Reproducibility: MODERATE (agent non-determinism)
- Failure isolation: EXCELLENT
- Cost: HIGH (13x LLM calls)
- Latency: HIGH (sequential or parallel)
- Complexity: HIGH
- Risk of fabricated outputs: HIGH (LLM hallucination without grounding)

### Model B: Thirteen workflow nodes with typed scientific roles
Workflow functions acting as domain-specific processing steps.
- Scientific rigor: MODERATE (deterministic, auditable)
- Provenance: CLEAR (workflow node chain)
- Reproducibility: HIGH (deterministic)
- Failure isolation: MODERATE (in-process calls)
- Cost: LOW (no extra LLM calls)
- Latency: LOW
- Complexity: LOW (current architecture)
- Risk of fabricated outputs: LOW (pipeline-driven)

### Model C: Central workflow with specialized scientific services
Single LangGraph workflow calling service classes (like current data_plane pipelines).
- Essentially the CURRENT architecture
- Scientific rigor: MODERATE
- Provenance: CLEAR
- Risk of fabricated outputs: LOW
- **THIS IS WHAT SYTHERA ALREADY HAS**

### Model D: Hybrid — small number of orchestrated agents + deterministic services
2-3 LLM agents for planning/synthesis + deterministic retrieval pipelines.
- Scientific rigor: HIGH (human-grade reasoning + deterministic retrieval)
- Cost: MODERATE (2-3x LLM calls)
- Risk: MODERATE

### Model E: One synthesis agent over verified domain evidence
Single LLM agent consuming verified pipeline evidence, producing recommendations.
- Scientific rigor: MODERATE
- Cost: LOW (1x LLM call)
- Risk of fabricated outputs: MODERATE (single-agent, needs strong grounding)

## Comparison matrix

| Criterion | Model A (13 agents) | Model B (13 nodes) | Model C (current) | Model D (hybrid) | Model E (1 agent) |
|---|---|---|---|---|---|
| Scientific rigor | HIGH | MODERATE | MODERATE | HIGH | MODERATE |
| Provenance | CLEAR | CLEAR | CLEAR | CLEAR | MIXED |
| Reproducibility | LOW | HIGH | HIGH | MODERATE | LOW |
| Failure isolation | HIGH | MODERATE | MODERATE | HIGH | LOW |
| Governance | COMPLEX | SIMPLE | SIMPLE | MODERATE | SIMPLE |
| Cost | VERY HIGH | LOW | LOW | MODERATE | LOW |
| Latency | HIGH | LOW | LOW | MODERATE | LOW |
| Complexity | VERY HIGH | LOW | LOW | MODERATE | LOW |
| A2A compatibility | NATURAL | ADAPTER | ADAPTER | NATURAL | NATURAL |
| Risk of fabrication | HIGH | LOW | LOW | MODERATE | HIGH |

## Recommendation prerequisites

Evidence needed before choosing:
1. What problem do agents solve that current workflow doesn't?
2. Can current workflow nodes be labeled with agent identities without changing architecture?
3. Is multi-agent independence required by the scientific domain, or is it an architectural preference?
4. Would A2A consumers accept a single "submit_mission" endpoint vs 13 domain skills?
5. What is the budget for LLM calls per mission?

## Tentative assessment

**Model B or C appears most appropriate** for the current maturity level. The workflow already performs all 13 domains. Adding agent identities as labels on workflow nodes (Model B) would satisfy the Agent Card without the risk of LLM fabrication. Model D (hybrid) is the aspirational target — but only after deterministic retrieval is proven and governance hardened.
