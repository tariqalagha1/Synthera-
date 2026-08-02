"""
Scientific Agent Contracts — typed, drug-research-specific output models.

Every scientific agent in the cascade produces a ScientificFinding.
This is the contract that downstream agents (synthesis, ranking, validation)
consume. Not generic ETL — every field has drug research meaning.

Design principles:
- Every finding carries drug + disease context
- Every finding carries L0-L6 causal evidence grade
- Every finding carries provenance (which agent, which engine, which sources)
- Every finding carries confidence + contradiction flags
- Every finding is consumable by synthesis, ranking, and dossier agents
- No field is generic — all map to drug repurposing decisions
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4


# ═══════════════════════════════════════════════════════════
# Evidence & Causal Grading
# ═══════════════════════════════════════════════════════════

class EvidenceGrade(str, Enum):
    """L0-L6 causal evidence ladder — from theoretical to proven."""
    L0_THEORETICAL = "L0"              # Computational prediction only
    L1_IN_VITRO = "L1"                 # Cell-based assay
    L2_ANIMAL_MODEL = "L2"             # Animal model evidence
    L3_OBSERVATIONAL = "L3"            # Human observational / RWE
    L4_CLINICAL_TRIAL_SMALL = "L4"     # Small clinical trial (Phase I/II)
    L5_CLINICAL_TRIAL_LARGE = "L5"     # Large RCT (Phase III)
    L6_REAL_WORLD_CONFIRMED = "L6"     # Confirmed in practice / guidelines


class FindingType(str, Enum):
    """What kind of drug research finding this is."""
    DRUG_TARGET = "drug_target"                # Molecular target identified
    MECHANISM_OF_ACTION = "mechanism"          # How the drug works
    DRUG_DISEASE_LINK = "drug_disease_link"    # Drug→disease association
    SAFETY_SIGNAL = "safety_signal"            # Safety/toxicity finding
    EFFICACY_SIGNAL = "efficacy_signal"        # Efficacy evidence
    BIOMARKER = "biomarker"                    # Biomarker discovery
    PATHWAY = "pathway"                        # Pathway mapping
    REPURPOSING_OPPORTUNITY = "repurposing"    # New indication candidate
    TRANSLATIONAL_READINESS = "translational"  # Development readiness
    CONTRADICTION = "contradiction"            # Evidence conflict
    KNOWLEDGE_GAP = "knowledge_gap"            # Identified gap


class ConfidenceTier(str, Enum):
    HIGH = "HIGH"           # Multiple independent sources converge
    MODERATE = "MODERATE"   # Evidence from 2+ domains
    LOW = "LOW"             # Limited or indirect evidence
    SPECULATIVE = "SPECULATIVE"  # Theoretical only


# ═══════════════════════════════════════════════════════════
# Core Output Contract
# ═══════════════════════════════════════════════════════════

@dataclass
class ScientificFinding:
    """Canonical output contract for every scientific agent.

    This is what every agent in the scientific cascade MUST produce.
    Downstream agents (EvidenceSynthesis, CandidateRanking, DossierGeneration)
    consume this directly — no transformation needed.
    """

    # ── Identity ──
    finding_id: str = field(default_factory=lambda: str(uuid4()))
    agent_id: str = ""                       # Which agent produced this (e.g., l3.scientific.mechanism...)
    agent_name: str = ""                     # Human name (e.g., "Mechanism Analysis Agent")

    # ── Core drug research context ──
    drug_name: str = ""                      # Drug being investigated
    drug_id: str = ""                        # ChEMBL / DrugBank / PubChem ID
    disease_name: str = ""                   # Target disease
    disease_id: str = ""                     # MeSH / DOID
    finding_type: FindingType = FindingType.DRUG_DISEASE_LINK
    finding_summary: str = ""                # One-paragraph human-readable summary

    # ── Evidence grading ──
    evidence_grade: EvidenceGrade = EvidenceGrade.L0_THEORETICAL
    confidence_tier: ConfidenceTier = ConfidenceTier.SPECULATIVE
    confidence_score: float = 0.0            # 0.0–1.0
    confidence_rationale: str = ""           # Why this confidence level

    # ── Scientific payload (domain-specific) ──
    payload: dict[str, Any] = field(default_factory=dict)

    # ── Drug research meaning ──
    therapeutic_relevance: str = ""          # Why this matters for drug repurposing
    actionable_hypothesis: str = ""          # What to test/validate next
    contradicts_prior: bool = False          # Does this conflict with existing findings?
    contradicts_finding_ids: list[str] = field(default_factory=list)
    evidence_gaps: list[str] = field(default_factory=list)

    # ── Provenance ──
    source_engines: list[str] = field(default_factory=list)  # data_plane modules used
    data_sources: list[str] = field(default_factory=list)    # External sources (PubMed, ChEMBL, etc.)
    produced_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    mission_id: str = ""

    # ── Governance ──
    governance_rules_applied: list[str] = field(default_factory=list)
    human_review_required: bool = False
    validated_by: str = ""                   # Validator agent ID
    validation_status: str = ""              # "pending", "passed", "failed"

    def to_dict(self) -> dict:
        return {
            "finding_id": self.finding_id,
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "drug_name": self.drug_name,
            "disease_name": self.disease_name,
            "finding_type": self.finding_type.value,
            "finding_summary": self.finding_summary,
            "evidence_grade": self.evidence_grade.value,
            "confidence_tier": self.confidence_tier.value,
            "confidence_score": self.confidence_score,
            "therapeutic_relevance": self.therapeutic_relevance,
            "actionable_hypothesis": self.actionable_hypothesis,
            "contradicts_prior": self.contradicts_prior,
            "evidence_gaps": self.evidence_gaps,
            "source_engines": self.source_engines,
            "data_sources": self.data_sources,
            "produced_at": self.produced_at,
            "human_review_required": self.human_review_required,
        }

    @classmethod
    def empty(cls, drug: str = "", disease: str = "") -> "ScientificFinding":
        return cls(drug_name=drug, disease_name=disease)


# ═══════════════════════════════════════════════════════════
# Domain-Specific Payload Types
# ═══════════════════════════════════════════════════════════

@dataclass
class DrugTargetPayload:
    """Payload for drug target identification findings."""
    target_name: str = ""                    # Gene/protein name
    target_uniprot: str = ""                 # UniProt ID
    target_class: str = ""                   # GPCR, kinase, ion channel, etc.
    binding_affinity_nm: float = 0.0         # Binding affinity in nM
    selectivity_score: float = 0.0           # How selective vs off-targets
    druggability_score: float = 0.0          # Tractable target score
    known_ligands: list[str] = field(default_factory=list)
    disease_relevance_score: float = 0.0     # How relevant to target disease
    target_novelty: str = ""                 # "novel", "known", "well-characterized"


@dataclass
class MechanismPayload:
    """Payload for mechanism of action findings."""
    mechanism_type: str = ""                 # agonist, antagonist, inhibitor, modulator, etc.
    primary_target: str = ""
    pathway_name: str = ""
    pathway_id: str = ""                     # KEGG / Reactome ID
    downstream_effects: list[str] = field(default_factory=list)
    upstream_regulators: list[str] = field(default_factory=list)
    rate_limiting_step: str = ""
    intervention_point: str = ""
    cross_domain_support: list[str] = field(default_factory=list)  # Which domains support this


@dataclass
class DrugDiseaseLinkPayload:
    """Payload for drug-disease association findings."""
    association_type: str = ""               # direct, indirect, inferred, computational
    effect_direction: str = ""               # BENEFICIAL, NULL, ADVERSE
    effect_size: str = ""                    # HR, OR, RR with CI
    p_value: str = ""
    study_count: int = 0
    total_patients: int = 0
    publication_pmids: list[str] = field(default_factory=list)
    clinical_trial_nct_ids: list[str] = field(default_factory=list)
    rwe_support: bool = False
    mechanistic_plausibility: str = ""


@dataclass
class SafetyPayload:
    """Payload for safety/toxicology findings."""
    adverse_events: list[dict] = field(default_factory=list)  # {event, frequency, severity}
    toxicity_class: str = ""                 # hepatotoxic, cardiotoxic, nephrotoxic, etc.
    drug_interactions: list[dict] = field(default_factory=list)  # {drug, mechanism, severity}
    contraindications: list[str] = field(default_factory=list)
    black_box_warning: bool = False
    pregnancy_category: str = ""
    therapeutic_index: str = ""              # Narrow or wide
    max_tolerated_dose: str = ""
    ld50: str = ""


@dataclass
class TranslationalPayload:
    """Payload for translational readiness findings."""
    readiness_tier: str = ""                 # DEVELOPMENT_READY, ADVANCED, MODERATE, EARLY, SPECULATIVE
    readiness_score: float = 0.0
    animal_model_relevance: str = ""
    human_relevance_score: float = 0.0
    dosing_projection: str = ""              # Projected human dose
    formulation_feasibility: str = ""
    regulatory_pathway: str = ""             # 505(b)(2), ANDA, NDA, etc.
    development_timeline_years: str = ""
    key_uncertainties: list[str] = field(default_factory=list)
    go_no_go_criteria: list[str] = field(default_factory=list)


@dataclass
class SerendipityPayload:
    """Payload for serendipitous discovery findings."""
    signal_type: str = ""                    # FAILED_TRIAL, OFF_TARGET, CROSS_INDICATION, etc.
    original_intent: str = ""
    unexpected_observation: str = ""
    proposed_mechanism: str = ""
    repurposing_potential_score: float = 0.0
    supporting_evidence_count: int = 0
    novelty_assessment: str = ""             # How novel is this observation


@dataclass
class EthnomedicinePayload:
    """Payload for ethnomedicine/traditional medicine findings."""
    knowledge_system: str = ""               # TCM, Ayurveda, etc.
    plant_botanical_name: str = ""
    plant_part_used: str = ""
    traditional_indication: str = ""
    preparation_method: str = ""
    active_compounds: list[str] = field(default_factory=list)
    modern_validation_status: str = ""       # validated, partial, unvalidated
    historical_usage_centuries: int = 0
    safety_record: str = ""                  # well-documented, limited, unknown


@dataclass
class OmicsPayload:
    """Payload for omics analysis findings."""
    omics_domain: str = ""                   # GENOMICS, TRANSCRIPTOMICS, PROTEOMICS, etc.
    target_gene: str = ""
    variant_type: str = ""                   # SNP, CNV, indel, etc.
    expression_change: str = ""              # UP, DOWN, UNCHANGED
    fold_change: float = 1.0
    cohort_size: int = 0
    disease_association: str = ""
    biomarker_potential: str = ""            # diagnostic, prognostic, predictive
    replication_status: str = ""


@dataclass
class BiomarkerPayload:
    """Payload for biomarker discovery findings."""
    biomarker_name: str = ""
    biomarker_type: str = ""                 # diagnostic, prognostic, predictive, pharmacodynamic
    specimen_type: str = ""                  # blood, tissue, urine, CSF
    sensitivity: float = 0.0
    specificity: float = 0.0
    auc: float = 0.0                         # Area under ROC curve
    validation_cohort_size: int = 0
    clinical_utility: str = ""
    regulatory_status: str = ""              # FDA cleared, CE marked, research only


@dataclass
class ClinicalEvidencePayload:
    """Payload for clinical evidence grading findings."""
    causal_grade: EvidenceGrade = EvidenceGrade.L0_THEORETICAL
    evidence_items: list[dict] = field(default_factory=list)
    strength_of_recommendation: str = ""     # STRONG, MODERATE, WEAK, INSUFFICIENT
    evidence_synthesis: str = ""             # Narrative synthesis of all evidence
    major_contradictions: list[str] = field(default_factory=list)
    publication_bias_risk: str = ""          # LOW, MODERATE, HIGH
    heterogeneity_assessment: str = ""


@dataclass
class CandidateRankingPayload:
    """Payload for candidate prioritization findings."""
    rank: int = 0
    drug_name: str = ""
    indication: str = ""
    evidence_score: float = 0.0
    safety_score: float = 0.0
    mechanism_score: float = 0.0
    translational_score: float = 0.0
    novelty_score: float = 0.0
    feasibility_score: float = 0.0
    composite_score: float = 0.0
    ranking_rationale: str = ""
    ip_status: str = ""                      # patent_expired, generic, proprietary
    development_risk: str = ""               # LOW, MODERATE, HIGH
    time_to_clinic_years: str = ""
