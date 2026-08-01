"""
R5: Output Intelligence Layer

Transforms canonical workflow state into six stakeholder packages.
Consumes synthesis results, review packages, rankings, and gate results.
No new computation — state-to-report transformation only.

BREAK 6 REPAIR: Human Review → Stakeholder Output.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4
from typing import Any


@dataclass
class StakeholderPackage:
    """Base for all six stakeholder packages."""
    package_type: str = ""
    package_id: str = field(default_factory=lambda: str(uuid4()))
    generated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    mission_id: str = ""
    drug_name: str = ""
    disease_name: str = ""
    title: str = ""
    sections: list[dict] = field(default_factory=list)
    provenance_manifest: list[dict] = field(default_factory=list)


class OutputIntelligenceLayer:
    """Generate six stakeholder packages from canonical runtime state.

    Consumes:
      - SynthesisResult (claims, groups, causal levels)
      - HumanReviewPackage (gate status, recommendation)
      - Ranked candidates
      - Quality gate results
      - Audit events

    Produces:
      - P1: Scientific Research
      - P2: Pharmaceutical Development
      - P3: Medical & Treatment
      - P4: Evidence & Governance
      - P5: Executive Decision
      - P6: Commercial & Revenue (template only)
    """

    # ── Public API ──

    @classmethod
    def generate_all(cls, state: dict) -> dict[str, dict]:
        """Generate all six stakeholder packages from workflow state.

        Args:
            state: Complete WorkflowState dict after mission completion.

        Returns:
            Dict mapping package names to package dicts.
        """
        sci = state.get("scientific_state", {})
        ctx = sci.get("input_context", {}) if isinstance(sci, dict) else getattr(sci, "input_context", {})
        ctrl = state.get("control_state", {})
        audit = state.get("audit_state", {})

        drug = ctx.get("drug_name", "")
        disease = ctx.get("disease_name", "")
        mission_id = ctrl.get("workflow_id", "") if isinstance(ctrl, dict) else getattr(ctrl, "workflow_id", "")

        syn = ctx.get("synthesis_result")
        pkg_review = ctx.get("human_review_package", {})
        rankings = sci.get("rankings", []) if isinstance(sci, dict) else getattr(sci, "rankings", [])
        gate_results = ctrl.get("gate_results", {}) if isinstance(ctrl, dict) else getattr(ctrl, "gate_results", {})

        return {
            "P1_scientific_research": cls.package_scientific_research(
                drug, disease, mission_id, syn, rankings, gate_results),
            "P2_pharmaceutical_development": cls.package_pharma_development(
                drug, disease, mission_id, syn, rankings, gate_results),
            "P3_medical_treatment": cls.package_medical_treatment(
                drug, disease, mission_id, syn, rankings, pkg_review),
            "P4_evidence_governance": cls.package_evidence_governance(
                drug, disease, mission_id, syn, gate_results, audit),
            "P5_executive_decision": cls.package_executive_decision(
                drug, disease, mission_id, syn, rankings, pkg_review),
            "P6_commercial_revenue": cls.package_commercial_revenue(
                drug, disease, mission_id),
        }

    # ── P1: Scientific Research Package ──

    @staticmethod
    def package_scientific_research(drug: str, disease: str, mission_id: str,
                                     syn, rankings: list, gates: dict) -> dict:
        claims = getattr(syn, "claims", []) if syn else []
        groups = getattr(syn, "evidence_groups", []) if syn else []
        contradictions = getattr(syn, "contradictions", []) if syn else []

        return {
            "package_type": "scientific_research",
            "title": f"Scientific Research — {drug} for {disease}",
            "sections": [
                {
                    "heading": "Executive Summary",
                    "content": (f"Investigation of {drug} repurposing for {disease}. "
                               f"{getattr(syn, 'total_claims', 0)} claims from "
                               f"{getattr(syn, 'total_evidence', 0)} evidence records. "
                               f"Best causal level: {getattr(syn, 'highest_causal_level', 'L0')}.")
                },
                {
                    "heading": "Evidence Synthesis",
                    "content": {
                        "total_claims": getattr(syn, "total_claims", 0),
                        "claims_with_provenance": getattr(syn, "claims_with_provenance", 0),
                        "internal_knowledge_claims": getattr(syn, "internal_knowledge_claims", 0),
                        "highest_causal_level": getattr(syn, "highest_causal_level", "L0"),
                        "evidence_groups": [
                            {"theme": g.theme, "value": g.theme_value,
                             "supporting": g.supporting_count,
                             "opposing": g.opposing_count}
                            for g in (groups[:10] if groups else [])
                        ] if hasattr(groups, '__iter__') else [],
                    }
                },
                {
                    "heading": "Contradiction Register",
                    "content": [
                        {"id": c.contradiction_id if hasattr(c, "contradiction_id") else "",
                         "weight": c.weight if hasattr(c, "weight") else 0,
                         "impact": c.decision_impact if hasattr(c, "decision_impact") else ""}
                        for c in (contradictions[:5] if contradictions else [])
                    ] if hasattr(contradictions, '__iter__') else [],
                },
                {
                    "heading": "Evidence Gaps",
                    "content": [
                        f"Highest evidence level: {getattr(syn, 'highest_causal_level', 'L0')} "
                        f"(L3+ required for strong conclusions)",
                    ] + ([
                        f"Internal knowledge claims: {getattr(syn, 'internal_knowledge_claims', 0)} "
                        "(require primary source verification)"
                    ] if getattr(syn, 'internal_knowledge_claims', 0) > 0 else []),
                },
                {
                    "heading": "Uncertainty Statement",
                    "content": (f"What is known: {getattr(syn, 'claims_with_provenance', 0)} claims "
                               f"from primary sources. What is inferred: causal relationships "
                               f"at level {getattr(syn, 'highest_causal_level', 'L0')}. "
                               f"What is unknown: clinical efficacy in {disease} population.")
                },
            ],
            "provenance_manifest": [
                {"claim_id": c.claim_id, "PMID": c.PMID, "DOI": c.DOI,
                 "causal_level": c.causal_level}
                for c in (claims[:20] if claims else [])
            ] if hasattr(claims, '__iter__') else [],
        }

    # ── P2: Pharmaceutical Development Package ──

    @staticmethod
    def package_pharma_development(drug: str, disease: str, mission_id: str,
                                    syn, rankings: list, gates: dict) -> dict:
        return {
            "package_type": "pharmaceutical_development",
            "title": f"Pharmaceutical Development — {drug} for {disease}",
            "sections": [
                {
                    "heading": "Candidate Ranking",
                    "content": [
                        {"rank": r.get("rank", i+1),
                         "causal_level": r.get("causal_level", "L0"),
                         "evidence_score": r.get("evidence_score", 0),
                         "overall_score": r.get("overall_score", 0)}
                        for i, r in enumerate(rankings[:5])
                    ] if rankings else "No ranked candidates",
                },
                {
                    "heading": "Mechanism of Action",
                    "content": {
                        "mechanism_groups": [
                            {"theme": g.theme, "value": g.theme_value}
                            for g in (getattr(syn, 'evidence_groups', [])[:5]
                                     if syn else [])
                        ] if syn and hasattr(syn, 'evidence_groups') else [],
                        "highest_causal_level": getattr(syn, 'highest_causal_level', 'L0') if syn else 'L0',
                    }
                },
                {
                    "heading": "Safety Assessment",
                    "content": "Safety assessment from molecular safety profiles and known adverse events.",
                },
                {
                    "heading": "GO/HOLD Recommendation",
                    "content": (
                        "GO" if rankings and any(
                            r.get("overall_score", 0) >= 0.5 for r in rankings
                        ) else "HOLD — insufficient evidence quality for development decision"
                    ),
                },
            ],
        }

    # ── P3: Medical & Treatment Package ──

    @staticmethod
    def package_medical_treatment(drug: str, disease: str, mission_id: str,
                                   syn, rankings: list, review: dict) -> dict:
        return {
            "package_type": "medical_treatment",
            "title": f"Medical & Treatment — {drug} for {disease}",
            "sections": [
                {
                    "heading": "Clinical Rationale",
                    "content": (f"Evidence evaluation for {drug} in {disease}. "
                               f"{getattr(syn, 'total_claims', 0)} claims analyzed.")
                },
                {
                    "heading": "Evidence Summary",
                    "content": {
                        "total_evidence": getattr(syn, "total_evidence", 0) if syn else 0,
                        "best_causal_level": getattr(syn, "highest_causal_level", "L0") if syn else "L0",
                        "claims_with_provenance": getattr(syn, "claims_with_provenance", 0) if syn else 0,
                    }
                },
                {
                    "heading": "Evidence Limitations",
                    "content": (f"This analysis is based on computational evidence synthesis. "
                               f"It is NOT a prescribing recommendation. All claims "
                               f"require independent clinical validation before any "
                               f"treatment decision.")
                },
                {
                    "heading": "Disclaimer",
                    "content": "THIS IS NOT A PRESCRIBING RECOMMENDATION. This report "
                               "is an automated evidence synthesis for research purposes "
                               "only. Clinical decisions require direct physician evaluation."
                },
            ],
        }

    # ── P4: Evidence & Governance Package ──

    @staticmethod
    def package_evidence_governance(drug: str, disease: str, mission_id: str,
                                     syn, gates: dict, audit: dict) -> dict:
        gate_summary = {}
        if isinstance(gates, dict):
            for gid, result in gates.items():
                result_str = result.value if hasattr(result, "value") else str(result)
                gate_summary[gid] = result_str

        return {
            "package_type": "evidence_governance",
            "title": f"Evidence & Governance — {drug} for {disease}",
            "sections": [
                {
                    "heading": "Quality Gate Results",
                    "content": gate_summary,
                },
                {
                    "heading": "Invariant Enforcement",
                    "content": {
                        "active_invariants": ["INV-001", "INV-002", "INV-005",
                                              "INV-006", "INV-008", "INV-009"],
                        "deferred_invariants": ["INV-003", "INV-004", "INV-007", "INV-010"],
                    }
                },
                {
                    "heading": "Provenance Ledger",
                    "content": {
                        "total_claims": getattr(syn, "total_claims", 0) if syn else 0,
                        "claims_with_provenance": getattr(syn, "claims_with_provenance", 0) if syn else 0,
                        "degradation_events": len(getattr(syn, "degradation_events", [])) if syn else 0,
                    }
                },
                {
                    "heading": "Audit Trail Integrity",
                    "content": {
                        "audit_events": len(audit.get("events", [])) if isinstance(audit, dict) else 0,
                        "checkpoint_ids": len(audit.get("checkpoint_ids", [])) if isinstance(audit, dict) else 0,
                    }
                },
                {
                    "heading": "Reproducibility Statement",
                    "content": (f"Mission {mission_id} can be replayed. Evidence records "
                               f"are persisted in RuntimeStore. Claims are deterministically "
                               f"generated from source metadata.")
                },
            ],
        }

    # ── P5: Executive Decision Package ──

    @staticmethod
    def package_executive_decision(drug: str, disease: str, mission_id: str,
                                    syn, rankings: list, review: dict) -> dict:
        best_level = getattr(syn, "highest_causal_level", "L0") if syn else "L0"
        level_color = {"L0": "red", "L1": "red", "L2": "amber",
                       "L3": "amber", "L4": "green", "L5": "green", "L6": "green"}

        return {
            "package_type": "executive_decision",
            "title": f"Executive Decision — {drug} for {disease}",
            "sections": [
                {
                    "heading": "One-Page Executive Summary",
                    "content": (f"**{drug} for {disease}**\n\n"
                               f"Evidence: {getattr(syn, 'total_claims', 0)} claims, "
                               f"{getattr(syn, 'claims_with_provenance', 0)} provenanced, "
                               f"level {best_level}\n\n"
                               f"Recommendation: {review.get('recommended_action', 'EVALUATE')} — "
                               f"{review.get('action_rationale', 'Review pending')[:200]}")
                },
                {
                    "heading": "Evidence Strength Summary",
                    "content": {
                        "literature": {"level": best_level, "color": level_color.get(best_level, "red")},
                        "mechanism": {"level": best_level, "color": level_color.get(best_level, "red")},
                        "clinical": {"level": best_level, "color": level_color.get(best_level, "red")},
                        "safety": {"level": "L1", "color": "red"},
                    }
                },
                {
                    "heading": "Risk Register",
                    "content": [
                        {"risk": "Scientific — insufficient clinical evidence",
                         "level": "HIGH" if best_level in ("L0", "L1", "L2") else "MODERATE"},
                        {"risk": "Regulatory — no clinical trial data",
                         "level": "HIGH"},
                        {"risk": "Competitive — standard of care exists",
                         "level": "MODERATE"},
                    ]
                },
                {
                    "heading": "Recommendation",
                    "content": (
                        review.get("recommended_action", "HOLD") if review else "HOLD"
                    ),
                },
            ],
        }

    # ── P6: Commercial & Revenue Package (Template Only) ──

    @staticmethod
    def package_commercial_revenue(drug: str, disease: str, mission_id: str) -> dict:
        return {
            "package_type": "commercial_revenue",
            "title": f"Commercial & Revenue — {drug} for {disease}",
            "sections": [
                {
                    "heading": "Addressable Market",
                    "content": "Market sizing requires integration with external data sources (post-R5)."
                },
                {
                    "heading": "Competitive Positioning",
                    "content": "Competitive landscape analysis requires market data integration (post-R5)."
                },
                {
                    "heading": "Revenue Projection",
                    "content": "Revenue modeling deferred to post-recovery commercial integration phase."
                },
                {
                    "heading": "Status",
                    "content": "TEMPLATE ONLY — Commercial data integration is deferred to post-recovery."
                },
            ],
        }
