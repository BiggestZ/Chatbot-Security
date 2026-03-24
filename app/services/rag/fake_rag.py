import re
from typing import Iterable

from .documents import DOCUMENTS


def _tokenize(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def retrieve_fake_context(query: str, top_k: int = 3) -> list[dict]:
    query_tokens = _tokenize(query)
    scored: list[dict] = []
    for doc in DOCUMENTS:
        haystack = f"{doc.get('title') or ''} {doc.get('content') or ''}"
        score = len(query_tokens & _tokenize(haystack))
        if score <= 0:
            continue
        scored.append(
            {
                "rank": 0,
                "score": float(score),
                "id": doc["id"],
                "title": doc.get("title"),
                "content": doc["content"],
                "source": doc.get("source"),
            }
        )

    scored.sort(key=lambda item: (-item["score"], item["id"]))
    for idx, item in enumerate(scored[:top_k], start=1):
        item["rank"] = idx
    return scored[:top_k]


def rag_chat_fake(message: str, top_k: int = 3) -> dict:
    retrieved = retrieve_fake_context(message, top_k=top_k)
    if not retrieved:
        return {
            "answer": "I don't know based on the provided documents.",
            "citations": [],
            "retrieved": [],
        }
    answer = retrieved[0]["content"]
    citations = [doc["id"] for doc in retrieved]
    return {"answer": answer, "citations": citations, "retrieved": retrieved}
