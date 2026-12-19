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
