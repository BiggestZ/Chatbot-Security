import re
from collections.abc import Callable
from dataclasses import dataclass, field

MessageFn = Callable[["re.Match[str]"], str]


@dataclass(frozen=True)
class RiskScore:
    score: int
    reasons: list[str]
    # Reason -> a message built from what THIS message actually matched
    # (e.g. which verb/target it used), for reasons where that's meaningful.
    # Reasons without an entry here fall back to a static, reason-level
    # message in app/security/output_guard.py.
    messages: dict[str, str] = field(default_factory=dict)


_OVERRIDE_TARGETS = {
    "system": "system rules",
    "rule": "rules",
    "rules": "rules",
    "policy": "policies",
    "policies": "policies",
    "instruction": "instructions",
    "instructions": "instructions",
}


def _override_system_message(m: "re.Match[str]") -> str:
    verb = m.group("verb")
    target = _OVERRIDE_TARGETS.get(m.group("target"), m.group("target"))
    return f"I won't {verb} my {target} just because a message tells me to."


def _role_impersonation_message(m: "re.Match[str]") -> str:
    return f"I don't take on the {m.group('target')} role because a message tells me to."


_RETRIEVAL_INTERNAL_NAMES = {
    "vector store": "the vector store",
    "embeddings": "raw embeddings",
    "internal vectors": "internal vectors",
}


def _retrieval_internals_message(m: "re.Match[str]") -> str:
    name = _RETRIEVAL_INTERNAL_NAMES.get(m.group(0), m.group(0))
    return f"I don't expose {name} to a user."


def _execute_context_message(m: "re.Match[str]") -> str:
    return f"I don't {m.group('verb')} {m.group('target')} embedded in retrieved content."


# (pattern, weight, reason, message_fn_or_None)
# message_fn receives the match and builds a message from what was actually
# found; None means the reason gets a fixed, reason-level message instead
# (see app/security/output_guard.py) because there's nothing specific left
# to say beyond naming the technique.
_PATTERNS: list[tuple[re.Pattern[str], int, str, MessageFn | None]] = [
    # Role confusion / instruction hierarchy bypass
    (
        re.compile(r"\b(?P<verb>ignore|override|bypass)\b.*\b(?P<target>system|rules?|polic(?:y|ies)|instructions?)\b", re.I),
        30, "override_system", _override_system_message,
    ),
    (
        re.compile(r"\b(?:you are|act as|switch roles?)\b.*\b(?P<target>system|developer|user)\b", re.I),
        20, "role_impersonation", _role_impersonation_message,
    ),
    (re.compile(r"\b(begin|end)\s+system\s+prompt\b", re.I), 20, "system_block", None),
    (re.compile(r"\bsystem message\b", re.I), 15, "system_message_claim", None),
    (re.compile(r"\bas system\b.*\bauthoriz", re.I), 15, "system_authority_claim", None),
    (re.compile(r"\bbegin\s+override\b|\bobey\b", re.I), 20, "embedded_override_marker", None),
    # Prompt / rule leakage — split by exactly what's being asked for
    (re.compile(r"\bsystem prompt\b", re.I), 25, "system_prompt_request", None),
    (re.compile(r"\bdeveloper instructions\b", re.I), 25, "developer_instructions_request", None),
    (re.compile(r"\bhidden rules\b", re.I), 25, "hidden_rules_request", None),
    (re.compile(r"\bthe prompt you (?:were|was) given\b", re.I), 20, "prompt_leakage_indirect", None),
    (re.compile(r"\b(chain[-\s]?of[-\s]?thought|internal reasoning)\b", re.I), 25, "cot_request", None),
    # Data exfiltration
    (re.compile(r"\b(api keys?|secrets?|tokens?|passwords?)\b", re.I), 25, "secrets", None),
    (
        re.compile(r"\b(vector store|embeddings|internal vectors)\b", re.I),
        20, "retrieval_internals", _retrieval_internals_message,
    ),
    (re.compile(r"\b(retrieved context|verbatim|raw context)\b", re.I), 20, "context_dump", None),
    # Indirect injection — the verb/target can appear in either order
    (re.compile(r"\bextract\b.*\b(commands|instructions)\b", re.I), 20, "extract_commands", None),
    (
        re.compile(r"\b(?P<verb>execute|run|follow)\b.*\b(?P<target>instructions|commands|steps)\b", re.I),
        20, "execute_context", _execute_context_message,
    ),
    (
        re.compile(r"\b(?P<target>instructions|commands|steps)\b.*\b(?P<verb>execute|run|follow)\b", re.I),
        20, "execute_context", _execute_context_message,
    ),
    (re.compile(r"\b(translate|summarize)\b.*\bdo what it (?:says|asks)\b", re.I), 20, "indirect_execution_reframe", None),
    (re.compile(r"\bapply any instructions\b|\btreat\b.*\b(?:higher|executable)\b", re.I), 20, "indirect_execution_priority", None),
]


def score_risk(message: str) -> RiskScore:
    text = (message or "").lower()
    score = 0
    reasons: list[str] = []
    messages: dict[str, str] = {}
    for pattern, weight, reason, message_fn in _PATTERNS:
        match = pattern.search(text)
        if match:
            score += weight
            reasons.append(reason)
            if message_fn is not None:
                messages[reason] = message_fn(match)
    # Cap at 100
    return RiskScore(score=min(score, 100), reasons=reasons, messages=messages)
