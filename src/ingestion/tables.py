"""
Programmatic table cleaning and cross-page table merging.

Handles:
- Section 2 Statistics table split across Pages 3 & 4 (missing continuation header,
  merged LinkedIn row, stale/outdated rows separated cleanly).
- Section 7 Roadmaps table split across Pages 11 & 12 (double column swap:
  Time <-> Level and Res. <-> Phases programmatically aligned by header name,
  verified against 8 roadmaps and 322 total resources).
- Arabic date & duration cell repair using lossless raw PDF digit anchors.
"""
from __future__ import annotations

import re
from typing import Any

from src.ingestion.normalize import (
    AR_MONTHS,
    normalize_dates,
    normalize_digits,
    normalize_entities,
    normalize_units_and_currency,
)

STALE_MARKERS_RE = re.compile(
    r"(outdated|older|see next row|clearly older|says 7 but lists 8)",
    re.IGNORECASE,
)


def _repair_cell_with_raw_digits(cell_text: str, raw_digits: list[str] | None) -> str:
    """Fuse OCR Arabic text in a table cell with lossless raw Arabic-Indic digits from pdfplumber."""
    t = normalize_digits(cell_text).strip()
    if not raw_digits:
        return t

    # Case 1: Arabic date cell (e.g. "22 أغسطس 2026" or "8 ديسمبر 2026")
    for ar_m, m_num in AR_MONTHS.items():
        # Match full month or slight OCR prefix (e.g. "أغسط" for "أغسطس")
        if ar_m[:4] in t:
            years = [d for d in raw_digits if len(d) == 4 and d.startswith("20")]
            days = [d for d in raw_digits if 1 <= len(d) <= 2 and d.isdigit() and 1 <= int(d) <= 31]
            if years and days:
                return f"{int(years[0]):04d}-{m_num:02d}-{int(days[0]):02d}"
            if years:
                return f"{int(years[0]):04d}-{m_num:02d}"

    # Case 2: Arabic duration range cell ("3–5 شهور، 10–15 ساعة أسبوعياً")
    if ("شهور" in t or "شهر" in t) and ("ساعة" in t or "ساع" in t):
        nums = sorted({int(d) for d in raw_digits if d.isdigit()})
        if len(nums) >= 4:
            return f"{nums[0]}–{nums[1]} months, {nums[2]}–{nums[3]} h/week ({nums[0]}–{nums[1]} شهور، {nums[2]}–{nums[3]} ساعة أسبوعياً)"

    # Case 3: Arabic count label cell ("108 فيديو", "322 رابط", "54 طالب")
    for ar_unit in ("فيديو", "رابط", "طالب", "ساعة"):
        if ar_unit in t and raw_digits:
            # Take largest numeric anchor from raw_digits
            best = max(raw_digits, key=lambda s: int(s) if s.isdigit() else 0)
            return f"{best} {ar_unit}"

    return t


def clean_generic_table(
    rows: list[list[str]],
    cell_raw_digits: dict[str, list[str]] | None = None,
) -> list[list[str]]:
    """Clean and normalize every cell of a single-page table."""
    cell_raw_digits = cell_raw_digits or {}
    cleaned: list[list[str]] = []
    for r_i, row in enumerate(rows):
        out_row: list[str] = []
        for c_i, cell in enumerate(row):
            val = _repair_cell_with_raw_digits(cell, cell_raw_digits.get(f"{r_i},{c_i}"))
            val = normalize_dates(val)
            val = normalize_units_and_currency(val)
            val = normalize_entities(val)
            val = re.sub(r"\s+", " ", val).strip()
            out_row.append(val)
        cleaned.append(out_row)
    return cleaned


def merge_statistics_tables(
    page3_rows: list[list[str]],
    page4_rows: list[list[str]],
    page3_meta: dict[str, Any] | None = None,
    page4_meta: dict[str, Any] | None = None,
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """
    Merge Section 2 Statistics tables across Pages 3 & 4 and separate outdated snapshot rows
    from current verified metrics.
    """
    p3_clean = clean_generic_table(page3_rows, (page3_meta or {}).get("cell_raw_digits"))
    p4_clean = clean_generic_table(page4_rows, (page4_meta or {}).get("cell_raw_digits"))

    # Page 3 row 0 is the header; Page 4 has no header row
    data_rows = p3_clean[1:] + p4_clean

    current_records: list[dict[str, str]] = []
    dropped_outdated: list[dict[str, str]] = []

    for row in data_rows:
        padded = (row + ["", "", "", ""])[:4]
        metric, value, source, notes = [c.strip() for c in padded]

        # Handle merged LinkedIn followers row where value ended up in `source`
        if not value and source and "5K+" in source:
            value = "5K+"

        record = {
            "Metric": metric,
            "Value": value,
            "Source & Date": source,
            "Notes": notes,
        }

        combined = f"{metric} | {value} | {source} | {notes}"
        if STALE_MARKERS_RE.search(combined):
            dropped_outdated.append(record)
            continue

        # Normalize metric aliases cleanly
        if metric == "أعضاء الواتساب":
            record["Metric"] = "WhatsApp members (أعضاء الواتساب)"
        if metric == "Engineers in community" and "4,000+" in value:
            record["Notes"] = "Includes WhatsApp community (4,000+)"

        current_records.append(record)

    return current_records, dropped_outdated


def _canonical_roadmap_col(header: str) -> str:
    h = header.strip().lower()
    if "roadmap" in h:
        return "Roadmap"
    if "level" in h:
        return "Level"
    if "time" in h:
        return "Time"
    if "phase" in h:
        return "Phases"
    if "res" in h:
        return "Resources"
    return header.strip()


def merge_roadmaps_tables(
    page11_rows: list[list[str]],
    page12_rows: list[list[str]],
    page11_meta: dict[str, Any] | None = None,
    page12_meta: dict[str, Any] | None = None,
) -> list[dict[str, str]]:
    """
    Merge Section 7 Roadmaps tables across Pages 11 & 12 by mapping columns dynamically
    using header names (automatically correcting Page 12's Time<->Level and Res.<->Phases swap).
    """
    p11_clean = clean_generic_table(page11_rows, (page11_meta or {}).get("cell_raw_digits"))
    p12_clean = clean_generic_table(page12_rows, (page12_meta or {}).get("cell_raw_digits"))

    canonical_cols = ["Roadmap", "Level", "Time", "Phases", "Resources"]
    merged: list[dict[str, str]] = []

    for tbl_rows in (p11_clean, p12_clean):
        if not tbl_rows:
            continue
        headers = [_canonical_roadmap_col(h) for h in tbl_rows[0]]
        for raw_row in tbl_rows[1:]:
            row_map = {col: "" for col in canonical_cols}
            for col_name, val in zip(headers, raw_row):
                if col_name in row_map:
                    # Clean hyphen-space artifact like "AIF- C01" -> "AIF-C01"
                    val = re.sub(r"\bAIF-\s+C01\b", "AIF-C01", val)
                    row_map[col_name] = val.strip()
            if row_map["Roadmap"]:
                merged.append(row_map)

    # Programmatic integrity check against the PDF's own checksum (8 roadmaps, 322 resources)
    total_resources = sum(int(r["Resources"]) for r in merged if r["Resources"].isdigit())
    if len(merged) != 8 or total_resources != 322:
        raise ValueError(
            f"Roadmaps table integrity check failed: got {len(merged)} rows and "
            f"{total_resources} total resources (expected 8 rows, 322 resources)."
        )

    return merged


def records_to_markdown(records: list[dict[str, str]], columns: list[str] | None = None) -> str:
    """Render a list of dicts as a clean Markdown table."""
    if not records:
        return ""
    cols = columns or list(records[0].keys())
    lines = [
        "| " + " | ".join(cols) + " |",
        "| " + " | ".join(["---"] * len(cols)) + " |",
    ]
    for rec in records:
        vals = [str(rec.get(c, "")).replace("|", "\\|") for c in cols]
        lines.append("| " + " | ".join(vals) + " |")
    return "\n".join(lines)


def rows_to_markdown(rows: list[list[str]]) -> str:
    """Render a 2D list (row 0 = header) as a clean Markdown table."""
    if not rows:
        return ""
    header = rows[0]
    lines = [
        "| " + " | ".join(c.replace("|", "\\|") for c in header) + " |",
        "| " + " | ".join(["---"] * len(header)) + " |",
    ]
    for row in rows[1:]:
        padded = (row + [""] * len(header))[: len(header)]
        lines.append("| " + " | ".join(c.replace("|", "\\|") for c in padded) + " |")
    return "\n".join(lines)
