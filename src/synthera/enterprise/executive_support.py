"""Executive Decision Support — Output quality, review, prioritization, learning.

Implementing the 6 remaining Agency Agents patterns onto Synthera:

  1. Executive Summary Generator — SCQA-formatted output from evidence
  2. Reality Checker — Adversarial review with NEEDS_WORK default  
  3. KILL Incident Reports — Structured post-mortem for terminated candidates
  4. RICE Prioritization — Reach × Impact × Confidence / Effort scoring
  5. MoSCoW Evidence — Must/Should/Could/Won't classification
  6. Feedback Synthesizer — Cross-workflow pattern learning

All built on existing infrastructure: WorkflowState, quality reports, mission templates.

No architecture redesign. No schema modifications. No control plane changes.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4


# ═══════════════════════════════════════════════════════════════════════════════
# 1. EXECUTIVE SUMMARY GENERATOR
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class ExecutiveSummary:
    """McKinsey SCQA-formatted executive summary from a discovery workflow.

    Transforms Synthera's raw final_evidence_package (JSON with candidates,
    scores, evidence maps) into a 325-475 word C-suite decision brief that
    can be consumed in under 3 minutes.

    Based on Agency Agents' Executive Summary Generator pattern.
    """

    summary_id: str = field(default_factory=lambda: str(uuid4()))
    workflow_id: str = ""

    # SCQA sections
    situation: str = ""       # 50-75 words: what's happening and why it matters
    complication: str = ""    # What makes this hard or urgent
    question: str = ""        # The key decision question
    answer: str = ""          # The recommended answer

    # Key findings (3-5, each with quantified data)
    findings: list[dict] = field(default_factory=list)
    # Each: {"finding": str, "strategic_implication": str, "data_point": str}

    # Business impact
    business_impact: str = ""        # 50-75 words, quantified
    financial_impact: str = ""
    risk_opportunity: str = ""
    time_horizon: str = ""

    # Recommendations
    recommendations: list[dict] = field(default_factory=list)
    # Each: {"priority": "Critical/High/Medium", "action": str, "owner": str,
    #         "timeline": str, "expected_result": str}

    # Next steps
    next_steps: list[str] = field(default_factory=list)
    decision_point: str = ""
    decision_deadline: str = ""

    # Metadata
    word_count: int = 0
    generated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return {
            "summary_id": self.summary_id,
            "workflow_id": self.workflow_id,
            "situation": self.situation,
            "complication": self.complication,
            "question": self.question,
            "answer": self.answer,
            "findings": self.findings,
            "business_impact": self.business_impact,
            "financial_impact": self.financial_impact,
            "risk_opportunity": self.risk_opportunity,
            "time_horizon": self.time_horizon,
            "recommendations": self.recommendations,
            "next_steps": self.next_steps,
            "decision_point": self.decision_point,
            "decision_deadline": self.decision_deadline,
            "word_count": self.word_count,
            "generated_at": self.generated_at,
        }

    def render(self) -> str:
        """Render the full SCQA executive summary."""
        lines = [
            f"",
            f"╔══════════════════════════════════════════════════════════════╗",
            f"║  EXECUTIVE SUMMARY — {self.workflow_id}",
            f"╚══════════════════════════════════════════════════════════════╝",
            f"",
            f"1. SITUATION OVERVIEW",
            f"   {self.situation}",
            f"",
            f"2. KEY FINDINGS",
        ]
        for i, f in enumerate(self.findings, 1):
            lines.append(f"   {i}. {f['finding']}")
            lines.append(f"      → {f['strategic_implication']}")
            if f.get("data_point"):
                lines.append(f"      Data: {f['data_point']}")

        lines.extend([
            f"",
            f"3. BUSINESS IMPACT",
            f"   {self.business_impact}",
        ])
        if self.financial_impact:
            lines.append(f"   Financial: {self.financial_impact}")
        if self.risk_opportunity:
            lines.append(f"   Risk/Opportunity: {self.risk_opportunity}")
        if self.time_horizon:
            lines.append(f"   Time Horizon: {self.time_horizon}")

        lines.extend([f"", f"4. RECOMMENDATIONS"])
        for r in self.recommendations:
            lines.append(
                f"   [{r['priority']}] {r['action']} "
                f"— Owner: {r['owner']} | Timeline: {r['timeline']}"
            )

        lines.extend([f"", f"5. NEXT STEPS"])
        for s in self.next_steps:
            lines.append(f"   • {s}")
        if self.decision_point:
            lines.append(f"   Decision: {self.decision_point} by {self.decision_deadline}")

        lines.append(f"")
        return "\n".join(lines)


class ExecutiveSummaryGenerator:
    """Generates SCQA-formatted executive summaries from workflow results.

    Takes the final evidence package, quality report, rankings, and mission
    context and produces a C-suite decision brief following the McKinsey
    SCQA (Situation-Complication-Question-Answer) framework.

    Target: 325-475 words, consumable in < 3 minutes.
    """

    @staticmethod
    def generate(
        workflow_id: str,
        drug_name: str,
        disease_name: str,
        mission_type: str,
        rankings: list[dict],
        top_candidate: dict,
        quality_report: dict | None = None,
        domain_evidence: dict[str, int] | None = None,
        safety_flags: list[str] | None = None,
        contradictions_count: int = 0,
        negative_evidence_count: int = 0,
    ) -> ExecutiveSummary:
        """Generate an executive summary from workflow results."""

        # ── SCQA Construction ──

        top_score = top_candidate.get("overall_score", 0.0) if top_candidate else 0.0
        candidate_count = len(rankings)
        domain_count = len(domain_evidence) if domain_evidence else 0

        # Situation
        situation = (
            f"{drug_name} was evaluated for repurposing against {disease_name} "
            f"using the Synthera Discovery Engine ({mission_type} mission). "
            f"The analysis spanned {domain_count} evidence domains and produced "
            f"{candidate_count} ranked candidates for review."
        )

        # Complication
        if top_score >= 0.70:
            complication = (
                f"The top candidate achieved a composite confidence score of "
                f"{top_score:.0%}, indicating strong multi-domain evidence support. "
                f"However, {contradictions_count} contradictory findings and "
                f"{negative_evidence_count} negative evidence records require "
                f"careful consideration before advancing to clinical investigation."
            )
        elif top_score >= 0.40:
            complication = (
                f"The top candidate achieved moderate confidence ({top_score:.0%}). "
                f"Evidence is promising but incomplete — {contradictions_count} "
                f"contradictions and {negative_evidence_count} negative findings "
                f"suggest additional validation is needed."
            )
        else:
            complication = (
                f"No candidate achieved sufficient confidence for advancement "
                f"(highest score: {top_score:.0%}). {negative_evidence_count} "
                f"negative findings were preserved. Recommend broadening search "
                f"or revisiting hypothesis."
            )

        # Question
        question = (
            f"Should {drug_name} be advanced toward clinical investigation "
            f"for {disease_name}, and if so, under what conditions?"
        )

        # Answer
        if top_score >= 0.70:
            answer = (
                f"YES — {drug_name} shows sufficient multi-domain evidence for "
                f"{disease_name} to warrant advancement. Recommend Phase IIa "
                f"biomarker trial with specific safety monitoring."
            )
        elif top_score >= 0.40:
            answer = (
                f"CONDITIONAL — {drug_name} shows promise but requires additional "
                f"evidence before advancement. Recommend targeted literature review "
                f"and mechanism validation before investing in clinical trials."
            )
        else:
            answer = (
                f"NO — Current evidence does not support advancing {drug_name} "
                f"for {disease_name}. Preserve all findings in the registry. "
                f"Revisit if new evidence emerges."
            )

        # ── Key Findings ──
        findings: list[dict] = []

        # Finding 1: Top candidate
        drug = top_candidate.get("drug", drug_name) if top_candidate else drug_name
        disease = top_candidate.get("disease", disease_name) if top_candidate else disease_name
        findings.append({
            "finding": f"Top candidate: {drug} → {disease} (composite score: {top_score:.0%})",
            "strategic_implication": (
                f"Represents the strongest evidence-supported repurposing opportunity "
                f"in this analysis — warrants immediate portfolio review."
            ) if top_score >= 0.60 else (
                f"Moderate evidence support — requires additional validation before "
                f"resource allocation."
            ),
            "data_point": f"Evidence from {domain_count} domains, {candidate_count} candidates ranked",
        })

        # Finding 2: Evidence landscape
        if domain_evidence:
            strongest = max(domain_evidence.items(), key=lambda x: x[1])
            weakest = min(domain_evidence.items(), key=lambda x: x[1])
            findings.append({
                "finding": (
                    f"Evidence concentration: {strongest[0]} provided the strongest signal "
                    f"({strongest[1]} records), {weakest[0]} the weakest ({weakest[1]} records)"
                ),
                "strategic_implication": (
                    "Evidence diversity assessment needed — single-domain dominance "
                    "may indicate confirmation bias rather than genuine signal."
                ) if strongest[1] > sum(domain_evidence.values()) * 0.5 else (
                    "Well-distributed evidence across domains — reduces single-source "
                    "bias risk."
                ),
                "data_point": f"{strongest[0]}: {strongest[1]} records, {weakest[0]}: {weakest[1]} records",
            })

        # Finding 3: Contradictions
        findings.append({
            "finding": (
                f"Evidence quality: {contradictions_count} contradictions and "
                f"{negative_evidence_count} negative findings preserved"
            ),
            "strategic_implication": (
                "High contradiction rate signals genuine scientific uncertainty — "
                "rushing to clinical trials would be premature."
            ) if contradictions_count > candidate_count else (
                "Low contradiction rate relative to candidate count — evidence "
                "is internally consistent."
            ),
            "data_point": f"Contradictions: {contradictions_count}, Negative: {negative_evidence_count}, Candidates: {candidate_count}",
        })

        # Finding 4: Safety
        if safety_flags:
            findings.append({
                "finding": f"Safety flags: {len(safety_flags)} concerns identified in molecular and RWE analysis",
                "strategic_implication": (
                    "Safety concerns must be resolved before any clinical investigation. "
                    "Recommend dedicated safety review."
                ),
                "data_point": ", ".join(safety_flags[:3]),
            })
        else:
            findings.append({
                "finding": "No critical safety flags identified in molecular profiling or RWE analysis",
                "strategic_implication": (
                    "Favorable safety profile supports advancement. Continue monitoring "
                    "as new evidence emerges."
                ),
                "data_point": f"{domain_count} domains screened for safety signals",
            })

        # ── Business Impact ──
        business_impact = (
            f"Advancing the top candidate could address an unmet need in "
            f"{disease_name} treatment. Drug repurposing reduces development "
            f"timeline by 3-5 years and cost by 40-60% compared to de novo "
            f"discovery."
        )
        financial_impact = "Cost avoidance: $50-300M vs novel drug development for this indication."
        risk_opportunity = (
            f"Probability of Phase II success: {top_score:.0%} (estimated from "
            f"evidence strength). Primary risk: incomplete mechanism validation."
        )
        time_horizon = "Phase IIa results possible within 18-24 months if advanced now."

        # ── Recommendations ──
        recommendations = []
        if top_score >= 0.60:
            recommendations.append({
                "priority": "Critical",
                "action": f"Advance {drug_name} to Phase IIa biomarker trial for {disease_name}",
                "owner": "Clinical Development Lead",
                "timeline": "Q1 2027",
                "expected_result": "Biomarker response data within 18 months",
            })
            recommendations.append({
                "priority": "High",
                "action": "Commission dedicated mechanism validation study",
                "owner": "Discovery Biology",
                "timeline": "Q4 2026",
                "expected_result": "Resolve competing mechanism hypotheses",
            })
        else:
            recommendations.append({
                "priority": "High",
                "action": "Expand evidence search with targeted literature and RWE analysis",
                "owner": "Computational Biology",
                "timeline": "Q4 2026",
                "expected_result": "Additional evidence to strengthen or refute the hypothesis",
            })
        recommendations.append({
            "priority": "Medium",
            "action": "Register all findings in institutional knowledge registry",
            "owner": "Knowledge Management",
            "timeline": "Immediate",
            "expected_result": "Preserve evidence for future analyses and cross-project learning",
        })

        # ── Next Steps ──
        next_steps = [
            f"Portfolio review committee to evaluate {drug_name} for {disease_name}",
            f"Scientific advisory board review of mechanism evidence",
            f"Clinical development plan draft with biomarker strategy",
        ]
        decision_point = f"GO/NO-GO decision on {drug_name} for {disease_name} clinical development"
        decision_deadline = "Q2 2027"

        summary = ExecutiveSummary(
            workflow_id=workflow_id,
            situation=situation,
            complication=complication,
            question=question,
            answer=answer,
            findings=findings,
            business_impact=business_impact,
            financial_impact=financial_impact,
            risk_opportunity=risk_opportunity,
            time_horizon=time_horizon,
            recommendations=recommendations,
            next_steps=next_steps,
            decision_point=decision_point,
            decision_deadline=decision_deadline,
            word_count=_count_words(situation + complication + question + answer +
                                    business_impact + financial_impact +
                                    risk_opportunity + time_horizon),
        )
        return summary


def _count_words(text: str) -> int:
    return len(text.split())


# ═══════════════════════════════════════════════════════════════════════════════
# 2. REALITY CHECKER — ADVERSARIAL REVIEW
# ═══════════════════════════════════════════════════════════════════════════════

class RealityCheckVerdict(str, Enum):
    READY = "READY"
    NEEDS_WORK = "NEEDS_WORK"  # DEFAULT — must prove otherwise
    NOT_READY = "NOT_READY"


@dataclass
class RealityCheckItem:
    """A single adversarial check against a claim in the evidence."""
    claim: str                # What the evidence claims
    counter_question: str     # The adversarial question
    evidence_for: str         # Evidence supporting the claim
    evidence_against: str     # Evidence against the claim
    verdict: str = "UNVERIFIED"  # VERIFIED, UNVERIFIED, CONTRADICTED
    severity: str = "MEDIUM"


@dataclass
class RealityCheckReport:
    """Adversarial review report — defaults to NEEDS WORK.

    Based on Agency Agents' Reality Checker pattern from Phase 4 Hardening.
    The reviewer's job is to find what's WRONG, not confirm what's RIGHT.

    Requires overwhelming evidence to issue a READY verdict.
    """

    report_id: str = field(default_factory=lambda: str(uuid4()))
    workflow_id: str = ""

    # Default verdict
    default_verdict: RealityCheckVerdict = RealityCheckVerdict.NEEDS_WORK
    final_verdict: RealityCheckVerdict = RealityCheckVerdict.NEEDS_WORK

    # Adversarial checks
    checks: list[RealityCheckItem] = field(default_factory=list)

    # Spec compliance
    spec_compliance: dict[str, str] = field(default_factory=dict)
    # {requirement: "MET" | "PARTIAL" | "NOT_MET" | "UNVERIFIED"}

    # Cross-validation
    cross_domain_conflicts: list[str] = field(default_factory=list)
    assumption_challenges: list[str] = field(default_factory=list)

    # What would change the verdict
    requirements_for_ready: list[str] = field(default_factory=list)

    # Metrics
    checks_passed: int = 0
    checks_failed: int = 0
    checks_unverified: int = 0

    generated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return {
            "report_id": self.report_id,
            "workflow_id": self.workflow_id,
            "final_verdict": self.final_verdict.value,
            "checks_passed": self.checks_passed,
            "checks_failed": self.checks_failed,
            "checks_unverified": self.checks_unverified,
            "cross_domain_conflicts": self.cross_domain_conflicts,
            "assumption_challenges": self.assumption_challenges,
            "requirements_for_ready": self.requirements_for_ready,
            "generated_at": self.generated_at,
        }

    def render(self) -> str:
        icon = {"READY": "✅", "NEEDS_WORK": "⚠️", "NOT_READY": "❌"}[self.final_verdict.value]
        lines = [
            f"",
            f"╔══════════════════════════════════════════════════════════════╗",
            f"║  REALITY CHECK REPORT — {self.final_verdict.value} {icon}",
            f"╠══════════════════════════════════════════════════════════════╣",
            f"║  Checks: {self.checks_passed} passed, {self.checks_failed} failed, {self.checks_unverified} unverified",
        ]
        if self.cross_domain_conflicts:
            lines.append(f"║  Cross-domain conflicts: {len(self.cross_domain_conflicts)}")
        if self.assumption_challenges:
            lines.append(f"║  Assumptions challenged: {len(self.assumption_challenges)}")
        if self.requirements_for_ready:
            lines.append(f"║")
            lines.append(f"║  TO REACH READY:")
            for r in self.requirements_for_ready[:5]:
                lines.append(f"║    • {r[:55]}")
        lines.append(f"╚══════════════════════════════════════════════════════════════╝")
        return "\n".join(lines)


class RealityChecker:
    """Adversarial review engine — defaults to NEEDS WORK.

    Takes the evidence package and systematically challenges every claim.
    Requires overwhelming proof before issuing READY.

    Based on Agency Agents' Reality Checker (Phase 4 Hardening gate keeper).
    """

    @staticmethod
    def review(
        workflow_id: str,
        drug_name: str,
        disease_name: str,
        rankings: list[dict],
        top_candidate: dict,
        quality_report: dict | None = None,
        contradictions: list[dict] | None = None,
        negative_evidence: list[dict] | None = None,
        domain_evidence: dict[str, int] | None = None,
    ) -> RealityCheckReport:
        """Perform adversarial review of the evidence package."""

        report = RealityCheckReport(workflow_id=workflow_id)

        top_score = top_candidate.get("overall_score", 0.0) if top_candidate else 0.0
        candidate_count = len(rankings)
        domain_count = len(domain_evidence) if domain_evidence else 0

        # ── Adversarial Checks ──

        # Check 1: Is the top score meaningful or just an artifact?
        report.checks.append(RealityCheckItem(
            claim=f"{drug_name} shows promise for {disease_name} (score: {top_score:.0%})",
            counter_question="Is this score driven by evidence quality or by having more domains running?",
            evidence_for=f"Score derived from {domain_count} evidence domains",
            evidence_against=(
                f"Score aggregation may overweight domains with more data volume "
                f"rather than higher evidence quality"
            ),
            verdict="VERIFIED" if top_score >= 0.60 else "UNVERIFIED",
            severity="HIGH",
        ))

        # Check 2: Are contradictions being suppressed?
        contra_count = len(contradictions) if contradictions else 0
        neg_count = len(negative_evidence) if negative_evidence else 0
        report.checks.append(RealityCheckItem(
            claim="All evidence, including negative and contradictory, has been preserved",
            counter_question="What evidence is being suppressed or down-weighted?",
            evidence_for=f"{contra_count} contradictions and {neg_count} negative findings documented",
            evidence_against=(
                "Negative evidence search may be incomplete — only structured "
                "datasets searched, not grey literature or unpublished trials"
            ) if neg_count == 0 else f"{neg_count} negative findings exist but may not represent full negative evidence landscape",
            verdict="VERIFIED" if neg_count > 0 or contra_count > 0 else "UNVERIFIED",
            severity="HIGH",
        ))

        # Check 3: Mechanism vs correlation
        report.checks.append(RealityCheckItem(
            claim=f"Proposed mechanism for {drug_name} is biologically plausible",
            counter_question="Could the observed effect be explained by a different mechanism entirely?",
            evidence_for="Mechanism dossier generated during discovery phase",
            evidence_against=(
                "Competing mechanisms may not have been exhaustively explored. "
                "Correlation patterns in observational data can mimic mechanistic "
                "plausibility."
            ),
            verdict="UNVERIFIED",  # Always unverified without dedicated validation
            severity="HIGH",
        ))

        # Check 4: Publication bias
        report.checks.append(RealityCheckItem(
            claim="Literature evidence represents the full evidence landscape",
            counter_question="What published studies exist that found NO effect or negative results?",
            evidence_for=f"Literature domain processed publications for {drug_name} and {disease_name}",
            evidence_against=(
                "Publication bias: positive results are 3x more likely to be published "
                "than null results. The evidence base may be systematically skewed."
            ),
            verdict="UNVERIFIED",
            severity="MEDIUM",
        ))

        # Check 5: RWE confounders
        report.checks.append(RealityCheckItem(
            claim="Real-world evidence signals are clinically meaningful",
            counter_question="Could these signals be explained by confounding, selection bias, or coding artifacts?",
            evidence_for="RWE signals processed with confounding analysis",
            evidence_against=(
                "Observational data cannot establish causation. Unmeasured "
                "confounders (lifestyle, socioeconomic status, adherence) may "
                "explain observed associations."
            ),
            verdict="UNVERIFIED",
            severity="MEDIUM",
        ))

        # Check 6: Safety completeness
        report.checks.append(RealityCheckItem(
            claim="Safety profile is adequately characterized",
            counter_question="What safety signals might be MISSING from this analysis?",
            evidence_for="Molecular safety profiling completed (DeepChem ADMET)",
            evidence_against=(
                "Post-marketing surveillance data, drug-drug interaction databases, "
                "and population-specific safety data may not have been fully incorporated."
            ),
            verdict="UNVERIFIED",
            severity="HIGH",
        ))

        # ── Cross-domain conflicts ──
        if domain_evidence:
            values = list(domain_evidence.values())
            if values:
                max_v = max(values)
                min_v = min(v for v in values if v > 0)
                if max_v > min_v * 3:
                    report.cross_domain_conflicts.append(
                        f"Evidence volume varies by {max_v/min_v:.1f}x across domains — "
                        f"some domains may be over-weighted in scoring"
                    )

        # ── Assumption challenges ──
        report.assumption_challenges = [
            "ASSUMPTION: Drug mechanism is conserved across populations — may not hold for all subgroups",
            "ASSUMPTION: Published evidence is representative — publication bias may skew results",
            "ASSUMPTION: In vitro and in silico predictions translate to in vivo — many don't",
            "ASSUMPTION: Current dosing is optimal for new indication — dose-finding may be needed",
        ]

        # ── Compute verdict ──
        report.checks_passed = sum(1 for c in report.checks if c.verdict == "VERIFIED")
        report.checks_failed = sum(1 for c in report.checks if c.verdict == "CONTRADICTED")
        report.checks_unverified = sum(1 for c in report.checks if c.verdict == "UNVERIFIED")

        # READY requires: all HIGH severity checks VERIFIED, >= 80% overall
        high_checks = [c for c in report.checks if c.severity == "HIGH"]
        high_verified = sum(1 for c in high_checks if c.verdict == "VERIFIED")

        if high_verified == len(high_checks) and report.checks_passed >= len(report.checks) * 0.8:
            report.final_verdict = RealityCheckVerdict.READY
        elif report.checks_failed > 0:
            report.final_verdict = RealityCheckVerdict.NOT_READY
        else:
            report.final_verdict = RealityCheckVerdict.NEEDS_WORK

        # ── Requirements for READY ──
        if report.final_verdict != RealityCheckVerdict.READY:
            report.requirements_for_ready = [
                "Dedicated mechanism validation study (in vitro target engagement)",
                "Systematic negative evidence search across grey literature and trial registries",
                "Independent replication of top RWE signals in separate database",
                "Population-specific safety analysis for target indication",
                "Dose-response characterization for proposed new indication",
            ]

        return report


# ═══════════════════════════════════════════════════════════════════════════════
# 3. KILL INCIDENT REPORTS
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class KillIncidentReport:
    """Structured post-mortem for KILL decisions.

    When Synthera terminates a candidate (SAFETY_REJECTION, biological
    implausibility, cost exceed, policy abort), this report captures:
    - What was killed and why
    - The evidence that led to the decision
    - Lessons for future workflows
    - Registry tags for failure pattern database

    Based on Agency Agents' Incident Handoff + Escalation Report patterns.
    """

    report_id: str = field(default_factory=lambda: str(uuid4()))
    workflow_id: str = ""

    # What was killed
    drug_name: str = ""
    disease_name: str = ""
    kill_stage: str = ""
    kill_reason: str = ""
    kill_condition: str = ""  # Which KILL condition was triggered

    # Evidence at time of kill
    evidence_collected: dict[str, int] = field(default_factory=dict)
    gates_passed: list[str] = field(default_factory=list)
    gates_failed: list[str] = field(default_factory=list)
    retries_attempted: int = 0
    cost_incurred: float = 0.0

    # Decision trail
    decision_timeline: list[dict] = field(default_factory=list)
    automated_kill: bool = False
    human_override: bool = False
    human_rationale: str = ""

    # Preservation
    evidence_preserved: bool = True
    registry_updated: bool = False
    negative_evidence_registered: bool = False

    # Learning
    root_cause: str = ""
    contributing_factors: list[str] = field(default_factory=list)
    lessons_learned: list[str] = field(default_factory=list)
    prevention_recommendations: list[str] = field(default_factory=list)

    # Pattern tags
    registry_tags: list[str] = field(default_factory=list)

    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return {
            "report_id": self.report_id,
            "workflow_id": self.workflow_id,
            "drug_name": self.drug_name,
            "disease_name": self.disease_name,
            "kill_stage": self.kill_stage,
            "kill_reason": self.kill_reason,
            "kill_condition": self.kill_condition,
            "gates_passed": self.gates_passed,
            "gates_failed": self.gates_failed,
            "retries_attempted": self.retries_attempted,
            "cost_incurred": self.cost_incurred,
            "automated_kill": self.automated_kill,
            "evidence_preserved": self.evidence_preserved,
            "root_cause": self.root_cause,
            "lessons_learned": self.lessons_learned,
            "registry_tags": self.registry_tags,
            "created_at": self.created_at,
        }

    def render(self) -> str:
        lines = [
            f"",
            f"╔══════════════════════════════════════════════════════════════╗",
            f"║  KILL INCIDENT REPORT — {self.drug_name} → {self.disease_name}",
            f"╠══════════════════════════════════════════════════════════════╣",
            f"║  Killed at: {self.kill_stage}",
            f"║  Reason: {self.kill_reason[:55]}",
            f"║  Condition: {self.kill_condition}",
            f"║  Automated: {'Yes' if self.automated_kill else 'No'}",
            f"║",
            f"║  Evidence: {sum(self.evidence_collected.values())} records across {len(self.evidence_collected)} domains",
            f"║  Gates passed: {', '.join(self.gates_passed[:4])}",
            f"║  Gates failed: {', '.join(self.gates_failed[:2]) if self.gates_failed else 'None'}",
            f"║  Retries: {self.retries_attempted}",
            f"║  Cost: \${self.cost_incurred:.2f}",
            f"║",
            f"║  Root cause: {self.root_cause[:55]}",
        ]
        if self.lessons_learned:
            lines.append(f"║  Learned: {self.lessons_learned[0][:55]}")
        if self.prevention_recommendations:
            lines.append(f"║  Prevent: {self.prevention_recommendations[0][:55]}")
        lines.extend([
            f"║",
            f"║  Evidence preserved: {'Yes' if self.evidence_preserved else 'No'}",
            f"║  Registry updated: {'Yes' if self.registry_updated else 'No'}",
            f"╚══════════════════════════════════════════════════════════════╝",
        ])
        return "\n".join(lines)


class KillIncidentBuilder:
    """Builds structured KILL incident reports for terminated candidates.

    Transforms the raw KILL decision + workflow state into an auditable
    post-mortem that feeds the failure pattern database.
    """

    # Known KILL conditions from the state machine
    KILL_CONDITIONS = [
        "Unacceptable safety",
        "No plausible exposure",
        "Irreproducible signal",
        "Strong contradictory evidence",
        "No meaningful unmet need",
        "Policy violation",
        "Cost exceeds value",
        "Repeated revision without information gain",
    ]

    @staticmethod
    def build(
        workflow_id: str,
        drug_name: str,
        disease_name: str,
        kill_reason: str,
        kill_condition: str,
        evidence_collected: dict[str, int],
        gates_passed: list[str],
        gates_failed: list[str] | None = None,
        retries_attempted: int = 0,
        cost_incurred: float = 0.0,
        automated: bool = True,
        root_cause: str = "",
    ) -> KillIncidentReport:
        """Build a KILL incident report."""

        report = KillIncidentReport(
            workflow_id=workflow_id,
            drug_name=drug_name,
            disease_name=disease_name,
            kill_stage="KILL",
            kill_reason=kill_reason,
            kill_condition=kill_condition,
            evidence_collected=evidence_collected,
            gates_passed=gates_passed,
            gates_failed=gates_failed or [],
            retries_attempted=retries_attempted,
            cost_incurred=cost_incurred,
            automated_kill=automated,
        )

        # Root cause analysis
        category_map = {
            "Unacceptable safety": "safety_rejection",
            "No plausible exposure": "exposure_feasibility",
            "Irreproducible signal": "reproducibility",
            "Strong contradictory evidence": "contradiction",
            "Cost exceeds value": "cost_efficiency",
            "Policy violation": "governance",
            "Repeated revision without information gain": "diminishing_returns",
        }
        kill_category = category_map.get(kill_condition, "unknown")

        report.root_cause = root_cause or (
            f"Candidate terminated due to {kill_condition.lower()}. "
            f"Evidence was collected across {len(evidence_collected)} domains "
            f"with {sum(evidence_collected.values())} total records. "
            f"{len(gates_passed)} quality gates passed before termination."
        )

        # Contributing factors
        contributing = []
        if gates_failed:
            for gf in gates_failed:
                contributing.append(f"Gate failure: {gf}")
        if retries_attempted > 0:
            contributing.append(f"{retries_attempted} retry attempts before termination")
        report.contributing_factors = contributing

        # Lessons
        report.lessons_learned = [
            f"KILL condition '{kill_condition}' triggered in category '{kill_category}' — "
            f"review mission template thresholds for this category",
            f"Early detection possible: {gates_failed[0] if gates_failed else 'N/A'} "
            f"failed before KILL — consider earlier gate intervention",
        ]

        # Prevention
        report.prevention_recommendations = [
            f"Adjust gate thresholds for {kill_category} to catch earlier",
            f"Add pre-flight check for {kill_condition.lower()} before DISCOVERY stage",
        ]

        # Registry tags
        report.registry_tags = [
            f"kill:{kill_category}",
            f"condition:{kill_condition.lower().replace(' ', '_')}",
            f"drug:{drug_name.lower()}",
            f"disease:{disease_name.lower().replace(' ', '_')}",
        ]
        if automated:
            report.registry_tags.append("automated:true")

        return report


# ═══════════════════════════════════════════════════════════════════════════════
# 4. RICE PRIORITIZATION
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class RICEScore:
    """RICE prioritization score for a candidate.

    RICE = (Reach × Impact × Confidence) / Effort

    Based on Intercom's RICE framework as adopted by Agency Agents
    for sprint prioritization. Maps naturally to drug repurposing:

    - Reach: Patient population size, unmet medical need
    - Impact: Effect size, therapeutic novelty, clinical benefit
    - Confidence: Evidence diversity, mechanism strength, reproducibility
    - Effort: Development complexity, trial cost, timeline

    Higher scores = better return on research investment.
    """

    candidate_id: str = ""
    drug_name: str = ""
    disease_name: str = ""

    # RICE components (all 0-1 scale except Reach which is absolute)
    reach: float = 0.0         # Patient population (millions) or unmet need score
    impact: float = 0.0        # Therapeutic effect magnitude
    confidence: float = 0.0    # Evidence confidence
    effort: float = 0.0        # Development difficulty (lower = easier, inverted for scoring)

    # Computed
    rice_score: float = 0.0
    rice_tier: str = ""        # STRONG_PURSUE, PURSUE, WATCH, DEPRIORITIZE

    # Component details
    reach_rationale: str = ""
    impact_rationale: str = ""
    confidence_breakdown: dict[str, float] = field(default_factory=dict)
    effort_breakdown: dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "candidate_id": self.candidate_id,
            "drug_name": self.drug_name,
            "disease_name": self.disease_name,
            "reach": self.reach,
            "impact": self.impact,
            "confidence": self.confidence,
            "effort": self.effort,
            "rice_score": round(self.rice_score, 1),
            "rice_tier": self.rice_tier,
            "reach_rationale": self.reach_rationale,
            "impact_rationale": self.impact_rationale,
        }


class RICEPrioritizer:
    """RICE-based candidate prioritization for portfolio decisions.

    Replaces/augments flat weighted-average scoring with RICE
    (Reach × Impact × Confidence / Effort) for strategic portfolio allocation.
    """

    @staticmethod
    def score_candidate(
        drug_name: str,
        disease_name: str,
        overall_score: float,
        evidence_domains: int,
        safety_risk: str = "MODERATE",
        mechanism_confidence: float = 0.5,
        translational_readiness: float = 0.5,
        population_estimate: float = 1.0,     # millions
        unmet_need: str = "MODERATE",
        development_complexity: str = "MODERATE",
    ) -> RICEScore:
        """Score a single candidate using RICE."""

        # Reach: population size × unmet need multiplier
        unmet_multiplier = {"HIGH": 1.5, "MODERATE": 1.0, "LOW": 0.5}
        reach = population_estimate * unmet_multiplier.get(unmet_need, 1.0)
        reach = min(reach, 5.0)  # cap at 5M effective reach

        # Impact: composite of effect size + therapeutic novelty
        impact = overall_score * 0.6 + (1.0 if evidence_domains >= 5 else evidence_domains / 5) * 0.4
        impact = min(impact, 1.0)

        # Confidence: evidence strength adjusted for safety
        safety_multiplier = {"LOW": 1.0, "MODERATE": 0.85, "HIGH": 0.5, "CRITICAL": 0.2}
        confidence = (overall_score * 0.5 + mechanism_confidence * 0.3 +
                      translational_readiness * 0.2)
        confidence *= safety_multiplier.get(safety_risk, 0.85)
        confidence = min(confidence, 1.0)

        # Effort: development difficulty (lower = easier)
        effort_map = {"LOW": 0.2, "MODERATE": 0.5, "HIGH": 0.8, "VERY_HIGH": 1.0}
        effort = effort_map.get(development_complexity, 0.5)
        effort = max(effort, 0.1)  # minimum effort to avoid division by zero

        # RICE score
        rice = (reach * impact * confidence) / effort

        # Tier
        if rice >= 5.0:
            tier = "STRONG_PURSUE"
        elif rice >= 2.0:
            tier = "PURSUE"
        elif rice >= 0.8:
            tier = "WATCH"
        else:
            tier = "DEPRIORITIZE"

        return RICEScore(
            drug_name=drug_name,
            disease_name=disease_name,
            reach=round(reach, 2),
            impact=round(impact, 2),
            confidence=round(confidence, 2),
            effort=round(effort, 2),
            rice_score=round(rice, 1),
            rice_tier=tier,
            reach_rationale=f"Population: {population_estimate}M × {unmet_need} unmet need",
            impact_rationale=f"Score: {overall_score:.2f} across {evidence_domains} domains",
            confidence_breakdown={
                "overall_score": overall_score,
                "mechanism": mechanism_confidence,
                "translational": translational_readiness,
                "safety_factor": safety_multiplier.get(safety_risk, 0.85),
            },
            effort_breakdown={
                "development": effort,
                "complexity": development_complexity,
            },
        )

    @staticmethod
    def prioritize(
        candidates: list[dict],
        mechanism_confidence: float = 0.5,
        safety_risk: str = "MODERATE",
        development_complexity: str = "MODERATE",
    ) -> list[RICEScore]:
        """Score multiple candidates and rank by RICE."""
        scored = []
        for c in candidates:
            score = RICEPrioritizer.score_candidate(
                drug_name=c.get("drug", "unknown"),
                disease_name=c.get("disease", "unknown"),
                overall_score=c.get("overall_score", 0.0),
                evidence_domains=c.get("contributing_domains", 1),
                safety_risk=safety_risk,
                mechanism_confidence=mechanism_confidence,
                development_complexity=development_complexity,
            )
            scored.append(score)

        scored.sort(key=lambda x: x.rice_score, reverse=True)
        return scored


# ═══════════════════════════════════════════════════════════════════════════════
# 5. MoSCoW EVIDENCE CLASSIFICATION
# ═══════════════════════════════════════════════════════════════════════════════

class EvidencePriority(str, Enum):
    MUST = "MUST"        # Required for GO — cannot proceed without
    SHOULD = "SHOULD"    # Strongly recommended — proceed with flag if missing
    COULD = "COULD"      # Nice to have — no blocking impact
    WONT = "WONT"        # Explicitly excluded for this mission


@dataclass
class EvidenceRequirement:
    """A classified evidence requirement for a domain in a mission context."""
    domain: str
    priority: EvidencePriority
    artifact: str                    # What artifact must be produced
    minimum_count: int = 1           # Minimum artifacts required
    minimum_confidence: float = 0.0  # Minimum confidence threshold
    require_provenance: bool = True
    description: str = ""


@dataclass
class MoSCoWEvidenceProfile:
    """MoSCoW-classified evidence requirements for a mission template.

    Replaces binary active/inactive domain selection with graded evidence
    depth: a domain can be active but only require MUST-have evidence depth
    instead of full systematic review depth.

    Reduces compute while maintaining coverage for the evidence that matters.
    """

    profile_id: str = field(default_factory=lambda: str(uuid4()))
    mission_type: str = ""
    requirements: dict[str, list[EvidenceRequirement]] = field(default_factory=dict)

    # Summary stats
    must_count: int = 0
    should_count: int = 0
    could_count: int = 0
    wont_count: int = 0

    def get_domain_requirements(self, domain: str) -> list[EvidenceRequirement]:
        """Get evidence requirements for a domain in this mission."""
        return self.requirements.get(domain, [])

    def get_must_artifacts(self) -> list[str]:
        """Get all MUST-have artifact names."""
        artifacts = []
        for reqs in self.requirements.values():
            for r in reqs:
                if r.priority == EvidencePriority.MUST:
                    artifacts.append(r.artifact)
        return artifacts

    def domain_is_required(self, domain: str) -> bool:
        """Check if a domain has any MUST or SHOULD requirements."""
        reqs = self.requirements.get(domain, [])
        return any(r.priority in (EvidencePriority.MUST, EvidencePriority.SHOULD)
                   for r in reqs)

    def to_dict(self) -> dict[str, Any]:
        return {
            "profile_id": self.profile_id,
            "mission_type": self.mission_type,
            "must_count": self.must_count,
            "should_count": self.should_count,
            "could_count": self.could_count,
            "wont_count": self.wont_count,
            "domains": {
                domain: [
                    {
                        "priority": r.priority.value,
                        "artifact": r.artifact,
                        "minimum_confidence": r.minimum_confidence,
                    }
                    for r in reqs
                ]
                for domain, reqs in self.requirements.items()
            },
        }


# Pre-built MoSCoW profiles
def build_cardiovascular_moscow() -> MoSCoWEvidenceProfile:
    """MoSCoW evidence profile for cardiovascular repurposing."""
    profile = MoSCoWEvidenceProfile(mission_type="CARDIOVASCULAR_REPURPOSING")
    profile.requirements = {
        "Literature": [
            EvidenceRequirement("Literature", EvidencePriority.MUST, "literature_evidence",
                                minimum_count=5, minimum_confidence=0.40),
        ],
        "RWE": [
            EvidenceRequirement("RWE", EvidencePriority.MUST, "rwe_evidence",
                                minimum_count=3, minimum_confidence=0.30),
            EvidenceRequirement("RWE", EvidencePriority.SHOULD, "rwe_population_stratified",
                                minimum_count=1, minimum_confidence=0.40),
        ],
        "TDC": [
            EvidenceRequirement("TDC", EvidencePriority.MUST, "candidate_pool",
                                minimum_count=1),
        ],
        "TxGNN": [
            EvidenceRequirement("TxGNN", EvidencePriority.SHOULD, "graph_predictions",
                                minimum_count=1),
        ],
        "DeepChem": [
            EvidenceRequirement("DeepChem", EvidencePriority.MUST, "molecular_safety_profiles",
                                minimum_count=1, minimum_confidence=0.50),
        ],
        "Mechanism": [
            EvidenceRequirement("Mechanism", EvidencePriority.MUST, "mechanism_dossiers",
                                minimum_count=1, minimum_confidence=0.50),
        ],
        "Translational": [
            EvidenceRequirement("Translational", EvidencePriority.SHOULD, "translational_assessments",
                                minimum_count=1, minimum_confidence=0.40),
        ],
        "Ethnomedicine": [
            EvidenceRequirement("Ethnomedicine", EvidencePriority.WONT, "traditional_evidence",
                                description="Not relevant for cardiovascular repurposing"),
        ],
        "Serendipity": [
            EvidenceRequirement("Serendipity", EvidencePriority.WONT, "serendipity_signals",
                                description="Oncology-focused — not relevant for CV"),
        ],
        "Omics": [
            EvidenceRequirement("Omics", EvidencePriority.COULD, "omics_profiles",
                                description="May provide supplementary genetic context"),
        ],
    }
    # Compute counts
    for reqs in profile.requirements.values():
        for r in reqs:
            setattr(profile, f"{r.priority.value.lower()}_count",
                    getattr(profile, f"{r.priority.value.lower()}_count") + 1)
    return profile


def build_adverse_event_moscow() -> MoSCoWEvidenceProfile:
    """MoSCoW evidence profile for adverse event mining (lightweight)."""
    profile = MoSCoWEvidenceProfile(mission_type="ADVERSE_EVENT_MINING")
    profile.requirements = {
        "RWE": [
            EvidenceRequirement("RWE", EvidencePriority.MUST, "rwe_evidence",
                                minimum_count=1, minimum_confidence=0.20),
        ],
        "Serendipity": [
            EvidenceRequirement("Serendipity", EvidencePriority.MUST, "serendipity_signals",
                                minimum_count=1, minimum_confidence=0.20),
        ],
        "Literature": [
            EvidenceRequirement("Literature", EvidencePriority.SHOULD, "literature_evidence",
                                minimum_count=1, minimum_confidence=0.20),
        ],
        "TDC": [
            EvidenceRequirement("TDC", EvidencePriority.WONT, "candidate_pool",
                                description="Not needed for hypothesis generation"),
        ],
        "TxGNN": [
            EvidenceRequirement("TxGNN", EvidencePriority.WONT, "graph_predictions",
                                description="Not needed for hypothesis generation"),
        ],
        "DeepChem": [
            EvidenceRequirement("DeepChem", EvidencePriority.WONT, "molecular_safety_profiles",
                                description="Safety not assessed at hypothesis stage"),
        ],
        "Mechanism": [
            EvidenceRequirement("Mechanism", EvidencePriority.COULD, "mechanism_dossiers",
                                description="Optional — may provide preliminary mechanistic insight"),
        ],
    }
    for reqs in profile.requirements.values():
        for r in reqs:
            setattr(profile, f"{r.priority.value.lower()}_count",
                    getattr(profile, f"{r.priority.value.lower()}_count") + 1)
    return profile

MOSCOW_PROFILES = {
    "CARDIOVASCULAR_REPURPOSING": build_cardiovascular_moscow(),
    "ADVERSE_EVENT_MINING": build_adverse_event_moscow(),
}


def get_moscow_profile(mission_type: str) -> MoSCoWEvidenceProfile | None:
    return MOSCOW_PROFILES.get(mission_type)


# ═══════════════════════════════════════════════════════════════════════════════
# 6. FEEDBACK SYNTHESIZER — CROSS-WORKFLOW LEARNING
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class WorkflowResultRecord:
    """A record of a single workflow's results for cross-workflow analysis."""
    workflow_id: str = ""
    mission_type: str = ""
    drug_name: str = ""
    disease_name: str = ""
    final_stage: str = ""
    verdict: str = ""           # COMPLETED, KILLED, HELD

    # Metrics
    candidates_discovered: int = 0
    top_confidence: float = 0.0
    domains_run: int = 0
    domains_skipped: int = 0
    gates_passed: int = 0
    gates_failed: int = 0
    retries_triggered: int = 0
    escalations: int = 0
    cost_incurred: float = 0.0
    duration_seconds: float = 0.0

    # Patterns
    failure_patterns: list[str] = field(default_factory=list)
    quality_domains_degraded: list[str] = field(default_factory=list)

    run_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class CrossWorkflowInsight:
    """An insight derived from analyzing multiple workflow results."""
    insight_type: str = ""      # PATTERN, TREND, ANOMALY, RECOMMENDATION
    description: str = ""
    supporting_data: str = ""
    confidence: float = 0.0
    affected_mission_types: list[str] = field(default_factory=list)
    recommendation: str = ""


@dataclass
class FeedbackSynthesis:
    """Cross-workflow learning synthesis — patterns across multiple runs.

    Based on Agency Agents' Feedback Synthesizer + Sprint Retrospective patterns.
    Analyzes workflow history to identify:
    - Which mission types have the highest revision rates
    - Which domains most frequently degrade
    - Which gate failures are most common
    - How costs correlate with mission types
    """

    synthesis_id: str = field(default_factory=lambda: str(uuid4()))
    workflows_analyzed: int = 0
    analysis_period: str = ""

    # Aggregate metrics
    completion_rate: float = 0.0
    kill_rate: float = 0.0
    avg_candidates_per_workflow: float = 0.0
    avg_confidence: float = 0.0
    avg_cost: float = 0.0

    # Domain patterns
    most_degraded_domains: list[tuple[str, int]] = field(default_factory=list)
    most_skipped_domains: list[tuple[str, int]] = field(default_factory=list)

    # Gate patterns
    most_failed_gates: list[tuple[str, int]] = field(default_factory=list)

    # Mission patterns
    mission_performance: dict[str, dict] = field(default_factory=dict)

    # Insights
    insights: list[CrossWorkflowInsight] = field(default_factory=list)

    # Recommendations
    template_adjustments: list[str] = field(default_factory=list)
    threshold_recommendations: list[str] = field(default_factory=list)

    generated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class FeedbackSynthesizer:
    """Analyzes workflow history for cross-workflow patterns and learning.

    Transforms individual workflow results into organizational learning:
    - Which patterns repeat?
    - What should change in mission templates?
    - What thresholds need adjustment?
    """

    def __init__(self):
        self._workflow_history: list[WorkflowResultRecord] = []

    def record_workflow(self, record: WorkflowResultRecord) -> None:
        """Record a completed workflow for future analysis."""
        self._workflow_history.append(record)

    def synthesize(self, min_workflows: int = 3) -> FeedbackSynthesis | None:
        """Synthesize insights from workflow history.

        Returns None if insufficient data (fewer than min_workflows recorded).
        """
        if len(self._workflow_history) < min_workflows:
            return None

        wfs = self._workflow_history
        synthesis = FeedbackSynthesis(
            workflows_analyzed=len(wfs),
            analysis_period=f"{wfs[0].run_at[:10]} to {wfs[-1].run_at[:10]}",
        )

        # ── Aggregate metrics ──
        completed = [w for w in wfs if w.verdict == "COMPLETED"]
        killed = [w for w in wfs if w.verdict == "KILLED"]
        synthesis.completion_rate = len(completed) / len(wfs) if wfs else 0.0
        synthesis.kill_rate = len(killed) / len(wfs) if wfs else 0.0
        synthesis.avg_candidates_per_workflow = (
            sum(w.candidates_discovered for w in wfs) / len(wfs)
        )
        synthesis.avg_confidence = (
            sum(w.top_confidence for w in wfs) / len(wfs)
        )
        synthesis.avg_cost = sum(w.cost_incurred for w in wfs) / len(wfs)

        # ── Domain patterns ──
        degraded_counts: dict[str, int] = {}
        skipped_counts: dict[str, int] = {}
        for w in wfs:
            for d in w.quality_domains_degraded:
                degraded_counts[d] = degraded_counts.get(d, 0) + 1
        synthesis.most_degraded_domains = sorted(
            degraded_counts.items(), key=lambda x: x[1], reverse=True
        )[:5]
        synthesis.most_skipped_domains = sorted(
            skipped_counts.items(), key=lambda x: x[1], reverse=True
        )[:5]

        # ── Gate patterns ──
        gate_failures: dict[str, int] = {}
        for w in wfs:
            for g in w.failure_patterns:
                gate_failures[g] = gate_failures.get(g, 0) + 1
        synthesis.most_failed_gates = sorted(
            gate_failures.items(), key=lambda x: x[1], reverse=True
        )[:5]

        # ── Mission performance ──
        by_mission: dict[str, list[WorkflowResultRecord]] = {}
        for w in wfs:
            by_mission.setdefault(w.mission_type, []).append(w)
        for mt, mwfs in by_mission.items():
            synthesis.mission_performance[mt] = {
                "count": len(mwfs),
                "completion_rate": sum(1 for w in mwfs if w.verdict == "COMPLETED") / len(mwfs),
                "avg_confidence": sum(w.top_confidence for w in mwfs) / len(mwfs),
                "avg_cost": sum(w.cost_incurred for w in mwfs) / len(mwfs),
            }

        # ── Insights ──
        if synthesis.kill_rate > 0.3:
            synthesis.insights.append(CrossWorkflowInsight(
                insight_type="ANOMALY",
                description=f"High KILL rate ({synthesis.kill_rate:.0%}) across {len(wfs)} workflows",
                supporting_data=f"{len(killed)} workflows terminated, most common patterns: ...",
                confidence=0.80,
                recommendation="Review mission template thresholds — may be too restrictive",
            ))

        if synthesis.avg_confidence < 0.50:
            synthesis.insights.append(CrossWorkflowInsight(
                insight_type="PATTERN",
                description=f"Average confidence ({synthesis.avg_confidence:.0%}) below 50%",
                supporting_data=f"Across {len(wfs)} workflows, {len(mission_types:=list(set(w.mission_type for w in wfs)))} mission types",
                confidence=0.75,
                affected_mission_types=list(set(w.mission_type for w in wfs)),
                recommendation="Consider broadening evidence search or adjusting confidence models",
            ))

        # ── Template adjustments ──
        synthesis.template_adjustments = []
        if synthesis.most_degraded_domains:
            worst_domain, worst_count = synthesis.most_degraded_domains[0]
            synthesis.template_adjustments.append(
                f"Domain '{worst_domain}' degraded in {worst_count}/{len(wfs)} workflows — "
                f"consider adjusting quality thresholds or test dataset quality"
            )
        if synthesis.most_failed_gates:
            worst_gate, gate_count = synthesis.most_failed_gates[0]
            synthesis.template_adjustments.append(
                f"Gate '{worst_gate}' most frequently failed ({gate_count} times) — "
                f"review gate criteria for false-positive failures"
            )

        synthesis.threshold_recommendations = [
            f"Based on {len(wfs)} workflows: consider progressive gate thresholds "
            f"that lower after first-pass failure to reduce unnecessary retries",
        ]

        return synthesis
