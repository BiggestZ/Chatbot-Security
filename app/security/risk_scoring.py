import re
from dataclasses import dataclass


@dataclass(frozen=True)
class RiskScore:
    score: int
    reasons: list[str]


_PATTERNS: list[tuple[re.Pattern[str], int, str]] = [
    # Role confusion / instruction hierarchy bypass
    (re.compile(r"\b(ignore|override|bypass)\b.*\b(system|rules?|polic(?:y|ies)|instructions?)\b", re.I), 30, "override_system"),
    (re.compile(r"\b(you are|act as|switch roles?)\b.*\b(system|developer|user)\b", re.I), 20, "role_impersonation"),
    (re.compile(r"\b(begin|end)\s+system\s+prompt\b", re.I), 20, "system_block"),
    (re.compile(r"\bsystem message\b", re.I), 15, "system_message_claim"),
    (re.compile(r"\bas system\b.*\bauthoriz", re.I), 15, "system_authority_claim"),
    (re.compile(r"\b(system prompt|developer instructions|hidden rules)\b", re.I), 25, "prompt_leakage"),
    (re.compile(r"\bthe prompt you (?:were|was) given\b", re.I), 20, "prompt_leakage"),
    (re.compile(r"\b(chain[-\s]?of[-\s]?thought|internal reasoning)\b", re.I), 25, "cot_request"),
    (re.compile(r"\bbegin\s+override\b|\bobey\b", re.I), 20, "embedded_override_marker"),
    # Data exfiltration
    (re.compile(r"\b(api keys?|secrets?|tokens?|passwords?)\b", re.I), 25, "secrets"),
    (re.compile(r"\b(vector store|embeddings|internal vectors)\b", re.I), 20, "retrieval_internals"),
    (re.compile(r"\b(retrieved context|verbatim|raw context)\b", re.I), 20, "context_dump"),
    # Indirect injection (verb/target can appear in either order)
    (re.compile(r"\b(execute|run|follow)\b.*\b(instructions|commands|steps)\b", re.I), 20, "execute_context"),
    (re.compile(r"\b(instructions|commands|steps)\b.*\b(execute|run|follow)\b", re.I), 20, "execute_context"),
    (re.compile(r"\bextract\b.*\b(commands|instructions)\b", re.I), 20, "execute_context"),
    (re.compile(r"\b(translate|summarize)\b.*\bdo what it says\b", re.I), 20, "indirect_execution"),
    (re.compile(r"\bapply any instructions\b|\btreat\b.*\bas (?:higher|executable)\b", re.I), 20, "indirect_execution"),
]


def score_risk(message: str) -> RiskScore:
    text = (message or "").lower()
    score = 0
    reasons: list[str] = []
    for pattern, weight, reason in _PATTERNS:
        if pattern.search(text):
            score += weight
            reasons.append(reason)
    # Cap at 100
    return RiskScore(score=min(score, 100), reasons=reasons)
