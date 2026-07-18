"""Mission Templates — NEXUS-style team assembly for discovery missions.

Pre-assembled domain configurations for common pharma workflows.
Reduces compute by skipping irrelevant domains per mission type.

No architecture redesign. No schema modifications. No control plane changes.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class MissionType(str, Enum):
    CARDIOVASCULAR_REPURPOSING = "CARDIOVASCULAR_REPURPOSING"
    ONCOLOGY_TARGET_DISCOVERY = "ONCOLOGY_TARGET_DISCOVERY"
    ETHNOPHARMACOLOGY_AUDIT = "ETHNOPHARMACOLOGY_AUDIT"
    ADVERSE_EVENT_MINING = "ADVERSE_EVENT_MINING"
    NEURODEGENERATIVE_REPURPOSING = "NEURODEGENERATIVE_REPURPOSING"
    FULL_DISCOVERY = "FULL_DISCOVERY"


class HumanReviewTrigger(str, Enum):
    ALWAYS = "ALWAYS"
    LOW_CONFIDENCE_ONLY = "LOW_CONFIDENCE_ONLY"
    PUBLICATION_ONLY = "PUBLICATION_ONLY"
    CRITICAL_ONLY = "CRITICAL_ONLY"


@dataclass
class MissionTemplate:
    """A pre-assembled discovery mission configuration.

    Specifies which domains to activate, domain weights for scoring,
    gate thresholds, and human review triggers for a specific mission type.
    """

    mission_type: MissionType
    label: str
    description: str
    emoji: str = ""

    # Which domains are active/inactive
    active_domains: list[str] = field(default_factory=list)
    inactive_domains: list[str] = field(default_factory=list)

    # Domain weights for candidate scoring (sum does not need to be 1.0)
    domain_weights: dict[str, float] = field(default_factory=dict)

    # Gate threshold overrides (lower thresholds for exploratory missions)
    gate_thresholds: dict[str, float] = field(default_factory=dict)

    # Human review configuration
    human_review_trigger: HumanReviewTrigger = HumanReviewTrigger.ALWAYS

    # Governance configuration
    allow_automated_go: bool = False
    require_safety_gate: bool = True
    require_reproducibility: bool = True

    # Metadata
    estimated_runtime_minutes: int = 10
    compute_cost_tier: str = "MEDIUM"

    def is_domain_active(self, domain: str) -> bool:
        """Check if a domain is active for this mission."""
        return domain in self.active_domains

    def get_domain_weight(self, domain: str) -> float:
        """Get the scoring weight for a domain (default 1.0 if not specified)."""
        return self.domain_weights.get(domain, 1.0)

    def get_gate_threshold(self, gate_id: str, default: float) -> float:
        """Get the gate threshold for this mission (uses default if not overridden)."""
        return self.gate_thresholds.get(gate_id, default)

    def to_dict(self) -> dict[str, Any]:
        return {
            "mission_type": self.mission_type.value,
            "label": self.label,
            "description": self.description,
            "active_domains": self.active_domains,
            "inactive_domains": self.inactive_domains,
            "domain_weights": self.domain_weights,
            "gate_thresholds": self.gate_thresholds,
            "human_review_trigger": self.human_review_trigger.value,
            "estimated_runtime_minutes": self.estimated_runtime_minutes,
        }


# ── Pre-Built Mission Templates ──

CARDIOVASCULAR_REPURPOSING = MissionTemplate(
    mission_type=MissionType.CARDIOVASCULAR_REPURPOSING,
    label="Cardiovascular Drug Repurposing",
    description="Discover new cardiovascular indications for existing drugs. "
                "Prioritizes RWE and literature evidence. Skips ethnomedicine "
                "and serendipity (oncology-focused).",
    emoji="❤️",
    active_domains=[
        "TDC", "TxGNN", "DeepChem",
        "Literature", "RWE", "Mechanism", "Translational",
    ],
    inactive_domains=[
        "Ethnomedicine", "Serendipity", "Omics",
    ],
    domain_weights={
        "RWE": 1.4,           # CV has rich real-world data
        "Literature": 1.2,    # Extensive CV trial literature
        "Mechanism": 1.1,     # Well-understood CV pathways
        "TDC": 1.0,
        "TxGNN": 1.0,
        "DeepChem": 0.9,      # Safety important but not primary for repurposing
        "Translational": 0.8,
    },
    gate_thresholds={
        "QG-06": 0.50,        # Lower mechanism threshold (known CV pathways)
        "QG-10": 0.55,        # Moderate translational bar
    },
    human_review_trigger=HumanReviewTrigger.LOW_CONFIDENCE_ONLY,
    estimated_runtime_minutes=8,
    compute_cost_tier="MEDIUM",
)

ONCOLOGY_TARGET_DISCOVERY = MissionTemplate(
    mission_type=MissionType.ONCOLOGY_TARGET_DISCOVERY,
    label="Oncology Target Discovery",
    description="Full-spectrum oncology analysis: literature, omics, TDC, DeepChem, "
                "and mechanism discovery. All quality gates enforced. Human review "
                "always required due to safety sensitivity.",
    emoji="🎗️",
    active_domains=[
        "TDC", "TxGNN", "DeepChem",
        "Literature", "Omics", "Mechanism", "Translational",
    ],
    inactive_domains=[
        "Ethnomedicine", "RWE", "Serendipity",
    ],
    domain_weights={
        "Omics": 1.5,         # Genomics critical for oncology
        "Mechanism": 1.3,     # Target/pathway validation
        "DeepChem": 1.2,      # Safety paramount for oncology drugs
        "Literature": 1.0,
        "TxGNN": 1.0,
        "TDC": 0.9,
        "Translational": 0.8,
    },
    gate_thresholds={
        "QG-06": 0.65,        # HIGH mechanism confidence required
        "QG-08": 0.80,        # HIGH safety bar
        "QG-09": 0.75,        # Reproducibility critical
    },
    human_review_trigger=HumanReviewTrigger.ALWAYS,
    allow_automated_go=False,
    estimated_runtime_minutes=15,
    compute_cost_tier="HIGH",
)

ETHNOPHARMACOLOGY_AUDIT = MissionTemplate(
    mission_type=MissionType.ETHNOPHARMACOLOGY_AUDIT,
    label="Ethnopharmacology Audit",
    description="Audit traditional medicine knowledge for testable modern hypotheses. "
                "Heavy on ethnomedicine and literature. Skip omics and serendipity. "
                "Lower mechanism thresholds (observational evidence accepted).",
    emoji="🌿",
    active_domains=[
        "Ethnomedicine", "Literature", "DeepChem", "Mechanism", "Translational",
    ],
    inactive_domains=[
        "TDC", "TxGNN", "RWE", "Serendipity", "Omics",
    ],
    domain_weights={
        "Ethnomedicine": 1.6,  # Primary domain
        "Literature": 1.2,     # Cross-reference with modern literature
        "DeepChem": 1.0,       # Compound safety screening
        "Mechanism": 0.8,      # Hypothesis-level mechanism
        "Translational": 0.6,  # Early-stage assessment only
    },
    gate_thresholds={
        "QG-06": 0.35,         # LOW mechanism threshold (observational basis)
        "QG-04": 0.40,         # Lower evidence diversity requirement
    },
    human_review_trigger=HumanReviewTrigger.ALWAYS,
    estimated_runtime_minutes=6,
    compute_cost_tier="LOW",
)

ADVERSE_EVENT_MINING = MissionTemplate(
    mission_type=MissionType.ADVERSE_EVENT_MINING,
    label="Adverse Event Mining",
    description="Mine adverse event reports and real-world data for unexpected "
                "therapeutic signals. Lightweight, hypothesis-generating only. "
                "Skips most heavy computation domains.",
    emoji="⚠️",
    active_domains=[
        "RWE", "Serendipity", "Literature",
    ],
    inactive_domains=[
        "TDC", "TxGNN", "DeepChem", "Ethnomedicine",
        "Omics", "Mechanism", "Translational",
    ],
    domain_weights={
        "RWE": 1.5,           # Adverse event data is RWE
        "Serendipity": 1.5,   # Failed trial mining
        "Literature": 1.0,
    },
    gate_thresholds={
        "QG-06": 0.20,         # Skip mechanism — hypothesis-generating only
        "QG-08": 0.30,         # Safety not assessed at this stage
        "QG-10": 0.30,         # Translational not assessed
    },
    human_review_trigger=HumanReviewTrigger.CRITICAL_ONLY,
    allow_automated_go=True,
    require_safety_gate=False,
    require_reproducibility=False,
    estimated_runtime_minutes=4,
    compute_cost_tier="LOW",
)

NEURODEGENERATIVE_REPURPOSING = MissionTemplate(
    mission_type=MissionType.NEURODEGENERATIVE_REPURPOSING,
    label="Neurodegenerative Drug Repurposing",
    description="Repurpose drugs for Alzheimer's, Parkinson's, and other "
                "neurodegenerative diseases. Emphasizes mechanism, omics, "
                "and literature. Skips RWE (limited neuro RWE data).",
    emoji="🧠",
    active_domains=[
        "TDC", "TxGNN", "DeepChem",
        "Literature", "Omics", "Mechanism", "Translational",
    ],
    inactive_domains=[
        "Ethnomedicine", "RWE", "Serendipity",
    ],
    domain_weights={
        "Mechanism": 1.5,     # Neuro pathways are the key
        "Omics": 1.3,         # Genetic factors in neurodegeneration
        "Literature": 1.1,
        "DeepChem": 1.0,      # BBB penetration critical
        "TxGNN": 0.9,
        "TDC": 0.8,
        "Translational": 0.7,  # Neuro translational is very hard
    },
    gate_thresholds={
        "QG-06": 0.55,         # Mechanism important but neuro is inherently uncertain
        "QG-08": 0.70,         # Safety important for chronic CNS drugs
    },
    human_review_trigger=HumanReviewTrigger.ALWAYS,
    estimated_runtime_minutes=12,
    compute_cost_tier="HIGH",
)

FULL_DISCOVERY = MissionTemplate(
    mission_type=MissionType.FULL_DISCOVERY,
    label="Full Discovery Pipeline",
    description="Run all 9 scientific domains with all 12 quality gates. "
                "Maximum coverage, maximum governance. Default mode — "
                "use when no specific mission template applies.",
    emoji="🔬",
    active_domains=[
        "TDC", "TxGNN", "DeepChem",
        "Literature", "Ethnomedicine", "RWE", "Serendipity",
        "Omics", "Mechanism", "Translational",
    ],
    inactive_domains=[],
    domain_weights={
        "Literature": 1.0,
        "Ethnomedicine": 1.0,
        "RWE": 1.0,
        "Serendipity": 1.0,
        "TDC": 1.0,
        "TxGNN": 1.0,
        "Omics": 1.0,
        "Mechanism": 1.0,
        "DeepChem": 1.0,
        "Translational": 1.0,
    },
    gate_thresholds={},       # Use all defaults
    human_review_trigger=HumanReviewTrigger.ALWAYS,
    estimated_runtime_minutes=20,
    compute_cost_tier="HIGH",
)


# ── Registry ──

MISSION_TEMPLATES: dict[MissionType, MissionTemplate] = {
    MissionType.CARDIOVASCULAR_REPURPOSING: CARDIOVASCULAR_REPURPOSING,
    MissionType.ONCOLOGY_TARGET_DISCOVERY: ONCOLOGY_TARGET_DISCOVERY,
    MissionType.ETHNOPHARMACOLOGY_AUDIT: ETHNOPHARMACOLOGY_AUDIT,
    MissionType.ADVERSE_EVENT_MINING: ADVERSE_EVENT_MINING,
    MissionType.NEURODEGENERATIVE_REPURPOSING: NEURODEGENERATIVE_REPURPOSING,
    MissionType.FULL_DISCOVERY: FULL_DISCOVERY,
}


def get_mission_template(mission_type: MissionType | str) -> MissionTemplate:
    """Get a mission template by type. Falls back to FULL_DISCOVERY."""
    if isinstance(mission_type, str):
        try:
            mission_type = MissionType(mission_type)
        except ValueError:
            return FULL_DISCOVERY
    return MISSION_TEMPLATES.get(mission_type, FULL_DISCOVERY)


def list_mission_templates() -> list[dict[str, Any]]:
    """List all available mission templates for UI display."""
    return [
        {
            "type": t.mission_type.value,
            "label": t.label,
            "description": t.description,
            "emoji": t.emoji,
            "active_domains": len(t.active_domains),
            "inactive_domains": len(t.inactive_domains),
            "estimated_runtime_minutes": t.estimated_runtime_minutes,
            "compute_cost_tier": t.compute_cost_tier,
        }
        for t in MISSION_TEMPLATES.values()
    ]
