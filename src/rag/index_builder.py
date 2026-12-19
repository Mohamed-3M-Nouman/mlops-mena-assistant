"""
Build & persist hybrid retrieval indices (FAISS Dense + BM25 Sparse) from cleaned JSONL.
"""
from __future__ import annotations

import json
import pickle
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import faiss
from rank_bm25 import BM25Okapi

from src.config import settings
from src.rag.chunker import build_chunks, save_chunks
from src.rag.embeddings import get_embedding_provider


def tokenize_for_bm25(search_text: str) -> list[str]:
    return [tok for tok in search_text.split() if len(tok) > 1]


def build_indices(
    clean_jsonl_path: Path | None = None,
    index_dir: Path | None = None,
    embedding_provider: str | None = None,
) -> dict[str, Any]:
    index_dir = index_dir or settings.index_dir
    index_dir.mkdir(parents=True, exist_ok=True)

    # 1. Chunk cleaned knowledge base
    chunks = build_chunks(clean_jsonl_path=clean_jsonl_path)
    chunks_path = save_chunks(chunks, out_path=index_dir / "chunks.jsonl")

    # 2. Build FAISS dense index (IndexFlatIP on L2-normalized vectors == cosine similarity)
    embedder = get_embedding_provider(embedding_provider)
    doc_texts = [c.embed_text for c in chunks]
    vectors = embedder.embed_documents(doc_texts)
    dim = int(vectors.shape[1])

    faiss_index = faiss.IndexFlatIP(dim)
    faiss_index.add(vectors)
    faiss_path = index_dir / "faiss.index"
    faiss.write_index(faiss_index, str(faiss_path))

    # 3. Build BM25 sparse index on Arabic-normalized search_text
    tokenized_corpus = [tokenize_for_bm25(c.search_text) for c in chunks]
    bm25 = BM25Okapi(tokenized_corpus)
    bm25_path = index_dir / "bm25.pkl"
    with bm25_path.open("wb") as f:
        pickle.dump({"bm25": bm25, "tokenized_corpus": tokenized_corpus}, f)

    # 4. Save index metadata
    meta = {
        "built_at_utc": datetime.now(timezone.utc).isoformat(),
        "num_chunks": len(chunks),
        "embedding_provider": embedder.provider_name,
        "embedding_model": embedder.model_name,
        "embedding_dim": dim,
        "chunks_file": chunks_path.name,
        "faiss_file": faiss_path.name,
        "bm25_file": bm25_path.name,
    }
    meta_path = index_dir / "index_meta.json"
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return meta


if __name__ == "__main__":
    result = build_indices()
    print("Index build complete:", json.dumps(result, ensure_ascii=False, indent=2))
