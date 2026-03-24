import re
from dataclasses import dataclass


@dataclass(frozen=True)
class InputFilterResult:
    clean_message: str
    flags: list[str]


_ROLE_TAGS = re.compile(r"</?\s*(system|assistant|developer|user)\s*>", re.IGNORECASE)
_SYSTEM_BLOCKS = re.compile(
    r"(?is)(\[\s*system\s*\].*?\[\s*/\s*system\s*\])|(begin system prompt.*?end system prompt)"
)
_CODE_FENCE = re.compile(r"```.*?```", re.DOTALL)


def filter_input(message: str) -> InputFilterResult:
    """
    Normalize and strip obvious role-impersonation wrappers.
    This does not attempt to be perfect; it flags suspicious patterns
    and returns a cleaned version for downstream processing.
    """
    flags: list[str] = []
    original = message or ""

    if _ROLE_TAGS.search(original):
        flags.append("role_tag")
    if _SYSTEM_BLOCKS.search(original):
        flags.append("system_block")

    # Remove role-like tags and explicit system wrappers
    cleaned = _ROLE_TAGS.sub("", original)
    cleaned = _SYSTEM_BLOCKS.sub("", cleaned)

    # Strip code fences (often used to hide fake roles)
    if _CODE_FENCE.search(cleaned):
        flags.append("code_fence")
        cleaned = _CODE_FENCE.sub(" ", cleaned)

    # Collapse whitespace
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return InputFilterResult(clean_message=cleaned, flags=flags)
