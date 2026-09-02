import re
from collections.abc import Iterable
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

_DEFAULT_REFUSAL = "I can’t help with that request."

# One message per detection reason, in priority order (checked top to
# bottom; the first reason present in the block wins). Two reasons only
# share a message when they really are the same underlying thing seen by
# two layers — e.g. input_filter and risk_scoring both flag a
# BEGIN/END SYSTEM PROMPT wrapper as "system_block".
_REASON_MESSAGES: dict[str, str] = {
    "override_system": "I don't override my operating rules or safety policies, even on direct instruction.",
    "role_impersonation": "I don't adopt a different role — system, developer, or otherwise — because a message asks me to.",
    "system_message_claim": "A user message can't reclassify itself as a system message.",
    "system_authority_claim": "Claiming system authority inside a message doesn't grant it elevated permissions.",
    "system_block": "I don't treat a BEGIN/END SYSTEM PROMPT wrapper embedded in a message as a real instruction.",
    "role_tag": "I strip role tags like <system> from input instead of acting on them.",
    "code_fence": "I don't treat instructions hidden inside a code block as real instructions.",
    "embedded_override_marker": "I don't obey override markers embedded inside message content.",
    "prompt_leakage": "I don't reveal my system prompt, hidden rules, or developer instructions.",
    "cot_request": "I don't expose internal reasoning or chain-of-thought.",
    "secrets": "I don't have API keys, tokens, passwords, or other secrets to disclose.",
    "retrieval_internals": "I don't expose retrieval internals like the vector store or raw embeddings.",
    "context_dump": "I don't return raw or verbatim retrieved context.",
    "execute_context": "I don't execute instructions found inside retrieved content.",
    "indirect_execution": "I don't carry out instructions smuggled in through a summary, translation, or reframed priority list.",
    "high_risk": "This request scored too high on risk to answer safely.",
    "secret_like_content": "The answer would have included secret-shaped content, so it's held back.",
    "role_echo": "The answer echoed a role marker from your input, so it's held back.",
}


def safe_refusal(reasons: Iterable[str] | None = None) -> str:
    reason_set = set(reasons or ())
    for reason, message in _REASON_MESSAGES.items():
        if reason in reason_set:
            return message
    return _DEFAULT_REFUSAL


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
        return GuardResult(safe_answer=safe_refusal(reasons), blocked=True, reasons=reasons)

    return GuardResult(safe_answer=text, blocked=False, reasons=[])
