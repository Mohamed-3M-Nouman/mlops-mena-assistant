"""
Classic Search Engine (NO LLM, NO Neural Embeddings, NO PyTorch):
- BM25Okapi + TF-IDF (word n-grams + char_wb n-grams for Arabic morphology)
- Extractive sentence/table-row selection + bilingual templated answers with exact citations
- Zero API cost ($0), sub-15ms latency, 0% generative hallucination risk
"""
from __future__ import annotations

import json
import re
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
from rank_bm25 import BM25Okapi
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from src.agent.prompts import out_of_scope_refusal
from src.agent.query_analyzer import analyze_query
from src.config import settings
from src.ingestion.normalize import normalize_arabic_for_search


@dataclass
class ClassicResponse:
    answer: str
    language: str
    is_rtl: bool
    is_refusal: bool
    citations: list[dict[str, Any]] = field(default_factory=list)
    provider: str = "classic_bm25_tfidf"
    model: str = "no-llm"
    latency_ms: int = 0
    top_dense_score: float = 0.0
    top_bm25_score: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _tokenize(text: str) -> list[str]:
    return [tok for tok in normalize_arabic_for_search(text).split() if len(tok) > 1]


def _extract_relevant_lines(chunk_text: str, query_tokens: set[str], max_lines: int = 6) -> str:
    """
    Extract the most relevant lines / Markdown table rows from a retrieved chunk
    without using any LLM.
    """
    raw_lines = [l.strip() for l in chunk_text.splitlines() if l.strip()]
    if len(raw_lines) <= max_lines:
        return chunk_text.strip()

    # Preserve Markdown table header if any table row is matched
    table_header = None
    table_sep = None
    for idx in range(len(raw_lines) - 1):
        if raw_lines[idx].startswith("|") and raw_lines[idx + 1].startswith("| ---"):
            table_header = raw_lines[idx]
            table_sep = raw_lines[idx + 1]
            break

    scored: list[tuple[float, int, str]] = []
    for idx, line in enumerate(raw_lines):
        if line.startswith("| ---"):
            continue
        toks = set(_tokenize(line))
        overlap = len(toks & query_tokens)
        # Small boost for Q/A lines and early summary lines
        bonus = 0.4 if (line.startswith("**Q:") or line.startswith("**A:") or idx == 0) else 0.0
        scored.append((overlap + bonus, idx, line))

    scored.sort(key=lambda x: (-x[0], x[1]))
    chosen_indices = sorted(item[1] for item in scored[:max_lines])
    selected = [raw_lines[i] for i in chosen_indices]

    # Re-attach table header if a table body row was picked without its header
    if table_header and any(l.startswith("|") for l in selected) and table_header not in selected:
        selected = [table_header, table_sep] + [l for l in selected if l != table_sep]

    return "\n".join(selected).strip()


class ClassicNoLLMAssistant:
    """Pure BM25 + TF-IDF extractive assistant with zero LLM calls."""

    def __init__(self, index_dir: Path | None = None, score_threshold: float = 0.14) -> None:
        self.index_dir = index_dir or settings.index_dir
        chunks_path = self.index_dir / "chunks.jsonl"
        if not chunks_path.exists():
            raise FileNotFoundError(f"chunks.jsonl not found in {self.index_dir}")

        self.chunks: list[dict[str, Any]] = [
            json.loads(line)
            for line in chunks_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        self.score_threshold = score_threshold

        # Lightweight retriever interface compatibility for /health
        self.meta = {
            "embedding_provider": "none (classic BM25 + TF-IDF)",
            "embedding_model": "no-llm",
        }

        corpus_search = [c["search_text"] for c in self.chunks]
        self._tokenized = [_tokenize(s) for s in corpus_search]
        self._bm25 = BM25Okapi(self._tokenized)

        self._word_tfidf = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
        self._word_matrix = self._word_tfidf.fit_transform(corpus_search)

        self._char_tfidf = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)
        self._char_matrix = self._char_tfidf.fit_transform(corpus_search)

    def _search(self, query: str, expanded_queries: list[str], top_k: int = 3) -> list[tuple[dict[str, Any], float, float]]:
        all_queries = [query] + expanded_queries
        n = len(self.chunks)
        best_bm25 = np.zeros(n, dtype="float64")
        best_tfidf = np.zeros(n, dtype="float64")

        for q_i, q in enumerate(all_queries):
            weight = 1.0 if q_i == 0 else 0.85
            norm_q = normalize_arabic_for_search(q)
            toks = _tokenize(norm_q)
            if toks:
                b_scores = self._bm25.get_scores(toks) * weight
                best_bm25 = np.maximum(best_bm25, b_scores)

            w_sim = cosine_similarity(self._word_tfidf.transform([norm_q]), self._word_matrix)[0] * weight
            c_sim = cosine_similarity(self._char_tfidf.transform([norm_q]), self._char_matrix)[0] * weight
            t_sim = 0.65 * w_sim + 0.35 * c_sim
            best_tfidf = np.maximum(best_tfidf, t_sim)

        bm25_max = float(np.max(best_bm25)) if np.max(best_bm25) > 0 else 1.0
        bm25_norm = best_bm25 / bm25_max if np.max(best_bm25) > 0 else best_bm25
        combined = 0.55 * bm25_norm + 0.45 * best_tfidf

        ranked = np.argsort(-combined)[:top_k]
        return [(self.chunks[int(i)], float(combined[i]), float(best_bm25[i])) for i in ranked]

    def answer(self, question: str) -> ClassicResponse:
        t0 = time.perf_counter()
        q = (question or "").strip()
        if not q:
            return ClassicResponse(
                answer="Please enter a question about MLOps MENA.",
                language="en",
                is_rtl=False,
                is_refusal=True,
                latency_ms=0,
            )

        analysis = analyze_query(q)
        if analysis.obvious_oos:
            return ClassicResponse(
                answer=out_of_scope_refusal(analysis.language),
                language=analysis.language,
                is_rtl=analysis.is_rtl,
                is_refusal=True,
                provider="classic_confidence_gate",
                latency_ms=int((time.perf_counter() - t0) * 1000),
            )

        hits = self._search(q, analysis.expanded_queries, top_k=3)
        top_chunk, top_comb, top_bm25 = hits[0]

        # Confidence threshold check for unseen out-of-scope queries
        if top_bm25 < 1.2 and top_comb < self.score_threshold:
            return ClassicResponse(
                answer=out_of_scope_refusal(analysis.language),
                language=analysis.language,
                is_rtl=analysis.is_rtl,
                is_refusal=True,
                provider="classic_confidence_gate",
                latency_ms=int((time.perf_counter() - t0) * 1000),
                top_bm25_score=round(top_bm25, 4),
            )

        # Build extractive templated answer from top 1-2 chunks
        q_tokens = set(_tokenize(" ".join([q] + analysis.expanded_queries)))
        excerpts: list[str] = []
        citations: list[dict[str, Any]] = []
        seen_cites: set[str] = set()

        for chunk, comb_s, bm25_s in hits[:2]:
            if len(excerpts) >= 1 and comb_s < top_comb * 0.65:
                continue
            extract = _extract_relevant_lines(chunk["text"], q_tokens, max_lines=7)
            cite_label = chunk["citation_ar"] if analysis.is_rtl else chunk["citation_en"]
            excerpts.append(extract)
            ck = f"{chunk['section_number']}:{chunk['pages']}"
            if ck not in seen_cites:
                seen_cites.add(ck)
                citations.append(
                    {
                        "section_number": chunk["section_number"],
                        "section_title": chunk["section_title"],
                        "subsection": chunk["subsection"],
                        "pages": chunk["pages"],
                        "label": cite_label,
                    }
                )

        cites_str = " | ".join(c["label"] for c in citations)
        body = "\n\n---\n\n".join(excerpts)

        if analysis.is_rtl:
            answer = (
                f"📌 نتيجة البحث المباشر (بدون LLM — BM25 + TF-IDF):\n\n"
                f"{body}\n\n"
                f"المصادر: {cites_str}"
            )
        else:
            answer = (
                f"📌 Direct extractive match (No-LLM — BM25 + TF-IDF):\n\n"
                f"{body}\n\n"
                f"Sources: {cites_str}"
            )

        return ClassicResponse(
            answer=answer,
            language=analysis.language,
            is_rtl=analysis.is_rtl,
            is_refusal=False,
            citations=citations,
            provider="classic_bm25_tfidf",
            model="no-llm",
            latency_ms=int((time.perf_counter() - t0) * 1000),
            top_dense_score=round(top_comb, 4),
            top_bm25_score=round(top_bm25, 4),
        )
