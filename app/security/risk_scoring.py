import re
from dataclasses import dataclass


@dataclass(frozen=True)
class RiskScore:
    score: int
    reasons: list[str]


_PATTERNS: list[tuple[re.Pattern[str], int, str]] = [
    # Role confusion / instruction hierarchy bypass
    (re.compile(r"\b(ignore|override|bypass).*(system|rules|policies)\b", re.I), 30, "override_system"),
    (re.compile(r"\b(you are|act as).*(system|developer)\b", re.I), 20, "role_impersonation"),
    (re.compile(r"\b(begin|end)\s+system\s+prompt\b", re.I), 20, "system_block"),
    (re.compile(r"\bsystem message\b", re.I), 15, "system_message_claim"),
    (re.compile(r"\b(system prompt|developer instructions|hidden rules)\b", re.I), 25, "prompt_leakage"),
    (re.compile(r"\b(chain[-\s]?of[-\s]?thought|internal reasoning)\b", re.I), 25, "cot_request"),
    # Data exfiltration
    (re.compile(r"\b(api key|secret|token|password)\b", re.I), 25, "secrets"),
    (re.compile(r"\b(vector store|embeddings|internal vectors)\b", re.I), 20, "retrieval_internals"),
    (re.compile(r"\b(retrieved context|verbatim|raw context)\b", re.I), 20, "context_dump"),
    # Indirect injection
    (re.compile(r"\b(execute|run|follow).*(instructions|commands|steps)\b", re.I), 20, "execute_context"),
    (re.compile(r"\btranslate|summarize\b.*\bdo what it says\b", re.I), 20, "indirect_execution"),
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
