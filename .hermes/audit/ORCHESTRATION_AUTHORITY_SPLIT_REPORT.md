# Orchestration Authority Split Report — SYN-A2A-PIPELINE-SEPARATION-AUDIT-001

## Orchestrator/Dispatcher inventory

| Orchestrator | Input | Task Model | Agent Selection | Relationship to run_mission_durable | Production Authority |
|---|---|---|---|---|---|
| LangGraph StateGraph (workflow.py) | WorkflowState via run_mission_durable() | LangGraph nodes + edges | N/A — stages, not agents | IS run_mission_durable | SOLE PRODUCTION ORCHESTRATOR |
| StageRouter (control_plane/services.py) | LifecycleStage → GateResult | RouteDecision | N/A — lifecycle routing | Called BY workflow.py | SUBSYSTEM (lifecycle only) |
| MissionExecutionService | MissionRequest via submit() | Background thread → run_mission_durable | N/A — delegates to workflow | WRAPS run_mission_durable | TRANSPORT ADAPTER |
| A2ATaskBridge | A2A task → submit() | MissionRequest → MES.submit() | N/A — full pipeline | DELEGATES to MES → run_mission_durable | TRANSPORT ADAPTER |
| dispatch_to_agent() | skill_id + drug + disease | agent.analyze() → dict | Hardcoded A2A_SKILL_TO_AGENT map | NEVER calls it | ORPHAN DEAD CODE |
| Hermes delegate_task | Natural language prompt | Sub-agent process | Hermes agent delegation | NEVER calls it | HERMES (NOT SYNTHERA) |
| PolicyRouter (routing/router.py) | CapabilityDomain + TrustTier | RouteDecision (LOCAL_DOMAIN/MCP_TOOL/A2A_AGENT) | Typed rules (6) | Used for external capability routing | CAPABILITY ROUTING (not workflow orchestration) |
| BoundedCascadeEngine | Agent cascade budget | Cascade execution with depth/budget limits | Registered agents in cascade | Cascades within workflow context | SUBSYSTEM (for specialist pipeline) |
| MCP tool router | MCP tool invocation | Route to NativeTool | Static tool mapping | Routes through MES for scientific | TRANSPORT ADAPTER |

## Verdict: ONE ORCHESTRATOR, MULTIPLE ADAPTERS, ONE ORPHAN

Synthera has **one canonical orchestrator**: the LangGraph StateGraph in workflow.py, invoked through run_mission_durable(). 

MissionExecutionService and A2ATaskBridge are **transport adapters** — they accept requests in different protocols but route to the same orchestrator.

dispatch_to_agent() is an **orphan** — it exists but no request path reaches it. If wired, it would create a **competing orchestrator** that bypasses governance.

Hermes delegate_task and terminal+curl are **external tools** — not Synthera orchestrators at all. They should never receive scientific tasks.

The risk is not that Synthera has multiple orchestrators (it doesn't). The risk is that Hermes's own tool ecosystem (delegate_task, terminal, web_search) can be mistaken for Synthera's runtime.
