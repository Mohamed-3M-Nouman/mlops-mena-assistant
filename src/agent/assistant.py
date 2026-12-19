"""
No-LLM Branch Assistant Wrapper:
Delegates directly to ClassicNoLLMAssistant (BM25 + TF-IDF + extractive templates).
Zero LLM calls, zero neural embeddings, zero API keys required.
"""
from __future__ import annotations

from pathlib import Path

from src.rag.classic_search import ClassicNoLLMAssistant, ClassicResponse

AssistantResponse = ClassicResponse


class MLOpsMENAAssistant(ClassicNoLLMAssistant):
    """Drop-in classic search assistant for the `no-llm` branch."""

    def __init__(self, index_dir: Path | None = None) -> None:
        super().__init__(index_dir=index_dir)
        # Keep `.retriever` attribute compatibility for FastAPI /health endpoint
        self.retriever = self
