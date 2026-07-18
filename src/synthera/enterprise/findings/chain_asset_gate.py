"""Hermes Governed Finding-Chaining Engine — Asset Gate.

Implements asset claim validation, financial claim validation,
and service-vs-asset income separation.

Every asset claim must be validated across six dimensions:
ownership path, IP status, access availability, protectability,
and blocking issues. Financial claims must carry a valid
FinancialClassification and cannot be upgraded without evidence.

Service income (consulting, advisory, labor) must always be
separated from asset income (licensing, royalties, asset sales).
No finding may conflate the two.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from .finding_types import (
    FindingNode,
    AssetStatus,
    CommercialStatus,
    FinancialClassification,
    EvidenceQuality,
    ConfidenceClass,
    ScientificStatus,
)


# ══════════════════════════════════════════════════════════════════
# Result types
# ══════════════════════════════════════════════════════════════════


@dataclass
class AssetValidationResult:
    """Result of asset claim validation."""
    is_ownable: bool = False
    ownership_path: str = ""
    ip_status: str = ""
    access_available: bool = False
    protectable: bool = False
    blocking_issues: list[str] = field(default_factory=list)
    explanation: str = ""
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class FinancialValidationResult:
    """Result of financial claim validation."""
    classification: str = FinancialClassification.UNSOURCED_ASSERTION.value
    is_supported: bool = False
    source: str = ""
    issues: list[str] = field(default_factory=list)
    explanation: str = ""
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class IncomeSeparationResult:
    """Result of service-vs-asset income separation."""
    has_asset_income: bool = False
    has_service_income: bool = False
    asset_income_basis: str = ""
    service_income_basis: str = ""
    issues: list[str] = field(default_factory=list)
    explanation: str = ""
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


# ══════════════════════════════════════════════════════════════════
# Asset claim keywords for automated detection
# ══════════════════════════════════════════════════════════════════

ASSET_CLAIM_KEYWORDS: list[str] = [
    "asset", "own", "ownership", "proprietary", "protectable",
    "differentiation", "moat", "barrier", "exclusive", "exclusivity",
    "patent", "trade secret", "know-how", "intellectual property",
    "ip", "license", "licensable", "royalty", "milestone payment",
    "compound", "molecule", "composition of matter", "formulation",
    "method of treatment", "device", "platform", "therapeutic",
    "intervention", "new chemical entity", "biologic", "antibody",
    "gene therapy", "cell therapy", "small molecule",
]

SERVICE_INCOME_KEYWORDS: list[str] = [
    "consulting", "advisory", "service", "services", "fee for service",
    "contract research", "cro", "testing service", "assay service",
    "screening service", "analysis service", "laboratory service",
    "consultation", "expert witness", "training", "workshop",
    "hourly rate", "retainer", "professional services",
    "managed service", "outsource", "staff augmentation",
]

ASSET_INCOME_KEYWORDS: list[str] = [
    "royalty", "license fee", "licensing revenue", "milestone",
    "upfront payment", "sublicense", "royalty-bearing",
    "asset sale", "spin out", "spin-off", "acquisition",
    "buyout", "option fee", "development milestone",
    "commercial milestone", "sales milestone", "product revenue",
    "drug revenue", "therapeutic revenue",
]

FINANCIAL_SOURCE_KEYWORDS: dict[str, list[str]] = {
    "quote": ["quote", "quoted price", "pricing quote", "vendor quote"],
    "signed_term": ["signed", "executed agreement", "binding term",
                    "term sheet", "contract", "agreement", "MTA",
                    "material transfer", "license agreement"],
    "comparable": ["comparable", "benchmark", "precedent", "analogous deal",
                   "similar transaction", "royalty rate survey"],
    "vendor_estimate": ["vendor estimate", "supplier estimate", "CRO estimate",
                        "CDMO estimate", "manufacturing estimate"],
    "internal": ["internal budget", "calculated", "cost model", "budget estimate",
                 "internal analysis", "forecast", "projection"],
}

PROTECTABLE_INDICATORS: list[str] = [
    "novel", "new", "first-in-class", "best-in-class", "differentiated",
    "superior", "improved", "enhanced", "selective", "specific",
    "unique mechanism", "novel mechanism", "new target", "first disclosure",
    "proprietary data", "trade secret", "confidential",
]

IP_STATUS_INDICATORS: dict[str, list[str]] = {
    "patent_filed": ["patent filed", "patent application", "provisional",
                     "PCT", "patent pending"],
    "patent_granted": ["patent granted", "issued patent", "US patent",
                       "EP patent", "granted claims"],
    "trade_secret": ["trade secret", "confidential information", "proprietary know-how",
                     "not publicly disclosed"],
    "no_ip": ["no IP", "public domain", "prior art", "known compound",
              "generic", "unprotectable", "obvious"],
}


# ══════════════════════════════════════════════════════════════════
# ChainAssetGate
# ══════════════════════════════════════════════════════════════════


class ChainAssetGate:
    """Validate asset claims, financial claims, and income separation.

    Ensures every asset and financial claim is traceable to its source,
    classified correctly, and does not conflate service income with
    asset income.
    """

    # ── validate_asset_claim ──────────────────────────────────────

    def validate_asset_claim(self, finding: FindingNode) -> AssetValidationResult:
        """Validate whether a finding supports an asset claim.

        Returns {is_ownable, ownership_path, ip_status, access_available,
                 protectable, blocking_issues}.

        An asset is ownable if: there is a clear ownership path,
        IP protection exists or is achievable, access is confirmed,
        the differentiation is protectable, and no blocking issues exist.
        """
        result = AssetValidationResult()

        title = finding.title or ""
        description = finding.description or ""
        asset_status = finding.asset_status or AssetStatus.NOT_AN_ASSET.value
        evidence_ids = finding.evidence_ids or []
        source_refs = finding.source_references or ""
        scientific_status = finding.scientific_status or ""
        confidence = finding.confidence_classification or ""
        evidence_quality = finding.evidence_quality or ""

        combined = f"{title} {description}".lower()

        # ── 1. Is it ownable? ──
        # Anything NOT_AN_ASSET or SCIENTIFIC_OPPORTUNITY is not yet ownable
        if asset_status in (AssetStatus.NOT_AN_ASSET.value,):
            result.is_ownable = False
            result.explanation = "Asset status is NOT_AN_ASSET — not ownable"
            if not any(kw in combined for kw in ASSET_CLAIM_KEYWORDS):
                result.explanation = "No asset-related content detected in finding"
            result.blocking_issues.append("Asset not recognized as ownable entity")
            return result

        # Check if asset formation is even under review
        if asset_status == AssetStatus.SCIENTIFIC_OPPORTUNITY.value:
            result.is_ownable = False
            result.explanation = "Scientific opportunity identified but not yet under asset review"
            result.blocking_issues.append("Asset formation review not initiated")
            return result

        # At ASSET_FORMATION_UNDER_REVIEW or above
        result.is_ownable = True

        # ── 2. Ownership path ──
        result.ownership_path = self._determine_ownership_path(finding)

        if not result.ownership_path:
            result.blocking_issues.append("No clear ownership path identified")
            if asset_status == AssetStatus.OWNED_OR_CONTROLLED.value:
                result.is_ownable = False

        # ── 3. IP status ──
        result.ip_status = self._determine_ip_status(finding)

        if result.ip_status == "no_ip":
            result.blocking_issues.append("No IP protection identified or achievable")
            result.protectable = False
        elif result.ip_status in ("patent_filed", "patent_granted", "trade_secret"):
            result.protectable = True

        # ── 4. Access available ──
        result.access_available = self._check_access(finding)

        if asset_status in (AssetStatus.ACCESS_CONFIRMED.value,):
            result.access_available = True
        elif asset_status == AssetStatus.OWNED_OR_CONTROLLED.value:
            result.access_available = True
        else:
            if not result.access_available:
                result.blocking_issues.append("Access to asset not confirmed")

        # ── 5. Protectable differentiation ──
        if result.ip_status not in ("no_ip",):
            # Check for protectability indicators
            if any(pi in combined for pi in PROTECTABLE_INDICATORS):
                result.protectable = True

        if not result.protectable and asset_status in (
                AssetStatus.PROTECTABLE_DIFFERENTIATION.value,
                AssetStatus.OWNERSHIP_PATH_ESTABLISHED.value,
                AssetStatus.ACCESS_CONFIRMED.value,
                AssetStatus.OWNED_OR_CONTROLLED.value):
            result.blocking_issues.append(
                "Claimed protectable differentiation but no protectability indicators detected"
            )

        # ── 6. Evidence quality for asset claims ──
        if asset_status in (AssetStatus.OWNED_OR_CONTROLLED.value,):
            if evidence_quality != EvidenceQuality.HIGH_QUALITY_MULTI_SOURCE.value:
                result.blocking_issues.append(
                    f"OWNED_OR_CONTROLLED asset with {evidence_quality} evidence — "
                    "requires HIGH_QUALITY_MULTI_SOURCE"
                )

        # ── Summarize ──
        if result.is_ownable and not result.blocking_issues:
            result.explanation = (
                f"Asset is ownable. Ownership path: {result.ownership_path}. "
                f"IP: {result.ip_status}. Access: {'available' if result.access_available else 'not available'}. "
                f"Protectable: {result.protectable}."
            )
        elif result.is_ownable and result.blocking_issues:
            result.explanation = (
                f"Asset is ownable with {len(result.blocking_issues)} blocking issues"
            )

        return result

    # ── validate_financial_claim ──────────────────────────────────

    def validate_financial_claim(self, finding: FindingNode) -> FinancialValidationResult:
        """Validate whether a finding supports a financial claim.

        Returns {classification: FinancialClassification, is_supported,
                 source, issues}.

        Financial claims must be classified correctly. UNSOURCED_ASSERTION
        cannot support COMMERCIAL_OPPORTUNITY or DEMONSTRATED_INCOME.
        """
        result = FinancialValidationResult()

        title = finding.title or ""
        description = finding.description or ""
        commercial_status = finding.commercial_status or CommercialStatus.NOT_COMMERCIAL.value
        evidence_ids = finding.evidence_ids or []
        source_refs = finding.source_references or ""
        evidence_quality = finding.evidence_quality or ""

        combined = f"{title} {description}".lower()

        # ── Determine financial classification ──
        classification, source = self._classify_financial(finding)
        result.classification = classification
        result.source = source

        # ── Check if supported ──
        unsupported = {
            FinancialClassification.UNSOURCED_ASSERTION.value,
            FinancialClassification.UNVERIFIED_RANGE.value,
            FinancialClassification.SCENARIO_ASSUMPTION.value,
        }

        supported = {
            FinancialClassification.OBSERVED_QUOTE.value,
            FinancialClassification.SIGNED_COMMERCIAL_TERM.value,
            FinancialClassification.COMPARABLE_TRANSACTION.value,
            FinancialClassification.VENDOR_ESTIMATE.value,
            FinancialClassification.INTERNAL_CALCULATED_BUDGET.value,
        }

        if classification in supported:
            result.is_supported = True
            result.explanation = f"Financial claim supported by {classification}: {source}"
        else:
            result.is_supported = False
            result.explanation = f"Financial claim classified as {classification} — not sufficiently supported"
            result.issues.append(f"Classification '{classification}' does not constitute supported financial evidence")

        # ── Check quality for financial assertions ──
        if classification == FinancialClassification.UNSOURCED_ASSERTION.value:
            result.issues.append("Financial claim has no identifiable source")
        elif classification == FinancialClassification.UNVERIFIED_RANGE.value:
            result.issues.append("Financial range is unverified — requires corroboration")
        elif classification == FinancialClassification.SCENARIO_ASSUMPTION.value:
            result.issues.append("Financial claim is scenario-based, not observed")

        # ── Check if financial evidence matches commercial status ──
        if commercial_status == CommercialStatus.REVENUE_GENERATING.value:
            if classification not in (
                    FinancialClassification.OBSERVED_QUOTE.value,
                    FinancialClassification.SIGNED_COMMERCIAL_TERM.value):
                result.issues.append(
                    f"REVENUE_GENERATING requires OBSERVED_QUOTE or SIGNED_COMMERCIAL_TERM, "
                    f"got {classification}"
                )

        if commercial_status == CommercialStatus.TERM_SHEET_RECEIVED.value:
            if classification not in (
                    FinancialClassification.SIGNED_COMMERCIAL_TERM.value,
                    FinancialClassification.OBSERVED_QUOTE.value,
                    FinancialClassification.COMPARABLE_TRANSACTION.value):
                result.issues.append(
                    f"TERM_SHEET_RECEIVED should have SIGNED_COMMERCIAL_TERM, "
                    f"OBSERVED_QUOTE, or COMPARABLE_TRANSACTION, got {classification}"
                )

        # ── Evidence check ──
        if classification in supported and not evidence_ids and not source_refs:
            result.issues.append("Supported financial classification but no evidence references")

        return result

    # ── separate_service_from_asset_income ────────────────────────

    def separate_service_from_asset_income(
        self,
        finding: FindingNode,
    ) -> IncomeSeparationResult:
        """Separate service income from asset income in a finding.

        Returns {has_asset_income, has_service_income,
                 asset_income_basis, service_income_basis}.

        Service income (consulting, advisory, labor) must be
        distinguished from asset income (licensing, royalties,
        asset sales). No finding may conflate the two.
        """
        result = IncomeSeparationResult()

        title = finding.title or ""
        description = finding.description or ""
        commercial_status = finding.commercial_status or ""
        asset_status = finding.asset_status or ""

        combined = f"{title} {description}".lower()

        # ── Detect asset income ──
        asset_income_matches: list[str] = []
        for kw in ASSET_INCOME_KEYWORDS:
            if kw.lower() in combined:
                asset_income_matches.append(kw)

        # Also detect from asset status
        if asset_status in (
                AssetStatus.OWNED_OR_CONTROLLED.value,
                AssetStatus.ACCESS_CONFIRMED.value,
                AssetStatus.OWNERSHIP_PATH_ESTABLISHED.value):
            if not asset_income_matches:
                asset_income_matches.append("asset_ownership_indicated")

        if asset_income_matches:
            result.has_asset_income = True
            result.asset_income_basis = "; ".join(asset_income_matches)

        # ── Detect service income ──
        service_income_matches: list[str] = []
        for kw in SERVICE_INCOME_KEYWORDS:
            if kw.lower() in combined:
                service_income_matches.append(kw)

        if service_income_matches:
            result.has_service_income = True
            result.service_income_basis = "; ".join(service_income_matches)

        # ── Check for conflation ──
        if result.has_asset_income and result.has_service_income:
            result.issues.append(
                "CRITICAL: Finding conflates asset income with service income. "
                "These must be separated into distinct findings."
            )
            result.explanation = (
                "Both asset income and service income detected in same finding. "
                "Asset income basis: " + result.asset_income_basis + ". "
                "Service income basis: " + result.service_income_basis + "."
            )
        elif result.has_asset_income:
            result.explanation = (
                f"Asset income detected: {result.asset_income_basis}"
            )
        elif result.has_service_income:
            result.explanation = (
                f"Service income detected: {result.service_income_basis}"
            )
        else:
            result.explanation = "No income claims detected in this finding"

        # ── Validate commercial status consistency ──
        if commercial_status == CommercialStatus.REVENUE_GENERATING.value:
            if not result.has_asset_income and not result.has_service_income:
                result.issues.append(
                    "REVENUE_GENERATING status but no income basis detected in finding text"
                )

        if result.has_asset_income and asset_status == AssetStatus.NOT_AN_ASSET.value:
            result.issues.append(
                "Asset income claimed but asset_status is NOT_AN_ASSET — contradiction"
            )

        return result

    # ═════════════════════════════════════════════════════════════
    # Private helpers
    # ═════════════════════════════════════════════════════════════

    def _determine_ownership_path(self, finding: FindingNode) -> str:
        """Determine the ownership path for the asset."""
        title = finding.title or ""
        description = finding.description or ""
        source_team = finding.source_team or ""
        asset_status = finding.asset_status or ""

        combined = f"{title} {description}".lower()

        # Check direct indicators
        if "owned by" in combined:
            return "direct_ownership"
        if "assigned to" in combined:
            return "assignment"
        if any(phrase in combined for phrase in ["exclusive license", "exclusively licensed"]):
            return "exclusive_license"
        if any(phrase in combined for phrase in ["non-exclusive license", "non-exclusively licensed"]):
            return "non_exclusive_license"
        if any(phrase in combined for phrase in ["option to license", "option agreement"]):
            return "option_to_license"
        if "jointly owned" in combined:
            return "joint_ownership"
        if source_team and asset_status in (
                AssetStatus.OWNED_OR_CONTROLLED.value,
                AssetStatus.ACCESS_CONFIRMED.value):
            return f"internal_{source_team}"
        if asset_status == AssetStatus.OWNERSHIP_PATH_ESTABLISHED.value:
            return "ownership_path_established"
        if asset_status == AssetStatus.ASSET_FORMATION_UNDER_REVIEW.value:
            return "pending_review"

        return "unknown"

    def _determine_ip_status(self, finding: FindingNode) -> str:
        """Determine the IP status of the finding."""
        title = finding.title or ""
        description = finding.description or ""

        combined = f"{title} {description}".lower()

        # Check in order of strength
        for status, indicators in IP_STATUS_INDICATORS.items():
            for indicator in indicators:
                if indicator.lower() in combined:
                    return status

        # Default: if asset formation is under review but no IP info
        asset_status = finding.asset_status or ""
        if asset_status in (AssetStatus.PROTECTABLE_DIFFERENTIATION.value,):
            return "patent_potential"
        if asset_status in (
                AssetStatus.OWNERSHIP_PATH_ESTABLISHED.value,
                AssetStatus.ACCESS_CONFIRMED.value,
                AssetStatus.OWNED_OR_CONTROLLED.value):
            return "trade_secret"  # Assume some form of protection exists

        return "no_ip"

    def _check_access(self, finding: FindingNode) -> bool:
        """Check if access to the asset is available."""
        asset_status = finding.asset_status or ""

        if asset_status in (
                AssetStatus.ACCESS_CONFIRMED.value,
                AssetStatus.OWNED_OR_CONTROLLED.value):
            return True

        # Check for access-related language
        title = finding.title or ""
        description = finding.description or ""
        combined = f"{title} {description}".lower()

        access_indicators = [
            "access confirmed", "access available", "available for licensing",
            "available for partnership", "in-house", "internal capability",
            "available internally", "accessible", "on site",
        ]
        if any(ai in combined for ai in access_indicators):
            return True

        return False

    def _classify_financial(self, finding: FindingNode) -> tuple[str, str]:
        """Classify the financial claim and identify its source.

        Returns (classification, source_description).
        """
        title = finding.title or ""
        description = finding.description or ""
        source_refs = finding.source_references or []
        evidence_ids = finding.evidence_ids or []

        combined = f"{title} {description}".lower()

        # Check for signed commercial terms
        for kw in FINANCIAL_SOURCE_KEYWORDS.get("signed_term", []):
            if kw in combined:
                return FinancialClassification.SIGNED_COMMERCIAL_TERM.value, f"signed_term: {kw}"

        # Check for observed quotes
        for kw in FINANCIAL_SOURCE_KEYWORDS.get("quote", []):
            if kw in combined:
                return FinancialClassification.OBSERVED_QUOTE.value, f"quote: {kw}"

        # Check for comparable transactions
        for kw in FINANCIAL_SOURCE_KEYWORDS.get("comparable", []):
            if kw in combined:
                return FinancialClassification.COMPARABLE_TRANSACTION.value, f"comparable: {kw}"

        # Check for vendor estimates
        for kw in FINANCIAL_SOURCE_KEYWORDS.get("vendor_estimate", []):
            if kw in combined:
                return FinancialClassification.VENDOR_ESTIMATE.value, f"vendor_estimate: {kw}"

        # Check for internal budgets
        for kw in FINANCIAL_SOURCE_KEYWORDS.get("internal", []):
            if kw in combined:
                return FinancialClassification.INTERNAL_CALCULATED_BUDGET.value, f"internal: {kw}"

        # Check for unverified ranges
        range_indicators = ["range", "estimated range", "between", "approximately",
                            "around", "roughly", "projected", "could be worth"]
        financial_value_indicators = ["$", "USD", "EUR", "million", "billion",
                                      "revenue", "payment", "price", "value",
                                      "worth", "fee", "cost"]
        has_financial = any(fi in combined for fi in financial_value_indicators)
        has_range = any(ri in combined for ri in range_indicators)

        if has_financial and has_range:
            return FinancialClassification.UNVERIFIED_RANGE.value, "unverified_range_detected"

        # Check for scenario assumptions
        scenario_indicators = ["scenario", "assumption", "if", "hypothetical",
                               "potential", "could generate", "might yield"]
        if has_financial and any(si in combined for si in scenario_indicators):
            return FinancialClassification.SCENARIO_ASSUMPTION.value, "scenario_assumption"

        # Check for any financial mentions at all
        if has_financial:
            if source_refs or evidence_ids:
                return FinancialClassification.UNVERIFIED_RANGE.value, "financial_mention_with_references"
            return FinancialClassification.UNSOURCED_ASSERTION.value, "unsourced_financial_assertion"

        # No financial content
        return FinancialClassification.UNSOURCED_ASSERTION.value, "no_financial_content_detected"
