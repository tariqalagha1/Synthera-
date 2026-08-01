"""
Synthera-2 A2A Orchestration Policy — MCP vs A2A vs local routing.
"""
from __future__ import annotations
from enum import Enum
from dataclasses import dataclass, field
from typing import Any

class ExecutionTarget(str, Enum):
    LOCAL = "local"; MCP_TOOL = "mcp_tool"; A2A_AGENT = "a2a_agent"; A2A_WITH_MCP = "a2a_with_mcp"

@dataclass
class RoutingDecision:
    target: ExecutionTarget = ExecutionTarget.LOCAL
    target_id: str = ""; reason: str = ""; confidence: float = 1.0
    estimated_cost: float = 0.0; requires_approval: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)

class OrchestrationPolicy:
    _AUTHORITATIVE_DOMAINS = {"drug_repurposing","drug discovery","therapeutic","repurposing","candidate_ranking","evidence_synthesis","causal_grading","scientific_review","stakeholder_output"}
    _MCP_SUITABLE_DOMAINS = {"literature_search","database_query","chemical_property","protein_structure","pathway_analysis","gene_expression","clinical_trials","pubchem","chembl","europepmc"}
    _A2A_SUITABLE_DOMAINS = {"specialized_analysis","multi_step_research","multi-step","external_validation","peer_review","domain_expert_review","regulatory_analysis","market_analysis","competitive_intel","competitive landscape","research analysis"}

    def __init__(self): self._routing_log: list[RoutingDecision] = []

    def route(self, requirement: str, context: dict[str, Any] | None = None,
              available_mcp_tools: list[str] | None = None,
              available_a2a_agents: list[str] | None = None) -> RoutingDecision:
        ctx = context or {}; mcp_tools = available_mcp_tools or []; a2a_agents = available_a2a_agents or []
        req_lower = requirement.lower()

        # Rule 1: Authoritative → LOCAL
        if self._is_authoritative(req_lower, ctx):
            d = RoutingDecision(target=ExecutionTarget.LOCAL, reason="Synthera-2 is authoritative for drug repurposing.", confidence=1.0)
            self._routing_log.append(d); return d

        # Rule 2: MCP match → MCP_TOOL
        if self._is_mcp_suitable(req_lower) and mcp_tools:
            best = self._find_best_match(req_lower, mcp_tools)
            if best:
                d = RoutingDecision(target=ExecutionTarget.MCP_TOOL, target_id=best, reason=f"MCP tool '{best}' match.", confidence=0.8)
                self._routing_log.append(d); return d

        # Rule 3: A2A match → A2A_AGENT / A2A_WITH_MCP
        if self._is_a2a_suitable(req_lower) and a2a_agents:
            best = self._find_best_match(req_lower, a2a_agents)
            if best:
                uses_mcp = ctx.get("agent_uses_mcp", {}).get(best, False)
                target = ExecutionTarget.A2A_WITH_MCP if uses_mcp else ExecutionTarget.A2A_AGENT
                d = RoutingDecision(target=target, target_id=best, reason=f"A2A agent '{best}' match." + (" (uses MCP)" if uses_mcp else ""), confidence=0.7, requires_approval=True)
                self._routing_log.append(d); return d

        # Rule 4: Fallback → LOCAL
        d = RoutingDecision(target=ExecutionTarget.LOCAL, reason="No specialized handler available. Synthera-2 handles directly.", confidence=0.5)
        self._routing_log.append(d); return d

    def _is_authoritative(self, req: str, ctx: dict) -> bool:
        for d in self._AUTHORITATIVE_DOMAINS:
            if d.replace("_"," ") in req or d in req: return True
        return bool(ctx.get("drug_name") and ctx.get("disease_name"))
    def _is_mcp_suitable(self, req: str) -> bool:
        return any(d.replace("_"," ") in req or d in req for d in self._MCP_SUITABLE_DOMAINS)
    def _is_a2a_suitable(self, req: str) -> bool:
        return any(d.replace("_"," ") in req or d in req for d in self._A2A_SUITABLE_DOMAINS)
    @staticmethod
    def _find_best_match(req: str, candidates: list[str]) -> str | None:
        """Find best matching candidate. If no word overlap but domain matches, return first candidate."""
        rw = set(req.lower().split()); best = None; bs = 0
        for c in candidates:
            cw = set(c.lower().replace("_"," ").replace("-"," ").split()); s = len(rw & cw)
            if s > bs: bs = s; best = c
        if best is None and candidates:
            return candidates[0]  # Fallback: return first candidate
        return best
    def get_routing_log(self): return list(self._routing_log)
    def clear_log(self): self._routing_log.clear()

    @staticmethod
    def assert_not_confused(a2a_agents: list[str], mcp_tools: list[str]):
        overlap = set(a2a_agents) & set(mcp_tools)
        if overlap: raise ValueError(f"CRITICAL: Agents registered as both A2A and MCP: {overlap}.")
    @staticmethod
    def validate_agent_independence(agent_id: str, agent_card: dict) -> bool:
        return bool(agent_card.get("skills")) and bool(agent_card.get("url"))
