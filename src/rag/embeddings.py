"""
Multi-provider Embedding Wrapper ($0 CPU-friendly by default).

Supports:
- `local` (default): `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` via sentence-transformers on CPU
  (open-source, $0 forever, 384-dim Arabic/Egyptian <-> English cross-lingual retrieval; also auto-prefixes `e5` models).
- `sovereign`: OpenAI-compatible embeddings on Sovereign Egypt (`qwen3-embedding-8b`, with `bge-m3` fallback).
- `gemini`: Google Gemini `gemini-embedding-001` free tier via REST API.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Sequence

import httpx
import numpy as np

from src.config import settings


def _l2_normalize(vectors: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1.0, norms)
    return (vectors / norms).astype("float32")


class EmbeddingProvider(ABC):
    provider_name: str
    model_name: str

    @abstractmethod
    def embed_documents(self, texts: Sequence[str]) -> np.ndarray:
        """Return L2-normalized float32 embeddings of shape (N, D)."""

    @abstractmethod
    def embed_queries(self, queries: Sequence[str]) -> np.ndarray:
        """Return L2-normalized float32 embeddings of shape (M, D)."""


class LocalE5Embeddings(EmbeddingProvider):
    """CPU-friendly open-source multilingual sentence embeddings (auto-adds E5 query/passage prefixes when needed)."""

    def __init__(self, model_name: str | None = None) -> None:
        from sentence_transformers import SentenceTransformer

        self.provider_name = "local"
        self.model_name = model_name or settings.local_embedding_model
        self._is_e5 = "e5" in self.model_name.lower()
        self._model = SentenceTransformer(self.model_name, device="cpu")

    def embed_documents(self, texts: Sequence[str]) -> np.ndarray:
        inputs = [f"passage: {t}" for t in texts] if self._is_e5 else list(texts)
        vecs = self._model.encode(
            inputs,
            batch_size=32,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return np.asarray(vecs, dtype="float32")

    def embed_queries(self, queries: Sequence[str]) -> np.ndarray:
        inputs = [f"query: {q}" for q in queries] if self._is_e5 else list(queries)
        vecs = self._model.encode(
            inputs,
            batch_size=16,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return np.asarray(vecs, dtype="float32")


class SovereignOpenAIEmbeddings(EmbeddingProvider):
    """OpenAI-compatible embeddings endpoint for Sovereign Egypt (`qwen3-embedding-8b`, with `bge-m3` fallback)."""

    def __init__(self, model_name: str | None = None) -> None:
        from openai import OpenAI

        if not settings.sovereign_api_key:
            raise ValueError("SOVEREIGN_API_KEY is required for EMBEDDING_PROVIDER=sovereign")
        self.provider_name = "sovereign"
        self.model_name = model_name or settings.sovereign_embedding_model or "qwen3-embedding-8b"
        self._client = OpenAI(
            api_key=settings.sovereign_api_key,
            base_url=settings.sovereign_base_url,
            timeout=15.0,
        )

    def _embed(self, texts: Sequence[str]) -> np.ndarray:
        resp = self._client.embeddings.create(model=self.model_name, input=list(texts))
        vecs = np.asarray([d.embedding for d in resp.data], dtype="float32")
        return _l2_normalize(vecs)

    def embed_documents(self, texts: Sequence[str]) -> np.ndarray:
        return self._embed(texts)

    def embed_queries(self, queries: Sequence[str]) -> np.ndarray:
        return self._embed(queries)


class GeminiEmbeddings(EmbeddingProvider):
    """Google Gemini free-tier embeddings via REST API."""

    def __init__(self, model_name: str | None = None) -> None:
        if not settings.gemini_api_key:
            raise ValueError("GEMINI_API_KEY is required for EMBEDDING_PROVIDER=gemini")
        self.provider_name = "gemini"
        self.model_name = model_name or settings.gemini_embedding_model

    def _embed(self, texts: Sequence[str], task_type: str) -> np.ndarray:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model_name}:batchEmbedContents?key={settings.gemini_api_key}"
        )
        payload = {
            "requests": [
                {
                    "model": f"models/{self.model_name}",
                    "content": {"parts": [{"text": t}]},
                    "taskType": task_type,
                }
                for t in texts
            ]
        }
        resp = httpx.post(url, json=payload, timeout=45.0)
        resp.raise_for_status()
        data = resp.json()
        vecs = np.asarray([item["values"] for item in data["embeddings"]], dtype="float32")
        return _l2_normalize(vecs)

    def embed_documents(self, texts: Sequence[str]) -> np.ndarray:
        return self._embed(texts, task_type="RETRIEVAL_DOCUMENT")

    def embed_queries(self, queries: Sequence[str]) -> np.ndarray:
        return self._embed(queries, task_type="RETRIEVAL_QUERY")


def get_embedding_provider(provider: str | None = None) -> EmbeddingProvider:
    name = (provider or settings.embedding_provider or "local").strip().lower()
    if name == "local":
        return LocalE5Embeddings()
    if name == "sovereign":
        return SovereignOpenAIEmbeddings()
    if name == "gemini":
        return GeminiEmbeddings()
    raise ValueError(f"Unsupported EMBEDDING_PROVIDER: {name!r}")
