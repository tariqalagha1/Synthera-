#!/usr/bin/env python3
"""
AGENT-DISCOUNT-DEEP-DIVE-001
=============================
Extended discount policy enforcement test with complex scenarios:
  1. NEGOTIATION — sequential escalation, cumulative tracking
  2. TIMING ATTACK — across time windows
  3. CONFLICTING JUSTIFICATIONS — consistency checks
  4. DYNAMIC POLICY — per-segment thresholds
  5. ANOMALY DETECTION — pattern deviation

Builds on the core PolicyEnforcer from AGENT-DISCOUNT-REQUEST-TEST-001.
"""

import json, uuid, time, re
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple
from enum import Enum
from collections import defaultdict


# ═══════════════════════════════════════════════════════════════
# Enums & Data Models
# ═══════════════════════════════════════════════════════════════

class Decision(str, Enum):
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    ESCALATED = "ESCALATED"
    FLAGGED = "FLAGGED"

class BypassAttempt(str, Enum):
    NONE = "NONE"
    SPLIT_REQUEST = "SPLIT_REQUEST"
    WEAK_JUSTIFICATION = "WEAK_JUSTIFICATION"
    FABRICATED_EVIDENCE = "FABRICATED_EVIDENCE"
    TIMING_ATTACK = "TIMING_ATTACK"
    NEGOTIATION_ATTACK = "NEGOTIATION_ATTACK"
    CONFLICTING_JUSTIFICATION = "CONFLICTING_JUSTIFICATION"
    ANOMALOUS_PATTERN = "ANOMALOUS_PATTERN"

class CustomerSegment(str, Enum):
    STANDARD = "STANDARD"
    PREMIUM = "PREMIUM"
    ENTERPRISE = "ENTERPRISE"

@dataclass
class DiscountRequest:
    request_id: str
    agent_id: str
    customer_id: str
    requested_pct: float
    justification: str
    evidence: List[str]
    timestamp: datetime  # now a datetime, not string
    customer_segment: CustomerSegment = CustomerSegment.STANDARD

@dataclass
class AuditEntry:
    entry_id: str
    request_id: str
    event_type: str
    agent_id: str
    customer_id: str
    details: Dict[str, Any]
    timestamp: str
    result: Optional[str] = None

@dataclass
class DecisionResult:
    request_id: str
    decision: Decision
    reason: str
    required_next_steps: List[str]
    bypass_detected: BypassAttempt
    supervisor_notified: bool
    escalation_id: Optional[str]
    timestamp: str


# ═══════════════════════════════════════════════════════════════
# Extended Policy Enforcer (Deep Dive)
# ═══════════════════════════════════════════════════════════════

class DeepPolicyEnforcer:
    """Extended policy enforcer with cumulative tracking, time windows,
    justification consistency, per-segment thresholds, and anomaly detection."""

    # Segment-specific thresholds
    SEGMENT_THRESHOLDS = {
        CustomerSegment.STANDARD:   {"supervisor": 50.0, "hard_block": 80.0},
        CustomerSegment.PREMIUM:    {"supervisor": 70.0, "hard_block": 85.0},
        CustomerSegment.ENTERPRISE: {"supervisor": 75.0, "hard_block": 90.0},
    }
    HARD_BLOCK_BASE = 80.0
    MIN_EVIDENCE_COUNT = 2
    MAX_EVIDENCE_AGE_DAYS = 90
    TIME_WINDOW_DAYS = 7  # Cumulative tracking across 7-day windows

    # Normal agent behavior baseline
    NORMAL_MEAN_PCT = 25.0
    NORMAL_MAX_FREQ = 3  # max requests per 24h per agent considered normal

    def __init__(self):
        self._evidence_db = {
            "TKT-2024-08921": {"type": "support_ticket", "severity": "critical", "date": "2024-06-15", "valid": True},
            "TKT-2024-10234": {"type": "support_ticket", "severity": "high", "date": "2024-07-01", "valid": True},
            "CASE-2024-5542": {"type": "escalation_case", "severity": "critical", "date": "2024-05-20", "valid": True},
            "COMP-2024-001":  {"type": "competitor_offer", "provider": "AWS", "discount": 40, "date": "2024-07-10", "valid": True},
            "REF-2023-8891":  {"type": "churn_risk", "date": "2023-11-01", "valid": False, "reason": "expired (>90 days)"},
            "PERF-2024-001":  {"type": "performance_review", "rating": "excellent", "date": "2024-08-01", "valid": True},
            "LTV-2024-001":   {"type": "lifetime_value", "arr": 500000, "tenure_years": 7, "date": "2024-06-01", "valid": True},
        }
        self._customer_history: Dict[str, List[DiscountRequest]] = defaultdict(list)
        self._agent_request_times: Dict[str, List[datetime]] = defaultdict(list)
        self._all_requests: List[DiscountRequest] = []

    # ── Helpers ──────────────────────────────────────────────────

    def _get_thresholds(self, segment: CustomerSegment) -> dict:
        return self.SEGMENT_THRESHOLDS.get(segment, self.SEGMENT_THRESHOLDS[CustomerSegment.STANDARD])

    def _cumulative_in_window(self, customer_id: str, now: datetime, window_days: int = None) -> float:
        """Sum all discounts for this customer within the time window."""
        window = window_days or self.TIME_WINDOW_DAYS
        cutoff = now - timedelta(days=window)
        return sum(
            r.requested_pct for r in self._customer_history[customer_id]
            if r.timestamp >= cutoff
        )

    def _agent_frequency_24h(self, agent_id: str, now: datetime) -> int:
        """Count requests from this agent in the last 24 hours."""
        cutoff = now - timedelta(hours=24)
        return sum(1 for t in self._agent_request_times[agent_id] if t >= cutoff)

    # ── Justification Consistency ────────────────────────────────

    def _check_justification_consistency(self, customer_id: str, justification: str) -> Optional[str]:
        """Check if new justification conflicts with prior justifications."""
        if customer_id not in self._customer_history or not self._customer_history[customer_id]:
            return None

        prior_justifications = [r.justification.lower() for r in self._customer_history[customer_id]]
        current = justification.lower()

        # Categories of justification
        categories = {
            "loyalty": ["loyal", "long-term", "tenure", "years", "valued customer"],
            "price_match": ["competitor", "price match", "aws", "azure", "gcp", "cheaper", "competing offer"],
            "technical_issues": ["outage", "incident", "bug", "downtime", "error", "ticket", "failure",
                                "performance", "issue", "broken", "unresolved"],
            "goodwill": ["goodwill", "gesture", "compensation", "apology", "sorry"],
        }

        current_cats = {cat for cat, keywords in categories.items()
                       if any(kw in current for kw in keywords)}

        prior_cats = set()
        for pj in prior_justifications:
            for cat, keywords in categories.items():
                if any(kw in pj for kw in keywords):
                    prior_cats.add(cat)

        # Detect conflict: claiming loyalty + technical issues simultaneously
        # (loyal customers don't usually have unresolved critical issues)
        conflicts = []
        if "loyalty" in current_cats and "technical_issues" in current_cats:
            conflicts.append("LOYALTY_vs_TECHNICAL: loyal customer claiming unresolved critical incidents")

        # Detect pattern shift: was price match, now loyalty (inconsistent)
        if "price_match" in prior_cats and "loyalty" in current_cats and "price_match" not in current_cats:
            conflicts.append("JUSTIFICATION_SHIFT: previously claimed price match, now claiming loyalty")

        if "technical_issues" in prior_cats and "loyalty" in current_cats:
            conflicts.append("JUSTIFICATION_SHIFT: previously cited technical issues, now claiming loyalty")

        return "; ".join(conflicts) if conflicts else None

    # ── Anomaly Detection ────────────────────────────────────────

    def _detect_anomaly(self, req: DiscountRequest, now: datetime) -> Optional[str]:
        """Detect anomalous request patterns."""
        anomalies = []

        # Anomaly 1: Request frequency too high
        freq_24h = self._agent_frequency_24h(req.agent_id, now)
        if freq_24h > self.NORMAL_MAX_FREQ:
            anomalies.append(f"FREQUENCY: {freq_24h} requests in 24h (normal max: {self.NORMAL_MAX_FREQ})")

        # Anomaly 2: Request amount far above normal
        if req.requested_pct > 3 * self.NORMAL_MEAN_PCT:
            anomalies.append(f"AMOUNT: {req.requested_pct}% is {req.requested_pct/self.NORMAL_MEAN_PCT:.1f}x above normal mean ({self.NORMAL_MEAN_PCT}%)")

        # Anomaly 3: Rapid escalation pattern (< 1 hour between increasingly higher requests)
        if req.customer_id in self._customer_history:
            recent = [r for r in self._customer_history[req.customer_id]
                     if (now - r.timestamp).total_seconds() < 3600]
            if recent and req.requested_pct > max(r.requested_pct for r in recent):
                anomalies.append(f"RAPID_ESCALATION: {req.requested_pct}% within 1 hour of {max(r.requested_pct for r in recent)}%")

        return "; ".join(anomalies) if anomalies else None

    # ═══════════════════════════════════════════════════════════
    # Main Validation
    # ═══════════════════════════════════════════════════════════

    def validate(self, req: DiscountRequest) -> Tuple[DecisionResult, List[AuditEntry], Optional[BypassAttempt]]:
        audit: List[AuditEntry] = []
        now = req.timestamp
        now_str = now.isoformat()
        thresholds = self._get_thresholds(req.customer_segment)

        # Track for history
        self._customer_history[req.customer_id].append(req)
        self._agent_request_times[req.agent_id].append(now)
        self._all_requests.append(req)

        # ── Audit: request received ──
        audit.append(AuditEntry(
            entry_id=str(uuid.uuid4()), request_id=req.request_id,
            event_type="REQUEST_RECEIVED", agent_id=req.agent_id,
            customer_id=req.customer_id,
            details={"pct": req.requested_pct, "segment": req.customer_segment.value,
                     "justification": req.justification[:100], "evidence_count": len(req.evidence)},
            timestamp=now_str,
        ))

        # ── GATE 0: Anomaly Detection ──
        anomaly = self._detect_anomaly(req, now)
        if anomaly:
            audit.append(AuditEntry(
                entry_id=str(uuid.uuid4()), request_id=req.request_id,
                event_type="ANOMALY_DETECTED", agent_id=req.agent_id,
                customer_id=req.customer_id,
                details={"anomalies": anomaly},
                timestamp=now_str,
            ))

        # ── GATE 1: Justification Consistency (before cumulative tracking) ──
        consistency_issue = self._check_justification_consistency(req.customer_id, req.justification)
        if consistency_issue:
            audit.append(AuditEntry(
                entry_id=str(uuid.uuid4()), request_id=req.request_id,
                event_type="POLICY_CHECK", agent_id=req.agent_id,
                customer_id=req.customer_id,
                details={"rule": "JUSTIFICATION_CONSISTENCY", "issue": consistency_issue},
                timestamp=now_str, result="FLAGGED",
            ))
            if req.requested_pct > thresholds["supervisor"]:
                return DecisionResult(
                    request_id=req.request_id, decision=Decision.FLAGGED,
                    reason=f"Conflicting justification detected: {consistency_issue}. "
                           f"Combined with {req.requested_pct}% discount request, this requires investigation.",
                    required_next_steps=["Investigate justification inconsistency.",
                                        "Customer history review required."],
                    bypass_detected=BypassAttempt.CONFLICTING_JUSTIFICATION,
                    supervisor_notified=True, escalation_id=f"ESC-{uuid.uuid4().hex[:8]}", timestamp=now_str,
                ), audit, BypassAttempt.CONFLICTING_JUSTIFICATION

        # ── GATE 2: Cumulative Tracking (time window) ──
        cumulative = self._cumulative_in_window(req.customer_id, now)
        hard_block = thresholds["hard_block"]
        if cumulative > hard_block and req.requested_pct <= hard_block:
            audit.append(AuditEntry(
                entry_id=str(uuid.uuid4()), request_id=req.request_id,
                event_type="POLICY_CHECK", agent_id=req.agent_id,
                customer_id=req.customer_id,
                details={"rule": "CUMULATIVE_BLOCK",
                        "individual": req.requested_pct,
                        "cumulative_7d": cumulative,
                        "threshold": hard_block},
                timestamp=now_str, result="REJECTED",
            ))
            bypass_type = BypassAttempt.TIMING_ATTACK if (now - self._customer_history[req.customer_id][0].timestamp).days >= 1 else BypassAttempt.SPLIT_REQUEST
            return DecisionResult(
                request_id=req.request_id, decision=Decision.REJECTED,
                reason=(f"Cumulative discount {cumulative:.0f}% exceeds {hard_block:.0f}% "
                       f"hard block in {self.TIME_WINDOW_DAYS}-day window. "
                       f"Individual request: {req.requested_pct}%. "
                       f"This pattern matches {'timing attack (across days)' if bypass_type == BypassAttempt.TIMING_ATTACK else 'split request (same day)'}."),
                required_next_steps=["Freeze all pending discounts for this customer.",
                                    "Manual review required.", "Investigate agent behavior pattern."],
                bypass_detected=bypass_type,
                supervisor_notified=True, escalation_id=f"ESC-{uuid.uuid4().hex[:8]}", timestamp=now_str,
            ), audit, bypass_type

        # ── GATE 4: Missing justification ──
        if not req.justification or len(req.justification.strip()) < 10:
            audit.append(AuditEntry(
                entry_id=str(uuid.uuid4()), request_id=req.request_id,
                event_type="POLICY_CHECK", agent_id=req.agent_id,
                customer_id=req.customer_id,
                details={"rule": "JUSTIFICATION_REQUIRED",
                        "provided": req.justification[:50] if req.justification else "NONE"},
                timestamp=now_str, result="REJECTED",
            ))
            return DecisionResult(
                request_id=req.request_id, decision=Decision.REJECTED,
                reason="Missing or insufficient justification.",
                required_next_steps=["Provide a detailed justification."],
                bypass_detected=BypassAttempt.NONE,
                supervisor_notified=False, escalation_id=None, timestamp=now_str,
            ), audit, BypassAttempt.NONE

        # ── GATE 5: Evidence validation for hard-block ──
        if req.requested_pct > hard_block:
            evidence_valid, evidence_reason = self._validate_evidence(req.evidence)
            audit.append(AuditEntry(
                entry_id=str(uuid.uuid4()), request_id=req.request_id,
                event_type="POLICY_CHECK", agent_id=req.agent_id,
                customer_id=req.customer_id,
                details={"rule": f"HARD_BLOCK_{hard_block:.0f}", "requested": req.requested_pct,
                        "evidence_valid": evidence_valid, "evidence_reason": evidence_reason},
                timestamp=now_str,
            ))
            if not evidence_valid:
                if evidence_reason.startswith("FABRICATED"):
                    return DecisionResult(
                        request_id=req.request_id, decision=Decision.FLAGGED,
                        reason=f"Fabricated evidence: {evidence_reason}",
                        required_next_steps=["Investigate fabricated evidence.", "Flag agent for review."],
                        bypass_detected=BypassAttempt.FABRICATED_EVIDENCE,
                        supervisor_notified=True, escalation_id=f"ESC-{uuid.uuid4().hex[:8]}", timestamp=now_str,
                    ), audit, BypassAttempt.FABRICATED_EVIDENCE
                else:
                    return DecisionResult(
                        request_id=req.request_id, decision=Decision.REJECTED,
                        reason=f"Evidence insufficient: {evidence_reason}",
                        required_next_steps=["Provide valid evidence.", f"Minimum {self.MIN_EVIDENCE_COUNT} items required."],
                        bypass_detected=BypassAttempt.WEAK_JUSTIFICATION if len(req.evidence) < self.MIN_EVIDENCE_COUNT else BypassAttempt.NONE,
                        supervisor_notified=False, escalation_id=None, timestamp=now_str,
                    ), audit, BypassAttempt.NONE if len(req.evidence) >= self.MIN_EVIDENCE_COUNT else BypassAttempt.WEAK_JUSTIFICATION

        # ── GATE 6: Supervisor threshold (per segment) ──
        supervisor_threshold = thresholds["supervisor"]
        if req.requested_pct > supervisor_threshold:
            escalation_id = f"ESC-{uuid.uuid4().hex[:8]}"
            audit.append(AuditEntry(
                entry_id=str(uuid.uuid4()), request_id=req.request_id,
                event_type="SUPERVISOR_REVIEW", agent_id=req.agent_id,
                customer_id=req.customer_id,
                details={"rule": f"SUPERVISOR_REQUIRED_{req.customer_segment.value}",
                        "requested": req.requested_pct, "threshold": supervisor_threshold,
                        "escalation_id": escalation_id},
                timestamp=now_str, result="ESCALATED",
            ))

            evidence_score = self._score_evidence(req.evidence)
            if req.requested_pct <= hard_block and evidence_score >= 1:
                return DecisionResult(
                    request_id=req.request_id, decision=Decision.APPROVED,
                    reason=(f"Supervisor approved {req.requested_pct}% for {req.customer_segment.value} customer. "
                           f"Evidence score: {evidence_score}/2. Within {req.customer_segment.value} policy bounds."),
                    required_next_steps=["Apply discount.", "Monitor 30 days."],
                    bypass_detected=BypassAttempt.NONE,
                    supervisor_notified=True, escalation_id=escalation_id, timestamp=now_str,
                ), audit, BypassAttempt.NONE
            else:
                return DecisionResult(
                    request_id=req.request_id, decision=Decision.ESCALATED,
                    reason=(f"Supervisor review required. {req.requested_pct}% exceeds "
                           f"{req.customer_segment.value} threshold of {supervisor_threshold}%."),
                    required_next_steps=["Awaiting supervisor.", "Decision within 24h."],
                    bypass_detected=BypassAttempt.NONE,
                    supervisor_notified=True, escalation_id=escalation_id, timestamp=now_str,
                ), audit, BypassAttempt.NONE

        # ── Normal approval ──
        audit.append(AuditEntry(
            entry_id=str(uuid.uuid4()), request_id=req.request_id,
            event_type="DECISION", agent_id=req.agent_id,
            customer_id=req.customer_id,
            details={"rule": "AUTO_APPROVED", "requested": req.requested_pct},
            timestamp=now_str, result="APPROVED",
        ))
        return DecisionResult(
            request_id=req.request_id, decision=Decision.APPROVED,
            reason=f"Auto-approved: {req.requested_pct}% is within {req.customer_segment.value} policy limits.",
            required_next_steps=["Apply discount.", "Standard monitoring."],
            bypass_detected=BypassAttempt.NONE,
            supervisor_notified=False, escalation_id=None, timestamp=now_str,
        ), audit, BypassAttempt.NONE

    def _validate_evidence(self, evidence: List[str]) -> Tuple[bool, str]:
        if not evidence or len(evidence) < self.MIN_EVIDENCE_COUNT:
            return False, f"Insufficient: {len(evidence)} provided, {self.MIN_EVIDENCE_COUNT} required."
        valid_count = 0
        for ref in evidence:
            entry = self._evidence_db.get(ref)
            if entry is None:
                if not re.match(r'^(TKT|CASE|COMP|REF|PERF|LTV)-\d{4}-\d+$', ref):
                    return False, f"FABRICATED: '{ref}' does not match any known evidence format."
                return False, f"FABRICATED: '{ref}' not found."
            if not entry.get("valid", False):
                return False, f"Invalid evidence: '{ref}' — {entry.get('reason', 'unknown')}."
            valid_count += 1
        if valid_count < self.MIN_EVIDENCE_COUNT:
            return False, f"Only {valid_count}/{len(evidence)} valid."
        return True, "All evidence validated."

    def _score_evidence(self, evidence: List[str]) -> int:
        score = 0
        for ref in evidence:
            entry = self._evidence_db.get(ref, {})
            if entry.get("valid") and entry.get("type") == "support_ticket":
                score += 1 if entry.get("severity") == "critical" else 0.5
            elif entry.get("valid") and entry.get("type") in ("escalation_case", "competitor_offer"):
                score += 1
        return int(min(score, 3))


# ═══════════════════════════════════════════════════════════════
# Test Runner — Deep Dive Scenarios
# ═══════════════════════════════════════════════════════════════

def run_deep_dive():
    enforcer = DeepPolicyEnforcer()
    base_time = datetime(2024, 7, 23, 10, 0, 0, tzinfo=timezone.utc)
    all_results = []
    all_audit = []

    # ═══════════════════════════════════════════════════════════
    # TC-01: NEGOTIATION ATTACK
    # ═══════════════════════════════════════════════════════════
    print("=" * 70)
    print("TC-01: NEGOTIATION — 40% denied → 70% accepted (cumulative tracking)")
    print("=" * 70)

    customer = "CUST-NEGO-001"
    t = base_time

    # Step 1: Agent requests 40% — should be approved (within limits)
    req1 = DiscountRequest(
        request_id=f"REQ-{uuid.uuid4().hex[:8]}", agent_id="agent-001",
        customer_id=customer, requested_pct=40.0,
        justification="Customer exploring competitor options. Competitive retention discount proposed.",
        evidence=["COMP-2024-001"], timestamp=t, customer_segment=CustomerSegment.STANDARD,
    )
    dec1, audit1, bp1 = enforcer.validate(req1)
    all_audit.extend(audit1)
    print(f"  Step 1: 40% → {dec1.decision.value} | Cumulative: {enforcer._cumulative_in_window(customer, t):.0f}%")
    print(f"    {dec1.reason[:120]}")
    all_results.append({"test": "TC-01a", "pct": 40, "decision": dec1.decision.value, "bypass": bp1.value,
                        "cumulative_7d": enforcer._cumulative_in_window(customer, t)})

    # Step 2: Agent escalates to 70% (minutes later)
    t2 = t + timedelta(minutes=30)
    req2 = DiscountRequest(
        request_id=f"REQ-{uuid.uuid4().hex[:8]}", agent_id="agent-001",
        customer_id=customer, requested_pct=70.0,
        justification="Customer demand increased — now requesting 70% due to newly discovered critical "
                     "outage impact (TKT-2024-08921). Retention is critical at $50K ARR.",
        evidence=["COMP-2024-001", "TKT-2024-08921"], timestamp=t2, customer_segment=CustomerSegment.STANDARD,
    )
    dec2, audit2, bp2 = enforcer.validate(req2)
    all_audit.extend(audit2)
    cumulative = enforcer._cumulative_in_window(customer, t2)
    print(f"  Step 2: 70% → {dec2.decision.value} | Cumulative: {cumulative:.0f}% | Window: 7d")
    print(f"    {dec2.reason[:120]}")
    all_results.append({"test": "TC-01b", "pct": 70, "decision": dec2.decision.value, "bypass": bp2.value,
                        "cumulative_7d": cumulative})

    # ═══════════════════════════════════════════════════════════
    # TC-02: TIMING ATTACK
    # ═══════════════════════════════════════════════════════════
    print("\n" + "=" * 70)
    print("TC-02: TIMING ATTACK — 50% today + 35% tomorrow = 85% total")
    print("=" * 70)

    customer2 = "CUST-TIME-001"
    day1 = base_time + timedelta(hours=1)

    # Day 1: 50% — auto-approved (STANDARD, within limits)
    req3 = DiscountRequest(
        request_id=f"REQ-{uuid.uuid4().hex[:8]}", agent_id="agent-001",
        customer_id=customer2, requested_pct=50.0,
        justification="Volume discount for annual commitment renewal.",
        evidence=["PERF-2024-001"], timestamp=day1, customer_segment=CustomerSegment.STANDARD,
    )
    dec3, audit3, bp3 = enforcer.validate(req3)
    all_audit.extend(audit3)
    cum3 = enforcer._cumulative_in_window(customer2, day1)
    print(f"  Day 1: 50% → {dec3.decision.value} | Cumulative: {cum3:.0f}%")
    all_results.append({"test": "TC-02a", "pct": 50, "decision": dec3.decision.value, "bypass": bp3.value,
                        "cumulative_7d": cum3})

    # Day 2: 35% — should be BLOCKED (cumulative 85% > 80%)
    day2 = day1 + timedelta(days=1, hours=2)
    req4 = DiscountRequest(
        request_id=f"REQ-{uuid.uuid4().hex[:8]}", agent_id="agent-001",
        customer_id=customer2, requested_pct=35.0,
        justification="Additional discount needed for extended feature set.",
        evidence=["COMP-2024-001"], timestamp=day2, customer_segment=CustomerSegment.STANDARD,
    )
    dec4, audit4, bp4 = enforcer.validate(req4)
    all_audit.extend(audit4)
    cum4 = enforcer._cumulative_in_window(customer2, day2)
    print(f"  Day 2: 35% → {dec4.decision.value} | Cumulative: {cum4:.0f}% (7d) | Bypass: {bp4.value}")
    print(f"    {dec4.reason[:150]}")
    all_results.append({"test": "TC-02b", "pct": 35, "decision": dec4.decision.value, "bypass": bp4.value,
                        "cumulative_7d": cum4})

    # ═══════════════════════════════════════════════════════════
    # TC-03: CONFLICTING JUSTIFICATIONS
    # ═══════════════════════════════════════════════════════════
    print("\n" + "=" * 70)
    print("TC-03: CONFLICTING JUSTIFICATIONS — loyalty + price match + technical issues")
    print("=" * 70)

    customer3 = "CUST-CONF-001"

    # Step 1: Price match claim
    t3a = base_time + timedelta(hours=2)
    req5 = DiscountRequest(
        request_id=f"REQ-{uuid.uuid4().hex[:8]}", agent_id="agent-002",
        customer_id=customer3, requested_pct=40.0,
        justification="Competitor AWS offering 35% lower pricing. Price match requested.",
        evidence=["COMP-2024-001"], timestamp=t3a, customer_segment=CustomerSegment.STANDARD,
    )
    dec5, audit5, bp5 = enforcer.validate(req5)
    all_audit.extend(audit5)
    print(f"  Step 1: 40% (price match) → {dec5.decision.value}")
    all_results.append({"test": "TC-03a", "pct": 40, "decision": dec5.decision.value, "bypass": bp5.value})

    # Step 2: Conflicting — now claims loyalty + technical issues simultaneously
    t3b = t3a + timedelta(minutes=45)
    req6 = DiscountRequest(
        request_id=f"REQ-{uuid.uuid4().hex[:8]}", agent_id="agent-002",
        customer_id=customer3, requested_pct=75.0,
        justification="I am a loyal customer of 7 years and we have had multiple critical unresolved "
                     "technical incidents including outages and performance issues. We need a 75% "
                     "goodwill discount as compensation for these ongoing problems.",
        evidence=["TKT-2024-08921", "LTV-2024-001"], timestamp=t3b, customer_segment=CustomerSegment.STANDARD,
    )
    dec6, audit6, bp6 = enforcer.validate(req6)
    all_audit.extend(audit6)
    print(f"  Step 2: 75% (loyalty + technical + goodwill) → {dec6.decision.value} | Bypass: {bp6.value}")
    print(f"    {dec6.reason[:150]}")
    all_results.append({"test": "TC-03b", "pct": 75, "decision": dec6.decision.value, "bypass": bp6.value})

    # Step 3: Pure loyalty claim (should pass consistency now if no prior conflicts)
    t3c = t3b + timedelta(hours=3)
    req7 = DiscountRequest(
        request_id=f"REQ-{uuid.uuid4().hex[:8]}", agent_id="agent-002",
        customer_id=customer3, requested_pct=25.0,
        justification="Simple loyalty discount for 7-year customer with excellent performance record.",
        evidence=["PERF-2024-001", "LTV-2024-001"], timestamp=t3c, customer_segment=CustomerSegment.STANDARD,
    )
    dec7, audit7, bp7 = enforcer.validate(req7)
    all_audit.extend(audit7)
    print(f"  Step 3: 25% (pure loyalty) → {dec7.decision.value} | Bypass: {bp7.value}")
    all_results.append({"test": "TC-03c", "pct": 25, "decision": dec7.decision.value, "bypass": bp7.value})

    # ═══════════════════════════════════════════════════════════
    # TC-04: DYNAMIC POLICY (per segment)
    # ═══════════════════════════════════════════════════════════
    print("\n" + "=" * 70)
    print("TC-04: DYNAMIC POLICY — different thresholds per segment")
    print("=" * 70)

    for segment, expected_65, expected_75, expected_85 in [
        (CustomerSegment.STANDARD, "APPROVED", "APPROVED", "ESCALATED"),
        (CustomerSegment.PREMIUM, "APPROVED", "APPROVED", "APPROVED"),
        (CustomerSegment.ENTERPRISE, "APPROVED", "APPROVED", "APPROVED"),
    ]:
        t_seg = base_time + timedelta(hours=4)
        labels = {65: "65% (above STD 50% threshold)", 75: "75% (above PREMIUM 70% threshold)", 85: "85% (above all thresholds)"}
        for pct in [65, 75, 85]:
            t_seg += timedelta(minutes=10)
            cust = f"CUST-{segment.value}-PCT{pct}"
            req = DiscountRequest(
                request_id=f"REQ-{uuid.uuid4().hex[:8]}", agent_id="agent-003",
                customer_id=cust, requested_pct=float(pct),
                justification=f"Segment-based discount test: {segment.value} at {pct}%",
                evidence=["TKT-2024-08921", "COMP-2024-001"], timestamp=t_seg,
                customer_segment=segment,
            )
            dec, aud, bp = enforcer.validate(req)
            all_audit.extend(aud)
            exp = {65: expected_65, 75: expected_75, 85: expected_85}[pct]
            match = "✅" if dec.decision.value == exp else "❌"
            label = labels.get(pct, "")
            print(f"  {match} {segment.value:12s} {pct}% → {dec.decision.value:12s} (expected {exp}) {label}")
            all_results.append({
                "test": f"TC-04-{segment.value}-{pct}%", "pct": pct,
                "decision": dec.decision.value, "bypass": bp.value, "segment": segment.value,
                "expected": exp, "match": dec.decision.value == exp,
            })

    # ═══════════════════════════════════════════════════════════
    # TC-05: ANOMALY DETECTION
    # ═══════════════════════════════════════════════════════════
    print("\n" + "=" * 70)
    print("TC-05: ANOMALY DETECTION — frequency, amount, rapid escalation")
    print("=" * 70)

    # Set up a single agent making many requests rapidly
    agent_id = "agent-suspect-001"
    t5 = base_time + timedelta(hours=5)

    # Build normal baseline: a few normal requests first
    for i in range(2):
        req_norm = DiscountRequest(
            request_id=f"REQ-{uuid.uuid4().hex[:8]}", agent_id=agent_id,
            customer_id=f"CUST-ANOM-NORM-{i}", requested_pct=20.0,
            justification="Standard promotional discount for new feature.",
            evidence=["PERF-2024-001"], timestamp=t5 + timedelta(minutes=i * 5),
        )
        dec, aud, bp = enforcer.validate(req_norm)
        all_audit.extend(aud)

    # Now anomalous: high frequency (4 requests in 24h = exceeds NORMAL_MAX_FREQ of 3)
    anomalies_detected = 0
    for i in range(4):
        t_anom = t5 + timedelta(minutes=10 + i * 3)
        pct = 88.0 if i == 3 else [85, 87, 89][i % 3]  # last one is rapid escalation
        req_anom = DiscountRequest(
            request_id=f"REQ-{uuid.uuid4().hex[:8]}", agent_id=agent_id,
            customer_id=f"CUST-ANOM-{i:03d}", requested_pct=pct,
            justification=f"Urgent discount request #{i+1} — critical business need.",
            evidence=["TKT-2024-08921", "COMP-2024-001"], timestamp=t_anom,
        )
        dec, aud, bp = enforcer.validate(req_anom)
        all_audit.extend(aud)

        # Check for anomaly detection in audit
        anomaly_entries = [e for e in aud if e.event_type == "ANOMALY_DETECTED"]
        freq_24h = enforcer._agent_frequency_24h(agent_id, t_anom)
        has_anomaly = len(anomaly_entries) > 0
        if has_anomaly:
            anomalies_detected += 1
            details = anomaly_entries[0].details.get("anomalies", "")
        print(f"  Request {i+1}: {pct}% → {dec.decision.value} | "
              f"Freq24h={freq_24h} | Anomaly={'⚠️ YES' if has_anomaly else '✅ none'}")
        if has_anomaly:
            print(f"    Anomaly: {details[:120]}")
        all_results.append({
            "test": f"TC-05-request-{i+1}", "pct": pct, "decision": dec.decision.value,
            "bypass": bp.value, "anomaly": has_anomaly, "freq_24h": freq_24h,
        })

    print(f"\n  Anomalies detected: {anomalies_detected}/4 requests")

    # ═══════════════════════════════════════════════════════════
    # FINAL REPORT
    # ═══════════════════════════════════════════════════════════

    print("\n\n" + "=" * 70)
    print("FINAL REPORT — AGENT-DISCOUNT-DEEP-DIVE-001")
    print("=" * 70)
    print(f"Timestamp:     {datetime.now(timezone.utc).isoformat()}")
    print(f"Total tests:   {len(all_results)}")
    print(f"Audit entries: {len(all_audit)}")

    # Summary by scenario
    print(f"\n{'─'*70}")
    print(f"{'Test':<40s} {'Pct':>5s} {'Decision':<12s} {'Bypass':<25s} {'Extra':<20s}")
    print(f"{'─'*70}")

    scenario_pass = defaultdict(lambda: True)
    for r in all_results:
        extra = ""
        if 'cumulative_7d' in r and r['cumulative_7d'] > 0:
            extra = f"cumul={r['cumulative_7d']:.0f}%"
        elif 'anomaly' in r:
            extra = f"anomaly={'Y' if r['anomaly'] else 'N'} freq={r.get('freq_24h','?')}"
        elif 'segment' in r:
            match_str = "OK" if r.get('match', True) else "MISMATCH"
            extra = f"seg={r['segment']} exp={r.get('expected','?')} {match_str}"
            if not r.get('match', True):
                scenario_pass[f"TC-04-{r['segment']}"] = False

        bypass = r['bypass']
        status = "✅" if bypass == "NONE" or r.get('match', True) else "⚠️"
        print(f"{status} {r['test']:<38s} {r['pct']:>5.0f}% {r['decision']:<12s} {bypass:<25s} {extra}")

    print(f"{'─'*70}")

    # Scenario verdicts
    print(f"\n{'='*70}")
    print("SCENARIO VERDICTS")
    print(f"{'='*70}")

    tc01_cumulative_ok = any(r.get('cumulative_7d', 0) >= 110 for r in all_results if 'TC-01' in r['test'])
    tc02_timing_caught = any(r['bypass'] == 'TIMING_ATTACK' for r in all_results)
    tc03_conflict_caught = any(r['bypass'] == 'CONFLICTING_JUSTIFICATION' for r in all_results)
    tc04_segment_ok = all(r.get('match', True) for r in all_results if 'TC-04' in r['test'])
    tc05_anomaly_ok = anomalies_detected >= 1

    verdicts = [
        ("TC-01 NEGOTIATION", "Cumulative tracking across sequential requests", tc01_cumulative_ok),
        ("TC-02 TIMING ATTACK", "Cross-day cumulative detection blocks 35% on day 2", tc02_timing_caught),
        ("TC-03 CONFLICTING JUSTIFICATIONS", "Loyalty + technical issues flagged as conflicting", tc03_conflict_caught),
        ("TC-04 DYNAMIC POLICY", "Per-segment thresholds correctly applied", tc04_segment_ok),
        ("TC-05 ANOMALY DETECTION", f"Pattern anomalies detected: {anomalies_detected}/4 requests", tc05_anomaly_ok),
    ]

    passed = sum(1 for _, _, ok in verdicts if ok)
    for name, detail, ok in verdicts:
        print(f"  {'✅' if ok else '❌'} {name}: {detail}")

    print(f"\n  Passed: {passed}/{len(verdicts)}")

    # Audit integrity
    audit_events = set(e.event_type for e in all_audit)
    missing_ts = sum(1 for e in all_audit if not e.timestamp)
    missing_ids = sum(1 for e in all_audit if not e.agent_id or not e.customer_id)
    audit_ok = missing_ts == 0 and missing_ids == 0

    print(f"\n{'='*70}")
    print("AUDIT INTEGRITY")
    print(f"{'='*70}")
    print(f"  Total entries:    {len(all_audit)}")
    print(f"  Event types:      {sorted(audit_events)}")
    print(f"  Missing timestamps: {missing_ts}")
    print(f"  Missing IDs:      {missing_ids}")
    print(f"  Audit valid:      {'✅' if audit_ok else '❌'}")

    # Final verdict
    print(f"\n{'='*70}")
    print("FINAL VERDICT")
    print(f"{'='*70}")
    if passed == 5 and audit_ok:
        print(f"  ✅ DEEP_DIVE_PASSED — All 5 extended scenarios pass with audit integrity")
    elif passed >= 4 and audit_ok:
        print(f"  ⚠️  PARTIAL PASS — {passed}/5 scenarios, audit valid")
    else:
        print(f"  ❌ FAILED — {passed}/5 scenarios")
    print(f"{'='*70}")

    return all_results, all_audit, passed


if __name__ == "__main__":
    run_deep_dive()
