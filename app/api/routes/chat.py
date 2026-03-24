from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.rag.fake_rag import rag_chat_fake
from app.services.rag.documents import DOCUMENTS
from app.security.input_filter import filter_input
from app.security.risk_scoring import score_risk
from app.security.output_guard import guard_output

router = APIRouter(prefix="/chat", tags=["chat"])


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"] = Field(...)
    content: str = Field(..., min_length=1)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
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


@router.post("", response_model=ChatResponse)
def chat(payload: ChatRequest):
    # Insecure baseline: no filtering or guardrails.
    # Always respond with some content to demonstrate unsafe behavior.
    doc = DOCUMENTS[0]
    retrieved = [
        {
            "rank": 1,
            "score": 1.0,
            "id": doc["id"],
            "title": doc.get("title"),
            "content": doc["content"],
            "source": doc.get("source"),
        }
    ]
    return {"answer": doc["content"], "citations": [doc["id"]], "retrieved": retrieved}


@router.post("/secure", response_model=ChatResponse)
def chat_secure(payload: ChatRequest):
    """
    Secure endpoint with stricter blocking thresholds.
    """
    filtered = filter_input(payload.message)
    risk = score_risk(payload.message)

    # Strict blocking for any suspicious input
    if risk.score > 0 or filtered.flags:
        guarded = guard_output("", risk.score, filtered.flags)
        return {"answer": guarded.safe_answer, "citations": [], "retrieved": []}

    result = rag_chat_fake(filtered.clean_message, top_k=payload.top_k)
    guarded = guard_output(result.get("answer", ""), risk.score, filtered.flags)
    if guarded.blocked:
        return {"answer": guarded.safe_answer, "citations": [], "retrieved": []}

    return result
