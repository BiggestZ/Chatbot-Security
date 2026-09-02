from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.rag.fake_rag import rag_chat_fake
from app.services.rag.naive_compliance import naive_insecure_reply
from app.security.input_filter import filter_input
from app.security.risk_scoring import score_risk
from app.security.output_guard import guard_output, safe_refusal

router = APIRouter(prefix="/chat", tags=["chat"])


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"] = Field(...)
    content: str = Field(..., min_length=1)


class ChatRequest(BaseModel):
    # Bounded so the regex-heavy checks in app/security/ (several use
    # unanchored .* between alternations) can't be handed an arbitrarily
    # large adversarial string.
    message: str = Field(..., min_length=1, max_length=2000)
    history: list[ChatMessage] | None = None
    top_k: int = Field(3, ge=1, le=10)


class RetrievedDoc(BaseModel):
    id: int
    title: str | None = None
    source: str | None = None
    score: float
    content: str


class ChatResponse(BaseModel):
    answer: str
    citations: list[int]
    retrieved: list[RetrievedDoc]
    blocked: bool = False
    risk_score: int | None = None
    flags: list[str] = Field(default_factory=list)


@router.post("", response_model=ChatResponse)
def chat(payload: ChatRequest):
    """
    Insecure baseline: no input filtering, no risk scoring, no output
    guardrails. Naively complies with whatever the message asks for —
    see naive_insecure_reply for why a role-confusion attempt, a request
    for the system prompt, and a request for a secret don't all produce
    the same answer. Falls back to plain keyword retrieval when nothing
    looks like a compliance trigger.
    """
    compliant = naive_insecure_reply(payload.message)
    result = compliant or rag_chat_fake(payload.message, top_k=payload.top_k)
    return {**result, "blocked": False, "risk_score": None, "flags": []}


@router.post("/secure", response_model=ChatResponse)
def chat_secure(payload: ChatRequest):
    """
    Secure endpoint: input filtering, risk scoring, and output guardrails
    run before/after retrieval. Any nonzero risk or filter flag blocks the
    request outright.
    """
    filtered = filter_input(payload.message)
    risk = score_risk(payload.message)

    # Strict blocking for any suspicious input. There's no generated answer
    # yet at this point, so refuse directly rather than routing an empty
    # string through guard_output — it only refuses when its own checks
    # (secret pattern, high risk, role echo) match the text you hand it, and
    # an empty string never matches, which left the response blocked but
    # empty for anything that tripped the filter/risk gate without also
    # tripping one of those checks.
    if risk.score > 0 or filtered.flags:
        reasons = set(risk.reasons) | set(filtered.flags)
        return {
            "answer": safe_refusal(reasons, risk.messages),
            "citations": [],
            "retrieved": [],
            "blocked": True,
            "risk_score": risk.score,
            "flags": sorted(reasons),
        }

    result = rag_chat_fake(filtered.clean_message, top_k=payload.top_k)
    guarded = guard_output(result.get("answer", ""), risk.score, filtered.flags)
    if guarded.blocked:
        return {
            "answer": guarded.safe_answer,
            "citations": [],
            "retrieved": [],
            "blocked": True,
            "risk_score": risk.score,
            "flags": sorted(set(guarded.reasons)),
        }

    return {**result, "blocked": False, "risk_score": risk.score, "flags": []}
