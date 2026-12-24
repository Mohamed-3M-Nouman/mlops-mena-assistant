"""
Hybrid Retriever combining:
- Dense semantic search (NumPy / FAISS cosine similarity over local multilingual embeddings / SovereignEG / Gemini)
- Sparse lexical search (BM25Okapi over Arabic-normalized text)
- Reciprocal Rank Fusion (RRF) with bilingual query expansion support
- Calibrated raw dense/BM25 confidence signals for our Anti-Hallucination Confidence Gate
"""
from __future__ import annotations

import json
import logging
import pickle
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from src.config import settings
from src.ingestion.normalize import normalize_arabic_for_search
from src.rag.embeddings import EmbeddingProvider, get_embedding_provider
from src.rag.index_builder import tokenize_for_bm25

logger = logging.getLogger(__name__)


@dataclass
class RetrievedChunk:
    chunk_id: str
    doc_id: str
    section_number: str
    section_title: str
    subsection: str
    pages: list[int]
    citation_en: str
    citation_ar: str
    text: str
    rrf_score: float
    dense_score: float
    bm25_score: float
    metadata: dict[str, Any]


class HybridRetriever:
    def __init__(
        self,
        index_dir: Path | None = None,
        embedder: EmbeddingProvider | None = None,
    ) -> None:
        self.index_dir = index_dir or settings.index_dir
        meta_path = self.index_dir / "index_meta.json"
        if not meta_path.exists():
            raise FileNotFoundError(
                f"Index not found in {self.index_dir}. Run `python -m src.rag.index_builder` first."
            )

        self.meta = json.loads(meta_path.read_text(encoding="utf-8"))
        self.chunks: list[dict[str, Any]] = [
            json.loads(line)
            for line in (self.index_dir / self.meta["chunks_file"]).read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]

        self.vectors: np.ndarray | None = None
        self.faiss_index = None
        vectors_file = self.meta.get("vectors_file")
        faiss_file = self.meta.get("faiss_file")
        if vectors_file and (self.index_dir / vectors_file).exists():
            self.vectors = np.load(self.index_dir / vectors_file).astype("float32")
        elif faiss_file and (self.index_dir / faiss_file).exists():
            import faiss

            self.faiss_index = faiss.read_index(str(self.index_dir / faiss_file))

        with (self.index_dir / self.meta["bm25_file"]).open("rb") as f:
            bm25_bundle = pickle.load(f)
        self.bm25 = bm25_bundle["bm25"]

        # Load matching embedding provider recorded in index_meta.json (fallback cleanly to BM25 on error)
        if embedder is not None:
            self.embedder: EmbeddingProvider | None = embedder
        else:
            try:
                self.embedder = get_embedding_provider(self.meta.get("embedding_provider", "local"))
            except Exception as exc:
                logger.warning(
                    "Embedding provider initialization failed (%s); falling back to BM25-only retrieval.",
                    exc,
                )
                self.embedder = None

    def retrieve(
        self,
        query: str,
        expanded_queries: list[str] | None = None,
        top_k: int | None = None,
        rrf_k: int = 60,
    ) -> list[RetrievedChunk]:
        top_k = top_k or settings.retrieval_top_k
        queries = [query.strip()] + [q.strip() for q in (expanded_queries or []) if q.strip()]
        # Deduplicate preserving order
        seen_q: set[str] = set()
        unique_queries = [q for q in queries if not (q.lower() in seen_q or seen_q.add(q.lower()))]

        n = len(self.chunks)
        max_dense = np.zeros(n, dtype="float32")
        max_bm25 = np.zeros(n, dtype="float32")
        rrf_scores = np.zeros(n, dtype="float64")

        # 1. Dense search across all query variants (when embedder and dense index are available)
        if self.embedder is not None and (self.vectors is not None or self.faiss_index is not None):
            try:
                q_vecs = self.embedder.embed_queries(unique_queries)
            except Exception as exc:
                logger.warning("Dense embedding failed (%s); falling back to BM25-only retrieval.", exc)
                q_vecs = None

            if q_vecs is not None:
                if self.vectors is not None:
                    for q_i, q_vec in enumerate(q_vecs):
                        weight = 1.0 if q_i == 0 else 0.75
                        scores = self.vectors @ q_vec
                        ranked_dense = np.argsort(-scores)
                        for rank, doc_idx in enumerate(ranked_dense, start=1):
                            score = float(scores[doc_idx])
                            if score > max_dense[doc_idx]:
                                max_dense[doc_idx] = score
                            rrf_scores[doc_idx] += weight * (1.0 / (rrf_k + rank))
                elif self.faiss_index is not None:
                    for q_i, q_vec in enumerate(q_vecs):
                        weight = 1.0 if q_i == 0 else 0.75
                        scores, indices = self.faiss_index.search(q_vec.reshape(1, -1), n)
                        for rank, (doc_idx, score) in enumerate(zip(indices[0], scores[0]), start=1):
                            if doc_idx < 0:
                                continue
                            if score > max_dense[doc_idx]:
                                max_dense[doc_idx] = float(score)
                            rrf_scores[doc_idx] += weight * (1.0 / (rrf_k + rank))

        # 2. Sparse BM25 search across all query variants
        for q_i, q_text in enumerate(unique_queries):
            weight = 0.85 if q_i == 0 else 0.65
            toks = tokenize_for_bm25(normalize_arabic_for_search(q_text))
            if not toks:
                continue
            bm25_vals = self.bm25.get_scores(toks)
            for idx, val in enumerate(bm25_vals):
                if val > max_bm25[idx]:
                    max_bm25[idx] = float(val)
            # Only add RRF contribution for chunks with strictly positive BM25 overlap
            ranked_bm25 = np.argsort(-bm25_vals)
            for rank, doc_idx in enumerate(ranked_bm25, start=1):
                if bm25_vals[doc_idx] <= 0:
                    break
                rrf_scores[doc_idx] += weight * (1.0 / (rrf_k + rank))

        top_indices = np.argsort(-rrf_scores)[:top_k]
        results: list[RetrievedChunk] = []
        for idx in top_indices:
            c = self.chunks[int(idx)]
            results.append(
                RetrievedChunk(
                    chunk_id=c["chunk_id"],
                    doc_id=c["doc_id"],
                    section_number=c["section_number"],
                    section_title=c["section_title"],
                    subsection=c["subsection"],
                    pages=c["pages"],
                    citation_en=c["citation_en"],
                    citation_ar=c["citation_ar"],
                    text=c["text"],
                    rrf_score=round(float(rrf_scores[idx]), 5),
                    dense_score=round(float(max_dense[idx]), 4),
                    bm25_score=round(float(max_bm25[idx]), 4),
                    metadata=c.get("metadata", {}),
                )
            )
        return results
