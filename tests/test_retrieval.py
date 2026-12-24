"""
Retrieval quality tests covering English, MSA Arabic, Egyptian Arabic,
cross-language retrieval, OCR-scanned sections, and out-of-scope confidence separation.
"""
from __future__ import annotations

import pytest

from src.agent.query_analyzer import analyze_query
from src.rag.retriever import HybridRetriever


@pytest.fixture(scope="module")
def retriever() -> HybridRetriever:
    return HybridRetriever()


@pytest.mark.parametrize(
    "query,expected_sections",
    [
        ("Who founded MLOps MENA?", {"3"}),
        ("What year was MLOps MENA founded?", {"1"}),
        ("How many phases and resources are in the MLOps Roadmap for Seniors?", {"7"}),
        ("بكام كورس الـ FDE وطريقة الدفع إزاي؟", {"5", "6"}),
        ("لو أنا شغال DevOps أبدأ بأي roadmap؟", {"7", "11"}),
        ("التسجيلات بتفضل موجودة على يوتيوب ولا بتتشال؟", {"8", "11"}),
        ("What was Paper Club #1 about?", {"4", "10"}),
        ("ما هو الكتاب الذي يقرأه نادي الكتاب ومن يقدمه؟", {"4", "10"}),
        ("هل يمكن للباحثين الأكاديميين الحصول على مساعدة؟", {"11"}),
        ("What is the refund policy for paid courses?", {"12"}),
        ("فيه استشارات فردية متاحة للحجز دلوقتي؟", {"12"}),
        ("How many subscribers does the YouTube channel have?", {"2", "9"}),
    ],
)
def test_hybrid_retrieval_finds_expected_section(
    retriever: HybridRetriever, query: str, expected_sections: set[str]
) -> None:
    analysis = analyze_query(query)
    hits = retriever.retrieve(query, expanded_queries=analysis.expanded_queries, top_k=5)
    found_sections = {h.section_number for h in hits}
    assert found_sections & expected_sections, (
        f"Query {query!r} missed expected sections {expected_sections}; got {[(h.section_number, h.subsection, h.dense_score) for h in hits]}"
    )


def test_out_of_scope_scores_lower_than_in_scope(retriever: HybridRetriever) -> None:
    in_scope = retriever.retrieve("What is the price of the FDE course?", top_k=1)[0]
    oos_weather = retriever.retrieve("What is the weather forecast in Assiut tomorrow?", top_k=1)[0]
    oos_league = retriever.retrieve("مين هياخد الدوري المصري السنة دي؟", top_k=1)[0]
    assert in_scope.dense_score > oos_weather.dense_score
    assert in_scope.dense_score > oos_league.dense_score


def test_bm25_fallback_when_embedder_fails() -> None:
    import numpy as np

    from src.rag.embeddings import EmbeddingProvider

    class FailingEmbedder(EmbeddingProvider):
        provider_name = "failing"
        model_name = "failing-mock"

        def embed_documents(self, texts):
            raise RuntimeError("API quota exhausted")

        def embed_queries(self, queries):
            raise RuntimeError("API quota exhausted")

    query = "بكام كورس الـ FDE وطريقة الدفع إزاي؟"
    hits = HybridRetriever(embedder=FailingEmbedder()).retrieve(
        query,
        expanded_queries=analyze_query(query).expanded_queries,
        top_k=5,
    )
    assert len(hits) > 0
    assert all(h.dense_score == 0.0 for h in hits)
    assert max(h.bm25_score for h in hits) > 0
    found_sections = {h.section_number for h in hits}
    assert found_sections & {"5", "6"}


def test_numpy_vectors_retrieval_without_faiss(tmp_path) -> None:
    import json
    import pickle

    import numpy as np
    from rank_bm25 import BM25Okapi

    from src.ingestion.normalize import normalize_arabic_for_search
    from src.rag.embeddings import EmbeddingProvider
    from src.rag.index_builder import tokenize_for_bm25

    chunks = [
        {
            "chunk_id": "c1",
            "doc_id": "d1",
            "section_number": "3",
            "section_title": "3. Team & leadership",
            "subsection": "Founder",
            "pages": [5],
            "citation_en": "Section 3, Page 5",
            "citation_ar": "القسم 3، صفحة 5",
            "text": "Aya Nasser Salama founded MLOps MENA.",
            "search_text": normalize_arabic_for_search("Aya Nasser Salama founded MLOps MENA."),
            "metadata": {},
        },
        {
            "chunk_id": "c2",
            "doc_id": "d2",
            "section_number": "6",
            "section_title": "6. Courses",
            "subsection": "FDE",
            "pages": [9],
            "citation_en": "Section 6, Page 9",
            "citation_ar": "القسم 6، صفحة 9",
            "text": "Forward Deployed Engineer FDE course costs 5000 EGP.",
            "search_text": normalize_arabic_for_search("Forward Deployed Engineer FDE course costs 5000 EGP."),
            "metadata": {},
        },
    ]

    (tmp_path / "chunks.jsonl").write_text(
        "\n".join(json.dumps(c, ensure_ascii=False) for c in chunks) + "\n",
        encoding="utf-8",
    )

    # Orthogonal unit float32 vectors: c1=[1, 0, 0, 0], c2=[0, 1, 0, 0]
    vectors = np.array(
        [
            [1.0, 0.0, 0.0, 0.0],
            [0.0, 1.0, 0.0, 0.0],
        ],
        dtype="float32",
    )
    np.save(tmp_path / "vectors.npy", vectors)

    tokenized = [tokenize_for_bm25(c["search_text"]) for c in chunks]
    bm25 = BM25Okapi(tokenized)
    with (tmp_path / "bm25.pkl").open("wb") as f:
        pickle.dump({"bm25": bm25, "tokenized_corpus": tokenized}, f)

    meta = {
        "num_chunks": 2,
        "embedding_provider": "stub",
        "embedding_model": "stub-4d",
        "embedding_dim": 4,
        "chunks_file": "chunks.jsonl",
        "vectors_file": "vectors.npy",
        "bm25_file": "bm25.pkl",
    }
    (tmp_path / "index_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    class StubEmbedder(EmbeddingProvider):
        provider_name = "stub"
        model_name = "stub-4d"

        def embed_documents(self, texts):
            return np.tile(np.array([[0.0, 1.0, 0.0, 0.0]], dtype="float32"), (len(texts), 1))

        def embed_queries(self, queries):
            return np.tile(np.array([[0.0, 1.0, 0.0, 0.0]], dtype="float32"), (len(queries), 1))

    hr = HybridRetriever(index_dir=tmp_path, embedder=StubEmbedder())
    assert hr.faiss_index is None
    assert hr.vectors is not None

    hits = hr.retrieve("How much is the FDE course?", top_k=2)
    assert hits[0].chunk_id == "c2"
    assert hits[0].dense_score > 0.99
