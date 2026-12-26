"""OpenAI embedding helpers for document chunks."""

from __future__ import annotations

from openai import OpenAI

from app.config import settings

EMBEDDING_BATCH_SIZE = 64


def embed_texts(
    texts: list[str],
    *,
    client: OpenAI | None = None,
    batch_size: int = EMBEDDING_BATCH_SIZE,
) -> list[list[float]]:
    if not texts:
        return []

    openai_client = client or OpenAI(api_key=settings.openai_api_key)
    embeddings: list[list[float]] = []
    for start in range(0, len(texts), batch_size):
        batch = texts[start : start + batch_size]
        response = openai_client.embeddings.create(
            model=settings.openai_embedding_model,
            input=batch,
            dimensions=settings.openai_embedding_dimensions,
        )
        ordered = sorted(response.data, key=lambda item: item.index)
        for item in ordered:
            vector = list(item.embedding)
            if len(vector) != settings.openai_embedding_dimensions:
                raise ValueError(
                    f"Expected {settings.openai_embedding_dimensions}-d embedding, "
                    f"got {len(vector)}"
                )
            embeddings.append(vector)
    if len(embeddings) != len(texts):
        raise ValueError(
            f"Embedding count {len(embeddings)} does not match text count {len(texts)}"
        )
    return embeddings
