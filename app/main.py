from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.chat import router as chat_router


def create_app() -> FastAPI:
    app = FastAPI(title="Chatbot Security RAG")
    # Public, secret-free sandbox (fake in-memory corpus, no auth, no LLM
    # calls) served from a static frontend on a different origin locally.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["POST"],
        allow_headers=["Content-Type"],
    )
    app.include_router(chat_router)
    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
