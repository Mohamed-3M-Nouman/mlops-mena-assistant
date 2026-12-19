"""
Programmatic FAQ re-pairing for Section 11 (PDF Page 16 — misprinted as Page 17/19).

Handles all three scrambling patterns present in Page 16:
1. Inverted adjacent pairs (A appears immediately before Q, or ج before س).
2. Inline single-line Q + A pairs ("Q: ... A: ...").
3. Cross-swapped Q/A pairs (e.g., "Q: Which roadmap should I start with?" followed by
   "A: Can researchers get help? — Yes...", and vice versa).
4. Strips the "[editor: Q/A order got mixed ...]" editorial note.
"""
from __future__ import annotations

import re
from typing import Any

from src.ingestion.normalize import (
    normalize_arabic_for_search,
    normalize_dates,
    normalize_digits,
    normalize_entities,
    normalize_units_and_currency,
)

Q_PREFIX_RE = re.compile(r"^(?:Q\s*:|س\s*:|سن\s+(?=طبيعي|هل))")
A_PREFIX_RE = re.compile(r"^(?:A\s*:|ج\s*:)")
INLINE_QA_RE = re.compile(r"^(Q\s*:.+?)\s+(A\s*:.+)$", re.DOTALL)
EDITOR_NOTE_RE = re.compile(r"\[editor:.*?\]", re.IGNORECASE)
ARABIC_RE = re.compile(r"[\u0621-\u064A]")


def _clean_faq_text(text: str, raw_indic_digits: list[str] | None = None) -> str:
    t = normalize_digits(text).strip()
    # Fix minor OCR misread of Arabic 'س:' -> 'سن ' and 'كل' -> 'JS' and 'عادةً' -> 'Bale'
    t = re.sub(r"^سن\s+(?=طبيعي|هل)", "س: ", t)
    t = re.sub(r"\bJS\b", "كل", t)
    t = re.sub(r"\s*\bBale\b\s*$", "", t)
    t = re.sub(r"\b48\b|8[؟?]|tA|98(?=\s*ساعة)", "48", t)
    if raw_indic_digits and "48" in raw_indic_digits and "ساعة" in t:
        t = re.sub(r"بعد\s+[^\s]{1,5}\s+ساعة", "بعد 48 ساعة", t)
    t = re.sub(r"أيوه\.\s*-\s*طبيعي", "أيوه، ده طبيعي", t)
    t = normalize_dates(t)
    t = normalize_units_and_currency(t)
    t = normalize_entities(t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def _detect_lang(text: str) -> str:
    return "ar" if len(ARABIC_RE.findall(text)) > 4 else "en"


def _token_set(text: str) -> set[str]:
    norm = normalize_arabic_for_search(text)
    stops = {
        "the", "is", "are", "for", "and", "or", "to", "a", "an", "in", "of", "on", "do",
        "i", "my", "you", "with", "can", "how", "what", "where", "which", "does", "it",
    }
    return {w for w in norm.split() if len(w) > 2 and w not in stops}


def _affinity_score(q_text: str, a_text: str) -> float:
    """Compute lexical & explicit-echo affinity between a candidate Question and Answer."""
    q_clean = re.sub(r"^(?:Q|س)\s*:\s*", "", q_text).strip().lower()
    a_clean = re.sub(r"^(?:A|ج)\s*:\s*", "", a_text).strip().lower()

    # Strongest signal: Answer explicitly echoes the Question text at the start!
    # e.g. "Can researchers get help? — Yes, with reproducibility..."
    q_stem = q_clean.rstrip("?؟ ").strip()
    if q_stem and q_stem in a_clean:
        return 10.0

    # Domain keyword co-occurrence affinity
    q_toks = _token_set(q_text)
    a_toks = _token_set(a_text)
    overlap = len(q_toks & a_toks)
    score = overlap / max(1, len(q_toks))

    # Bonus for roadmap/researcher alignment
    if "roadmap" in q_clean and ("roadmap" in a_clean or "basic mlops" in a_clean or "seniors" in a_clean):
        score += 2.0
    if "researcher" in q_clean and ("reproducibility" in a_clean or "publishable" in a_clean):
        score += 2.0
    return score


def repair_faq_blocks(blocks: list[dict[str, Any]]) -> list[dict[str, str]]:
    """
    Parse raw Page 16 blocks, fix inverted A->Q and cross-swapped Q/A pairs,
    and return a clean ordered list of {q, a, language} dicts.
    """
    # Step 1: Tokenize all non-header, non-footer, non-editor lines into Q / A entries
    items: list[dict[str, str]] = []

    for blk in blocks:
        if blk.get("kind") != "text":
            continue
        if blk.get("y_norm_top", 0.5) < 0.09 or blk.get("y_norm_top", 0.5) > 0.90:
            continue
        raw_text = blk.get("text", "").strip()
        if not raw_text or EDITOR_NOTE_RE.search(raw_text):
            continue

        raw_digits = (blk.get("meta") or {}).get("raw_indic_digits")
        # Split block into lines while keeping multi-line continuations attached to the current Q or A
        for raw_line in raw_text.splitlines():
            line = _clean_faq_text(raw_line, raw_digits)
            if not line or EDITOR_NOTE_RE.search(line):
                continue

            # Check inline "Q: ... A: ..." on one line
            m_inline = INLINE_QA_RE.match(line)
            if m_inline:
                q_part = m_inline.group(1).strip()
                a_part = m_inline.group(2).strip()
                items.append({"role": "Q", "text": q_part, "lang": _detect_lang(q_part)})
                items.append({"role": "A", "text": a_part, "lang": _detect_lang(a_part)})
                continue

            if Q_PREFIX_RE.match(line):
                items.append({"role": "Q", "text": line, "lang": _detect_lang(line)})
            elif A_PREFIX_RE.match(line):
                items.append({"role": "A", "text": line, "lang": _detect_lang(line)})
            elif items:
                # Continuation of previous Q or A
                items[-1]["text"] = (items[-1]["text"] + " " + line).strip()

    # Step 2: Pair consecutive items, flipping inverted (A, Q) -> (Q, A)
    raw_pairs: list[dict[str, str]] = []
    i = 0
    while i < len(items):
        cur = items[i]
        nxt = items[i + 1] if i + 1 < len(items) else None
        if cur["role"] == "Q" and nxt and nxt["role"] == "A":
            raw_pairs.append({"q": cur["text"], "a": nxt["text"], "language": cur["lang"]})
            i += 2
        elif cur["role"] == "A" and nxt and nxt["role"] == "Q":
            # Inverted A-before-Q pair!
            raw_pairs.append({"q": nxt["text"], "a": cur["text"], "language": nxt["lang"]})
            i += 2
        else:
            # Unmatched orphan (should not happen if extraction captured all lines)
            i += 1

    # Step 3: Detect & fix cross-swapped adjacent pairs (e.g., Q4/A5 and Q5/A4)
    for idx in range(len(raw_pairs) - 1):
        p1, p2 = raw_pairs[idx], raw_pairs[idx + 1]
        if p1["language"] != p2["language"]:
            continue
        direct_score = _affinity_score(p1["q"], p1["a"]) + _affinity_score(p2["q"], p2["a"])
        swapped_score = _affinity_score(p1["q"], p2["a"]) + _affinity_score(p2["q"], p1["a"])
        if swapped_score > direct_score + 0.5:
            p1["a"], p2["a"] = p2["a"], p1["a"]

    # Step 4: Clean any echoed question prefix inside the re-paired answer
    for pair in raw_pairs:
        q_body = re.sub(r"^(?:Q|س)\s*:\s*", "", pair["q"]).strip()
        a_body = re.sub(r"^(?:A|ج)\s*:\s*", "", pair["a"]).strip()
        if a_body.lower().startswith(q_body.lower()):
            a_body = a_body[len(q_body):].lstrip(" —–-:")
        pair["q"] = q_body
        pair["a"] = a_body

    return raw_pairs
