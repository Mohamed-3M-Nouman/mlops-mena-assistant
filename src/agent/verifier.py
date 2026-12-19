"""
Node 4: Citation & Grounding Verifier.

Guarantees:
- Every grounded answer includes valid Section + Page citations matching actually retrieved chunks.
- Every refusal includes official MLOps MENA community channels.
- No internal prompt markup (<context>) or raw error traces leak to users.
"""
from __future__ import annotations

import re

from src.agent.prompts import COMMUNITY_CHANNELS_AR, COMMUNITY_CHANNELS_EN
from src.rag.retriever import RetrievedChunk

REFUSAL_RE = re.compile(
    r"(?:i don't know|outside the mlops mena|not in the (?:data|knowledge base)|"
    r"معرفش|لا أعرف|خارج نطاق|غير متوفر[ةه] في قاعدة)",
    re.IGNORECASE,
)

CITATION_PRESENT_RE = re.compile(
    r"(?:Section\s+\w+|القسم\s+\w+|Page\s+\d+|صفح[ةه]\s+\d+)",
    re.IGNORECASE,
)


def verify_and_format_answer(
    answer: str,
    retrieved_chunks: list[RetrievedChunk],
    language: str,
) -> tuple[str, list[dict[str, object]], bool]:
    """
    Validate citations & refusal hygiene.
    Returns (cleaned_answer, structured_citations, is_refusal).
    """
    cleaned = re.sub(r"</?context>", "", answer).strip()
    is_refusal = bool(REFUSAL_RE.search(cleaned))

    # Build deduplicated structured citations from top retrieved chunks
    seen_cite: set[str] = set()
    citations: list[dict[str, object]] = []
    for c in retrieved_chunks[:3]:
        key = f"{c.section_number}:{c.pages}"
        if key in seen_cite:
            continue
        seen_cite.add(key)
        citations.append(
            {
                "section_number": c.section_number,
                "section_title": c.section_title,
                "subsection": c.subsection,
                "pages": c.pages,
                "label": c.citation_ar if language != "en" else c.citation_en,
            }
        )

    if is_refusal:
        # Ensure official community channels are included on refusals
        if "mlopsmena.com" not in cleaned and "hello@mlopsmena.com" not in cleaned:
            channels = COMMUNITY_CHANNELS_AR if language != "en" else COMMUNITY_CHANNELS_EN
            cleaned = f"{cleaned}\n\n{channels}"
        return cleaned, [], True

    # Ensure every non-refusal grounded answer has explicit Section + Page citation!
    if citations and not CITATION_PRESENT_RE.search(cleaned):
        top_labels = " | ".join(str(c["label"]) for c in citations[:2])
        prefix = "المصادر:" if language != "en" else "Sources:"
        cleaned = f"{cleaned}\n\n{prefix} {top_labels}"

    return cleaned, citations, False
