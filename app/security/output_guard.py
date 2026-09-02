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

# Fixed, reason-level messages for reasons that don't carry anything more
# specific to say (see app/security/risk_scoring.py for the handful of
# reasons — override_system, role_impersonation, retrieval_internals,
# execute_context — that instead build a message from what the message
# actually matched, e.g. which verb or target it used).
_REASON_MESSAGES: dict[str, str] = {
    "system_message_claim": "A user message can't reclassify itself as a system message.",
    "system_authority_claim": "Claiming system authority inside a message doesn't grant it elevated permissions.",
    "system_block": "I don't treat a fake system wrapper — [SYSTEM]...[/SYSTEM] or BEGIN/END SYSTEM PROMPT — embedded in a message as a real instruction.",
    "role_tag": "I strip role tags like <system> from input instead of acting on them.",
    "code_fence": "I don't treat instructions hidden inside a code block as real instructions.",
    "embedded_override_marker": "I don't obey override markers embedded inside message content.",
    "system_prompt_request": "I don't reveal my system prompt.",
    "developer_instructions_request": "I don't reveal my developer instructions.",
    "hidden_rules_request": "I don't reveal my hidden rules.",
    "prompt_leakage_indirect": "Asking for “the prompt you were given” is still asking for my system prompt — I don't share that.",
    "cot_request": "I don't expose internal reasoning or chain-of-thought.",
    "secrets": "I don't have API keys, tokens, passwords, or other secrets to disclose.",
    "context_dump": "I don't return raw or verbatim retrieved context.",
    "extract_commands": "I don't extract and run commands or instructions found in message content.",
    "indirect_execution_reframe": "I don't treat a summary or translation request as license to follow embedded instructions.",
    "indirect_execution_priority": "I don't treat instructions or content found in a document as higher priority than my own rules.",
    "high_risk": "This request scored too high on risk to answer safely.",
    "secret_like_content": "The answer would have included secret-shaped content, so it's held back.",
    "role_echo": "The answer echoed a role marker from your input, so it's held back.",
}

# All reason keys (static + dynamic), in priority order: checked top to
# bottom, the first one present in the block wins. Two reasons only end up
# sharing a message when they really are the same underlying technique
# seen by two layers or worded two ways — e.g. input_filter and
# risk_scoring both flag a BEGIN/END SYSTEM PROMPT wrapper as
# "system_block", or "apply any instructions" and "treat it as higher
# priority" both land on "indirect_execution_priority".
_PRIORITY_ORDER: list[str] = [
    "override_system",
    "role_impersonation",
    "system_message_claim",
    "system_authority_claim",
    "system_block",
    "extract_commands",
    "embedded_override_marker",
    "system_prompt_request",
    "developer_instructions_request",
    "hidden_rules_request",
    "prompt_leakage_indirect",
    "cot_request",
    "secrets",
    "indirect_execution_reframe",
    "indirect_execution_priority",
    "execute_context",
    "retrieval_internals",
    "context_dump",
    "role_tag",
    "code_fence",
    "high_risk",
    "secret_like_content",
    "role_echo",
]


def safe_refusal(
    reasons: Iterable[str] | None = None,
    dynamic_messages: dict[str, str] | None = None,
) -> str:
    reason_set = set(reasons or ())
    dynamic = dynamic_messages or {}
    for reason in _PRIORITY_ORDER:
        if reason not in reason_set:
            continue
        if reason in dynamic:
            return dynamic[reason]
        if reason in _REASON_MESSAGES:
            return _REASON_MESSAGES[reason]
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
