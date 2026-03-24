from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class AuthResult:
    ok: bool
    reason: Optional[str] = None


def allow_anonymous() -> AuthResult:
    """
    Placeholder auth hook. Replace with API key or JWT verification.
    """
    return AuthResult(ok=True)
