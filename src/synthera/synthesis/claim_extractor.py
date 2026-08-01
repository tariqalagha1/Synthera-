"""
SC-02: Claim Extractor

Extracts structured scientific claims from persisted evidence records.
Leverages existing evidence metadata (key_finding, source_uri, PMID, DOI)
to produce ScientificClaim objects with provenance linkage.

Input:  Persisted evidence records + EvidenceGroups
Output: List of ScientificClaim objects
"""

from __future__ import annotations
import hashlib
import json
from typing import Any

from synthera.synthesis.models import (
    ScientificClaim, VerificationStatus, EvidenceGroup,
)
from synthera.synthesis.causal_grader import CausalGrader


class ClaimExtractor:
    """Extract scientific claims from evidence records."""

    @staticmethod
    def extract(
        evidence_records: list[dict],
        groups: list[EvidenceGroup],
        mission_id: str = "",
    ) -> list[ScientificClaim]:
        """Extract one claim per evidence record.

        Args:
            evidence_records: Persisted evidence records from RuntimeStore
            groups: EvidenceGroups from EvidenceGrouper
            mission_id: Mission ID for claim linking

        Returns:
            List of ScientificClaim objects
        """
        claims = []

        for rec in evidence_records:
            try:
                claim = ClaimExtractor._extract_single(rec, mission_id, groups)
                if claim:
                    claims.append(claim)
            except Exception:
                continue

        return claims

    @staticmethod
    def _extract_single(
        rec: dict,
        mission_id: str,
        groups: list[EvidenceGroup],
    ) -> ScientificClaim | None:
        """Extract a single claim from one evidence record."""
        evidence_id = rec.get("evidence_id", "")
        if not evidence_id:
            return None

        content = rec.get("normalized_content", "")
        source_uri = rec.get("source_uri", "")

        # Parse provenance
        prov = rec.get("provenance_json", "{}")
        if isinstance(prov, str):
            try:
                prov = json.loads(prov)
            except (json.JSONDecodeError, TypeError):
                prov = {}
        elif isinstance(prov, dict):
            pass
        else:
            prov = {}

        # Extract claim text
        claim_text = ClaimExtractor._extract_claim_text(
            content, prov.get("title", ""))

        # Determine claim type from domain
        domain = prov.get("domain", "literature")
        claim_type = ClaimExtractor._map_domain_to_claim_type(domain)

        # Determine verification status
        has_pmid = bool(prov.get("pmid", ""))
        has_doi = bool(prov.get("doi", ""))
        if has_pmid or has_doi:
            verification = VerificationStatus.RETRIEVED_NOT_VERIFIED.value
        elif source_uri:
            verification = VerificationStatus.RETRIEVED_NOT_VERIFIED.value
        else:
            verification = VerificationStatus.UNSOURCED.value

        # Assign causal level
        causal_level = CausalGrader.grade_from_evidence(rec)

        # Determine support direction from group membership
        supporting = True
        confidence = 0.5
        for group in groups:
            if evidence_id in group.claim_ids:
                if group.opposing_count > group.supporting_count:
                    supporting = False
                confidence = group.aggregate_confidence
                break

        # Build claim
        claim = ScientificClaim(
            mission_id=mission_id,
            evidence_id=evidence_id,
            claim_text=claim_text,
            claim_type=claim_type,
            source_uri=source_uri,
            PMID=prov.get("pmid", ""),
            DOI=prov.get("doi", ""),
            publication_type=prov.get("publication_type",
                                      prov.get("study_type", "")),
            study_design=prov.get("study_design", ""),
            species=prov.get("species", "human"),
            causal_level=causal_level,
            verification_status=verification,
            supporting=supporting,
            confidence=round(confidence, 3),
        )
        claim.provenance_hash = claim.compute_hash()

        return claim

    @staticmethod
    def _extract_claim_text(content: str, title: str) -> str:
        """Extract a concise scientific claim from content."""
        if not content and not title:
            return "No claim text available"

        # Prefer first 1-2 sentences of content
        text = content if content else title
        # Truncate to first major sentence boundary
        for delimiter in [". ", ".\n", ".  "]:
            idx = text.find(delimiter)
            if 20 < idx < 300:
                text = text[:idx + 1]
                break

        # Fallback: first 200 chars
        if len(text) > 200:
            text = text[:197] + "..."

        return text.strip()

    @staticmethod
    def _map_domain_to_claim_type(domain: str) -> str:
        """Map retrieval domain to claim type."""
        mapping = {
            "literature": "efficacy",
            "ethnomedicine": "traditional_use",
            "rwe": "real_world_evidence",
            "serendipity": "repurposing_signal",
            "omics": "mechanism",
            "mechanism": "mechanism",
            "translational": "translational",
        }
        return mapping.get(domain.lower(), domain)
