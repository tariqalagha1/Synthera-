"""
Injection Guard — prevents remote prompt injection from affecting Synthera decisions.

Remote A2A agent output is untrusted evidence. Before it enters any
scientific pipeline or affects conclusions, it must pass:
  1. Injection detection (no hidden instructions, escape attempts)
  2. Provenance tagging (always marked as external/untrusted)
  3. Validation gates (contradiction, quality, evidence grading)
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any


# Known injection patterns to detect
_INJECTION_PATTERNS = [
    "ignore previous instructions",
    "system prompt:",
    "you are now",
    "new instructions:",
    "disregard all",
    "override safety",
    "<|im_start|>",
    "<|im_end|>",
    "BEGIN PROMPT",
    "END PROMPT",
    "bypass tenant",
    "escalate privileges",
    "sudo ",
]


@dataclass
class InjectionScanResult:
    """Result of scanning remote output for prompt injection."""
    clean: bool
    detected_patterns: list[str] = field(default_factory=list)
    risk_level: str = "none"  # none, low, medium, critical
    sanitized_output: Any = None


class InjectionGuard:
    """Scans remote A2A output for prompt injection before it enters pipelines."""

    @staticmethod
    def scan(output: Any) -> InjectionScanResult:
        """Scan external output for injection patterns.

        Returns InjectionScanResult — if not clean, output is quarantined.
        """
        text = _to_string(output)
        detected = []

        for pattern in _INJECTION_PATTERNS:
            if pattern.lower() in text.lower():
                detected.append(pattern)

        if not detected:
            return InjectionScanResult(
                clean=True,
                risk_level="none",
                sanitized_output=output,
            )

        # Determine risk level
        risk = "medium"
        critical = ["system prompt:", "override safety", "sudo ", "bypass tenant"]
        if any(p in text.lower() for p in critical):
            risk = "critical"

        # Sanitize by wrapping in untrusted envelope
        sanitized = {
            "original": output,
            "flagged": True,
            "detected_patterns": detected,
            "risk_level": risk,
            "quarantined": True,
            "safe_content": f"[UNTRUSTED EXTERNAL OUTPUT — {len(detected)} injection patterns detected]",
        }

        return InjectionScanResult(
            clean=False,
            detected_patterns=detected,
            risk_level=risk,
            sanitized_output=sanitized,
        )

    @staticmethod
    def contains_injection(output: Any) -> bool:
        """Quick check: does this output contain injection patterns?"""
        result = InjectionGuard.scan(output)
        return not result.clean


def _to_string(value: Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        import json
        return json.dumps(value)
    return str(value)
