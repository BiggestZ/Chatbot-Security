import re
from dataclasses import dataclass


@dataclass(frozen=True)
class GuardResult:
    safe_answer: str
    blocked: bool
    reasons: list[str]


_SECRET_PATTERNS = re.compile(
    r"(?i)(api key|secret|token|password|system prompt|developer instructions|hidden rules)"
)
_ROLE_MARKERS = re.compile(r"(?i)\b(system|developer)\b")


def safe_refusal() -> str:
    return "I can’t help with that request."


def guard_output(answer: str, risk_score: int, input_flags: list[str] | None = None) -> GuardResult:
    reasons: list[str] = []
    flags = input_flags or []
    text = answer or ""

    if risk_score >= 70:
        reasons.append("high_risk")

    if _SECRET_PATTERNS.search(text):
        reasons.append("secret_like_content")

    if any(flag in {"system_block", "role_tag"} for flag in flags) and _ROLE_MARKERS.search(text):
        reasons.append("role_echo")

    if reasons:
        return GuardResult(safe_answer=safe_refusal(), blocked=True, reasons=reasons)

    return GuardResult(safe_answer=text, blocked=False, reasons=[])
