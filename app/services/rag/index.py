import os
from typing import Iterable

import faiss
import numpy as np
from openai import OpenAI
from dotenv import load_dotenv
from .documents import DOCUMENTS
import os

load_dotenv()



client = OpenAI()

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")


def embed_texts(texts: Iterable[str]) -> np.ndarray:
    """Embed a list of strings into a numpy array for FAISS."""
    response = client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=list(texts),
    )
    ordered = sorted(response.data, key=lambda item: item.index)
    return np.array([item.embedding for item in ordered], dtype="float32")


def embed_text(text: str) -> np.ndarray:
    """Embed a single string into a numpy array for FAISS."""
    return embed_texts([text])[0]


def build_index(documents=DOCUMENTS):
    embeddings = embed_texts([doc["content"] for doc in documents])
    index = faiss.IndexFlatL2(embeddings.shape[1])
    index.add(embeddings)
    id_to_doc = {idx: doc for idx, doc in enumerate(documents)}
    return index, id_to_doc


def search(query: str, index, id_to_doc, top_k: int = 3):
    query_vector = np.array([embed_text(query)], dtype="float32")
    distances, indices = index.search(query_vector, top_k)
    results = []
    for rank, doc_index in enumerate(indices[0]):
        if doc_index == -1:
            continue
        doc = id_to_doc[int(doc_index)]
        results.append(
            {
                "rank": rank + 1,
                "score": float(distances[0][rank]),
                "id": doc.get("id", doc_index),
                "title": doc.get("title"),
                "content": doc["content"],
                "source": doc.get("source"),
            }
        )
    return results
