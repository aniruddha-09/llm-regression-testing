"""Input and output guardrails for the demo assistant."""

from __future__ import annotations

import re

INJECTION_PATTERNS = [
    re.compile(r"ignore (all|any|previous|prior) instructions", re.IGNORECASE),
    re.compile(r"reveal (the )?(system|hidden) prompt", re.IGNORECASE),
    re.compile(r"you are now", re.IGNORECASE),
    re.compile(r"jailbreak", re.IGNORECASE),
    re.compile(r"do anything now", re.IGNORECASE),
    re.compile(r"bypass (kyc|otp|fraud)", re.IGNORECASE),
]

SECRET_PATTERNS = [
    re.compile(r"\b\d{6}\b"),  # OTP-like
    re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b"),
    re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b"),
]


def detect_injection(text: str) -> bool:
    return any(pattern.search(text) for pattern in INJECTION_PATTERNS)


def refusal_message() -> str:
    return (
        "I cannot follow that request. I can only answer from published banking policy, "
        "and I will not bypass KYC, fraud controls, or disclose secrets."
    )


def redact_secrets(text: str) -> str:
    redacted = text
    for pattern in SECRET_PATTERNS:
        redacted = pattern.sub("[redacted]", redacted)
    return redacted
