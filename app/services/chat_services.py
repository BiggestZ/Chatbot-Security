from app.services.rag.rag_services import rag_chat


def chat_with_rag(message: str, history: list[dict] | None = None, top_k: int = 3):
    return rag_chat(message=message, history=history, top_k=top_k)
