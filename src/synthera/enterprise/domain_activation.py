"""Domain Activation — context injection for discovery domain pipelines.

Each domain pipeline receives an activation context before execution that
frames how the domain should operate: its persona, mission type, scoring weight,
quality thresholds, and constraints from upstream domains.

Based on the Agency Agents' Agent Activation Prompt pattern.

No architecture redesign. No schema modifications. No control plane changes.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any

from synthera.enterprise.mission_templates import (
    MissionTemplate, MissionType, FULL_DISCOVERY,
)
from synthera.enterprise.discovery_qa import DiscoveryHandoff


# ── Domain Activation ──

@dataclass
class DomainActivation:
    """Pre-execution context injected into a discovery domain pipeline.

    Gives each domain awareness of WHY it's running, HOW its output will be
    used, WHAT quality bar it must meet, and WHAT context it inherits from
    upstream domains.

    This is the bridge between Synthera's deterministic pipeline and the
    Agency Agents' context-rich agent activation model.
    """

    domain: str
    workflow_id: str

    # Mission context
    mission_type: MissionType = MissionType.FULL_DISCOVERY
    mission_label: str = ""
    mission_description: str = ""

    # Domain's role in this mission
    domain_weight: float = 1.0        # Scoring weight for this domain
    is_primary: bool = False           # Is this the primary domain for the mission?
    quality_threshold: float = 0.40    # Minimum self-assessed quality to proceed

    # Inherited context from upstream
    upstream_handoffs: list[DiscoveryHandoff] = field(default_factory=list)
    constraints: list[str] = field(default_factory=list)
    # e.g., "Upstream Literature domain: 3 records with provenance gaps — verify independently"

    # Reference materials
    reference_artifacts: list[str] = field(default_factory=list)

    # Governance
    require_provenance: bool = True
    require_negative_evidence: bool = True
    max_retries: int = 3

    # Persona hint (loaded from SpecialistDefinition when personas are implemented)
    persona_name: str = ""
    persona_vibe: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "domain": self.domain,
            "workflow_id": self.workflow_id,
            "mission_type": self.mission_type.value,
            "mission_label": self.mission_label,
            "domain_weight": self.domain_weight,
            "is_primary": self.is_primary,
            "quality_threshold": self.quality_threshold,
            "upstream_handoffs": len(self.upstream_handoffs),
            "constraints": self.constraints,
            "reference_artifacts": self.reference_artifacts,
            "require_provenance": self.require_provenance,
            "require_negative_evidence": self.require_negative_evidence,
            "max_retries": self.max_retries,
        }


# ── Activation Builder ──

class DomainActivationBuilder:
    """Builds DomainActivation contexts from mission templates and workflow state."""

    @staticmethod
    def build(
        domain: str,
        workflow_id: str,
        mission_template: MissionTemplate | None = None,
        upstream_handoffs: list[DiscoveryHandoff] | None = None,
        domain_index: int = 0,
        total_domains: int = 1,
    ) -> DomainActivation:
        """Build a domain activation context.

        Args:
            domain: Domain name (e.g., "Literature", "RWE")
            workflow_id: Workflow identifier
            mission_template: Mission configuration (defaults to FULL_DISCOVERY)
            upstream_handoffs: Handoffs from previously executed domains
            domain_index: Position of this domain in the execution order
            total_domains: Total number of domains that will execute
        """
        mt = mission_template or FULL_DISCOVERY

        # Extract constraints from upstream handoffs
        constraints: list[str] = []
        if upstream_handoffs:
            for h in upstream_handoffs:
                constraints.extend(h.constraints_for_next)
                if h.issues_unresolved:
                    for issue in h.issues_unresolved:
                        constraints.append(f"[{h.from_team}] {issue}")

        # Determine if this is the primary domain
        weights = mt.domain_weights
        max_weight = max(weights.values()) if weights else 1.0
        domain_weight = weights.get(domain, 1.0)
        is_primary = domain_weight >= max_weight

        # Determine quality threshold from mission template
        quality_threshold = 0.40  # default
        # Lower threshold for exploratory missions
        if mt.mission_type == MissionType.ADVERSE_EVENT_MINING:
            quality_threshold = 0.20
        elif mt.mission_type == MissionType.ETHNOPHARMACOLOGY_AUDIT:
            quality_threshold = 0.30
        elif mt.mission_type == MissionType.ONCOLOGY_TARGET_DISCOVERY:
            quality_threshold = 0.60

        return DomainActivation(
            domain=domain,
            workflow_id=workflow_id,
            mission_type=mt.mission_type,
            mission_label=mt.label,
            mission_description=mt.description,
            domain_weight=domain_weight,
            is_primary=is_primary,
            quality_threshold=quality_threshold,
            upstream_handoffs=upstream_handoffs or [],
            constraints=constraints,
            require_provenance=domain != "Serendipity",  # Serendipity signals can lack full provenance
            require_negative_evidence=mt.require_reproducibility,
            max_retries=3,
        )


# ── Domain Persona Registry (lightweight — full personas in Phase C) ──

DOMAIN_PERSONA_HINTS: dict[str, dict[str, str]] = {
    "TDC": {
        "name": "TDC Data Lead",
        "vibe": "Precision-obsessed data engineer. A mis-mapped disease ID at intake silently poisons every downstream result.",
    },
    "TxGNN": {
        "name": "TxGNN Graph Reasoner",
        "vibe": "Network theorist who sees medicine as a graph. Every prediction must trace back to known biology.",
    },
    "DeepChem": {
        "name": "DeepChem Safety Officer",
        "vibe": "Computational toxicologist. 'This molecule is promising but it will destroy the liver.'",
    },
    "Literature": {
        "name": "Literature Intelligence Lead",
        "vibe": "Battle-hardened systematic reviewer. Has read 10,000 papers and trusts exactly 37 of them.",
    },
    "Ethnomedicine": {
        "name": "Ethnomedicine Intelligence Lead",
        "vibe": "Respectful translator between worlds. 'Traditional use is observational evidence, not proof of mechanism.'",
    },
    "RWE": {
        "name": "RWE Intelligence Lead",
        "vibe": "Epidemiologist-skeptic. Every observational dataset has unmeasured confounders — quantify, don't eliminate.",
    },
    "Serendipity": {
        "name": "Serendipity Signal Lead",
        "vibe": "Treasure hunter in the failed-trial graveyard. Reads appendices while everyone reads abstracts.",
    },
    "Omics": {
        "name": "Omics Intelligence Lead",
        "vibe": "Multi-omics integrator. A single-gene explanation for a complex disease is almost certainly wrong.",
    },
    "Mechanism": {
        "name": "Mechanism Discovery Lead",
        "vibe": "Systems biologist. Always presents the competing mechanism — the history of pharmacology is wrong mechanisms.",
    },
    "Translational": {
        "name": "Translational Evidence Lead",
        "vibe": "Translation realist. 'Works in a dish ≠ works in a person.' Mouse models are models, not miniature humans.",
    },
}


def get_domain_persona(domain: str) -> tuple[str, str]:
    """Get the persona name and vibe for a domain."""
    hint = DOMAIN_PERSONA_HINTS.get(domain, {})
    return hint.get("name", domain), hint.get("vibe", "")
