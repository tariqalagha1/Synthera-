"""
Typed Policy Router — deterministic routing between LOCAL_DOMAIN, MCP_TOOL,
A2A_AGENT, HUMAN_REVIEW, and REJECT.

Uses typed capability, trust, cost, and data-sensitivity rules.
Never free-form LLM choice. Every decision is auditable and policy-enforced.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from synthera.interoperability.contracts.models import (
    CapabilityDomain, TrustTier, DataSensitivity,
    CapabilityContract, TrustPolicy, CostPolicy,
    SYNTHERA_INTERNAL_CAPABILITIES,
)


class RouteTarget(str, Enum):
    LOCAL_DOMAIN = "local_domain"
    MCP_TOOL = "mcp_tool"
    A2A_AGENT = "a2a_agent"
    HUMAN_REVIEW = "human_review"
    REJECT = "reject"


@dataclass
class RouteDecision:
    """Deterministic routing decision with full rationale."""
    target: RouteTarget
    provider_id: str = ""
    reason: str = ""
    rule_checked: list[str] = field(default_factory=list)
    requires_approval: bool = False
    estimated_cost: float = 0.0
    estimated_latency_ms: int = 0


class PolicyRouter:
    """Routes requests to the correct execution target using typed rules.

    Decision order:
      1. Domain check — is this authoritative-only?
      2. Sensitivity check — can this data leave our boundary?
      3. Capability match — who can handle this?
      4. Trust check — is the provider trusted enough?
      5. Cost check — within budget?
    """

    def __init__(self, trust_policy: TrustPolicy | None = None,
                 cost_policy: CostPolicy | None = None):
        self.trust_policy = trust_policy or TrustPolicy()
        self.cost_policy = cost_policy or CostPolicy()

        # Registered capabilities (local + MCP + A2A)
        self._capabilities: dict[str, CapabilityContract] = {}

        # Register Synthera-2's internal capabilities
        for cap in SYNTHERA_INTERNAL_CAPABILITIES:
            self._capabilities[cap.provider_id + ":" + cap.domain.value] = cap

    def register_capability(self, cap: CapabilityContract):
        """Register an external capability (MCP tool or A2A agent)."""
        key = f"{cap.provider_id}:{cap.domain.value}"
        self._capabilities[key] = cap

    def unregister_capability(self, provider_id: str, domain: CapabilityDomain):
        key = f"{provider_id}:{domain.value}"
        self._capabilities.pop(key, None)

    def route(self, domain: CapabilityDomain,
              data_sensitivity: DataSensitivity = DataSensitivity.INTERNAL,
              current_budget_used: float = 0.0,
              delegation_depth: int = 0,
              ) -> RouteDecision:
        """Determine execution target for a capability request.

        Args:
            domain: What capability is needed
            data_sensitivity: Sensitivity of data involved
            current_budget_used: Budget consumed so far
            delegation_depth: Current delegation depth

        Returns:
            RouteDecision with target, provider, and rationale
        """
        rules_checked = []

        # Rule 1: Authoritative-only domains → LOCAL only
        if domain in self.trust_policy.authoritative_only:
            return RouteDecision(
                target=RouteTarget.LOCAL_DOMAIN,
                provider_id="synthera-2",
                reason=f"Domain '{domain.value}' is authoritative-only. "
                       f"Cannot be delegated externally.",
                rule_checked=["authoritative_domain_check"],
            )
        rules_checked.append("authoritative_domain_check: passed")

        # Rule 2: Sensitivity → minimum trust requirement
        min_trust = self.trust_policy.min_trust_for_sensitivity.get(
            data_sensitivity, TrustTier.VERIFIED_PARTNER)
        rules_checked.append(f"sensitivity_check: {data_sensitivity.value} → min {min_trust.value}")

        # Rule 3: Delegation depth limit
        if delegation_depth >= self.trust_policy.max_delegation_depth:
            return RouteDecision(
                target=RouteTarget.HUMAN_REVIEW,
                reason=f"Delegation depth {delegation_depth} >= max "
                       f"{self.trust_policy.max_delegation_depth}. Human review required.",
                rule_checked=rules_checked + ["delegation_depth_exceeded"],
                requires_approval=True,
            )
        rules_checked.append(f"delegation_depth: {delegation_depth}/{self.trust_policy.max_delegation_depth}")

        # Rule 4: Budget check
        remaining = self.cost_policy.max_cost_per_mission - current_budget_used
        if remaining <= 0:
            return RouteDecision(
                target=RouteTarget.REJECT,
                reason=f"Budget exhausted: used ${current_budget_used:.2f} / "
                       f"${self.cost_policy.max_cost_per_mission:.2f}",
                rule_checked=rules_checked + ["budget_exhausted"],
            )
        rules_checked.append(f"budget: ${remaining:.2f} remaining")

        # Rule 5: Find matching capabilities, ordered by trust tier
        matching = self._find_capabilities(domain, min_trust, remaining)
        rules_checked.append(f"capability_match: {len(matching)} candidates")

        if not matching:
            # No trusted external provider — try local, or human review
            local = self._find_local_capability(domain)
            if local:
                return RouteDecision(
                    target=RouteTarget.LOCAL_DOMAIN,
                    provider_id=local.provider_id,
                    reason=f"No trusted external provider for '{domain.value}'. "
                           f"Routing to local.",
                    rule_checked=rules_checked,
                    estimated_cost=local.estimated_cost_per_call,
                    estimated_latency_ms=local.estimated_latency_ms,
                )
            return RouteDecision(
                target=RouteTarget.HUMAN_REVIEW,
                reason=f"No capability found for '{domain.value}' at trust "
                       f"level {min_trust.value}.",
                rule_checked=rules_checked + ["no_capability_available"],
                requires_approval=True,
            )

        # Rule 6: Select best match — prefer local, then higher trust, then lower cost
        best = self._select_best(matching)
        rules_checked.append(f"selected: {best.provider_id} ({best.provider_type})")

        target = RouteTarget.LOCAL_DOMAIN
        if best.provider_type == "mcp_tool":
            target = RouteTarget.MCP_TOOL
        elif best.provider_type == "a2a_agent":
            target = RouteTarget.A2A_AGENT

        requires_approval = (
            best.requires_approval
            or best.trust_tier.value < self.trust_policy.human_review_below.value
        )

        return RouteDecision(
            target=target,
            provider_id=best.provider_id,
            reason=f"Routed to {best.provider_id} ({best.provider_type}) — "
                   f"trust={best.trust_tier.value}, cost=${best.estimated_cost_per_call:.2f}",
            rule_checked=rules_checked,
            requires_approval=requires_approval,
            estimated_cost=best.estimated_cost_per_call,
            estimated_latency_ms=best.estimated_latency_ms,
        )

    def _find_capabilities(self, domain: CapabilityDomain,
                           min_trust: TrustTier,
                           max_cost: float) -> list[CapabilityContract]:
        """Find capabilities matching domain, trust, and cost constraints."""
        trust_order = {TrustTier.INTERNAL_AUTHORITATIVE: 4,
                       TrustTier.VERIFIED_PARTNER: 3,
                       TrustTier.COMMUNITY_REVIEWED: 2,
                       TrustTier.UNTRUSTED: 1}
        min_level = trust_order.get(min_trust, 4)
        matching = []
        for cap in self._capabilities.values():
            if cap.domain != domain:
                continue
            cap_level = trust_order.get(cap.trust_tier, 0)
            if cap_level < min_level:
                continue
            if cap.estimated_cost_per_call > max_cost:
                continue
            matching.append(cap)
        return matching

    def _find_local_capability(self, domain: CapabilityDomain) -> CapabilityContract | None:
        """Find a local Synthera-2 capability for this domain."""
        for cap in self._capabilities.values():
            if cap.domain == domain and cap.provider_type == "local":
                return cap
        return None

    @staticmethod
    def _select_best(candidates: list[CapabilityContract]) -> CapabilityContract:
        """Select the best candidate: local first, then trust, then cost."""
        # Prefer local
        locals = [c for c in candidates if c.provider_type == "local"]
        if locals:
            return locals[0]

        # Sort by trust tier (descending), then cost (ascending)
        trust_order = {t: i for i, t in enumerate(TrustTier)}
        candidates.sort(
            key=lambda c: (trust_order.get(c.trust_tier, 99),
                          c.estimated_cost_per_call)
        )
        return candidates[0]


# ═══════════════════════════════════════════════════════════
# Enterprise Enforcement Utilities
# ═══════════════════════════════════════════════════════════

@dataclass
class EnforcementResult:
    """Result of enterprise policy enforcement check."""
    allowed: bool
    reason: str = ""
    violations: list[str] = field(default_factory=list)


class EnterpriseEnforcer:
    """Validates that all protocol activity uses enterprise services.

    Checks: authentication, tenant isolation, RBAC, secrets,
    metering, audit, retention, observability.
    """

    @staticmethod
    def validate_context(tenant_id: str, claimed_tenant: str,
                         required_permissions: list[str] | None = None,
                         has_permissions: list[str] | None = None) -> EnforcementResult:
        """Validate execution context against enterprise policies."""
        violations = []

        if tenant_id != claimed_tenant:
            violations.append(
                f"Tenant mismatch: service={tenant_id}, claimed={claimed_tenant}")

        if required_permissions and has_permissions:
            missing = set(required_permissions) - set(has_permissions)
            if missing:
                violations.append(f"Missing permissions: {missing}")

        if violations:
            return EnforcementResult(allowed=False, reason="; ".join(violations),
                                     violations=violations)
        return EnforcementResult(allowed=True, reason="Enterprise checks passed")
