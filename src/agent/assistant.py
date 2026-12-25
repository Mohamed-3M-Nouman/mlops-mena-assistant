"""
Full 4-Node Agentic RAG Orchestrator for MLOps MENA Assistant:
  Node 1: Query Analyzer (Language Detect + Bilingual Expansion + OOS Pre-Screen)
  Node 2: Hybrid Retriever (FAISS + BM25 + RRF) + Calibrated Confidence Gate
  Node 3: Grounded LLM Generator (SovereignEG Qwen -> Groq -> Gemini -> Extractive Fallback)
  Node 4: Citation & Grounding Verifier
"""
from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field
from typing import Any

from src.agent.llm_client import MultiProviderLLMClient
from src.agent.prompts import build_system_prompt, format_context, out_of_scope_refusal
from src.agent.query_analyzer import analyze_query
from src.agent.verifier import verify_and_format_answer
from src.config import settings
from src.rag.retriever import HybridRetriever


@dataclass
class AssistantResponse:
    answer: str
    language: str
    is_rtl: bool
    is_refusal: bool
    citations: list[dict[str, Any]] = field(default_factory=list)
    provider: str = ""
    model: str = ""
    latency_ms: int = 0
    top_dense_score: float = 0.0
    top_bm25_score: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class MLOpsMENAAssistant:
    def __init__(
        self,
        retriever: HybridRetriever | None = None,
        llm_client: MultiProviderLLMClient | None = None,
        dense_threshold: float | None = None,
    ) -> None:
        self.retriever = retriever or HybridRetriever()
        self.llm = llm_client or MultiProviderLLMClient()
        # For local multilingual cosine similarity, in-scope queries score clearly higher than
        # unrelated OOS queries (which also have ~0 BM25 overlap). We use a joint gate.
        self.dense_threshold = dense_threshold if dense_threshold is not None else settings.confidence_threshold

    def answer(
        self,
        question: str,
        history: list[dict[str, str]] | None = None,
    ) -> AssistantResponse:
        t0 = time.perf_counter()
        q = (question or "").strip()
        if not q:
            return AssistantResponse(
                answer="Please enter a question about MLOps MENA! / من فضلك اكتب سؤالك عن مجتمع MLOps MENA!",
                language="en",
                is_rtl=False,
                is_refusal=True,
                provider="input_guard",
                model="none",
                latency_ms=0,
            )

        # Normalize short-term conversation history (max last 6 valid messages)
        safe_history: list[dict[str, str]] = []
        for turn in (history or [])[-6:]:
            role = str(turn.get("role") or "").strip().lower()
            content = str(turn.get("content") or "").strip()
            if role in ("user", "assistant") and content:
                safe_history.append({"role": role, "content": content[:600]})

        prev_user_q = next(
            (t["content"] for t in reversed(safe_history) if t["role"] == "user"),
            "",
        )

        # Node 1: Query Analyzer
        analysis = analyze_query(q)

        # Fast-path out-of-scope refusal (saves LLM quota & guarantees 0% hallucination)
        if analysis.obvious_oos:
            return AssistantResponse(
                answer=out_of_scope_refusal(analysis.language),
                language=analysis.language,
                is_rtl=analysis.is_rtl,
                is_refusal=True,
                citations=[],
                provider="confidence_gate",
                model="none",
                latency_ms=int((time.perf_counter() - t0) * 1000),
            )

        # Follow-up carry-over (0 ms extra LLM call): blend previous user turn into retrieval expansion
        expanded_queries = list(analysis.expanded_queries)
        if prev_user_q:
            combined_q = f"{prev_user_q} {q}".strip()
            if combined_q not in expanded_queries:
                expanded_queries.append(combined_q)
            if not analysis.expanded_queries:
                prev_analysis = analyze_query(prev_user_q)
                for pq in prev_analysis.expanded_queries:
                    if pq not in expanded_queries:
                        expanded_queries.append(pq)

        # Node 2: Hybrid Retrieval
        chunks = self.retriever.retrieve(
            q,
            expanded_queries=expanded_queries,
            top_k=settings.retrieval_top_k,
        )
        top_dense = max((c.dense_score for c in chunks), default=0.0)
        top_bm25 = max((c.bm25_score for c in chunks), default=0.0)

        # Calibrated Confidence Gate: refuse when BOTH semantic and lexical relevance are very low
        if not chunks or (top_dense < self.dense_threshold and top_bm25 < 1.5):
            return AssistantResponse(
                answer=out_of_scope_refusal(analysis.language),
                language=analysis.language,
                is_rtl=analysis.is_rtl,
                is_refusal=True,
                citations=[],
                provider="confidence_gate",
                model="none",
                latency_ms=int((time.perf_counter() - t0) * 1000),
                top_dense_score=top_dense,
                top_bm25_score=top_bm25,
            )

        # Node 3: Grounded LLM Generation with Multi-Provider Fallback
        system_prompt = build_system_prompt(analysis.language)
        user_prompt = f"{format_context(chunks)}\n\nUser Question: {q}"
        llm_res = self.llm.generate(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            retrieved_chunks=chunks,
            language=analysis.language,
            history=safe_history,
        )

        # Node 4: Citation & Grounding Verifier
        final_answer, citations, is_refusal = verify_and_format_answer(
            llm_res.text, chunks, analysis.language
        )

        return AssistantResponse(
            answer=final_answer,
            language=analysis.language,
            is_rtl=analysis.is_rtl,
            is_refusal=is_refusal,
            citations=citations,
            provider=llm_res.provider,
            model=llm_res.model,
            latency_ms=int((time.perf_counter() - t0) * 1000),
            top_dense_score=top_dense,
            top_bm25_score=top_bm25,
        )
