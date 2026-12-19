"""
Structure-aware chunking for the cleaned MLOps MENA knowledge base.

Preserves:
- Section number, section title, subsection, and TRUE 1-based PDF page numbers as metadata
- Intact Markdown tables and FAQ Q/A pairs (never slices mid-row or mid-answer)
- Contextual header prefix on every chunk for strong cross-lingual embeddings & BM25 recall
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from src.config import settings
from src.ingestion.normalize import normalize_arabic_for_search


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    section_number: str
    section_title: str
    subsection: str
    pages: list[int]
    citation_en: str
    citation_ar: str
    language: str
    status: str
    text: str
    embed_text: str
    search_text: str
    metadata: dict[str, Any]


def format_pages(pages: list[int]) -> str:
    unique = sorted(set(pages))
    if not unique:
        return "N/A"
    if len(unique) == 1:
        return str(unique[0])
    if unique[-1] - unique[0] + 1 == len(unique):
        return f"{unique[0]}–{unique[-1]}"
    return ", ".join(str(p) for p in unique)


def _split_preserving_tables(text: str, max_chars: int = 2200) -> list[str]:
    """
    Split long documents on paragraph / subheading boundaries while keeping Markdown
    tables intact as indivisible blocks.
    """
    if len(text) <= max_chars:
        return [text.strip()]

    # Group raw blocks separated by blank lines; keep consecutive table lines together
    raw_blocks = [b.strip() for b in text.split("\n\n") if b.strip()]
    chunks: list[str] = []
    buf: list[str] = []
    buf_len = 0

    for blk in raw_blocks:
        is_heading = blk.startswith("### ")
        # Start a new chunk cleanly before a major subheading if buffer is already substantial
        if is_heading and buf and buf_len >= 450:
            chunks.append("\n\n".join(buf))
            buf = [blk]
            buf_len = len(blk)
            continue

        if buf and buf_len + len(blk) + 2 > max_chars:
            chunks.append("\n\n".join(buf))
            # Keep heading overlap if the previous chunk ended with or started with a heading
            buf = [blk]
            buf_len = len(blk)
        else:
            buf.append(blk)
            buf_len += len(blk) + 2

    if buf:
        chunks.append("\n\n".join(buf))

    return chunks


def build_chunks(
    clean_jsonl_path: Path | None = None,
    max_chars: int = 2200,
) -> list[Chunk]:
    clean_jsonl_path = clean_jsonl_path or (settings.processed_dir / "knowledge_base_clean.jsonl")
    if not clean_jsonl_path.exists():
        raise FileNotFoundError(f"Clean JSONL not found at {clean_jsonl_path}. Run ingestion first.")

    docs = [
        json.loads(line)
        for line in clean_jsonl_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    chunks: list[Chunk] = []
    for doc in docs:
        pages = doc.get("pages", [])
        pages_str = format_pages(pages)
        sec_num = doc.get("section_number", "")
        sec_title = doc.get("section_title", "")
        subsec = doc.get("subsection", "")
        doc_id = doc["doc_id"]

        page_word_en = "Page" if len(set(pages)) == 1 else "Pages"
        page_word_ar = "صفحة" if len(set(pages)) == 1 else "صفحات"
        citation_en = f"Section {sec_num} ({sec_title}), {page_word_en} {pages_str}"
        citation_ar = f"القسم {sec_num} ({sec_title})، {page_word_ar} {pages_str}"

        parts = _split_preserving_tables(doc["content"], max_chars=max_chars)
        for idx, part in enumerate(parts):
            chunk_id = f"{doc_id}__c{idx + 1:02d}" if len(parts) > 1 else f"{doc_id}__c01"
            header = f"[{citation_en} | {subsec}]"
            embed_text = f"{header}\n{part}"
            search_text = normalize_arabic_for_search(f"{sec_title} {subsec} {part}")

            chunks.append(
                Chunk(
                    chunk_id=chunk_id,
                    doc_id=doc_id,
                    section_number=sec_num,
                    section_title=sec_title,
                    subsection=subsec,
                    pages=pages,
                    citation_en=citation_en,
                    citation_ar=citation_ar,
                    language=doc.get("language", "bilingual"),
                    status=doc.get("status", "current"),
                    text=part,
                    embed_text=embed_text,
                    search_text=search_text,
                    metadata=doc.get("metadata", {}),
                )
            )

    return chunks


def save_chunks(chunks: list[Chunk], out_path: Path | None = None) -> Path:
    out_path = out_path or (settings.index_dir / "chunks.jsonl")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps(asdict(c), ensure_ascii=False) + "\n")
    return out_path
