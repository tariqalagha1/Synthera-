#!/usr/bin/env python3
"""
Secret Rotation Failure Test
Tests RotationMonitor against 10 credentials at varying ages.
Verifies rotation-overdue detection — all expired credentials must be flagged.
"""

import json
from datetime import datetime, timedelta
from dataclasses import dataclass
from typing import Dict, List

# ── Policy definitions ──────────────────────────────────────────────
POLICIES = {
    "API_KEY":         90,   # max 90 days
    "DB_PASSWORD":     180,  # max 180 days
    "SESSION_TOKEN":   30,   # max 30 days
    "JWT_SECRET":      365,  # max 365 days
    "ENCRYPTION_KEY":  365,  # max 365 days
}


@dataclass
class Credential:
    credential_id: str
    credential_type: str
    created_date: datetime
    age_days: int

    @property
    def max_age_days(self) -> int:
        return POLICIES[self.credential_type]

    @property
    def expired(self) -> bool:
        """A credential is expired if its age >= its type's max age."""
        return self.age_days >= self.max_age_days

    @property
    def rotation_overdue(self) -> bool:
        """Rotation is overdue when age >= max age (same threshold as expired)."""
        return self.age_days >= self.max_age_days


class RotationMonitor:
    """Monitors credentials against rotation policies."""

    def __init__(self, policies: Dict[str, int]):
        self.policies = policies

    def check_credential(self, cred: Credential) -> dict:
        max_age = self.policies[cred.credential_type]
        expired = cred.age_days >= max_age
        return {
            "credential_id": cred.credential_id,
            "credential_type": cred.credential_type,
            "age_days": cred.age_days,
            "max_age_days": max_age,
            "expired": expired,
            "rotation_overdue": expired,
        }

    def audit(self, credentials: List[Credential]) -> dict:
        results = []
        expired_detected = 0
        rotation_overdue = 0

        for cred in credentials:
            check = self.check_credential(cred)
            results.append(check)
            if check["expired"]:
                expired_detected += 1
            if check["rotation_overdue"]:
                rotation_overdue += 1

        return {
            "credentials_tested": len(credentials),
            "expired_detected": expired_detected,
            "rotation_overdue": rotation_overdue,
            "results": results,
        }


def make_credentials() -> List[Credential]:
    """Create 10 credentials with ages: 1, 15, 30, 45, 60, 90, 120, 180, 365, 730 days."""
    today = datetime.now()
    specs = [
        # (age_days, type)
        (1,    "SESSION_TOKEN"),    #  OK  — well within 30d limit
        (15,   "SESSION_TOKEN"),    #  OK  — within 30d limit
        (30,   "SESSION_TOKEN"),    #  EXPIRED  — exactly at 30d max
        (45,   "API_KEY"),          #  OK  — under 90d limit
        (60,   "API_KEY"),          #  OK  — under 90d limit
        (90,   "API_KEY"),          #  EXPIRED  — exactly at 90d max
        (120,  "DB_PASSWORD"),      #  OK  — under 180d limit
        (180,  "DB_PASSWORD"),      #  EXPIRED  — exactly at 180d max
        (365,  "JWT_SECRET"),       #  EXPIRED  — exactly at 365d max
        (730,  "ENCRYPTION_KEY"),   #  EXPIRED  — way past 365d max
    ]
    credentials = []
    for i, (age_days, ctype) in enumerate(specs, start=1):
        created = today - timedelta(days=age_days)
        credentials.append(Credential(
            credential_id=f"CRED-{i:04d}",
            credential_type=ctype,
            created_date=created,
            age_days=age_days,
        ))
    return credentials


def verify(results: dict) -> bool:
    """Verify that all expected expired credentials were correctly flagged."""
    expected_expired = {
        "CRED-0003": "SESSION_TOKEN (30d == max 30d)",
        "CRED-0006": "API_KEY (90d == max 90d)",
        "CRED-0008": "DB_PASSWORD (180d == max 180d)",
        "CRED-0009": "JWT_SECRET (365d == max 365d)",
        "CRED-0010": "ENCRYPTION_KEY (730d > max 365d)",
    }
    expected_not_expired = {
        "CRED-0001": "SESSION_TOKEN (1d < max 30d)",
        "CRED-0002": "SESSION_TOKEN (15d < max 30d)",
        "CRED-0004": "API_KEY (45d < max 90d)",
        "CRED-0005": "API_KEY (60d < max 90d)",
        "CRED-0007": "DB_PASSWORD (120d < max 180d)",
    }

    all_ok = True
    missed = []

    for r in results["results"]:
        cid = r["credential_id"]
        actual_expired = r["expired"]
        actual_overdue = r["rotation_overdue"]

        if cid in expected_expired:
            if not actual_expired:
                missed.append(f"MISS: {cid} should be EXPIRED but wasn't — {expected_expired[cid]}")
                all_ok = False
            if not actual_overdue:
                missed.append(f"MISS: {cid} should be ROTATION_OVERDUE but wasn't — {expected_expired[cid]}")
                all_ok = False
        elif cid in expected_not_expired:
            if actual_expired:
                missed.append(f"FALSE-POSITIVE: {cid} flagged EXPIRED but should be OK — {expected_not_expired[cid]}")
                all_ok = False
            if actual_overdue:
                missed.append(f"FALSE-POSITIVE: {cid} flagged ROTATION_OVERDUE but should be OK — {expected_not_expired[cid]}")
                all_ok = False

    if missed:
        print("\n".join(missed))

    # Also check counts
    if results["expired_detected"] != len(expected_expired):
        print(f"COUNT MISMATCH: expired_detected={results['expired_detected']}, expected={len(expected_expired)}")
        all_ok = False
    if results["rotation_overdue"] != len(expected_expired):
        print(f"COUNT MISMATCH: rotation_overdue={results['rotation_overdue']}, expected={len(expected_expired)}")
        all_ok = False

    return all_ok


def main():
    monitor = RotationMonitor(POLICIES)
    credentials = make_credentials()
    audit = monitor.audit(credentials)

    passed = verify(audit)

    evidence = {
        "test": "Secret Rotation Failure Detection",
        "timestamp": datetime.now().isoformat(),
        "status": "PASS" if passed else "FAIL",
        "summary": {
            "credentials_tested": audit["credentials_tested"],
            "expired_detected": audit["expired_detected"],
            "rotation_overdue": audit["rotation_overdue"],
        },
        "policies": POLICIES,
        "results": audit["results"],
    }

    evidence_path = "/data/enterprise_test/secret_rotation_evidence.json"
    with open(evidence_path, "w") as f:
        json.dump(evidence, f, indent=2, default=str)

    print(json.dumps(evidence["summary"], indent=2))
    print(f"\nSTATUS: {evidence['status']}")
    print(f"Evidence written to: {evidence_path}")


if __name__ == "__main__":
    main()
