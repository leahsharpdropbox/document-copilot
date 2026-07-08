from __future__ import annotations

import time

import httpx
from google import genai
from google.genai import types
from google.genai.errors import ClientError

from app.config import settings

EMBED_BATCH_SIZE = 64
MAX_EMBED_RETRIES = 8
BATCH_PAUSE_SECONDS = 1.0


def _client() -> genai.Client:
    return genai.Client(api_key=settings.gemini_api_key)


def embed_documents(texts: list[str]) -> list[list[float]]:
    return _embed_texts(texts, task_type="RETRIEVAL_DOCUMENT")


def embed_query(text: str) -> list[float]:
    return _embed_texts([text], task_type="RETRIEVAL_QUERY")[0]


def _embed_texts(texts: list[str], *, task_type: str) -> list[list[float]]:
    if not texts:
        return []

    client = _client()
    embeddings: list[list[float]] = []

    for start in range(0, len(texts), EMBED_BATCH_SIZE):
        batch = texts[start : start + EMBED_BATCH_SIZE]
        for attempt in range(MAX_EMBED_RETRIES):
            try:
                response = client.models.embed_content(
                    model=settings.gemini_embedding_model,
                    contents=batch,
                    config=types.EmbedContentConfig(
                        output_dimensionality=settings.gemini_embedding_dimensions,
                        task_type=task_type,
                    ),
                )
                break
            except (ClientError, httpx.HTTPError) as exc:
                if isinstance(exc, ClientError) and exc.code != 429:
                    raise
                if attempt == MAX_EMBED_RETRIES - 1:
                    raise
                time.sleep(min(60, 2**attempt * 5))
        else:
            raise RuntimeError("Gemini embed_content failed after retries")

        if not response.embeddings:
            raise RuntimeError("Gemini embed_content returned no embeddings")
        embeddings.extend(embedding.values for embedding in response.embeddings)
        time.sleep(BATCH_PAUSE_SECONDS)

    return embeddings
